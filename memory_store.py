import json
import os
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


def load_memory() -> dict:
    _ensure_dirs()
    if not os.path.isfile(MEMORY_FILE):
        return {"notes": {}, "routines": {}, "skills": {}}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("notes", {})
                data.setdefault("routines", {})
                data.setdefault("skills", {})
                return data
    except Exception:
        pass
    return {"notes": {}, "routines": {}, "skills": {}}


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


def get_routines() -> dict:
    return load_memory().get("routines", {})


def save_skill(name: str, recipe: str) -> str:
    data = load_memory()
    data["skills"][name] = recipe
    save_memory_data(data)
    return f"Learned skill '{name}'"


def get_skills() -> dict:
    return load_memory().get("skills", {})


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
