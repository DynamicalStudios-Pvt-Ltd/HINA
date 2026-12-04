import json
import os
import re
import shutil
import sys
import time
import uuid
from datetime import datetime


def get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


DATA_DIR = os.path.join(get_app_dir(), "data")
BACKUPS_DIR = os.path.join(DATA_DIR, "backups")
MEMORY_FILE = os.path.join(DATA_DIR, "memory.json")
HISTORY_FILE = os.path.join(DATA_DIR, "history.jsonl")
UNDO_FILE = os.path.join(BACKUPS_DIR, "undo_stack.json")
SCHEDULES_FILE = os.path.join(DATA_DIR, "schedules.json")


def _ensure_dirs():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(BACKUPS_DIR, exist_ok=True)


def _default_memory() -> dict:
    return {
        "notes": {},
        "routines": {},
        "skills": {},
        "preferences": [],
        "custom_prompt": "",
        "tool_stats": {},
    }


def load_memory() -> dict:
    _ensure_dirs()
    if not os.path.isfile(MEMORY_FILE):
        return _default_memory()
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("notes", {})
                data.setdefault("routines", {})
                data.setdefault("skills", {})
                data.setdefault("preferences", [])
                data.setdefault("custom_prompt", "")
                data.setdefault("tool_stats", {})
                return data
    except Exception:
        pass
    return _default_memory()


def save_memory_data(data: dict):
    _ensure_dirs()
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def set_note(key: str, value: str) -> str:
    data = load_memory()
    data["notes"][key] = value
    save_memory_data(data)
    return f"Saved memory '{key}' = '{value}'"


def get_notes() -> dict:
    return load_memory().get("notes", {})


def save_routine(name: str, command: str) -> str:
    data = load_memory()
    data["routines"][name] = command
    save_memory_data(data)
    return f"Saved routine '{name}'"


def delete_routine(name: str) -> bool:
    data = load_memory()
    if name in data.get("routines", {}):
        del data["routines"][name]
        save_memory_data(data)
        return True
    return False


def get_routines() -> dict:
    return load_memory().get("routines", {})


ROUTINE_MARKETPLACE = [
    {
        "name": "Auto-organize Downloads",
        "category": "Productivity",
        "author": "DynamicalStudios",
        "description": "Sort messy ~/Downloads files cleanly into Images, Documents, Archives, Installers, and Code.",
        "command": "Use organize_folder on my Downloads folder (~\\Downloads) and summarize what files were sorted.",
    },
    {
        "name": "Daily PC Health & Disk Report",
        "category": "System",
        "author": "DynamicalStudios",
        "description": "Check CPU load, RAM free, C/D drive free space, and top heavy processes.",
        "command": "Run system_stats and list_processes, then give a brief health check summary with recommendations.",
    },
    {
        "name": "Git PR & Code Review",
        "category": "Developer",
        "author": "DynamicalStudios",
        "description": "Inspect git status, diff stats, and recent commits in the workspace to flag issues.",
        "command": "Run git_tool status, diff, and log in the workspace and review any uncommitted changes carefully.",
    },
    {
        "name": "Daily Recon Scan",
        "category": "Security",
        "author": "DynamicalStudios",
        "description": "List listening local ports, active startup programs, and top network/memory consumers.",
        "command": "Run run_powershell to list listening TCP ports (Get-NetTCPConnection -State Listen) and high-memory processes cleanly.",
    },
    {
        "name": "Focus Desk Clean Sweep",
        "category": "Automation",
        "author": "DynamicalStudios",
        "description": "Report open windows cleanly and suggest closing noisy background apps.",
        "command": "Run manage_window list and clipboard_history, then summarize what windows are open right now.",
    },
]


def export_routines_pack() -> dict:
    return {
        "format": "hina-routine-pack-v1",
        "routines": [
            {"name": k, "command": v, "author": "local"}
            for k, v in get_routines().items()
        ],
    }


def import_routines_pack(payload: object) -> list[str]:
    imported: list[str] = []
    if isinstance(payload, dict) and "routines" in payload:
        raw_items = payload["routines"]
        if isinstance(raw_items, dict):
            items = [{"name": k, "command": v} for k, v in raw_items.items()]
        elif isinstance(raw_items, list):
            items = raw_items
        else:
            items = []
    elif isinstance(payload, dict) and "name" in payload and "command" in payload:
        items = [payload]
    elif isinstance(payload, list):
        items = payload
    else:
        items = []

    data = load_memory()
    for it in items:
        if isinstance(it, dict):
            nm = str(it.get("name") or "").strip()
            cmd = str(it.get("command") or "").strip()
            if nm and cmd:
                data["routines"][nm] = cmd
                imported.append(nm)
    if imported:
        save_memory_data(data)
    return imported


def save_skill(name: str, recipe: str) -> str:
    data = load_memory()
    data["skills"][name] = recipe
    save_memory_data(data)
    return f"Learned skill '{name}'"


def get_skills() -> dict:
    return load_memory().get("skills", {})


def get_custom_prompt() -> str:
    return (load_memory().get("custom_prompt") or "").strip()


def set_custom_prompt(text: str) -> str:
    data = load_memory()
    data["custom_prompt"] = (text or "").strip()[:2000]
    save_memory_data(data)
    return "Saved custom Hina prompt."


def get_preferences() -> list[str]:
    prefs = load_memory().get("preferences") or []
    return [str(p) for p in prefs if str(p).strip()]


def add_preference(fact: str) -> str:
    clean = " ".join((fact or "").strip().split())[:220]
    if not clean or any(tok in clean.lower() for tok in ("password", "api_key", "secret", "token=")):
        return ""
    data = load_memory()
    prefs = [str(p) for p in (data.get("preferences") or []) if str(p).strip()]
    prefs = [p for p in prefs if p.lower() != clean.lower()]
    prefs.append(clean)
    data["preferences"] = prefs[-30:]
    save_memory_data(data)
    return clean


def remove_preference(fact: str) -> bool:
    data = load_memory()
    prefs = [str(p) for p in (data.get("preferences") or [])]
    kept = [p for p in prefs if p != fact]
    if len(kept) == len(prefs):
        return False
    data["preferences"] = kept
    save_memory_data(data)
    return True


def learn_from_message(user_text: str) -> str | None:
    """Passively extract Hermes-style user preferences & rules from natural chat."""
    txt = (user_text or "").strip()
    if len(txt) < 8 or len(txt) > 320:
        return None
    patterns = [
        (r"\b(?:call me|my name is)\s+([A-Za-z0-9_.-]+(?:\s+[A-Za-z0-9_.-]+){0,2}?)(?=\s+(?:and|but|so|because|that|who)\b|[.,;!\n]|$)", True),
        (r"\bremember(?:\s+that)?\s+(.{6,140}?)(?=[.;!\n]|$)", False),
        (r"\b(i\s+(?:prefer|always use|like to use|usually use|work in)\s+.{3,120}?)(?=[.,;!\n]|$)", False),
        (r"\b((?:always|never)\s+(?:reply|respond|use|open|save|speak|code)\s+.{4,120}?)(?=[.,;!\n]|$)", False),
    ]
    learned = []
    for clause in re.split(r"[.!?\n]+|;\s*|\band\s+(?=(?:i\s|call\s|remember\s|always\s|never\s))", txt, flags=re.IGNORECASE):
        part = clause.strip()
        if not part:
            continue
        for pat, is_name in patterns:
            m = re.search(pat, part, flags=re.IGNORECASE)
            if m:
                captured = m.group(1).strip(" .,!")
                if is_name:
                    captured = f"User's name: {captured}"
                saved = add_preference(captured)
                if saved and saved not in learned:
                    learned.append(saved)
    return "; ".join(learned) if learned else None


def record_tool_usage(tool: str):
    t = (tool or "").strip()
    if not t or t == "done":
        return
    data = load_memory()
    stats = data.get("tool_stats") or {}
    stats[t] = int(stats.get(t, 0)) + 1
    data["tool_stats"] = stats
    save_memory_data(data)


def get_adaptive_profile_summary() -> str:
    data = load_memory()
    parts = []
    prefs = data.get("preferences") or []
    if prefs:
        parts.append("User Preferences: " + "; ".join(prefs[-10:]))
    stats = data.get("tool_stats") or {}
    if stats:
        top = sorted(stats.items(), key=lambda kv: kv[1], reverse=True)[:5]
        parts.append("Frequent Tools: " + ", ".join(f"{k}({v})" for k, v in top))
    return "\n".join(parts)


def search_memory(query: str) -> str:
    q = query.strip().lower()
    if not q:
        return "Error: empty search query."
    data = load_memory()
    hits = []
    for section in ("notes", "routines", "skills"):
        for k, v in data.get(section, {}).items():
            if k.startswith("_"):
                continue
            if q in str(k).lower() or q in str(v).lower():
                hits.append(f"[{section}] {k}: {v}")
    for entry in read_recent_history(200):
        txt = f"{entry.get('tag', '')} {entry.get('content', '')}"
        if q in txt.lower():
            hits.append(f"[history {entry.get('ts', '')}] {entry.get('tag')}: {entry.get('content', '')[:180]}")
    return "\n".join(hits[:25]) if hits else f"No memory/history matches for '{query}'."


def append_history(tag: str, content: str):
    _ensure_dirs()
    entry = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "tag": tag,
        "content": content,
    }
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_recent_history(limit: int = 20) -> list[dict]:
    if not os.path.isfile(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()[-limit:]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _conversations_path() -> str:
    return os.path.join(DATA_DIR, "conversations.json")


def _load_conversations_raw() -> list[dict]:
    p = _conversations_path()
    if not os.path.isfile(p):
        return []
    try:
        data = json.load(open(p, "r", encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_conversations_raw(items: list[dict]):
    _ensure_dirs()
    with open(_conversations_path(), "w", encoding="utf-8") as f:
        json.dump(items[-40:], f, indent=2)


def save_conversation(conv_id: str, title: str, events: list[dict]) -> dict:
    cid = (conv_id or uuid.uuid4().hex[:8]).strip()
    clean_title = " ".join((title or "Untitled Task").split())[:64] or "Untitled Task"
    clean_events = list(events[-80:]) if isinstance(events, list) else []
    items = [c for c in _load_conversations_raw() if c.get("id") != cid]
    entry = {
        "id": cid,
        "title": clean_title,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "count": len(clean_events),
        "events": clean_events,
    }
    items.append(entry)
    _save_conversations_raw(items)
    return entry


def list_conversations(limit: int = 25) -> list[dict]:
    items = _load_conversations_raw()
    return [
        {"id": c.get("id", ""), "title": c.get("title", "Untitled"), "updated_at": c.get("updated_at", ""), "count": len(c.get("events") or [])}
        for c in reversed(items[-limit:])
    ]


def get_conversation(conv_id: str) -> dict | None:
    for c in _load_conversations_raw():
        if c.get("id") == conv_id:
            return c
    return None


def delete_conversation(conv_id: str) -> bool:
    items = _load_conversations_raw()
    kept = [c for c in items if c.get("id") != conv_id]
    if len(kept) == len(items):
        return False
    _save_conversations_raw(kept)
    return True


def _load_undo_stack() -> list[dict]:
    _ensure_dirs()
    if not os.path.isfile(UNDO_FILE):
        return []
    try:
        with open(UNDO_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save_undo_stack(stack: list[dict]):
    _ensure_dirs()
    with open(UNDO_FILE, "w", encoding="utf-8") as f:
        json.dump(stack[-50:], f, indent=2)


def checkpoint_file(target_path: str):
    abs_path = os.path.abspath(target_path)
    stack = _load_undo_stack()
    existed = os.path.isfile(abs_path)
    backup_name = None
    if existed:
        backup_name = f"{int(time.time())}_{uuid.uuid4().hex[:8]}.bak"
        shutil.copy2(abs_path, os.path.join(BACKUPS_DIR, backup_name))
    stack.append({
        "ts": datetime.now().isoformat(timespec="seconds"),
        "path": abs_path,
        "existed": existed,
        "backup_file": backup_name,
    })
    _save_undo_stack(stack)


def undo_last_file() -> str:
    stack = _load_undo_stack()
    if not stack:
        return "Nothing to undo — no file edits recorded yet."
    item = stack.pop()
    _save_undo_stack(stack)
    target = item["path"]
    if item["existed"] and item["backup_file"]:
        bak = os.path.join(BACKUPS_DIR, item["backup_file"])
        if not os.path.isfile(bak):
            return f"Error: backup snapshot missing for {target}"
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(bak, target)
        return f"Restored previous version of: {target}"
    if os.path.isfile(target):
        os.remove(target)
        return f"Removed newly created file: {target}"
    return f"File already absent: {target}"


def list_checkpoints(limit: int = 15) -> list[dict]:
    return _load_undo_stack()[-limit:]


def load_schedules() -> list[dict]:
    _ensure_dirs()
    if not os.path.isfile(SCHEDULES_FILE):
        return []
    try:
        with open(SCHEDULES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_schedules(items: list[dict]):
    _ensure_dirs()
    with open(SCHEDULES_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)


def add_schedule(
    command: str,
    delay_seconds: int = 0,
    repeat_seconds: int = 0,
    daily_time: str = "",
) -> dict:
    items = load_schedules()
    now = time.time()
    next_run = now + max(1, delay_seconds) if delay_seconds > 0 else (
        now + max(5, repeat_seconds) if repeat_seconds > 0 else now + 60
    )
    entry = {
        "id": uuid.uuid4().hex[:8],
        "kind": "cron" if (repeat_seconds > 0 or daily_time) else "once",
        "command": command,
        "repeat_seconds": int(repeat_seconds),
        "daily_time": daily_time.strip(),
        "next_run": next_run,
        "last_date": "",
    }
    items.append(entry)
    save_schedules(items)
    return entry


def add_watcher(folder: str, pattern: str, command: str) -> dict:
    abs_dir = os.path.abspath(folder)
    seen = sorted(os.listdir(abs_dir)) if os.path.isdir(abs_dir) else []
    items = load_schedules()
    entry = {
        "id": uuid.uuid4().hex[:8],
        "kind": "watcher",
        "folder": abs_dir,
        "pattern": pattern or "*",
        "command": command,
        "seen": seen,
    }
    items.append(entry)
    save_schedules(items)
    return entry


def remove_schedule(item_id: str) -> bool:
    items = load_schedules()
    kept = [x for x in items if x.get("id") != item_id]
    if len(kept) == len(items):
        return False
    save_schedules(kept)
    return True
