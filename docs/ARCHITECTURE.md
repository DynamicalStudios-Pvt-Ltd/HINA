# HINA — Technical Architecture & API Reference (`v2.0.0`)

> Maintained by [**DynamicalStudios Private Limited**](https://github.com/DynamicalStudios-Pvt-Ltd)

## 1. High-Level Architecture

```text
User Input (Desktop UI / 3D Hina Stage / Macro Recorder / Voice / Phone PWA / Telegram)
   │
   ▼
BodyController (body_app.py · 0.0.0.0:8765)
   ├─► Built-in WebView2 Brains (brain_webview.py · persistent cookies & custom URLs)
   ├─► Chrome Extension Bridge (chrome_extension/content.js + background.js)
   └─► Hybrid Direct LLM Engine (llm_backends.py · Ollama 127.0.0.1:11434 & OpenAI/Gemini/Anthropic APIs)
          │
          ▼  (Structured JSON Action OR Clean Conversational Reply)
   BodyController.handle_action / handle_plain_reply
          │
          ├─► "tool": "done" ──► HINA/DONE card + Emotion Pose + Single or Dual-Brain Handoff
          └─► Tool & Swarm Execution:
                ├─► pc_tools.py (UIA Tree First, Screen-Diff crop, WinRT OCR Self-Healing, Win32, ADB)
                ├─► desktop_worker.py (Win32 CreateDesktopW isolated Hidden Desktop processes)
                ├─► mcp_client.py (stdio & HTTP JSON-RPC 2.0 MCP tools)
                ├─► plugin_loader.py (dynamic `plugins/*.py` SDK)
                ├─► selector_memory.py (`data/hina_selectors.db` SQLite healed selectors)
                └─► ThreadPoolExecutor (`spawn_subagents` up to 4 concurrent sub-tasks)
```

---

## 2. Brain-Body JSON Protocol & Expressions

Every prompt injects active mode guidance, saved notes/skills, Hermes-style learned preferences (`preferences`), frequent tool stats (`tool_stats`), `custom_prompt`, loaded plugin summaries, and connected MCP server hints:

```json
{
  "tool": "get_ui_tree",
  "emotion": "curious",
  "args": {
    "title": "Visual Studio Code",
    "max_elements": 60
  },
  "approved": true,
  "say": "Let me inspect the window controls cleanly first!"
}
```

- **Supported `emotion` values:** `happy`, `excited`, `smug`, `curious`, `shy`, `proud`, `sleepy`, `clumsy`.
- **Clean Plain Replies:** If a chat AI responds without a JSON block (such as conversational greetings), `handle_plain_reply()` logs a clean `HINA` card, updates mood (`chat`), and resets status to `Idle · Ready` cleanly.

---

## 3. Complete HTTP & LAN API Surface (`127.0.0.1:8765` / `0.0.0.0:8765`)

Non-localhost requests require `remote_enabled = True` and matching 6-digit PIN (`X-Body-Pin` header or `?pin=`).

### Core Control, 3D Companion & Auth
| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/` & `/pet` | `GET` | Main Web/PWA UI (`ui/index.html`) and transparent Desktop Companion (`ui/pet.html`) |
| `/ui/state?since=<id>` | `GET` | Version (`2.0.0`), status, Brain backends/providers, mood, avatar version, macro state, and events |
| `/ui/onboarding_status` | `GET` | First-launch wizard probe (Ollama availability, PIN, LAN URL, loaded plugins & MCP count) |
| `/ui/command` / `/ui/steer` / `/ui/stop` | `POST` | Dispatch task (`learn_from_message` runs automatically), mid-run steer, or cancel |
| `/ui/share_screen` & `/ui/live_frame` | `POST`/`GET` | Annotated screenshot prompt or fast Live JPEG viewer + remote click/type |
| `/ui/avatar` & `/avatar/current.<ext>` | `POST`/`GET` | Upload/reset custom `.vrm`, `.glb`, or `.gltf` 3D character models as-is |
| `/ui/preferences` | `GET`/`POST` | View/add/remove Hermes learned preferences and save `custom_prompt` |
| `/ui/conversations` / `new` / `load` / `delete` | `GET`/`POST` | List persistent chat threads (`data/conversations.json`), start new thread, restore, or delete |
| `/ui/undo` | `POST` | Restore or remove the last file edited via `write_file` |

### Ecosystem, Hybrid LLMs, Background Workers & Updater
| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/ui/ai_window` | `POST` | Open Built-in AI (`gemini`..`qwen` or `custom` URL) or Chrome Bridge fallback |
| `/ui/llm_backends` | `GET`/`POST` | Probe Ollama, configure `webui`/`ollama`/`official_api`, fast router, and test completions |
| `/ui/plugins` & `/ui/plugins/open_dir` | `GET`/`POST` | Inspect loaded `plugins/*.py` tools & open `plugins/` in Explorer |
| `/ui/mcp` | `GET`/`POST` | List, add/update, remove, or probe stdio/HTTP JSON-RPC 2.0 MCP servers |
| `/ui/routines` / `export` / `import` / `delete` | `GET`/`POST` | Saved routines, curated Community Packs, `.json` import & export |
| `/ui/macro` | `GET`/`POST` | Start/stop/compile `"Watch Me Once"` workflow recordings into HINA Routines |
| `/ui/desktop_worker` | `GET`/`POST` | Launch or clean up processes on a hidden Win32 `CreateDesktopW` desktop |
| `/ui/selectors` | `GET` | Inspect SQLite healed UIA/DOM selectors & failure recovery logs |
| `/ui/update/check` & `/ui/update/apply` | `GET`/`POST` | Check GitHub Releases (`DynamicalStudios-Pvt-Ltd/HINA`) & stage self-update for `HINA.exe` |
| `/extension/*` | `GET`/`POST` | Chrome Bridge prompt polling, action replies, DOM execution & `heal_selector` sync |

---

## 4. Storage & Persistence (`data/` — Excluded From Git)

When running `HINA.exe`, `data/` and `plugins/` are resolved alongside the executable (`BASE_DIR`):

- `data/webview_profile/` — Persistent WebView2 browser logins across all built-in AI windows
- `data/memory.json` — Learned preferences (`preferences`), `custom_prompt`, `tool_stats`, notes, routines, skills, and PIN
- `data/conversations.json` — Persistent Chat Sessions displayed in the left sidebar (`Chats & History`)
- `data/hina_selectors.db` — SQLite self-healing UIA & Chrome DOM selector database + failure logs
- `data/mcp_servers.json` — Configured stdio/HTTP MCP server definitions
- `data/api_config.json` — Ollama & Official REST API configuration (keys stored locally, never committed)
- `data/macros.json` & `data/schedules.json` — Recorded Watch-Me-Once macros, Cron jobs & folder watchers
- `data/backups/` & `data/history.jsonl` — Pre-edit file undo snapshots and session logs
