"""SQLite-backed Self-Healing Selector & Error Memory for UIA + Chrome DOM targeting."""
import os
import sqlite3
import threading
import time


import memory_store

_DB_LOCK = threading.Lock()


def _db_path() -> str:
    return os.path.join(memory_store.DATA_DIR, "hina_selectors.db")


def _connect():
    os.makedirs(memory_store.DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(_db_path(), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS selectors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scope TEXT NOT NULL,
            app_key TEXT NOT NULL,
            target_label TEXT NOT NULL,
            control_type TEXT DEFAULT '',
            automation_id TEXT DEFAULT '',
            css_selector TEXT DEFAULT '',
            x INTEGER DEFAULT 0,
            y INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            healed_count INTEGER DEFAULT 0,
            last_error TEXT DEFAULT '',
            updated_at REAL DEFAULT 0,
            UNIQUE(scope, app_key, target_label)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS failure_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            scope TEXT NOT NULL,
            target TEXT NOT NULL,
            error_msg TEXT NOT NULL,
            resolution TEXT DEFAULT ''
        )
        """
    )
    conn.commit()
    return conn


def upsert_selector(
    scope: str,
    app_key: str,
    target_label: str,
    control_type: str = "",
    automation_id: str = "",
    css_selector: str = "",
    x: int = 0,
    y: int = 0,
    healed: bool = False,
):
    lbl = " ".join((target_label or "").strip().split())
    if not lbl:
        return
    with _DB_LOCK:
        conn = _connect()
        try:
            conn.execute(
                """
                INSERT INTO selectors
                    (scope, app_key, target_label, control_type, automation_id, css_selector, x, y, success_count, healed_count, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(scope, app_key, target_label) DO UPDATE SET
                    control_type=CASE WHEN excluded.control_type != '' THEN excluded.control_type ELSE selectors.control_type END,
                    automation_id=CASE WHEN excluded.automation_id != '' THEN excluded.automation_id ELSE selectors.automation_id END,
                    css_selector=CASE WHEN excluded.css_selector != '' THEN excluded.css_selector ELSE selectors.css_selector END,
                    x=CASE WHEN excluded.x > 0 THEN excluded.x ELSE selectors.x END,
                    y=CASE WHEN excluded.y > 0 THEN excluded.y ELSE selectors.y END,
                    success_count=selectors.success_count + 1,
                    healed_count=selectors.healed_count + excluded.healed_count,
                    updated_at=excluded.updated_at
                """,
                (
                    scope,
                    (app_key or "global").lower(),
                    lbl,
                    control_type,
                    automation_id,
                    css_selector,
                    int(x or 0),
                    int(y or 0),
                    1 if healed else 0,
                    time.time(),
                ),
            )
            conn.commit()
        finally:
            conn.close()


def lookup_selector(scope: str, app_key: str, target_label: str) -> dict | None:
    lbl = " ".join((target_label or "").strip().split())
    if not lbl:
        return None
    with _DB_LOCK:
        conn = _connect()
        try:
            row = conn.execute(
                """
                SELECT * FROM selectors
                WHERE scope = ? AND (app_key = ? OR app_key = 'global') AND LOWER(target_label) = LOWER(?)
                ORDER BY (app_key = ?) DESC, updated_at DESC LIMIT 1
                """,
                (scope, (app_key or "global").lower(), lbl, (app_key or "global").lower()),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def record_failure(scope: str, target: str, error_msg: str, resolution: str = ""):
    with _DB_LOCK:
        conn = _connect()
        try:
            conn.execute(
                "INSERT INTO failure_log (ts, scope, target, error_msg, resolution) VALUES (?, ?, ?, ?, ?)",
                (time.time(), scope, target[:200], error_msg[:400], resolution[:300]),
            )
            conn.commit()
        finally:
            conn.close()


def list_selectors(limit: int = 50) -> dict:
    with _DB_LOCK:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT * FROM selectors ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
            errs = conn.execute(
                "SELECT * FROM failure_log ORDER BY ts DESC LIMIT 20"
            ).fetchall()
            return {
                "selectors": [dict(r) for r in rows],
                "failures": [dict(r) for r in errs],
            }
        finally:
            conn.close()
