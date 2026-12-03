""""Watch Me Once" Macro-to-Agent Recorder for HINA."""
import ctypes
import json
import os
import subprocess
import threading
import time
from ctypes import wintypes

import memory_store


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def _macros_file() -> str:
    return os.path.join(memory_store.DATA_DIR, "macros.json")


def _get_foreground_title() -> str:
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return ""
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value.strip()


def _inspect_uia_label_at(x: int, y: int) -> dict:
    ps = (
        "Add-Type -AssemblyName UIAutomationClient; "
        f"$el = [System.Windows.Automation.AutomationElement]::FromPoint([System.Windows.Point]::new({x}, {y})); "
        "if ($null -eq $el) { Write-Output '{}'; exit 0 }; "
        "$ct = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\\.', ''; "
        "$n = ($el.Current.Name -replace '[\\r\\n]+', ' ').Trim(); "
        "$aid = ($el.Current.AutomationId -replace '[\\r\\n]+', ' ').Trim(); "
        "@{ct=$ct; name=$n; aid=$aid} | ConvertTo-Json -Compress"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=3,
        )
        raw = (proc.stdout or "").strip()
        if raw.startswith("{"):
            return json.loads(raw)
    except Exception:
        pass
    return {}


class MacroRecorder:
    """Safely records user clicks + foreground app/UIA targets and converts them to runnable HINA routines."""

    def __init__(self):
        self.lock = threading.Lock()
        self.recording = False
        self.steps: list[dict] = []
        self._stop_evt = threading.Event()
        self._thread = None
        self._started_at = 0.0

    def status(self) -> dict:
        with self.lock:
            return {
                "recording": self.recording,
                "step_count": len(self.steps),
                "steps": list(self.steps[-40:]),
            }

    def start(self) -> dict:
        with self.lock:
            if self.recording:
                return {"recording": True, "step_count": len(self.steps)}
            self.steps = []
            self.recording = True
            self._started_at = time.time()
            self._stop_evt.clear()
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        return {"recording": True, "step_count": 0}

    def add_dom_step(self, url: str, action: str, selector: str = "", label: str = "", value: str = ""):
        with self.lock:
            if not self.recording:
                return
            self.steps.append({
                "kind": "chrome_dom",
                "t": round(time.time() - self._started_at, 2),
                "url": url[:200],
                "action": action,
                "selector": selector[:160],
                "label": label[:120],
                "value": value[:120],
            })

    def _poll_loop(self):
        user32 = ctypes.windll.user32
        was_left = False
        was_right = False
        while not self._stop_evt.is_set():
            l_down = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
            r_down = bool(user32.GetAsyncKeyState(0x02) & 0x8000)
            if (l_down and not was_left) or (r_down and not was_right):
                pt = _POINT()
                user32.GetCursorPos(ctypes.byref(pt))
                win_title = _get_foreground_title()
                btn = "right" if (r_down and not was_right) else "left"
                # Ignore clicks inside HINA's own window controls
                if win_title and win_title != "HINA":
                    idx = None
                    with self.lock:
                        if self.recording and len(self.steps) < 80:
                            idx = len(self.steps)
                            self.steps.append({
                                "kind": "desktop_click",
                                "t": round(time.time() - self._started_at, 2),
                                "window": win_title[:80],
                                "button": btn,
                                "x": int(pt.x),
                                "y": int(pt.y),
                                "uia": {},
                            })
                    if idx is not None:
                        threading.Thread(
                            target=self._enrich_uia, args=(idx, int(pt.x), int(pt.y)), daemon=True
                        ).start()
            was_left = l_down
            was_right = r_down
            time.sleep(0.03)

    def _enrich_uia(self, idx: int, x: int, y: int):
        info = _inspect_uia_label_at(x, y)
        if not info:
            return
        with self.lock:
            if 0 <= idx < len(self.steps):
                self.steps[idx]["uia"] = info

    def stop_and_compile(self, routine_name: str = "") -> dict:
        with self.lock:
            self.recording = False
            self._stop_evt.set()
        time.sleep(0.25)
        with self.lock:
            captured = list(self.steps)

        lines = []
        for i, st in enumerate(captured, 1):
            if st["kind"] == "chrome_dom":
                target = st.get("label") or st.get("selector") or "target"
                lines.append(
                    f"{i}. On tab `{st.get('url', '')}`, perform `{st.get('action')}` on `{target}`"
                    + (f" with text `{st['value']}`" if st.get("value") else "")
                )
            else:
                uia = st.get("uia") or {}
                lbl = uia.get("name") or ""
                ct = uia.get("ct") or ""
                desc = f"{ct} '{lbl}'" if lbl else f"point ({st['x']}, {st['y']})"
                lines.append(
                    f"{i}. In window \"{st.get('window', 'Desktop')}\", focus if needed, inspect via `get_ui_tree`, "
                    f"and {st.get('button', 'left')}-click {desc} (fallback @({st['x']},{st['y']}))."
                )

        compiled_prompt = (
            "Execute this recorded user workflow step by step using `get_ui_tree`, `bg_click_element`, "
            "`click_element`, or `browser_tab`, verifying each step cleanly:\n" + ("\n".join(lines) if lines else "(no steps recorded)")
        )
        name = (routine_name or f"Macro_{int(time.time())}").strip()
        if captured:
            memory_store.save_routine(name, compiled_prompt)
            self._save_macro_record({"name": name, "steps": captured, "command": compiled_prompt, "ts": time.time()})

        return {
            "ok": True,
            "name": name,
            "step_count": len(captured),
            "steps": captured,
            "command": compiled_prompt,
        }

    def _save_macro_record(self, rec: dict):
        os.makedirs(memory_store.DATA_DIR, exist_ok=True)
        path = _macros_file()
        existing = []
        if os.path.isfile(path):
            try:
                existing = json.load(open(path, "r", encoding="utf-8"))
            except Exception:
                existing = []
        existing.append(rec)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(existing[-25:], f, indent=2)
