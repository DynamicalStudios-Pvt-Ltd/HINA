import base64
import ctypes
import fnmatch
import hmac
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from ctypes import wintypes
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_SINGLE_INSTANCE_MUTEX = None


def _ensure_single_instance() -> bool:
    global _SINGLE_INSTANCE_MUTEX
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _SINGLE_INSTANCE_MUTEX = k32.CreateMutexW(None, False, "Local\\DynamicalStudios_HINA_SingleInstance")
    if ctypes.get_last_error() == 183:
        try:
            urllib.request.urlopen("http://127.0.0.1:8765/ui/show", timeout=2).read()
        except Exception:
            pass
        return False
    return True


if __name__ == "__main__" and not _ensure_single_instance():
    sys.exit(0)

import pyperclip
import pystray
import webview
from PIL import Image, ImageDraw

import brain_webview
import desktop_worker
import llm_backends
import macro_recorder
import mcp_client
import memory_store
import pc_tools
import plugin_loader
import selector_memory
import telegram_bridge
import updater

try:
    import pyttsx3
except Exception:
    pyttsx3 = None


BIND_HOST = "0.0.0.0"
LOCAL_HOST = "127.0.0.1"
PORT = 8765
RESOURCE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
BASE_DIR = (
    os.path.dirname(os.path.abspath(sys.executable))
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.abspath(__file__))
)
UI_DIR = os.path.join(RESOURCE_DIR, "ui")
UI_FILE = os.path.join(UI_DIR, "index.html")
PET_FILE = os.path.join(UI_DIR, "pet.html")
STORAGE_DIR = brain_webview.resolve_persistent_storage_dir(BASE_DIR)
PLUGINS_DIR = os.path.join(BASE_DIR, "plugins")
BUNDLED_PLUGINS_DIR = os.path.join(RESOURCE_DIR, "plugins")
AVATAR_FILE = os.path.join(BASE_DIR, "data", "custom_avatar.bin")
AVATAR_EXT_FILE = os.path.join(BASE_DIR, "data", "custom_avatar.ext")
LEGACY_VRM_FILE = os.path.join(BASE_DIR, "data", "custom_avatar.vrm")

plugin_loader.ensure_default_plugins(PLUGINS_DIR, BUNDLED_PLUGINS_DIR)


def get_custom_avatar_info() -> tuple[str, str]:
    """Return (url_path, disk_path) for any user-loaded 3D character (.vrm/.glb/.gltf)."""
    if os.path.isfile(AVATAR_FILE):
        ext = ".vrm"
        if os.path.isfile(AVATAR_EXT_FILE):
            try:
                raw_ext = open(AVATAR_EXT_FILE, "r", encoding="utf-8").read().strip().lower()
                if raw_ext in (".vrm", ".glb", ".gltf"):
                    ext = raw_ext
            except Exception:
                pass
        return f"/avatar/current{ext}", AVATAR_FILE
    if os.path.isfile(LEGACY_VRM_FILE):
        return "/avatar/current.vrm", LEGACY_VRM_FILE
    return "", ""

ACTIVITY_BY_TOOL = {
    "run_powershell": "coding",
    "write_file": "coding",
    "read_file": "coding",
    "list_dir": "coding",
    "search_files": "coding",
    "search_in_files": "coding",
    "git_tool": "coding",
    "organize_folder": "coding",
    "download_file": "coding",
    "recycle_path": "coding",
    "undo_last_edit": "coding",
    "screenshot": "scanning",
    "get_ui_tree": "scanning",
    "screen_diff": "scanning",
    "ocr_screen": "scanning",
    "click_element": "scanning",
    "bg_click_element": "scanning",
    "bg_type_element": "scanning",
    "hidden_desktop_run": "system",
    "spawn_subagents": "thinking",
    "mcp_list_tools": "browser",
    "mcp_call_tool": "coding",
    "mouse_click": "scanning",
    "type_text": "scanning",
    "hotkey": "scanning",
    "scroll": "scanning",
    "browser_tab": "browser",
    "open_url": "browser",
    "quick_app": "browser",
    "open_app": "browser",
    "manage_window": "browser",
    "android_adb": "mobile",
    "system_stats": "system",
    "list_processes": "system",
    "kill_process": "system",
    "pc_power": "system",
    "set_brightness": "system",
    "media_control": "system",
    "windows_notify": "system",
    "clipboard_get": "system",
    "clipboard_set": "system",
    "clipboard_history": "system",
    "save_memory": "thinking",
    "save_routine": "thinking",
    "save_skill": "thinking",
    "search_memory": "thinking",
    "schedule_task": "thinking",
    "watch_folder": "thinking",
}
CHROME_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def resolve_chrome_extension_dir() -> str:
    """Return path to the unpacked HINA Bridge extension folder, extracting if bundled."""
    local_dir = os.path.join(BASE_DIR, "chrome_extension")
    if os.path.isdir(local_dir):
        return local_dir
    bundled_dir = os.path.join(RESOURCE_DIR, "chrome_extension")
    if os.path.isdir(bundled_dir):
        shutil.copytree(bundled_dir, local_dir, dirs_exist_ok=True)
        return local_dir
    parent_dir = os.path.abspath(os.path.join(BASE_DIR, "..", "chrome_extension"))
    if os.path.isdir(parent_dir):
        return parent_dir
    return local_dir


def open_url_in_chrome(url: str):
    """Open URL in Google Chrome when installed, falling back to default browser."""
    candidates = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        shutil.which("chrome") or "",
    ]
    for exe in candidates:
        if exe and os.path.isfile(exe):
            try:
                subprocess.Popen([exe, url])
                return
            except Exception:
                pass
    webbrowser.open(url)


def apply_pure_black_titlebar(title: str = "HINA"):
    """Force Windows 11 title bar to pure OLED black (#000000) via DWM."""
    try:
        hwnd = ctypes.windll.user32.FindWindowW(None, title)
        if not hwnd:
            match = pc_tools.find_window(title)
            if not match:
                return
            hwnd, _ = match
        dwmapi = ctypes.windll.dwmapi
        dark = ctypes.c_int(1)
        black = ctypes.c_int(0x00000000)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(black), ctypes.sizeof(black))
    except Exception:
        pass


def get_or_create_pin() -> str:
    notes = memory_store.get_notes()
    pin = notes.get("_remote_pin", "")
    if isinstance(pin, str) and len(pin) == 6 and pin.isdigit():
        return pin
    pin = str(secrets.randbelow(900000) + 100000)
    memory_store.set_note("_remote_pin", pin)
    return pin


MODE_GUIDANCE = {
    "pilot": "Focus on Windows automation, apps, files, and visual GUI actions.",
    "coder": "Focus on clean code, tests, git checkpoints, and verifying builds via run_powershell.",
    "researcher": "Focus on Chrome tab inspection, summarizing web pages, and saving structured notes.",
}


VALID_EMOTIONS = {"idle", "happy", "excited", "smug", "curious", "shy", "proud", "sleepy", "clumsy", "thinking", "working", "coding", "scanning", "mobile", "browser", "system"}


def infer_emotion(text: str, default: str = "happy") -> str:
    low = (text or "").lower()
    if any(k in low for k in ("sorry", "oops", "error", "whoops", "couldn't", "failed")):
        return "clumsy"
    if any(k in low for k in ("hehe", "smirk", "easy", "of course", "piece of cake", "watch this")):
        return "smug"
    if any(k in low for k in ("yay", "awesome", "woohoo", "amazing", "ready!", "!")):
        return "excited"
    if any(k in low for k in ("blush", "baka", "thank", "sweet", "flattered")):
        return "shy"
    if any(k in low for k in ("proud", "finished", "complete", "nailed")):
        return "proud"
    if "?" in low or "hmm" in low or "let me check" in low:
        return "curious"
    if any(k in low for k in ("sleepy", "yawn", "tired", "nap")):
        return "sleepy"
    return default


def build_brain_prompt(
    user_request: str,
    role: str = "single",
    mode_profile: str = "pilot",
    anime_companion: bool = True,
) -> str:
    """Wrap a user command in the Brain-Body JSON protocol prompt with Hermes-style adaptive memory."""
    notes = {k: v for k, v in memory_store.get_notes().items() if not k.startswith("_")}
    skills = memory_store.get_skills()
    adaptive = memory_store.get_adaptive_profile_summary()
    custom_prompt = memory_store.get_custom_prompt()
    plugins_sec = plugin_loader.get_plugin_prompt_section(PLUGINS_DIR)
    mcp_sec = mcp_client.McpManager().get_prompt_summary()

    mem_parts = []
    if adaptive:
        mem_parts.append(adaptive)
    if notes:
        mem_parts.append(f"Saved User Memory: {json.dumps(notes)}")
    if skills:
        mem_parts.append(f"Learned Skills: {json.dumps(list(skills.keys()))}")
    if plugins_sec:
        mem_parts.append(plugins_sec)
    if mcp_sec:
        mem_parts.append(mcp_sec)
    mem_snippet = ("\n" + "\n".join(mem_parts)) if mem_parts else ""
    custom_snippet = f"\nCustom User Instructions (follow strictly): {custom_prompt}" if custom_prompt else ""

    mode_line = MODE_GUIDANCE.get(mode_profile, MODE_GUIDANCE["pilot"])
    persona_line = (
        " Speak in 'say' as Hina: an expressive, witty, charming anime companion who adapts to the user's style "
        "and includes an appropriate 'emotion' (`happy`, `excited`, `smug`, `curious`, `shy`, `proud`, `sleepy`, `clumsy`)."
        if anime_companion
        else ""
    )
    role_line = (
        "You are BRAIN-1 (Builder). Write clean code, save files, and run real tests via Body tools."
        if role == "builder"
        else (
            "You are BRAIN-2 (Reviewer). Inspect the code and run real tests via Body tools. "
            "In your final 'done' reply, set \"approved\": true ONLY if everything works cleanly, "
            "or \"approved\": false with exact bugs/improvements in \"say\"."
            if role == "reviewer"
            else f"You are the BRAIN controlling my Windows PC (and Android via ADB) through Hina. {mode_line}"
        )
    ) + persona_line

    return f"""{role_line}{custom_snippet}{mem_snippet}
When given a task or message, decide the next action or reply cleanly. Even for simple greetings like "hi", reply with a single JSON block using `"tool": "done"` and your warm response in `"say"` (or normal conversational text).

```json
{{
  "tool": "run_powershell | open_app | open_url | quick_app | list_dir | search_files | search_in_files | read_file | write_file | undo_last_edit | recycle_path | organize_folder | download_file | system_stats | list_processes | kill_process | pc_power | set_brightness | windows_notify | git_tool | manage_window | media_control | get_ui_tree | screen_diff | screenshot | ocr_screen | click_element | bg_click_element | bg_type_element | mouse_click | type_text | hotkey | scroll | browser_tab | android_adb | hidden_desktop_run | spawn_subagents | mcp_list_tools | mcp_call_tool | clipboard_get | clipboard_set | clipboard_history | save_memory | learn_preference | save_routine | save_skill | search_memory | schedule_task | watch_folder | <any_loaded_plugin> | done",
  "emotion": "happy | excited | smug | curious | shy | proud | sleepy | clumsy",
  "args": {{
    "command": "PowerShell command or task prompt (for run_powershell, schedule_task, watch_folder)",
    "app_name": "chrome | vscode | notepad | explorer | terminal | calc | settings | taskmgr (for open_app)",
    "target": "youtube | whatsapp | spotify | gmail (for quick_app) | process name/PID (kill_process)",
    "query": "Search query, memory query, or tab match",
    "url": "https://... (for open_url, download_file, or browser_tab)",
    "path": "File, folder, repo, or APK path",
    "pattern": "Filename pattern like *.pdf (for search_files / search_in_files / watch_folder)",
    "content": "Text content (for write_file or clipboard_set)",
    "append": false,
    "action": "focus | snap | close | list | minimize_all (manage_window) | mute | volume_up | volume_down | play_pause | next | prev | stop (media_control) | lock_screen | sleep | display_off | empty_recycle_bin | battery_wifi (pc_power) | status | diff | log | checkpoint (git_tool) | list_tabs | open_tab | switch_tab | read_active_tab | tab_dom_links | tab_dom_click | tab_dom_type | tab_dom_scroll (browser_tab) | devices | tap | swipe | text | key | open_app | install_apk | screenshot (android_adb)",
    "title": "Window title match or notification title",
    "message": "Commit message or notification text",
    "level": 70,
    "mode": "left | right | maximize | minimize (for manage_window snap)",
    "selector": "CSS selector (optional for browser_tab tab_dom_click/type)",
    "package": "Android package e.g. com.whatsapp (for android_adb open_app)",
    "keycode": "KEYCODE_HOME | KEYCODE_BACK (for android_adb key)",
    "steps": 1,
    "active_window_only": false,
    "annotate_ui": true,
    "share_with_gemini": true,
    "element_id": 1,
    "x": 500,
    "y": 500,
    "x2": 500,
    "y2": 400,
    "button": "left | right | double",
    "text": "Text to type (for type_text, bg_type_element, tab_dom_type, android_adb text)",
    "press_enter": false,
    "keys": ["ctrl", "c"],
    "amount": -300,
    "key": "Memory, routine, or skill name",
    "value": "Memory value, learned user preference, or skill recipe",
    "target_label": "Visible button/control text for SQLite + OCR self-healing fallback",
    "region": [0, 0, 800, 600],
    "desktop_name": "HINA_WorkerDesktop (for hidden_desktop_run)",
    "subtasks": [{{"name": "worker-1", "tool": "system_stats", "args": {{}}}}],
    "server": "MCP server name (for mcp_list_tools / mcp_call_tool)",
    "tool_name": "MCP tool name (for mcp_call_tool)",
    "arguments": {{}},
    "delay_seconds": 60,
    "repeat_seconds": 0,
    "daily_time": "09:00"
  }},
  "approved": true,
  "say": "Short, natural Hina reply or progress update"
}}
```

Rules:
- Only include the relevant key(s) inside "args" (and include "approved" when reviewing).
- Use `learn_preference` whenever you discover a user preference, habit, name, favorite stack, or workflow rule so Hina adapts automatically over time.
- Prefer `get_ui_tree` first for Windows UI inspection (instant structured accessibility tree with zero screenshot overhead), use `screen_diff` when checking changed bounding boxes, and fall back to `screenshot` only when full visual context is needed.
- Always pass `target_label` alongside `element_id` when clicking/acting on UI elements so HINA can self-heal via WinRT OCR + SQLite if layouts shift.
- Use `spawn_subagents` to run 2-4 independent tool or sub-LLM tasks concurrently rather than one slow sequential chain.
- After each BODY EXECUTION RESULT, keep going until the whole task is done, then reply with `"tool": "done"` and your final summary in `"say"`.

My Request: {user_request}"""


def extract_action_json(text: str) -> dict | None:
    if not text:
        return None
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    for raw in reversed(fenced):
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and "tool" in data:
                return data
        except json.JSONDecodeError:
            pass
    # Scan directly with JSONDecoder.raw_decode so multi-level {} inside write_file code never breaks parsing
    decoder = json.JSONDecoder()
    found: list[dict] = []
    pos = 0
    while True:
        idx = text.find("{", pos)
        if idx == -1:
            break
        try:
            obj, end = decoder.raw_decode(text, idx)
            if isinstance(obj, dict) and "tool" in obj:
                found.append(obj)
                pos = end
                continue
        except json.JSONDecodeError:
            pass
        pos = idx + 1
    return found[-1] if found else None


class BodyController:
    """Core backend state, HTTP/LAN bridge, Dual-Brain orchestration, voice, and tools."""

    def __init__(self):
        self.lock = threading.Lock()
        self.pending_prompts: dict[str, tuple[str, str | None]] = {}
        self.pending_browser_task: dict | None = None
        self.browser_result_event = threading.Event()
        self.browser_result_data: dict | None = None
        self.last_poll_by_brain: dict[str, float] = {}
        self.last_ext_poll_by_brain: dict[str, tuple[float, bool]] = {}
        self.brain_providers: dict[str, str] = {}
        self.current_status: str = "Idle · Ready"
        self.cancelled: bool = False
        self.is_speaking: bool = False
        self.steer_notes: list[str] = []
        self.dual_round: int = 0
        self.original_task: str = ""

        # Settings
        self.dual_brain: bool = False
        self.max_rounds: int = 4
        self.confirm: bool = False
        self.tts_enabled: bool = True
        self.always_listen: bool = False
        self.active_window_only: bool = False
        self.remote_enabled: bool = True
        self.remote_pin: str = get_or_create_pin()
        self.auto_popup: bool = True
        self.mini_hud: bool = False
        self.on_top: bool = False
        self.wake_word_enabled: bool = True
        self.mode_profile: str = "pilot"
        self.anime_companion: bool = True
        self.mascot_mood: str = "idle"
        self.mascot_activity: str = "idle"
        self.mascot_tool: str = ""
        self.use_builtin_ai: bool = True
        self.use_builtin_by_brain: dict[str, bool] = {"brain-1": True, "brain-2": True}
        self.clipboard_history: list[str] = []
        self.tray_icon = None
        self.pet_window = None
        self.pet_visible: bool = False
        avatar_url, _ = get_custom_avatar_info()
        self.avatar_version: int = 1 if avatar_url else 0
        self._idle_seq: int = 0
        self.builtin_brains = brain_webview.BuiltInBrainManager(self, extract_action_json)
        self.mcp = mcp_client.McpManager()
        self.macro = macro_recorder.MacroRecorder()

        # Event stream for WebView & Phone UI
        self._event_seq: int = 0
        self.events: list[dict] = []
        self.conversation_id: str = secrets.token_hex(4)
        self.conversation_title: str = ""

        self.window = None
        self.window_visible: bool = True
        self.reply_to_telegram: bool = False
        self.tts_queue: queue.Queue[str | None] = queue.Queue()
        self._start_tts_worker()

        notes = memory_store.get_notes()
        self.telegram = telegram_bridge.TelegramBridge(
            on_command_fn=self._on_telegram_command,
            on_log_fn=self.add_event,
        )
        self.telegram.configure(notes.get("_tg_token", ""), notes.get("_tg_chat_id", ""))
        self._start_scheduler_loop()
        self._start_clipboard_watcher()

    def _start_clipboard_watcher(self):
        def loop():
            last = ""
            while True:
                time.sleep(1.5)
                try:
                    cur = pyperclip.paste() or ""
                    if cur and cur != last and not cur.startswith("You are the BRAIN") and not cur.startswith("You are BRAIN-"):
                        last = cur
                        with self.lock:
                            if not self.clipboard_history or self.clipboard_history[0] != cur:
                                self.clipboard_history.insert(0, cur[:1500])
                                self.clipboard_history = self.clipboard_history[:25]
                except Exception:
                    pass

        threading.Thread(target=loop, daemon=True).start()

    def _on_telegram_command(self, text: str):
        self.reply_to_telegram = True
        self.dispatch_user_command(text, from_telegram=True)

    def _start_scheduler_loop(self):
        def loop():
            while True:
                time.sleep(3)
                try:
                    items = memory_store.load_schedules()
                    if not items:
                        continue
                    now = time.time()
                    now_hm = datetime.now().strftime("%H:%M")
                    today = datetime.now().strftime("%Y-%m-%d")
                    changed = False
                    kept = []
                    for item in items:
                        kind = item.get("kind")
                        if kind == "watcher":
                            folder = item.get("folder", "")
                            pattern = item.get("pattern", "*")
                            if os.path.isdir(folder):
                                current = sorted(os.listdir(folder))
                                prev_set = set(item.get("seen") or [])
                                new_files = [
                                    f for f in current
                                    if f not in prev_set and fnmatch.fnmatch(f, pattern)
                                ]
                                if new_files:
                                    item["seen"] = current
                                    changed = True
                                    for nf in new_files[:3]:
                                        full_p = os.path.join(folder, nf)
                                        cmd = item.get("command", "").replace("{file}", full_p)
                                        self.add_event("WATCHER", f"Detected '{nf}' -> running task")
                                        self.dispatch_user_command(cmd)
                            kept.append(item)
                            continue

                        daily = item.get("daily_time", "")
                        rep = int(item.get("repeat_seconds") or 0)
                        due = False
                        if daily:
                            if now_hm == daily and item.get("last_date") != today:
                                due = True
                                item["last_date"] = today
                                changed = True
                        elif now >= float(item.get("next_run") or 0):
                            due = True

                        if due:
                            self.add_event("SCHEDULE", f"Running scheduled task: {item.get('command')}")
                            self.dispatch_user_command(item.get("command", ""))
                            if daily:
                                kept.append(item)
                            elif rep > 0:
                                item["next_run"] = now + rep
                                changed = True
                                kept.append(item)
                            else:
                                changed = True
                        else:
                            kept.append(item)

                    if changed:
                        memory_store.save_schedules(kept)
                except Exception:
                    pass

        threading.Thread(target=loop, daemon=True).start()

    def new_conversation(self) -> str:
        with self.lock:
            self.cancelled = True
            self.pending_prompts.clear()
            self.events.clear()
            self.conversation_id = secrets.token_hex(4)
            self.conversation_title = ""
            self.current_status = "Idle · Ready"
            cid = self.conversation_id
        self.set_mascot_state("idle", "idle", "")
        return cid

    def load_conversation(self, conv_id: str) -> dict | None:
        conv = memory_store.get_conversation(conv_id)
        if not conv:
            return None
        with self.lock:
            self.conversation_id = conv["id"]
            self.conversation_title = conv.get("title", "")
            self.events = []
            for ev in conv.get("events") or []:
                self._event_seq += 1
                self.events.append({
                    "id": self._event_seq,
                    "tag": ev.get("tag", "INFO"),
                    "message": ev.get("message", ""),
                    "ts": ev.get("ts", ""),
                    "image_url": ev.get("image_url"),
                })
            self.current_status = "Idle · Ready"
            snapshot = list(self.events)
        return {"id": conv["id"], "title": conv.get("title", ""), "events": snapshot}

    def add_event(self, tag: str, message: str, image_url: str | None = None):
        ts = datetime.now().strftime("%H:%M:%S")
        with self.lock:
            self._event_seq += 1
            ev = {
                "id": self._event_seq,
                "tag": tag,
                "message": message,
                "ts": ts,
                "image_url": image_url,
            }
            self.events.append(ev)
            if len(self.events) > 300:
                self.events = self.events[-200:]
            if tag in ("USER", "USER+SCREEN") and not self.conversation_title:
                self.conversation_title = " ".join((message or "").split())[:52]
            cid = self.conversation_id
            ctitle = self.conversation_title or "New Task"
            ev_snap = list(self.events) if tag in ("USER", "USER+SCREEN", "HINA", "DONE", "ERROR") else None
        memory_store.append_history(tag, message)
        if ev_snap:
            memory_store.save_conversation(cid, ctitle, ev_snap)

    def get_events_since(self, since_id: int) -> list[dict]:
        with self.lock:
            return [e for e in self.events if e["id"] > since_id]

    def rotate_pin(self) -> str:
        pin = str(secrets.randbelow(900000) + 100000)
        memory_store.set_note("_remote_pin", pin)
        with self.lock:
            self.remote_pin = pin
        return pin

    def _start_tts_worker(self):
        def worker():
            engine = None
            if pyttsx3 is not None:
                try:
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 180)
                except Exception:
                    engine = None
            while True:
                msg = self.tts_queue.get()
                if msg is None:
                    break
                if engine is not None:
                    self.is_speaking = True
                    try:
                        engine.say(msg)
                        engine.runAndWait()
                    except Exception:
                        pass
                    finally:
                        self.is_speaking = False

        threading.Thread(target=worker, daemon=True).start()

    def speak(self, text: str):
        if text and self.tts_enabled:
            self.tts_queue.put(text)

    def set_prompt(
        self,
        prompt: str,
        status: str = "Waiting for Chrome Extension...",
        image_b64: str | None = None,
        brain_id: str = "brain-1",
    ):
        cfg = llm_backends.load_config()
        backend = cfg.get("brain1_backend" if brain_id == "brain-1" else "brain2_backend", "webui")
        if backend == "webui" and cfg.get("fast_router_enabled") and not image_b64:
            if llm_backends.probe_ollama(cfg.get("ollama_url")).get("available"):
                backend = "ollama"
        if backend in ("ollama", "official_api"):
            with self.lock:
                self.cancelled = False
                self.pending_prompts.pop(brain_id, None)
                lbl = cfg.get("ollama_model") if backend == "ollama" else f"{cfg.get('api_provider')}:{cfg.get('api_model')}"
                self.current_status = f"[{brain_id}] {backend.upper()} ({lbl}) thinking..."
            threading.Thread(
                target=self._dispatch_direct_llm,
                args=(brain_id, backend, prompt, image_b64, cfg),
                daemon=True,
            ).start()
            return
        with self.lock:
            self.cancelled = False
            self.pending_prompts[brain_id] = (prompt, image_b64)
            self.current_status = f"[{brain_id}] {status}"

    def _dispatch_direct_llm(self, brain_id: str, backend: str, prompt: str, image_b64: str | None, cfg: dict):
        ok, text, latency_ms = llm_backends.chat_completion(backend, prompt, image_b64=image_b64, cfg=cfg)
        with self.lock:
            if self.cancelled:
                return
        prov_label = (
            f"Ollama ({cfg.get('ollama_model', 'local')})"
            if backend == "ollama"
            else f"{cfg.get('api_provider', 'API').title()} ({cfg.get('api_model', '')})"
        )
        self.mark_poll(brain_id, f"{prov_label} · {latency_ms}ms")
        if not ok:
            with self.lock:
                self.current_status = "Idle · Ready"
            self.set_mascot_state("clumsy", "clumsy", "llm_error", reset_after=4.0)
            self.add_event("ERROR", f"[{prov_label}] {text}")
            return
        action = extract_action_json(text)
        if action:
            self.handle_action(brain_id, action)
        else:
            self.handle_plain_reply(brain_id, prov_label, text)

    def pop_prompt(self, brain_id: str = "brain-1") -> tuple[str | None, str | None]:
        with self.lock:
            if self.cancelled:
                self.pending_prompts.clear()
                return None, None
            item = self.pending_prompts.pop(brain_id, None)
            if item:
                self.current_status = f"[{brain_id}] Sent to AI — waiting..."
                return item
            return None, None

    def requeue_prompt(self, brain_id: str, prompt: str, image_b64: str | None = None):
        with self.lock:
            if not self.cancelled and brain_id not in self.pending_prompts:
                self.pending_prompts[brain_id] = (prompt, image_b64)

    def add_steer_note(self, note: str):
        with self.lock:
            self.steer_notes.append(note)
        self.add_event("STEER", f"Queued mid-run instruction: {note}")
        self.speak("Got it, steering now.")

    def consume_steer_notes(self) -> str:
        with self.lock:
            if not self.steer_notes:
                return ""
            joined = "\n".join(f"- {n}" for n in self.steer_notes)
            self.steer_notes.clear()
            return f"\n\nUSER INTERJECTION (follow this immediately):\n{joined}"

    def set_browser_task(self, task: dict) -> dict:
        self.browser_result_event.clear()
        with self.lock:
            self.browser_result_data = None
            self.pending_browser_task = task
        if self.browser_result_event.wait(timeout=12):
            with self.lock:
                return self.browser_result_data or {"ok": False, "result": "Empty browser result."}
        with self.lock:
            self.pending_browser_task = None
        return {"ok": False, "result": "Timed out waiting for Chrome extension."}

    def pop_browser_task(self) -> dict | None:
        with self.lock:
            t = self.pending_browser_task
            self.pending_browser_task = None
            return t

    def set_browser_result(self, data: dict):
        with self.lock:
            self.browser_result_data = data
        self.browser_result_event.set()

    def set_mascot_state(self, mood: str, activity: str | None = None, tool: str = "", reset_after: float = 0.0):
        with self.lock:
            self._idle_seq += 1
            seq = self._idle_seq
            self.mascot_mood = mood
            self.mascot_activity = activity or mood
            self.mascot_tool = tool
        if reset_after > 0:
            def reset_fn():
                time.sleep(reset_after)
                with self.lock:
                    if self._idle_seq == seq:
                        self.mascot_mood = "idle"
                        self.mascot_activity = "idle"
                        self.mascot_tool = ""

            threading.Thread(target=reset_fn, daemon=True).start()

    def cancel(self):
        with self.lock:
            self.cancelled = True
            self.pending_prompts.clear()
            self.pending_browser_task = None
            self.steer_notes.clear()
            self.current_status = "Stopped by user"
            self._idle_seq += 1
            self.mascot_mood = "idle"
            self.mascot_activity = "idle"
            self.mascot_tool = ""
        self.builtin_brains.clear_waiting()
        self.add_event("STOP", "Stopped all active Brains.")

    def mark_poll(self, brain_id: str, provider: str | None = None):
        with self.lock:
            self.last_poll_by_brain[brain_id] = time.time()
            if provider:
                self.brain_providers[brain_id] = provider

    def mark_extension_poll(self, brain_id: str, provider: str | None = None, ready: bool = True):
        with self.lock:
            self.last_ext_poll_by_brain[brain_id] = (time.time(), bool(ready))
        if ready:
            label = provider.strip() if isinstance(provider, str) and provider.strip() else "Chrome"
            if "(Chrome)" not in label and "(App" not in label:
                label = f"{label} (Chrome)"
            self.mark_poll(brain_id, label)

    def is_extension_ready(self, brain_id: str) -> bool:
        with self.lock:
            ts, ready = self.last_ext_poll_by_brain.get(brain_id, (0.0, False))
        return bool(ready and (time.time() - ts) < 5.0)

    def is_builtin_enabled(self, brain_id: str) -> bool:
        with self.lock:
            return bool(self.use_builtin_by_brain.get(brain_id, self.use_builtin_ai))

    def get_provider(self, brain_id: str) -> str:
        cfg = llm_backends.load_config()
        backend = cfg.get("brain1_backend" if brain_id == "brain-1" else "brain2_backend", "webui")
        if backend == "ollama":
            return f"Ollama · {cfg.get('ollama_model', 'local')}"
        if backend == "official_api":
            return f"{cfg.get('api_provider', 'API').title()} · {cfg.get('api_model', '')}"
        with self.lock:
            prov = self.brain_providers.get(brain_id, "")
        if prov:
            return prov
        pkey = self.builtin_brains.providers.get(brain_id, "")
        return brain_webview.AI_URLS.get(pkey, (pkey.title(),))[0] if pkey else ""

    def is_brain_connected(self, brain_id: str) -> bool:
        cfg = llm_backends.load_config()
        backend = cfg.get("brain1_backend" if brain_id == "brain-1" else "brain2_backend", "webui")
        if backend in ("ollama", "official_api"):
            return True
        with self.lock:
            return (time.time() - self.last_poll_by_brain.get(brain_id, 0.0)) < 8.0

    def dispatch_user_command(self, user_cmd: str, from_telegram: bool = False):
        self.builtin_brains.clear_waiting("brain-1")
        with self.lock:
            self.dual_round = 1
            self.original_task = user_cmd
            self.steer_notes.clear()
            self.reply_to_telegram = from_telegram
            self.mascot_mood = "thinking"
            role = "builder" if self.dual_brain else "single"
            profile = self.mode_profile
            anime = self.anime_companion

        self.set_mascot_state("thinking", "curious")
        learned = memory_store.learn_from_message(user_cmd)
        prompt = build_brain_prompt(user_cmd, role=role, mode_profile=profile, anime_companion=anime)
        pyperclip.copy(prompt)
        self.set_prompt(prompt, "Queued for Brain 1...", brain_id="brain-1")
        self.add_event("USER", user_cmd)
        if learned:
            self.add_event("LEARNED", f"Remembered preference: {learned}")
        if self.auto_popup:
            self.show_window()
        if not self.is_brain_connected("brain-1"):
            self.add_event("CLIPBOARD", "Brain 1 offline — prompt copied to clipboard.")

    def capture_and_send_screen(self, user_cmd: str):
        self.builtin_brains.clear_waiting("brain-1")
        active_only = self.active_window_only
        self.add_event("SCREEN", "Capturing UI-tagged screen for Brain 1...")
        path, b64, legend = pc_tools.capture_screenshot(
            BASE_DIR, active_window_only=active_only, annotate_ui=True
        )
        if not b64:
            self.add_event("ERROR", f"Screenshot failed: {path}")
            return
        extra = f"\n\nDetected UI Elements:\n{legend}" if legend else ""
        role = "builder" if self.dual_brain else "single"
        self.set_mascot_state("thinking", "scanning", "screenshot")
        prompt = build_brain_prompt(
            user_cmd + extra, role=role, mode_profile=self.mode_profile, anime_companion=self.anime_companion
        )
        self.set_prompt(prompt, "Sending screen + prompt...", image_b64=b64, brain_id="brain-1")
        img_url = f"/screenshots/{os.path.basename(path)}"
        self.add_event("USER+SCREEN", user_cmd, image_url=img_url)
        if self.auto_popup:
            self.show_window()
        if not self.is_brain_connected("brain-1"):
            self.add_event("CLIPBOARD", "Brain 1 offline — open AI App -> Open / Sign In or use Chrome Bridge.")

    def _listen_once(self) -> str:
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$rec = New-Object System.Speech.Recognition.SpeechRecognitionEngine; "
            "$rec.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar)); "
            "$rec.SetInputToDefaultAudioDevice(); "
            "$res = $rec.Recognize([TimeSpan]::FromSeconds(7)); "
            "if ($res) { Write-Output $res.Text }"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=11,
        )
        return (proc.stdout or "").strip()

    def trigger_voice_once(self):
        self.add_event("VOICE", "Listening via microphone...")
        self.speak("Listening")

        def listen():
            try:
                while self.is_speaking:
                    time.sleep(0.1)
                spoken = self._listen_once()
                if spoken:
                    self.dispatch_user_command(spoken)
                else:
                    self.add_event("VOICE", "Didn't catch any speech.")
            except Exception as exc:
                self.add_event("VOICE_ERROR", str(exc))

        threading.Thread(target=listen, daemon=True).start()

    def start_always_listen_loop(self):
        def loop():
            self.add_event("VOICE", f"Always-Listen ON ({'Wake word: Hey Hina' if self.wake_word_enabled else 'Open mic'}).")
            while self.always_listen:
                if self.is_speaking:
                    time.sleep(0.2)
                    continue
                try:
                    spoken = self._listen_once()
                    if spoken and self.always_listen:
                        low = spoken.lower().strip()
                        if self.wake_word_enabled:
                            matched = False
                            for prefix in ("hey hina", "okay hina", "ok hina", "hina", "hey body", "okay body", "ok body", "body"):
                                if low.startswith(prefix):
                                    spoken = spoken[len(prefix):].lstrip(" ,.:;-")
                                    matched = True
                                    break
                            if not matched or not spoken:
                                continue
                        self.dispatch_user_command(spoken)
                except Exception:
                    time.sleep(1.0)
            self.add_event("VOICE", "Always-Listen mode OFF.")

        threading.Thread(target=loop, daemon=True).start()

    def handle_plain_reply(self, brain_id: str, provider_name: str, text: str):
        """Show clean conversational AI replies without raw JSON warnings or stuck waiting state."""
        clean = (text or "").strip()
        if not clean:
            return
        emotion = infer_emotion(clean, default="happy")
        with self.lock:
            self.current_status = "Idle · Ready"
        self.set_mascot_state(emotion, emotion, "chat", reset_after=6.0)
        self.add_event("HINA", clean)
        if len(clean) <= 240:
            self.speak(clean)
        if self.reply_to_telegram:
            self.telegram.send_message(clean[:3500])
            self.reply_to_telegram = False

    def handle_action(self, brain_id: str, action: dict):
        tool = action.get("tool", "").strip()
        args = action.get("args") or {}
        say = (action.get("say") or "").strip()
        raw_emo = (action.get("emotion") or "").strip().lower()
        emotion = raw_emo if raw_emo in VALID_EMOTIONS else infer_emotion(say, default="happy")

        if say:
            self.speak(say)

        if tool == "done":
            if self.dual_brain:
                self._handle_dual_brain_handoff(brain_id, action)
                return
            with self.lock:
                self.current_status = "Idle · Ready"
            self.set_mascot_state(emotion, emotion, "done", reset_after=6.0)
            final_msg = say or str(args.get("summary") or args.get("message") or "").strip() or "Task completed."
            self.add_event("DONE", final_msg)
            if self.reply_to_telegram:
                self.telegram.send_message(final_msg)
                self.reply_to_telegram = False
            return

        memory_store.record_tool_usage(tool)
        action_note = say or f"Running {tool}..."
        self.add_event("ACTION", action_note)

        if self.confirm:
            summary = f"[{brain_id}] Run tool '{tool}'?\n\n{json.dumps(args, indent=2)}"
            choice = ctypes.windll.user32.MessageBoxW(None, summary, "Approve PC Action?", 0x00040024)
            if choice != 6:
                result_prompt = (
                    "BODY EXECUTION RESULT:\n"
                    "The user declined to run this action. Reply with 'tool': 'done' or propose a safer step."
                )
                self.set_prompt(result_prompt, "Declined — notifying Brain...", brain_id=brain_id)
                self.add_event("BLOCKED", "Action declined by user.")
                return

        with self.lock:
            self.current_status = f"[{brain_id}] Working: {tool}..."
        act_kind = ACTIVITY_BY_TOOL.get(tool, "coding")
        mood_val = raw_emo if raw_emo in VALID_EMOTIONS else "working"
        self.set_mascot_state(mood_val, act_kind, tool)

        threading.Thread(
            target=self._execute_tool_thread, args=(brain_id, tool, args), daemon=True
        ).start()

    def _handle_dual_brain_handoff(self, brain_id: str, action: dict):
        say = action.get("say", "")
        approved = bool(action.get("approved", False))
        max_rounds = max(1, int(self.max_rounds or 4))
        steer = self.consume_steer_notes()

        with self.lock:
            rnd = self.dual_round
            task = self.original_task

        if brain_id == "brain-1":
            if not self.is_brain_connected("brain-2"):
                final_msg = say or "Brain 2 is offline — completed with Brain 1 result."
                self.add_event("DUAL-BRAIN", "Brain 2 is offline — finishing with Brain 1 result.")
                self.add_event("DONE", final_msg)
                with self.lock:
                    self.current_status = "Idle · Ready"
                self.set_mascot_state("happy", "happy", "done", reset_after=5.0)
                return
            review_req = (
                f"Round {rnd}/{max_rounds} — Review Brain 1's work for task:\n{task}\n\n"
                f"Brain 1 summary:\n{say}{steer}\n\n"
                "Inspect the files / run tests using Body tools, then reply with 'tool': 'done', "
                "\"approved\": true/false, and concrete feedback in \"say\"."
            )
            prompt = build_brain_prompt(review_req, role="reviewer")
            self.set_prompt(prompt, f"Round {rnd}: Handing off to Brain 2...", brain_id="brain-2")
            self.add_event("HANDOFF", f"Round {rnd}/{max_rounds}: Brain 1 -> Brain 2 (Reviewer)")
            return

        if approved or rnd >= max_rounds:
            with self.lock:
                self.current_status = "Done (Dual-Brain)"
            status_note = "APPROVED by Brain 2" if approved else f"Reached max rounds ({max_rounds})"
            final_msg = f"{status_note}: {say}"
            self.add_event("DONE", final_msg)
            if self.reply_to_telegram:
                self.telegram.send_message(final_msg)
                self.reply_to_telegram = False
            return

        with self.lock:
            self.dual_round += 1
            next_rnd = self.dual_round

        refine_req = (
            f"Round {next_rnd}/{max_rounds} — Refine your solution for task:\n{task}\n\n"
            f"Brain 2 (Reviewer) feedback:\n{say}{steer}\n\n"
            "Fix the issues, re-run tests, and reply with 'tool': 'done' when ready for re-review."
        )
        prompt = build_brain_prompt(refine_req, role="builder")
        self.set_prompt(prompt, f"Round {next_rnd}: Sending feedback to Brain 1...", brain_id="brain-1")
        self.add_event("HANDOFF", f"Round {next_rnd}/{max_rounds}: Brain 2 -> Brain 1 (Builder)")

    def _execute_tool_thread(self, brain_id: str, tool: str, args: dict):
        result_text, image_b64, image_url = self._execute_tool(tool, args)
        if result_text.startswith("Error"):
            self.set_mascot_state("clumsy", "clumsy", tool, reset_after=4.5)
        else:
            self.set_mascot_state("thinking", "thinking", tool)
        self.add_event("RESULT", result_text, image_url=image_url)

        with self.lock:
            if self.cancelled:
                return

        steer = self.consume_steer_notes()
        followup = (
            f"BODY EXECUTION RESULT (tool={tool}):\n"
            f"```\n{result_text}\n```{steer}\n"
            "Decide the next action JSON, or reply with 'tool': 'done' and your final answer in 'say'."
        )
        pyperclip.copy(followup)
        self.set_prompt(
            followup,
            "Sending execution result back to Gemini...",
            image_b64=image_b64,
            brain_id=brain_id,
        )

    def _execute_tool(self, tool: str, args: dict) -> tuple[str, str | None, str | None]:
        try:
            if tool == "run_powershell":
                cmd = args.get("command", "")
                return (pc_tools.run_ps(cmd) if cmd else "Error: missing 'command'."), None, None

            if tool == "open_app":
                app_name = (args.get("app_name") or "").strip().lower()
                target = pc_tools.APP_MAP.get(app_name, args.get("app_name", ""))
                if not target:
                    return "Error: missing 'app_name'.", None, None
                subprocess.Popen(target, shell=True)
                return f"Launched application: {target}", None, None

            if tool == "open_url":
                url = (args.get("url") or "").strip()
                if not url:
                    return "Error: missing 'url'.", None, None
                webbrowser.open(url)
                return f"Opened URL: {url}", None, None

            if tool == "quick_app":
                return pc_tools.quick_app_action(args.get("target", ""), args.get("query", "")), None, None

            if tool == "list_dir":
                path = args.get("path") or os.path.expanduser("~")
                if not os.path.isdir(path):
                    return f"Error: directory not found: {path}", None, None
                entries = sorted(os.listdir(path))[:120]
                return ("\n".join(entries) if entries else "(empty directory)"), None, None

            if tool == "search_files":
                root_dir = args.get("path") or os.path.expanduser("~")
                pattern = args.get("pattern") or "*"
                if not os.path.isdir(root_dir):
                    return f"Error: directory not found: {root_dir}", None, None
                ps = (
                    f"Get-ChildItem -Path '{root_dir.replace(chr(39), chr(39)*2)}' "
                    f"-Filter '{pattern.replace(chr(39), chr(39)*2)}' -Recurse -ErrorAction SilentlyContinue "
                    "| Select-Object -First 40 -ExpandProperty FullName"
                )
                return pc_tools.run_ps(ps), None, None

            if tool == "search_in_files":
                root_dir = args.get("path") or os.path.expanduser("~")
                query = args.get("query") or ""
                pattern = args.get("pattern") or "*.*"
                if not query:
                    return "Error: missing 'query'.", None, None
                ps = (
                    f"Get-ChildItem -Path '{root_dir.replace(chr(39), chr(39)*2)}' "
                    f"-Filter '{pattern.replace(chr(39), chr(39)*2)}' -File -Recurse -ErrorAction SilentlyContinue | "
                    f"Select-String -Pattern '{query.replace(chr(39), chr(39)*2)}' -SimpleMatch -ErrorAction SilentlyContinue | "
                    "Select-Object -First 30 Path, LineNumber, Line | Format-Table -AutoSize"
                )
                return pc_tools.run_ps(ps), None, None

            if tool == "read_file":
                path = args.get("path", "")
                if not path or not os.path.isfile(path):
                    return f"Error: file not found: {path}", None, None
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    return f.read(pc_tools.MAX_OUTPUT_CHARS), None, None

            if tool == "write_file":
                path = args.get("path", "")
                content = args.get("content", "")
                append = bool(args.get("append", False))
                if not path:
                    return "Error: missing 'path'.", None, None
                memory_store.checkpoint_file(path)
                parent = os.path.dirname(os.path.abspath(path))
                if parent:
                    os.makedirs(parent, exist_ok=True)
                with open(path, "a" if append else "w", encoding="utf-8") as f:
                    f.write(content)
                return f"{'Appended to' if append else 'Wrote'} file: {path} ({len(content)} chars) [undo checkpoint saved]", None, None

            if tool == "undo_last_edit":
                return memory_store.undo_last_file(), None, None

            if tool == "recycle_path":
                path = args.get("path", "")
                if not path or not os.path.exists(path):
                    return f"Error: path not found: {path}", None, None
                escaped = path.replace("'", "''")
                ps = (
                    "Add-Type -AssemblyName Microsoft.VisualBasic; "
                    f"if (Test-Path -LiteralPath '{escaped}' -PathType Container) {{ "
                    f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory('{escaped}','OnlyErrorDialogs','SendToRecycleBin') "
                    "} else { "
                    f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('{escaped}','OnlyErrorDialogs','SendToRecycleBin') "
                    "}; Write-Output 'Moved to Recycle Bin.'"
                )
                return pc_tools.run_ps(ps), None, None

            if tool == "organize_folder":
                return pc_tools.organize_folder(args.get("path", "")), None, None

            if tool == "download_file":
                return pc_tools.download_file(args.get("url", ""), args.get("path", "")), None, None

            if tool == "kill_process":
                return pc_tools.kill_process(str(args.get("target") or "")), None, None

            if tool == "pc_power":
                return pc_tools.pc_power(args.get("action", "battery_wifi")), None, None

            if tool == "set_brightness":
                return pc_tools.set_brightness(int(args.get("level") or 70)), None, None

            if tool == "windows_notify":
                return pc_tools.windows_notify(
                    args.get("title", "HINA"), args.get("message", "")
                ), None, None

            if tool == "git_tool":
                return pc_tools.git_tool(
                    args.get("path", BASE_DIR), args.get("action", "status"), args.get("message", "")
                ), None, None

            if tool == "system_stats":
                ps = (
                    "$os = Get-CimInstance Win32_OperatingSystem; "
                    "$cpu = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average; "
                    "$ramTotal = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2); "
                    "$ramFree = [math]::Round($os.FreePhysicalMemory / 1MB, 2); "
                    "Write-Output \"CPU Load: $cpu% | RAM Free: $ramFree GB / $ramTotal GB\"; "
                    "Get-PSDrive -PSProvider FileSystem | Select-Object Name, "
                    "@{N='UsedGB';E={[math]::Round($_.Used/1GB,2)}}, "
                    "@{N='FreeGB';E={[math]::Round($_.Free/1GB,2)}} | Format-Table -AutoSize"
                )
                return pc_tools.run_ps(ps), None, None

            if tool == "list_processes":
                ps = (
                    "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 25 "
                    "Name, Id, @{N='MemMB';E={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize"
                )
                return pc_tools.run_ps(ps), None, None

            if tool == "manage_window":
                return pc_tools.manage_window(
                    args.get("action", "list"), args.get("title", ""), args.get("mode", "maximize")
                ), None, None

            if tool == "media_control":
                act = (args.get("action") or "").strip().lower()
                steps = int(args.get("steps") or 1)
                vk = pc_tools.MEDIA_VK_MAP.get(act)
                if not vk:
                    return f"Error: unknown media action '{act}'.", None, None
                pc_tools.send_virtual_key(vk, steps)
                return f"Sent media key '{act}' (x{steps}).", None, None

            if tool == "get_ui_tree":
                return pc_tools.get_ui_tree(args.get("title") or args.get("window_title") or "", int(args.get("max_elements") or 60)), None, None

            if tool == "screen_diff":
                share = bool(args.get("share_with_gemini", True))
                path, b64, note = pc_tools.capture_screen_diff(BASE_DIR, args.get("region"))
                img_url = f"/screenshots/{os.path.basename(path)}"
                return f"Captured screen diff: {note} -> {path}", (b64 if share else None), img_url

            if tool == "screenshot":
                active_only = bool(args.get("active_window_only", False))
                annotate = bool(args.get("annotate_ui", True))
                share = bool(args.get("share_with_gemini", True))
                win_title = args.get("title", "")
                path, b64, legend = pc_tools.capture_screenshot(
                    BASE_DIR,
                    active_window_only=active_only,
                    annotate_ui=annotate,
                    window_title=win_title,
                )
                if not b64:
                    return f"Error capturing screenshot: {path}", None, None
                msg = f"Captured screenshot: {path}" + (f"\n\nUI Elements:\n{legend}" if legend else "")
                img_url = f"/screenshots/{os.path.basename(path)}"
                if self.reply_to_telegram:
                    self.telegram.send_photo(path, "PC Screenshot")
                return msg, (b64 if share else None), img_url

            if tool == "ocr_screen":
                return pc_tools.ocr_screen(BASE_DIR, args.get("path", "")), None, None

            if tool == "click_element":
                eid = args.get("element_id")
                lbl = str(args.get("target_label") or args.get("query") or "")
                if eid is None and not lbl:
                    return "Error: 'element_id' or 'target_label' is required.", None, None
                return pc_tools.click_ui_element(int(eid or -1), (args.get("button") or "left").strip().lower(), target_label=lbl), None, None

            if tool == "bg_click_element":
                eid = args.get("element_id")
                lbl = str(args.get("target_label") or args.get("query") or "")
                if eid is None and not lbl:
                    return "Error: 'element_id' or 'target_label' is required.", None, None
                return pc_tools.bg_uia_action(int(eid or -1), action="click", target_label=lbl), None, None

            if tool == "bg_type_element":
                eid = args.get("element_id")
                text = args.get("text", "")
                lbl = str(args.get("target_label") or args.get("query") or "")
                if (eid is None and not lbl) or not text:
                    return "Error: 'element_id' (or 'target_label') and 'text' are required.", None, None
                return pc_tools.bg_uia_action(int(eid or -1), action="type", text=text, target_label=lbl), None, None

            if tool == "mouse_click":
                x, y = args.get("x"), args.get("y")
                if x is None or y is None:
                    return "Error: 'x' and 'y' are required.", None, None
                pc_tools.win32_mouse_click(int(x), int(y), (args.get("button") or "left").lower())
                return f"Clicked at ({x}, {y}).", None, None

            if tool == "scroll":
                amount = int(args.get("amount") or -300)
                pc_tools.win32_scroll(amount)
                return f"Scrolled by {amount}.", None, None

            if tool == "type_text":
                text = args.get("text", "")
                press_enter = bool(args.get("press_enter", False))
                if not text:
                    return "Error: missing 'text'.", None, None
                pyperclip.copy(text)
                pc_tools.win32_hotkey(["ctrl", "v"])
                if press_enter:
                    time.sleep(0.05)
                    pc_tools.send_virtual_key(pc_tools.KEY_VK_MAP["enter"], 1)
                return f"Typed {len(text)} chars{' + Enter' if press_enter else ''}.", None, None

            if tool == "hotkey":
                keys = args.get("keys") or []
                if not isinstance(keys, list) or not keys:
                    return "Error: 'keys' must be a non-empty list.", None, None
                pc_tools.win32_hotkey(keys)
                return f"Pressed hotkey: {'+'.join(keys)}.", None, None

            if tool == "browser_tab":
                res = self.set_browser_task({
                    "action": args.get("action", "read_active_tab"),
                    "url": args.get("url", ""),
                    "query": args.get("query", ""),
                    "element_id": args.get("element_id"),
                    "selector": args.get("selector", ""),
                    "text": args.get("text", ""),
                    "press_enter": bool(args.get("press_enter", False)),
                    "amount": int(args.get("amount") or 500),
                })
                return str(res.get("result", res)), None, None

            if tool == "android_adb":
                msg, b64 = pc_tools.android_adb(BASE_DIR, args.get("action", "devices"), args)
                img_url = None
                if b64 and "Captured Android phone screenshot: " in msg:
                    p = msg.split("Captured Android phone screenshot: ", 1)[1].strip()
                    img_url = f"/screenshots/{os.path.basename(p)}"
                    if self.reply_to_telegram:
                        self.telegram.send_photo(p, "Android Screenshot")
                return msg, b64, img_url

            if tool == "clipboard_history":
                with self.lock:
                    items = [f"[{i+1}] {c[:200]}" for i, c in enumerate(self.clipboard_history)]
                return ("\n".join(items) if items else "(clipboard history is empty)"), None, None

            if tool == "clipboard_get":
                text = pyperclip.paste() or ""
                return (text[:pc_tools.MAX_OUTPUT_CHARS] if text else "(clipboard is empty)"), None, None

            if tool == "clipboard_set":
                content = args.get("content", "")
                pyperclip.copy(content)
                return f"Copied {len(content)} chars to clipboard.", None, None

            if tool == "save_memory":
                return memory_store.set_note(args.get("key", ""), args.get("value", "")), None, None

            if tool == "learn_preference":
                fact = args.get("value") or args.get("key") or args.get("content") or ""
                saved = memory_store.add_preference(fact)
                return (f"Learned user preference: {saved}" if saved else "Skipped empty/sensitive preference."), None, None

            if tool == "save_routine":
                return memory_store.save_routine(args.get("key", ""), args.get("command", "")), None, None

            if tool == "save_skill":
                return memory_store.save_skill(args.get("key", ""), args.get("value", "")), None, None

            if tool == "search_memory":
                return memory_store.search_memory(args.get("query", "")), None, None

            if tool == "schedule_task":
                cmd = args.get("command", "")
                if not cmd:
                    return "Error: missing 'command'.", None, None
                entry = memory_store.add_schedule(
                    command=cmd,
                    delay_seconds=int(args.get("delay_seconds") or 0),
                    repeat_seconds=int(args.get("repeat_seconds") or 0),
                    daily_time=args.get("daily_time", ""),
                )
                return f"Persisted schedule [{entry['id']}]: {cmd}", None, None

            if tool == "watch_folder":
                folder = args.get("path") or os.path.expanduser(r"~\Downloads")
                pattern = args.get("pattern") or "*"
                cmd = args.get("command", "")
                if not cmd:
                    return "Error: missing 'command' for folder watcher.", None, None
                entry = memory_store.add_watcher(folder, pattern, cmd)
                return f"Watching '{folder}' ({pattern}) [{entry['id']}].", None, None

            if tool == "hidden_desktop_run":
                cmd_line = str(args.get("command") or args.get("app_name") or "").strip()
                dname = str(args.get("desktop_name") or "HINA_WorkerDesktop").strip()
                res = desktop_worker.launch_on_hidden_desktop(
                    cmd_line, desktop_name=dname, hidden_window=bool(args.get("hidden", False))
                )
                return (
                    f"Launched PID={res['pid']} on hidden desktop '{res['desktop']}': {res['command']}"
                    if res.get("ok")
                    else f"Error: {res.get('error')}"
                ), None, None

            if tool == "mcp_list_tools":
                srv = str(args.get("server") or "").strip()
                tools_list = self.mcp.list_tools(srv)
                if not tools_list:
                    return "No MCP tools available (configure an MCP server under Settings -> Plugins & MCP).", None, None
                lines = [f"[{t['server']}] {t['name']}: {t['description']}" for t in tools_list[:40]]
                return "\n".join(lines), None, None

            if tool == "mcp_call_tool":
                srv = str(args.get("server") or "").strip()
                tname = str(args.get("tool_name") or args.get("key") or "").strip()
                targs = args.get("arguments") or args.get("args") or {}
                if not tname:
                    return "Error: 'tool_name' is required for mcp_call_tool.", None, None
                return self.mcp.call_tool(srv, tname, targs if isinstance(targs, dict) else {}), None, None

            if tool == "spawn_subagents":
                subtasks = args.get("subtasks") or []
                if not isinstance(subtasks, list) or not subtasks:
                    return "Error: 'subtasks' non-empty list is required.", None, None
                cfg = llm_backends.load_config()

                def run_one(st: dict) -> str:
                    name = str(st.get("name") or "worker")
                    if st.get("tool"):
                        out_txt, _, _ = self._execute_tool(str(st["tool"]), st.get("args") or {})
                        return f"[{name} · {st['tool']}]\n{out_txt[:1000]}"
                    task_txt = str(st.get("task") or st.get("command") or "")
                    if not task_txt:
                        return f"[{name}] Error: empty subtask."
                    backend = str(st.get("backend") or cfg.get("brain2_backend") or "ollama")
                    if backend == "webui":
                        backend = "ollama" if cfg.get("ollama_model") else "official_api"
                    ok, reply_txt, ms = llm_backends.chat_completion(backend, task_txt, cfg=cfg)
                    return f"[{name} · {backend} · {ms}ms]\n{(reply_txt if ok else 'Error: ' + reply_txt)[:1000]}"

                results = []
                with ThreadPoolExecutor(max_workers=min(4, len(subtasks))) as pool:
                    futs = {pool.submit(run_one, s): i for i, s in enumerate(subtasks[:4]) if isinstance(s, dict)}
                    ordered = [None] * len(futs)
                    for fut in as_completed(futs):
                        ordered[futs[fut]] = fut.result()
                    results = [r for r in ordered if r]
                return "\n\n---\n\n".join(results)[:pc_tools.MAX_OUTPUT_CHARS], None, None

            plugin_out = plugin_loader.run_plugin_tool(PLUGINS_DIR, tool, args)
            if plugin_out is not None:
                return plugin_out, None, None

            return f"Error: unsupported tool '{tool}'.", None, None
        except subprocess.TimeoutExpired:
            return "Error: command timed out after 30 seconds.", None, None
        except Exception as exc:
            return f"Error: {exc}", None, None

    def show_window(self):
        if not self.window:
            return
        already_visible = self.window_visible
        if not already_visible:
            self.window.show()
        self.window_visible = True
        apply_pure_black_titlebar("HINA")
        try:
            hwnd = ctypes.windll.user32.FindWindowW(None, "HINA")
            if hwnd:
                if ctypes.windll.user32.IsIconic(hwnd):
                    # Restore only if minimized; keep maximized state intact
                    ctypes.windll.user32.ShowWindow(hwnd, 9)
                elif not already_visible:
                    ctypes.windll.user32.ShowWindow(hwnd, 5)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
        except Exception:
            pass

    def toggle_window_visibility(self):
        if not self.window:
            return
        if self.window_visible:
            self.window.hide()
            self.window_visible = False
        else:
            self.show_window()

    def apply_window_mode(self, mini_hud: bool | None = None, on_top: bool | None = None):
        prev_mini = self.mini_hud
        if mini_hud is not None:
            self.mini_hud = bool(mini_hud)
        if on_top is not None:
            self.on_top = bool(on_top)
        if not self.window:
            return
        self.window.on_top = bool(self.on_top or self.mini_hud)
        # Only resize/reposition when the user actually toggles Mini HUD mode
        if mini_hud is None or self.mini_hud == prev_mini:
            return
        user32 = ctypes.windll.user32
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)
        if self.mini_hud:
            w, h = 410, 320
            self.window.resize(w, h)
            self.window.move(max(0, sw - w - 20), max(0, sh - h - 64))
        else:
            w, h = 980, 700
            self.window.resize(w, h)
            self.window.move(max(0, (sw - w) // 2), max(0, (sh - h) // 2))

    def set_desktop_pet(self, visible: bool | None = None):
        if visible is None:
            visible = not self.pet_visible
        self.pet_visible = bool(visible)
        if self.pet_visible and not self.pet_window:
            user32 = ctypes.windll.user32
            pet_w, pet_h = 340, 340
            pet_x = max(0, user32.GetSystemMetrics(0) - pet_w - 28)
            pet_y = max(0, user32.GetSystemMetrics(1) - pet_h - 68)
            pet_win = webview.create_window(
                "Desktop Companion",
                f"http://{LOCAL_HOST}:{PORT}/pet",
                width=pet_w,
                height=pet_h,
                x=pet_x,
                y=pet_y,
                transparent=True,
                frameless=True,
                on_top=True,
            )

            def on_pet_closing():
                if self.builtin_brains.quitting:
                    return True
                self.set_desktop_pet(False)
                return False

            pet_win._hina_profile_name = "hina_ui"
            pet_win.events.closing += on_pet_closing
            self.pet_window = pet_win
            return
        if not self.pet_window:
            return
        if self.pet_visible:
            self.pet_window.show()
        else:
            self.pet_window.hide()


def make_handler(ctrl: BodyController):
    class BodyRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _is_local(self) -> bool:
            return self.client_address[0] in ("127.0.0.1", "::1")

        def _is_authorized(self, qs: dict) -> bool:
            if self._is_local():
                return True
            if not ctrl.remote_enabled:
                return False
            supplied = (self.headers.get("X-Body-Pin") or qs.get("pin", [""])[0] or "").strip()
            return bool(supplied) and hmac.compare_digest(supplied, ctrl.remote_pin)

        def _send_json(self, code: int, payload: dict):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Body-Pin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()
            self.wfile.write(body)

        def _send_bytes(self, content_type: str, data: bytes):
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _parse_path(self) -> tuple[str, dict, str]:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            brain_id = qs.get("brain_id", ["brain-1"])[0]
            return parsed.path, qs, brain_id

        def do_OPTIONS(self):
            self._send_json(200, {"ok": True})

        def do_GET(self):
            path, qs, brain_id = self._parse_path()
            if path in ("/", "/ui"):
                with open(UI_FILE, "rb") as f:
                    self._send_bytes("text/html; charset=utf-8", f.read())
                return
            if path == "/manifest.webmanifest":
                with open(os.path.join(UI_DIR, "manifest.webmanifest"), "rb") as f:
                    self._send_bytes("application/manifest+json", f.read())
                return
            if path == "/icon.svg":
                with open(os.path.join(UI_DIR, "icon.svg"), "rb") as f:
                    self._send_bytes("image/svg+xml", f.read())
                return
            if path == "/pet":
                with open(PET_FILE, "rb") as f:
                    self._send_bytes("text/html; charset=utf-8", f.read())
                return
            if path == "/hina3d.js":
                with open(os.path.join(UI_DIR, "hina3d.js"), "rb") as f:
                    self._send_bytes("application/javascript; charset=utf-8", f.read())
                return
            if path.startswith("/vendor/"):
                fname = os.path.basename(path[len("/vendor/"):])
                vendor_dir = os.path.abspath(os.path.join(UI_DIR, "vendor"))
                fpath = os.path.abspath(os.path.join(vendor_dir, fname))
                if fname and fpath.startswith(vendor_dir + os.sep) and os.path.isfile(fpath):
                    ctype = "application/javascript; charset=utf-8" if fname.endswith((".js", ".mjs")) else "application/octet-stream"
                    with open(fpath, "rb") as f:
                        self._send_bytes(ctype, f.read())
                else:
                    self._send_json(404, {"ok": False, "error": "Vendor asset not found"})
                return
            if path in ("/avatar/current.vrm", "/avatar/current.glb", "/avatar/current.gltf"):
                _url, disk_path = get_custom_avatar_info()
                if disk_path and os.path.isfile(disk_path):
                    ctype = "model/gltf+json" if path.endswith(".gltf") else "model/gltf-binary"
                    with open(disk_path, "rb") as f:
                        self._send_bytes(ctype, f.read())
                else:
                    self._send_json(404, {"ok": False, "error": "No custom avatar"})
                return

            if not self._is_authorized(qs):
                self._send_json(401, {"ok": False, "error": "Unauthorized: PIN required"})
                return

            if path.startswith("/screenshots/"):
                fname = os.path.basename(path)
                fpath = os.path.join(BASE_DIR, "screenshots", fname)
                if os.path.isfile(fpath) and fname.endswith(".png"):
                    with open(fpath, "rb") as f:
                        self._send_bytes("image/png", f.read())
                else:
                    self._send_json(404, {"ok": False, "error": "Screenshot not found"})
                return

            if path == "/ui/show":
                if self._is_local():
                    ctrl.show_window()
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/state":
                since = int(qs.get("since", ["0"])[0])
                avatar_url, _avatar_disk = get_custom_avatar_info()
                llm_cfg = llm_backends.get_public_config()
                macro_st = ctrl.macro.status()
                with ctrl.lock:
                    status = ctrl.current_status
                self._send_json(200, {
                    "ok": True,
                    "version": updater.APP_VERSION,
                    "status": status,
                    "brain1_online": ctrl.is_brain_connected("brain-1"),
                    "brain2_online": ctrl.is_brain_connected("brain-2"),
                    "brain1_need_login": bool(ctrl.builtin_brains.login_needed.get("brain-1")),
                    "brain2_need_login": bool(ctrl.builtin_brains.login_needed.get("brain-2")),
                    "brain1_diag": ctrl.builtin_brains.last_diag.get("brain-1", ""),
                    "brain2_diag": ctrl.builtin_brains.last_diag.get("brain-2", ""),
                    "brain1_provider": ctrl.get_provider("brain-1"),
                    "brain2_provider": ctrl.get_provider("brain-2"),
                    "use_builtin_b1": ctrl.is_builtin_enabled("brain-1"),
                    "use_builtin_b2": ctrl.is_builtin_enabled("brain-2"),
                    "llm_b1_backend": llm_cfg.get("brain1_backend", "webui"),
                    "llm_b2_backend": llm_cfg.get("brain2_backend", "webui"),
                    "mini_hud": ctrl.mini_hud,
                    "on_top": ctrl.on_top,
                    "auto_popup": ctrl.auto_popup,
                    "startup_enabled": pc_tools.is_startup_enabled(),
                    "mascot_mood": ctrl.mascot_mood,
                    "mascot_activity": ctrl.mascot_activity,
                    "mascot_tool": ctrl.mascot_tool,
                    "desktop_pet": ctrl.pet_visible,
                    "avatar_url": avatar_url,
                    "avatar_version": ctrl.avatar_version,
                    "is_speaking": ctrl.is_speaking,
                    "anime_companion": ctrl.anime_companion,
                    "use_builtin_ai": ctrl.use_builtin_ai,
                    "builtin_b1": ctrl.builtin_brains.providers.get("brain-1", "gemini"),
                    "builtin_b2": ctrl.builtin_brains.providers.get("brain-2", "claude"),
                    "builtin_b1_custom_url": ctrl.builtin_brains.custom_urls.get("brain-1", ""),
                    "builtin_b2_custom_url": ctrl.builtin_brains.custom_urls.get("brain-2", ""),
                    "custom_prompt": memory_store.get_custom_prompt(),
                    "preferences_count": len(memory_store.get_preferences()),
                    "macro_recording": macro_st["recording"],
                    "macro_steps": macro_st["step_count"],
                    "desktop_workers": len(desktop_worker.list_worker_processes()),
                    "conversation_id": ctrl.conversation_id,
                    "events": ctrl.get_events_since(since),
                })
                return

            if path == "/ui/live_frame":
                jpg_bytes, sw, sh = pc_tools.capture_live_jpeg()
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(jpg_bytes)))
                self.send_header("X-Screen-Width", str(sw))
                self.send_header("X-Screen-Height", str(sh))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(jpg_bytes)
                return

            if path == "/ui/clipboard_history":
                with ctrl.lock:
                    items = list(ctrl.clipboard_history)
                self._send_json(200, {"ok": True, "items": items})
                return

            if path == "/ui/remote_info":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                lan_ip = pc_tools.get_lan_ip()
                self._send_json(200, {
                    "ok": True,
                    "remote_enabled": ctrl.remote_enabled,
                    "lan_url": f"http://{lan_ip}:{PORT}",
                    "pin": ctrl.remote_pin,
                    "tg_configured": bool(ctrl.telegram.token and ctrl.telegram.chat_id),
                    "tg_chat_id": ctrl.telegram.chat_id,
                })
                return

            if path == "/ui/schedules":
                self._send_json(200, {"ok": True, "schedules": memory_store.load_schedules()})
                return

            if path == "/ui/routines":
                self._send_json(200, {
                    "ok": True,
                    "routines": memory_store.get_routines(),
                    "marketplace": memory_store.ROUTINE_MARKETPLACE,
                })
                return

            if path == "/ui/routines/export":
                pack = memory_store.export_routines_pack()
                self._send_json(200, {"ok": True, "pack": pack})
                return

            if path == "/ui/plugins":
                self._send_json(200, {"ok": True, **plugin_loader.list_plugins_info(PLUGINS_DIR)})
                return

            if path == "/ui/mcp":
                tools_list = []
                err = ""
                if qs.get("probe", ["0"])[0] == "1":
                    try:
                        tools_list = ctrl.mcp.list_tools(qs.get("server", [""])[0])
                    except Exception as exc:
                        err = str(exc)
                self._send_json(200, {"ok": True, "servers": mcp_client.load_servers(), "tools": tools_list, "error": err})
                return

            if path == "/ui/llm_backends":
                self._send_json(200, {
                    "ok": True,
                    "config": llm_backends.get_public_config(),
                    "ollama": llm_backends.probe_ollama(),
                })
                return

            if path == "/ui/selectors":
                self._send_json(200, {"ok": True, **selector_memory.list_selectors()})
                return

            if path == "/ui/macro":
                self._send_json(200, {"ok": True, **ctrl.macro.status()})
                return

            if path == "/ui/desktop_worker":
                self._send_json(200, {"ok": True, "workers": desktop_worker.list_worker_processes()})
                return

            if path == "/ui/update/check":
                self._send_json(200, updater.check_for_updates())
                return

            if path == "/ui/onboarding_status":
                lan_ip = pc_tools.get_lan_ip()
                ollama_info = llm_backends.probe_ollama()
                plugins_info = plugin_loader.list_plugins_info(PLUGINS_DIR)
                self._send_json(200, {
                    "ok": True,
                    "version": updater.APP_VERSION,
                    "pin": ctrl.remote_pin,
                    "lan_url": f"http://{lan_ip}:{PORT}",
                    "ollama": ollama_info,
                    "builtin_b1": ctrl.builtin_brains.providers.get("brain-1", "gemini"),
                    "brain1_online": ctrl.is_brain_connected("brain-1"),
                    "plugins_count": len(plugins_info["tools"]),
                    "mcp_count": len(mcp_client.load_servers()),
                })
                return

            if path == "/ui/preferences":
                mem = memory_store.load_memory()
                self._send_json(200, {
                    "ok": True,
                    "custom_prompt": mem.get("custom_prompt", ""),
                    "preferences": mem.get("preferences", []),
                    "tool_stats": mem.get("tool_stats", {}),
                })
                return

            if path == "/ui/history":
                self._send_json(200, {"ok": True, "history": memory_store.read_recent_history(40)})
                return

            if path == "/ui/conversations":
                self._send_json(200, {
                    "ok": True,
                    "current_id": ctrl.conversation_id,
                    "conversations": memory_store.list_conversations(),
                })
                return

            if path == "/status":
                with ctrl.lock:
                    has_prompt = brain_id in ctrl.pending_prompts
                    status = ctrl.current_status
                self._send_json(200, {"ok": True, "has_pending_prompt": has_prompt, "status": status})
            elif path == "/extension/next_prompt":
                prov = qs.get("provider", [None])[0]
                ready_flag = qs.get("ready", ["1"])[0] != "0"
                ctrl.mark_extension_poll(brain_id, prov, ready_flag)
                can_pop = ready_flag and ((not ctrl.is_builtin_enabled(brain_id)) or (not ctrl.builtin_brains.is_ready(brain_id)))
                prompt, image_b64 = ctrl.pop_prompt(brain_id) if can_pop else (None, None)
                self._send_json(200, {"ok": True, "prompt": prompt, "image_b64": image_b64})
            elif path == "/extension/browser_task":
                task = ctrl.pop_browser_task()
                self._send_json(200, {"ok": True, "task": task})
            else:
                self._send_json(404, {"ok": False, "error": "Not found"})

        def do_POST(self):
            path, qs, qs_brain = self._parse_path()
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8", errors="replace") if length else "{}"
            try:
                data = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                self._send_json(400, {"ok": False, "error": "Invalid JSON"})
                return

            if path == "/ui/auth":
                if not ctrl.remote_enabled and not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Phone remote is disabled on PC."})
                    return
                supplied = (data.get("pin") or "").strip()
                if hmac.compare_digest(supplied, ctrl.remote_pin):
                    self._send_json(200, {"ok": True})
                else:
                    self._send_json(401, {"ok": False, "error": "Wrong PIN."})
                return

            if not self._is_authorized(qs):
                self._send_json(401, {"ok": False, "error": "Unauthorized: PIN required"})
                return

            if path == "/ui/rotate_pin":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                self._send_json(200, {"ok": True, "pin": ctrl.rotate_pin()})
                return

            if path == "/ui/command":
                cmd = (data.get("command") or "").strip()
                if cmd:
                    ctrl.dispatch_user_command(cmd)
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/steer":
                note = (data.get("note") or "").strip()
                if note:
                    ctrl.add_steer_note(note)
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/share_screen":
                cmd = (data.get("command") or "").strip() or (
                    "Look at my current screen (with numbered UI elements) and tell me what you see or do what I need."
                )
                threading.Thread(target=ctrl.capture_and_send_screen, args=(cmd,), daemon=True).start()
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/voice":
                ctrl.trigger_voice_once()
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/stop":
                ctrl.cancel()
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/hide":
                if self._is_local():
                    ctrl.toggle_window_visibility()
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/paste_json":
                action = extract_action_json(pyperclip.paste())
                if not action:
                    self._send_json(400, {"ok": False, "error": "No valid action JSON in clipboard."})
                    return
                ctrl.handle_action("brain-1", action)
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/routines":
                name = (data.get("name") or "").strip()
                cmd = (data.get("command") or "").strip()
                if name and cmd:
                    ctrl.add_event("ROUTINE", memory_store.save_routine(name, cmd))
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/routines/import":
                payload = data.get("pack") if "pack" in data else data
                imported = memory_store.import_routines_pack(payload)
                if imported:
                    ctrl.add_event("ROUTINE", f"Imported {len(imported)} routine(s): {', '.join(imported)}")
                self._send_json(200, {"ok": bool(imported), "imported": imported, "routines": memory_store.get_routines()})
                return

            if path == "/ui/routines/delete":
                deleted = memory_store.delete_routine((data.get("name") or "").strip())
                self._send_json(200, {"ok": deleted, "routines": memory_store.get_routines()})
                return

            if path == "/ui/plugins/open_dir":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                os.makedirs(PLUGINS_DIR, exist_ok=True)
                subprocess.Popen(["explorer.exe", PLUGINS_DIR])
                self._send_json(200, {"ok": True, "plugins_dir": PLUGINS_DIR})
                return

            if path == "/ui/mcp":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                act = data.get("action", "save")
                try:
                    if act == "remove":
                        servers = mcp_client.remove_server((data.get("name") or "").strip())
                        ctrl.mcp.invalidate(data.get("name"))
                        self._send_json(200, {"ok": True, "servers": servers})
                    elif act == "probe":
                        tools_list = ctrl.mcp.list_tools((data.get("name") or "").strip())
                        self._send_json(200, {"ok": True, "tools": tools_list, "servers": mcp_client.load_servers()})
                    else:
                        servers = mcp_client.add_or_update_server(data)
                        ctrl.mcp.invalidate(data.get("name"))
                        self._send_json(200, {"ok": True, "servers": servers})
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return

            if path == "/ui/llm_backends":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                act = data.get("action", "save")
                if act == "test":
                    backend = data.get("backend") or "ollama"
                    ok, txt, ms = llm_backends.chat_completion(backend, "Reply with ONLY the word: READY", cfg=llm_backends.load_config())
                    self._send_json(200, {"ok": ok, "reply": txt, "latency_ms": ms})
                    return
                llm_backends.save_config(data)
                self._send_json(200, {"ok": True, "config": llm_backends.get_public_config(), "ollama": llm_backends.probe_ollama()})
                return

            if path == "/ui/macro":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                act = data.get("action", "status")
                if act == "start":
                    st = ctrl.macro.start()
                    ctrl.set_mascot_state("curious", "scanning", "macro")
                    ctrl.add_event("INFO", "Watch-Me-Once Macro Recorder started. Perform your workflow clicks, then click Stop & Save.")
                    self._send_json(200, {"ok": True, **st})
                elif act == "stop":
                    res = ctrl.macro.stop_and_compile((data.get("name") or "").strip())
                    ctrl.set_mascot_state("proud", "proud", "macro", reset_after=4.0)
                    if res.get("step_count"):
                        ctrl.add_event("ROUTINE", f"Recorded {res['step_count']} action(s) -> saved routine '{res['name']}'.")
                    self._send_json(200, res)
                elif act == "dom_step":
                    ctrl.macro.add_dom_step(data.get("url", ""), data.get("dom_action", "click"), data.get("selector", ""), data.get("label", ""), data.get("value", ""))
                    self._send_json(200, {"ok": True, **ctrl.macro.status()})
                else:
                    self._send_json(200, {"ok": True, **ctrl.macro.status()})
                return

            if path == "/ui/desktop_worker":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                act = data.get("action", "launch")
                if act == "cleanup":
                    msg = desktop_worker.cleanup_desktop((data.get("desktop_name") or "HINA_WorkerDesktop").strip())
                    self._send_json(200, {"ok": True, "message": msg, "workers": desktop_worker.list_worker_processes()})
                    return
                res = desktop_worker.launch_on_hidden_desktop(
                    (data.get("command") or "notepad.exe").strip(),
                    desktop_name=(data.get("desktop_name") or "HINA_WorkerDesktop").strip(),
                    hidden_window=bool(data.get("hidden", False)),
                )
                self._send_json(200 if res.get("ok") else 400, res)
                return

            if path == "/ui/update/apply":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                res = updater.download_and_stage_update((data.get("download_url") or "").strip())
                self._send_json(200 if res.get("ok") else 400, res)
                if res.get("ok") and res.get("restarting"):
                    threading.Timer(0.6, lambda: os._exit(0)).start()
                return

            if path == "/ui/conversations/new":
                cid = ctrl.new_conversation()
                self._send_json(200, {"ok": True, "conversation_id": cid, "conversations": memory_store.list_conversations()})
                return

            if path == "/ui/conversations/load":
                loaded = ctrl.load_conversation((data.get("id") or "").strip())
                if not loaded:
                    self._send_json(404, {"ok": False, "error": "Conversation not found"})
                    return
                self._send_json(200, {"ok": True, **loaded})
                return

            if path == "/ui/conversations/delete":
                deleted = memory_store.delete_conversation((data.get("id") or "").strip())
                self._send_json(200, {"ok": deleted, "conversations": memory_store.list_conversations()})
                return

            if path == "/ui/undo":
                msg = memory_store.undo_last_file()
                ctrl.add_event("UNDO", msg)
                self._send_json(200, {"ok": True, "message": msg})
                return

            if path == "/ui/schedules":
                kind = data.get("kind", "cron")
                cmd = (data.get("command") or "").strip()
                if not cmd:
                    self._send_json(400, {"ok": False, "error": "Missing command"})
                    return
                if kind == "watcher":
                    entry = memory_store.add_watcher(
                        data.get("folder") or os.path.expanduser(r"~\Downloads"),
                        data.get("pattern") or "*",
                        cmd,
                    )
                else:
                    entry = memory_store.add_schedule(
                        command=cmd,
                        delay_seconds=int(data.get("delay_seconds") or 0),
                        repeat_seconds=int(data.get("repeat_seconds") or 0),
                        daily_time=data.get("daily_time", ""),
                    )
                self._send_json(200, {"ok": True, "entry": entry})
                return

            if path == "/ui/schedules/delete":
                removed = memory_store.remove_schedule(data.get("id", ""))
                self._send_json(200, {"ok": removed})
                return

            if path == "/ui/telegram":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                tok = (data.get("token") or "").strip()
                cid = (data.get("chat_id") or "").strip()
                memory_store.set_note("_tg_token", tok)
                memory_store.set_note("_tg_chat_id", cid)
                ctrl.telegram.configure(tok, cid)
                self._send_json(200, {"ok": True, "configured": bool(tok and cid)})
                return

            if path == "/ui/remote_click":
                x = int(data.get("x", 0))
                y = int(data.get("y", 0))
                btn = (data.get("button") or "left").lower()
                pc_tools.win32_mouse_click(x, y, btn)
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/remote_type":
                txt = data.get("text", "")
                enter = bool(data.get("enter", True))
                if txt:
                    pyperclip.copy(txt)
                    pc_tools.win32_hotkey(["ctrl", "v"])
                if enter:
                    time.sleep(0.05)
                    pc_tools.send_virtual_key(pc_tools.KEY_VK_MAP["enter"], 1)
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/ai_window":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                act = data.get("action", "open")
                bid = data.get("brain_id", "brain-1")
                if "use_builtin_ai" in data:
                    val = bool(data["use_builtin_ai"])
                    ctrl.use_builtin_ai = val
                    if act == "mode":
                        ctrl.use_builtin_by_brain["brain-1"] = val
                        ctrl.use_builtin_by_brain["brain-2"] = val
                        ctrl.builtin_brains.save_prefs()
                prov = data.get("provider")
                custom_url = (data.get("custom_url") or "").strip()
                if custom_url and not custom_url.startswith(("http://", "https://")):
                    custom_url = "https://" + custom_url
                if act == "open":
                    ctrl.use_builtin_by_brain[bid] = True
                    ctrl.use_builtin_ai = True
                    ctrl.builtin_brains.open_brain(bid, prov, custom_url=custom_url or None)
                elif act == "open_chrome":
                    ctrl.use_builtin_by_brain[bid] = False
                    ctrl.use_builtin_ai = any(ctrl.use_builtin_by_brain.values())
                    if prov in brain_webview.AI_URLS or prov == "custom":
                        ctrl.builtin_brains.providers[bid] = prov
                        if prov == "custom" and custom_url.startswith(("http://", "https://")):
                            ctrl.builtin_brains.custom_urls[bid] = custom_url
                    ctrl.builtin_brains.save_prefs()
                    pkey = prov or ctrl.builtin_brains.providers.get(bid, "gemini")
                    if pkey == "custom" and custom_url.startswith(("http://", "https://")):
                        label, url = "Custom AI", custom_url
                    else:
                        label, url = brain_webview.AI_URLS.get(pkey, ("Gemini", "https://gemini.google.com/app"))
                    ext_dir = resolve_chrome_extension_dir()
                    try:
                        pyperclip.copy(ext_dir)
                    except Exception:
                        pass
                    open_url_in_chrome(url)
                    ctrl.add_event(
                        "AI_WINDOW",
                        f"Opened {label} in Chrome for {bid.upper()}. Ensure HINA Bridge is loaded ({ext_dir}), set extension role to {bid.upper()}, and refresh that AI tab.",
                    )
                    self._send_json(200, {
                        "ok": True,
                        "use_builtin_ai": ctrl.use_builtin_ai,
                        "use_builtin_b1": ctrl.is_builtin_enabled("brain-1"),
                        "use_builtin_b2": ctrl.is_builtin_enabled("brain-2"),
                        "extension_path": ext_dir,
                        "url": url,
                    })
                    return
                elif act == "hide":
                    ctrl.builtin_brains.hide_brain(bid)
                elif act == "reset_profile":
                    ctrl.use_builtin_by_brain[bid] = True
                    ctrl.use_builtin_ai = True
                    ctrl.builtin_brains.save_prefs()
                    ok = ctrl.builtin_brains.reset_profile(bid)
                    if ok:
                        ctrl.add_event(
                            "AI_WINDOW",
                            f"Cleared browser session for {bid.upper()} only — sign into any separate account safely.",
                        )
                    self._send_json(200, {
                        "ok": ok,
                        "use_builtin_ai": ctrl.use_builtin_ai,
                        "use_builtin_b1": ctrl.is_builtin_enabled("brain-1"),
                        "use_builtin_b2": ctrl.is_builtin_enabled("brain-2"),
                    })
                    return
                self._send_json(200, {
                    "ok": True,
                    "use_builtin_ai": ctrl.use_builtin_ai,
                    "use_builtin_b1": ctrl.is_builtin_enabled("brain-1"),
                    "use_builtin_b2": ctrl.is_builtin_enabled("brain-2"),
                })
                return

            if path == "/ui/poke":
                line = (data.get("line") or "").strip()
                mood = data.get("mood") or "clumsy"
                ctrl.set_mascot_state(mood, mood, "poke", reset_after=4.0)
                if line:
                    ctrl.speak(line)
                self._send_json(200, {"ok": True})
                return

            if path == "/ui/pet_window":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                if "desktop_pet" in data:
                    ctrl.set_desktop_pet(bool(data["desktop_pet"]))
                else:
                    ctrl.set_desktop_pet(None)
                self._send_json(200, {"ok": True, "desktop_pet": ctrl.pet_visible})
                return

            if path == "/ui/avatar":
                if not self._is_local():
                    self._send_json(403, {"ok": False, "error": "Localhost only"})
                    return
                if data.get("action") == "reset":
                    for fp in (AVATAR_FILE, AVATAR_EXT_FILE, LEGACY_VRM_FILE):
                        if os.path.isfile(fp):
                            os.remove(fp)
                    ctrl.avatar_version += 1
                    self._send_json(200, {"ok": True, "avatar_url": "", "avatar_version": ctrl.avatar_version})
                    return
                b64 = (data.get("b64") or "").strip()
                if not b64:
                    self._send_json(400, {"ok": False, "error": "Missing 3D avatar base64 data"})
                    return
                raw_avatar = base64.b64decode(b64)
                if len(raw_avatar) > 65 * 1024 * 1024:
                    self._send_json(413, {"ok": False, "error": "3D model file exceeds 65MB"})
                    return
                fname = (data.get("filename") or "").strip().lower()
                raw_ext = (data.get("ext") or os.path.splitext(fname)[1] or ".vrm").strip().lower()
                if not raw_ext.startswith("."):
                    raw_ext = "." + raw_ext
                if raw_ext not in (".vrm", ".glb", ".gltf"):
                    self._send_json(400, {"ok": False, "error": "Supported 3D formats: .vrm, .glb, .gltf"})
                    return
                os.makedirs(os.path.dirname(AVATAR_FILE), exist_ok=True)
                with open(AVATAR_FILE, "wb") as f:
                    f.write(raw_avatar)
                with open(AVATAR_EXT_FILE, "w", encoding="utf-8") as f:
                    f.write(raw_ext)
                if os.path.isfile(LEGACY_VRM_FILE):
                    try:
                        os.remove(LEGACY_VRM_FILE)
                    except OSError:
                        pass
                ctrl.avatar_version += 1
                self._send_json(200, {
                    "ok": True,
                    "avatar_url": f"/avatar/current{raw_ext}",
                    "avatar_version": ctrl.avatar_version,
                    "ext": raw_ext,
                })
                return

            if path == "/ui/preferences":
                act = data.get("action", "")
                if act == "add":
                    fact = (data.get("fact") or "").strip()
                    k = (data.get("key") or "").strip()
                    v = (data.get("value") or "").strip()
                    combined = fact or (f"{k}: {v}" if k and v else (v or k))
                    if not combined:
                        self._send_json(400, {"ok": False, "error": "Preference value is required."})
                        return
                    memory_store.add_preference(combined)
                elif act == "remove":
                    target = (data.get("fact") or data.get("key") or "").strip()
                    if target:
                        memory_store.remove_preference(target)
                elif act == "set_custom_prompt":
                    memory_store.set_custom_prompt(str(data.get("custom_prompt") or ""))
                mem = memory_store.load_memory()
                self._send_json(200, {
                    "ok": True,
                    "custom_prompt": mem.get("custom_prompt", ""),
                    "preferences": mem.get("preferences", []),
                    "tool_stats": mem.get("tool_stats", {}),
                })
                return

            if path == "/ui/settings":
                prev_listen = ctrl.always_listen
                ctrl.dual_brain = bool(data.get("dual_brain", ctrl.dual_brain))
                ctrl.max_rounds = int(data.get("max_rounds", ctrl.max_rounds))
                ctrl.confirm = bool(data.get("confirm", ctrl.confirm))
                ctrl.tts_enabled = bool(data.get("tts", ctrl.tts_enabled))
                ctrl.always_listen = bool(data.get("always_listen", ctrl.always_listen))
                ctrl.active_window_only = bool(data.get("active_window_only", ctrl.active_window_only))
                ctrl.wake_word_enabled = bool(data.get("wake_word", ctrl.wake_word_enabled))
                if "anime_companion" in data:
                    ctrl.anime_companion = bool(data["anime_companion"])
                if "custom_prompt" in data:
                    memory_store.set_custom_prompt(str(data["custom_prompt"] or ""))
                if data.get("mode_profile") in MODE_GUIDANCE:
                    ctrl.mode_profile = data["mode_profile"]
                if self._is_local() and "startup_enabled" in data:
                    target_path = sys.executable if getattr(sys, "frozen", False) else os.path.join(BASE_DIR, "Launch_HINA.vbs")
                    pc_tools.set_startup_enabled(bool(data["startup_enabled"]), target_path)
                if self._is_local() and "remote_enabled" in data:
                    ctrl.remote_enabled = bool(data.get("remote_enabled"))
                if self._is_local() and "auto_popup" in data:
                    ctrl.auto_popup = bool(data.get("auto_popup"))
                if self._is_local() and ("mini_hud" in data or "on_top" in data):
                    ctrl.apply_window_mode(
                        mini_hud=data.get("mini_hud"),
                        on_top=data.get("on_top"),
                    )
                if ctrl.always_listen and not prev_listen:
                    ctrl.start_always_listen_loop()
                self._send_json(200, {"ok": True})
                return

            brain_id = data.get("brain_id") or qs_brain or "brain-1"
            if path == "/extension/action":
                ctrl.mark_extension_poll(brain_id, data.get("provider"), True)
                with ctrl.lock:
                    if ctrl.cancelled:
                        self._send_json(200, {"ok": True, "ignored": "cancelled"})
                        return
                raw_text = data.get("text", "")
                action = data.get("action") or extract_action_json(raw_text)
                if not action:
                    if isinstance(raw_text, str) and raw_text.strip():
                        prov = data.get("provider") or ctrl.get_provider(brain_id)
                        ctrl.handle_plain_reply(brain_id, prov, raw_text)
                        self._send_json(200, {"ok": True, "received_tool": "plain_reply"})
                        return
                    self._send_json(400, {"ok": False, "error": "No valid action JSON or reply text found"})
                    return
                ctrl.handle_action(brain_id, action)
                self._send_json(200, {"ok": True, "received_tool": action.get("tool")})
            elif path == "/extension/browser_result":
                ctrl.mark_poll(brain_id)
                ctrl.set_browser_result(data)
                self._send_json(200, {"ok": True})
            elif path == "/extension/heal_selector":
                selector_memory.upsert_selector(
                    data.get("scope") or "chrome_dom",
                    data.get("app_key") or "web",
                    data.get("label") or "",
                    css_selector=data.get("css_selector") or "",
                    healed=True,
                )
                selector_memory.record_failure("chrome_dom", data.get("label") or "", "CSS selector fallback", data.get("css_selector") or "")
                ctrl.add_event("HEALED", f"Self-healed Chrome selector for '{data.get('label')}' -> {data.get('css_selector')}")
                self._send_json(200, {"ok": True})
            else:
                self._send_json(404, {"ok": False, "error": "Not found"})

    return BodyRequestHandler


def start_global_hotkey(ctrl: BodyController):
    def loop():
        user32 = ctypes.windll.user32
        MOD_ALT = 0x0001
        VK_SPACE = 0x20
        WM_HOTKEY = 0x0312
        if not user32.RegisterHotKey(None, 1, MOD_ALT, VK_SPACE):
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == WM_HOTKEY and msg.wParam == 1:
                ctrl.toggle_window_visibility()
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        user32.UnregisterHotKey(None, 1)

    threading.Thread(target=loop, daemon=True).start()


def make_tray_image() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((10, 10, 54, 54), outline=(255, 255, 255, 255), width=4)
    draw.line((18, 42, 46, 22), fill=(255, 255, 255, 255), width=4)
    return img


def start_tray_icon(ctrl: BodyController):
    def on_show(_icon, _item):
        ctrl.show_window()

    def on_mini(_icon, _item):
        ctrl.show_window()
        ctrl.apply_window_mode(mini_hud=not ctrl.mini_hud)

    def on_pet(_icon, _item):
        ctrl.set_desktop_pet(not ctrl.pet_visible)

    def on_stop(_icon, _item):
        ctrl.cancel()

    def on_quit(icon, _item):
        icon.stop()
        ctrl.builtin_brains.quitting = True
        for w in list(ctrl.builtin_brains.windows.values()):
            try:
                w.destroy()
            except Exception:
                pass
        if ctrl.pet_window:
            try:
                ctrl.pet_window.destroy()
            except Exception:
                pass
        if ctrl.window:
            ctrl.window.destroy()

    menu = pystray.Menu(
        pystray.MenuItem("Open HINA", on_show, default=True),
        pystray.MenuItem("Toggle Desktop Companion", on_pet),
        pystray.MenuItem("Toggle Mini HUD", on_mini),
        pystray.MenuItem("Stop Active Tasks", on_stop),
        pystray.MenuItem("Quit", on_quit),
    )
    icon = pystray.Icon("HINA", make_tray_image(), "HINA", menu)
    ctrl.tray_icon = icon
    threading.Thread(target=icon.run, daemon=True).start()


def main():
    ctrl = BodyController()
    server = ThreadingHTTPServer((BIND_HOST, PORT), make_handler(ctrl))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    start_global_hotkey(ctrl)
    start_tray_icon(ctrl)

    window = webview.create_window(
        "HINA",
        f"http://{LOCAL_HOST}:{PORT}/",
        width=980,
        height=700,
        min_size=(340, 240),
        background_color="#000000",
    )
    window._hina_profile_name = "hina_ui"
    ctrl.window = window
    ctrl.builtin_brains.create_initial_windows()

    def on_closed():
        ctrl.builtin_brains.save_prefs()
        ctrl.builtin_brains.quitting = True
        if ctrl.tray_icon:
            try:
                ctrl.tray_icon.stop()
            except Exception:
                pass
        for w in list(ctrl.builtin_brains.windows.values()):
            try:
                w.destroy()
            except Exception:
                pass
        if ctrl.pet_window:
            try:
                ctrl.pet_window.destroy()
            except Exception:
                pass

    window.events.closed += on_closed

    def on_shown():
        if not ctrl.pet_visible and ctrl.pet_window:
            try:
                ctrl.pet_window.hide()
            except Exception:
                pass
        ctrl.builtin_brains.start_loop()
        for _ in range(10):
            if ctypes.windll.user32.FindWindowW(None, "HINA") or pc_tools.find_window("HINA"):
                apply_pure_black_titlebar("HINA")
                break
            time.sleep(0.15)

    os.makedirs(STORAGE_DIR, exist_ok=True)
    os.environ.setdefault(
        "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS",
        "--disable-blink-features=AutomationControlled --disable-background-timer-throttling --disable-renderer-backgrounding --disable-backgrounding-occluded-windows",
    )
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    brain_webview.install_profile_isolation_hook()
    webview.start(
        on_shown,
        user_agent=CHROME_USER_AGENT,
        private_mode=False,
        storage_path=STORAGE_DIR,
        debug=False,
    )


if __name__ == "__main__":
    main()
