# Web-AI Body — Technical Architecture & Protocol

> Maintained by [**DynamicalStudios Private Limited**](https://github.com/DynamicalStudios-Pvt-Ltd)

## 1. High-Level Data Flow

```text
User Input (Desktop UI / Mini HUD / Wake-Word Voice / Phone PWA / Telegram)
   │
   ▼
BodyController (body_app.py · 0.0.0.0:8765)
   ├─► Built-in AI Windows (brain_webview.py · WebView2 + persistent storage)
   └─► Optional Chrome Extension (chrome_extension/content.js + background.js)
          │
          ▼  (Returns JSON action block)
   BodyController.handle_action(brain_id, action)
          │
          ├─► "tool": "done" ──► Single-Brain finish OR Dual-Brain Handoff (Brain 1 ↔ Brain 2)
          └─► Tool execution (pc_tools.py / memory_store.py / browser_task)
                    │
                    └─► Sends BODY EXECUTION RESULT (+ optional screenshot PNG) back to AI
```

---

## 2. Brain-Body JSON Protocol

Every prompt sent to an AI Brain wraps the user’s request (plus optional saved notes/skills and active mode guidance) and instructs the AI to reply with one JSON block:

```json
{
  "tool": "screenshot",
  "args": {
    "active_window_only": false,
    "annotate_ui": true,
    "share_with_gemini": true
  },
  "approved": true,
  "say": "Taking a quick look at your screen!"
}
```

### Modes (`mode_profile`)
- **`pilot`**: Windows automation, apps, files, and visual GUI actions.
- **`coder`**: Code editing, test execution, `git_tool` checkpoints, and build verification.
- **`researcher`**: Chrome tab reading, DOM inspection, summarization, and structured notes.

### Dual-Brain Collaboration Flow
1. **Brain 1 (Builder)** receives the task and runs `write_file` / `run_powershell` / tests.
2. When Brain 1 sends `"tool": "done"`, `BodyController._handle_dual_brain_handoff` forwards Brain 1's summary (+ any mid-run **Steer** notes) to **Brain 2 (Reviewer)** if `brain-2` is connected.
3. **Brain 2** inspects files and runs verification commands.
4. When Brain 2 sends `"tool": "done"`:
   - If `"approved": true` or `dual_round >= max_rounds`, the loop completes.
   - Otherwise, feedback is routed back to **Brain 1** for the next refinement round.

---

## 3. Local HTTP & LAN API Surface (`127.0.0.1:8765` / `0.0.0.0:8765`)

All requests from non-localhost IP addresses require `remote_enabled = True` and a matching 6-digit PIN passed via the `X-Body-Pin` header or `?pin=` query parameter.

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/` | `GET` | Serves the pure-black UI / Mobile PWA (`ui/index.html`) |
| `/ui/state?since=<id>` | `GET` | Polls status, Brain online/provider flags, Hina mood, speaking state, and incremental event feed |
| `/ui/command` | `POST` | Dispatches a new command to Brain 1 (auto-pops window if `auto_popup` is enabled) |
| `/ui/steer` | `POST` | Queues a mid-run user steering instruction injected into the next AI prompt |
| `/ui/stop` | `POST` | Cancels pending prompts and stops active Brain loops |
| `/ui/share_screen` | `POST` | Captures UI-annotated screenshot and sends it with prompt |
| `/ui/live_frame` | `GET` | Streams fast compressed JPEG frame of primary screen + `X-Screen-Width` / `X-Screen-Height` headers |
| `/ui/remote_click` / `/ui/remote_type` | `POST` | Executes remote tap/click or paste+Enter from Live Screen viewer |
| `/ui/undo` | `POST` | Restores or deletes the last file touched by `write_file` |
| `/ui/schedules` | `GET`/`POST` | Lists or creates persistent Cron schedules and folder watchers (`data/schedules.json`) |
| `/ui/ai_window` | `POST` | Toggles Built-in AI mode and opens/switches Brain 1 & Brain 2 provider windows |
| `/extension/next_prompt` | `GET` | Chrome Extension polls for next queued prompt & optional base64 PNG |
| `/extension/action` | `POST` | Chrome Extension submits parsed AI JSON response |
| `/extension/browser_task` / `browser_result` | `GET`/`POST` | Relays active Chrome tab read/DOM commands |

---

## 4. Storage & Persistence (`data/`)

When frozen via PyInstaller (`Web-AI Body.exe`), `data/` and `screenshots/` are stored next to the executable:

- `data/webview_profile/` — Persistent WebView2 browser profile & AI logins (`private_mode=False`)
- `data/memory.json` — User notes, saved routines, learned skills, remote PIN (`_remote_pin`), and optional Telegram settings (`_tg_token`, `_tg_chat_id`)
- `data/schedules.json` — Persistent one-shot, interval, daily `HH:MM`, and folder watcher jobs
- `data/backups/` — Pre-edit file snapshots and `undo_stack.json`
- `data/history.jsonl` — Append-only session activity log
