"""Fast local task-aware prompt router for HINA (< 1 ms, zero extra AI round trips)."""

import json
import re

_CHAT_RE = re.compile(
    r"^(hi+|hello+|hey+|yo+|sup|hola|namaste|good\s*(morning|afternoon|evening|night)|"
    r"how\s+are\s+you.*|who\s+are\s+you.*|what\s+can\s+u?\s*do.*|thanks?.*|thank\s+you.*|ok+|cool|nice|lol)[\s?!.]*$",
    re.IGNORECASE,
)

_MOBILE_RE = re.compile(r"\b(adb|android|phone|apk|mobile|tap\s+screen|whatsapp\s+on\s+phone)\b", re.IGNORECASE)
_CODER_RE = re.compile(
    r"(\b(vs\s*code|vscode|code|python|script|llm|ai\s+model|bot|program|software|backend|frontend|"
    r"react|node|flask|fastapi|django|bug|debug|fix\s+error|git|repo|github|compile|unit\s*test|pytest|"
    r"build\s+(an?|me)|create\s+(an?|me)\s+(app|tool|ai|site|web|script|game))\b|"
    r"\.(py|js|ts|jsx|tsx|html|css|json|rs|go|cpp|java)\b|[A-Za-z]:\\)",
    re.IGNORECASE,
)
_WEB_UI_RE = re.compile(
    r"(\b(chrome|browser|tab|tabs|youtube|gmail|whatsapp|spotify|website|webpage|click|type\s+into|"
    r"scroll|screenshot|screen|ui\s+tree|window|snap|maximize|minimize|focus)\b|https?://)",
    re.IGNORECASE,
)


def classify_intent(
    user_request: str,
    role: str = "single",
    mode_profile: str = "pilot",
    has_screen: bool = False,
) -> str:
    """Classify request into the leanest tool/prompt pack without calling an external LLM."""
    if role == "reviewer":
        return "reviewer"
    text = (user_request or "").strip()
    if has_screen:
        return "web_ui"
    if len(text) <= 64 and _CHAT_RE.match(text):
        return "chat"
    if _MOBILE_RE.search(text):
        return "mobile"
    if mode_profile == "coder" or _CODER_RE.search(text):
        return "coder"
    if mode_profile == "researcher" or _WEB_UI_RE.search(text):
        return "web_ui"
    return "system"


_PACK_SPECS = {
    "chat": {
        "tools": "done",
        "args": '{"say": "Direct warm reply", "emotion": "happy|excited|smug|curious|shy|proud"}',
        "rules": "- Reply in 1 JSON block with `\"tool\": \"done\"`. Keep answers concise and natural.",
    },
    "reviewer": {
        "tools": "read_file | list_dir | search_in_files | run_powershell | get_ui_tree | done",
        "args": '{"path": "...", "pattern": "...", "command": "...", "approved": true, "say": "Concise review"}',
        "rules": (
            "- Run at most 1-2 targeted checks (syntax/tests) before deciding.\n"
            "- Finish with `\"tool\": \"done\"`, `\"approved\": true/false`, and concrete feedback in `\"say\"`."
        ),
    },
    "coder": {
        "tools": "write_file | read_file | run_powershell | open_app | list_dir | search_files | search_in_files | git_tool | undo_last_edit | spawn_subagents | done",
        "args": (
            '{"path": "...", "content": "...", "append": false, "command": "...", '
            '"app_name": "vscode|terminal", "pattern": "...", "action": "status|diff|checkpoint", "say": "..."}'
        ),
        "rules": (
            "- Work fast: combine folder setup + launching VS Code into 1 `run_powershell` call (or `open_app` + `write_file`).\n"
            "- Write complete, runnable code via `write_file` instead of only opening the editor.\n"
            "- Never run foreground/blocking GUI loops directly in `run_powershell`; run tests once, then finish with `\"tool\": \"done\"`."
        ),
    },
    "mobile": {
        "tools": "android_adb | screenshot | save_memory | done",
        "args": (
            '{"action": "devices|tap|swipe|text|key|open_app|install_apk|screenshot", '
            '"x": 500, "y": 500, "x2": 500, "y2": 400, "text": "...", "package": "...", "keycode": "KEYCODE_HOME", "say": "..."}'
        ),
        "rules": "- Inspect connected devices/state first, perform the Android action cleanly, and finish with `\"tool\": \"done\"`.",
    },
    "web_ui": {
        "tools": (
            "browser_tab | open_url | open_app | quick_app | manage_window | get_ui_tree | screen_diff | "
            "screenshot | ocr_screen | click_element | bg_click_element | bg_type_element | mouse_click | "
            "type_text | hotkey | scroll | done"
        ),
        "args": (
            '{"action": "list_tabs|open_tab|switch_tab|read_active_tab|tab_dom_links|tab_dom_click|tab_dom_type|focus|snap|close", '
            '"url": "https://...", "query": "...", "title": "...", "selector": "...", "element_id": 1, '
            '"target_label": "...", "text": "...", "press_enter": false, "keys": ["ctrl","l"], "mode": "left|right|maximize", "say": "..."}'
        ),
        "rules": (
            "- Prefer `get_ui_tree` / `browser_tab` DOM tools first; pass `target_label` alongside `element_id` for OCR/SQLite self-healing.\n"
            "- Keep moving cleanly after each BODY RESULT until finished, then return `\"tool\": \"done\"`."
        ),
    },
    "system": {
        "tools": (
            "run_powershell | open_app | open_url | quick_app | list_dir | search_files | search_in_files | "
            "read_file | write_file | organize_folder | download_file | system_stats | list_processes | "
            "kill_process | pc_power | set_brightness | windows_notify | media_control | manage_window | "
            "clipboard_get | clipboard_set | clipboard_history | save_memory | learn_preference | save_routine | "
            "save_skill | search_memory | schedule_task | watch_folder | hidden_desktop_run | spawn_subagents | done"
        ),
        "args": (
            '{"command": "...", "app_name": "chrome|vscode|notepad|explorer|terminal|calc|settings|taskmgr", '
            '"target": "...", "path": "...", "content": "...", "action": "...", "key": "...", "value": "...", '
            '"delay_seconds": 60, "repeat_seconds": 0, "daily_time": "09:00", "subtasks": [], "say": "..."}'
        ),
        "rules": (
            "- Only include relevant `args` keys for the chosen tool.\n"
            "- Use `learn_preference` when you learn user habits/preferences, and `spawn_subagents` for 2-4 parallel tasks.\n"
            "- Continue after each BODY RESULT until complete, then reply with `\"tool\": \"done\"`."
        ),
    },
}


def format_recent_context(events: list[dict] | None, max_items: int = 4) -> str:
    """Summarize recent turns and workspace paths so restarts retain immediate continuity."""
    if not events:
        return ""
    lines: list[str] = []
    paths: list[str] = []
    for ev in events[-12:]:
        tag = str(ev.get("tag") or "").upper()
        msg = " ".join(str(ev.get("message") or ev.get("content") or "").split())
        if not msg or tag not in ("USER", "ACTION", "DONE", "HINA"):
            continue
        for m in re.findall(r"[A-Za-z]:\\[^\s\"'`,;)]+", msg):
            if m not in paths:
                paths.append(m)
        if not msg.startswith("JSON {"):
            lines.append(f"{tag}: {msg[:120]}")
    parts: list[str] = []
    if paths:
        parts.append("Recent Paths: " + ", ".join(paths[-3:]))
    if lines:
        parts.append("Recent Chat: " + " | ".join(lines[-max_items:]))
    return "\n".join(parts)


def compose_brain_prompt(
    user_request: str,
    *,
    role: str = "single",
    mode_profile: str = "pilot",
    anime_companion: bool = True,
    mode_guidance: dict[str, str] | None = None,
    notes: dict | None = None,
    skills: dict | None = None,
    adaptive: str = "",
    custom_prompt: str = "",
    plugins_sec: str = "",
    mcp_sec: str = "",
    recent_context: str = "",
    has_screen: bool = False,
) -> tuple[str, str]:
    """Build a compact, task-specific prompt tailored to the intent and brain role.

    Returns (prompt_text, pack_name).
    """
    pack = classify_intent(user_request, role=role, mode_profile=mode_profile, has_screen=has_screen)
    spec = _PACK_SPECS[pack]

    if role == "builder":
        role_line = "You are BRAIN-1 (Builder). Build fast, write clean code, and verify with Body tools."
    elif role == "reviewer":
        role_line = "You are BRAIN-2 (Reviewer). Verify files/tests via Body tools and approve only if working cleanly."
    else:
        guidance = (mode_guidance or {}).get(mode_profile, "")
        role_line = f"You control this Windows PC (+ Android ADB) via Hina. {guidance}".strip()

    persona = (
        " In `say`, speak briefly as Hina (witty anime companion) with `emotion`."
        if anime_companion
        else ""
    )

    ctx_parts: list[str] = []
    if custom_prompt:
        ctx_parts.append(f"User Rules: {custom_prompt}")
    if pack != "chat":
        if recent_context and role != "reviewer":
            ctx_parts.append(recent_context)
        if adaptive:
            ctx_parts.append(adaptive)
        if notes:
            ctx_parts.append(f"Memory: {json.dumps(notes)}")
        if skills:
            ctx_parts.append(f"Skills: {json.dumps(list(skills.keys()))}")
        if plugins_sec:
            ctx_parts.append(plugins_sec)
        if mcp_sec:
            ctx_parts.append(mcp_sec)
    elif notes:
        # Keep quick chat personal without dumping tool/plugin catalogs
        ctx_parts.append(f"Memory: {json.dumps(notes)}")

    ctx_block = ("\n" + "\n".join(ctx_parts)) if ctx_parts else ""
    tools_line = spec["tools"]
    if pack not in ("chat", "reviewer"):
        extras = []
        if plugins_sec:
            extras.append("<plugin_tool>")
        if mcp_sec:
            extras.append("mcp_list_tools | mcp_call_tool")
        if extras:
            tools_line = tools_line.replace("| done", "| " + " | ".join(extras) + " | done")

    approved_field = '  "approved": true,\n' if role == "reviewer" else ""
    prompt = (
        f"{role_line}{persona}{ctx_block}\n"
        f"[Task Profile: {pack}] Respond with 1 JSON action block:\n"
        f"```json\n{{\n"
        f'  "tool": "{tools_line}",\n'
        f'  "emotion": "happy | excited | smug | curious | shy | proud | sleepy | clumsy",\n'
        f'  "args": {spec["args"]},\n'
        f"{approved_field}"
        f'  "say": "Short Hina reply or status"\n'
        f"}}\n```\n"
        f"Rules:\n{spec['rules']}\n\nRequest: {user_request}"
    )
    return prompt, pack
