<div align="center">

<img src="ui/company_logo.png" width="90" alt="DynamicalStudios Logo" />

# 🌸 HINA

**Autonomous Pure-Black Windows AI Desktop Pilot · Built-in Multi-AI Brains · Interactive Anime Companion · Voice & Phone Remote**

*Flagship Product by [**DynamicalStudios Private Limited**](https://github.com/DynamicalStudios-Pvt-Ltd) · Founded by [**Dynamic**](https://github.com/Luckyonegamer)*

[![Latest Release](https://img.shields.io/github/v/release/DynamicalStudios-Pvt-Ltd/HINA?style=for-the-badge&color=ffffff&labelColor=000000)](https://github.com/DynamicalStudios-Pvt-Ltd/HINA/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-000000?style=for-the-badge&logo=windows)](https://github.com/DynamicalStudios-Pvt-Ltd/HINA/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.11%2B-000000?style=for-the-badge&logo=python)](https://github.com/DynamicalStudios-Pvt-Ltd/HINA)
[![License: MIT](https://img.shields.io/badge/License-MIT-000000?style=for-the-badge)](LICENSE)

[**⬇️ Download `HINA.exe`**](https://github.com/DynamicalStudios-Pvt-Ltd/HINA/releases/latest) · [**📘 User Guide**](docs/USER_GUIDE.md) · [**🏗 Architecture**](docs/ARCHITECTURE.md) · [**💬 Discussions**](https://github.com/DynamicalStudios-Pvt-Ltd/HINA/discussions) · [**🐞 Report Bug**](https://github.com/DynamicalStudios-Pvt-Ltd/HINA/issues/new?template=bug_report.yml)

</div>

---

## 📖 Overview

**HINA** turns your free web AI sessions (**Gemini, ChatGPT, Claude, Grok, DeepSeek, Perplexity, Copilot, Le Chat, Qwen, or any custom URL**), **local Ollama**, and **official APIs (OpenAI / Gemini / Anthropic)** into an autonomous, self-healing Windows desktop Bridge Agent + interactive 3D anime companion with a clean collapsible AI workspace sidebar.

---

## 🧠 Hybrid Multi-Brain Backends

| Backend | Setup | Cost | Notes |
| --- | --- | :---: | --- |
| **Built-in WebView2 Brains** | Independent per-brain Windows (**AI App**) | Free | Persistent cookies in `data/webview_profile/`; Brain 2 defaults to ready Qwen |
| **Chrome Extension Bridge** | Load unpacked `chrome_extension/` | Free | **Per-tab Brain 1 / Brain 2 roles** + active DOM self-healing |
| **Local Ollama** | `http://127.0.0.1:11434` | Free / Offline | ~0.2s–2s local routing, vision & parallel sub-agents |
| **Official REST APIs** | API Key in **AI Brains** | Pay-per-use | OpenAI (and OpenAI-compatible), Gemini API, Anthropic Claude API |
| **⚡ Dual-Brain & Parallel Subagents** | Mix WebView + Chrome + Ollama/API | Hybrid | Run Brain 1 & Brain 2 simultaneously + up to 4 concurrent subagents |

---

## 🖥️ Bridge Agent Workspace (`v2.0.0`)

- **Collapsible Left Sidebar (`◧`):** Clean dark AI sidebar featuring **`+ New Conversation`**, **AI Brains & Ollama**, **Automations & Cron**, **Routines & Macros**, **Plugins, MCP & Workers**, **Phone Remote & Bot**, live persistent **`Chats & History`**, and bottom-pinned **`Settings & Persona`** + **Desktop Pet**.
- **Interactive Top Bridge Bar:** Shows live clickable **Brain 1** & **Brain 2** pills (`green` online, `amber` sign-in needed), **Live** screen viewer, **Hina** 3D toggle, **Undo**, **Mini HUD**, **Pin**, and **Hide**.

---

## 🌸 Meet Hina (Interactive 3D Anime Companion)

- **3D Cel-Shaded Stage (`Three.js` + `@pixiv/three-vrm`):** Full-body articulated 3D anime **Hina** walks across the composer bar, sits swinging her legs, tracks your mouse cursor, blinks naturally, lip-syncs during speech, and reacts with **8+ expressions** (`happy`, `excited`, `smug`, `curious`, `shy`, `proud`, `sleepy`, `clumsy`).
- **Synced Live to PC Work:** Opens a glowing **holo-laptop** during coding tasks, activates an **AR scanner visor** during `get_ui_tree`/`screenshot`, pulls out a **holo-phone** for `android_adb`, floats thinking cubes, and celebrates completions (`done`).
- **Bring Your Own 3D Character As-Is:** Upload any **`.vrm`, `.glb`, or `.gltf`** character in **Settings**—HINA preserves your model's original meshes, materials, textures, and embedded animations while normalizing scale automatically.

---

## ⚡ v2.0 Ecosystem, Intelligence & Background Engine

- **MCP (Model Context Protocol) Client (`mcp_client.py`):** Connect any stdio or HTTP JSON-RPC 2.0 MCP server (`mcp_list_tools`, `mcp_call_tool`) from **Settings -> Plugins & MCP**.
- **Drop-In Python Plugin SDK (`plugins/`):** Drop `.py` tools with a docstring and `run(args)` into `plugins/` to expose new capabilities automatically (`file_hash`, `port_check` included).
- **Community Routine Marketplace (`Routines`):** 1-click install curated packs, **Watch-Me-Once Macro Recorder (`⏺ Rec`)**, and `.json` routine pack import/export.
- **UIA Tree First + Smart Screen-Diff (`get_ui_tree`, `screen_diff`):** Fast structured Windows UIA tree queries without heavy full-screen images, plus cropped bounding-box diffs when vision is needed.
- **Self-Healing SQLite Selectors (`data/hina_selectors.db`):** Automatic WinRT OCR + Chrome DOM fallback repairs broken selectors and remembers them across runs.
- **Hidden Windows Virtual Desktop (`desktop_worker.py`):** Launch background workers cleanly via Win32 `CreateDesktopW` (`hidden_desktop_run`) without disturbing your main screen.
- **Onboarding Wizard, Auto-Updater & Installer (`updater.py`, `installer/HINA_Setup.iss`):** 30-second first-launch setup, GitHub Releases 1-click update check/apply, and Inno Setup installer script (supports Authenticode `SignTool` integration to clear Windows SmartScreen).

---

## 🛠 Complete Tool Reference

### 1. Screen Vision, UI Automation & Input
| Tool | Purpose |
| --- | --- |
| `get_ui_tree` | Extracts structured Windows UIA accessibility tree elements cleanly with **zero screenshot overhead** (and updates SQLite selector memory). |
| `screen_diff` | Captures changed screen `bounding_box` via `ImageChops.difference` (or custom `[x,y,w,h]` crop) to minimize image payloads. |
| `screenshot` | Captures primary monitor or active/named window, overlays `[1]`, `[2]`, `[3]` labels on buttons/inputs via Windows UI Automation, and attaches PNG to the AI. |
| `bg_click_element` | Triggers Windows UIA `InvokePattern` / `TogglePattern` / `SelectionItemPattern` in background, **self-healing via WinRT OCR + SQLite** if targets shift. |
| `bg_type_element` | Sets input text via Windows UIA `ValuePattern` without stealing keyboard focus (with self-healing OCR fallback). |
| `click_element` | Clicks any UI-tagged `[id]` element (`left`, `right`, `double`) with optional `target_label` OCR self-healing. |
| `hidden_desktop_run` | Launches a Windows app or script on an isolated Win32 `CreateDesktopW` worker desktop (`HINA_WorkerDesktop`) completely out of sight. |
| `spawn_subagents` | Runs up to **4 parallel sub-tasks** (`tool` executions or Ollama/API sub-LLM calls) concurrently via `ThreadPoolExecutor`. |
| `mcp_list_tools` / `mcp_call_tool` | Lists and calls tools on any configured stdio or HTTP JSON-RPC 2.0 MCP server. |
| `ocr_screen` | Runs built-in offline **Windows WinRT OCR** (`Windows.Media.Ocr`) to read text + `(x, y)` coordinates from any screen or image. |
| `mouse_click` / `scroll` / `type_text` / `hotkey` | Direct Win32 cursor clicking, vertical scrolling, typing, and keyboard shortcuts (`["ctrl", "c"]`, `["alt", "tab"]`, `["win", "r"]`). |

### 2. Files, Git & 1-Click Undo
| Tool | Purpose |
| --- | --- |
| `list_dir` / `search_files` / `search_in_files` | Browse folders, find files by glob pattern, or search inside file contents. |
| `read_file` / `write_file` | Read text files or create/overwrite/append files—automatically saving a snapshot to `data/backups/` before modifying. |
| `undo_last_edit` | Restores the previous version (or removes a newly created file) from `data/backups/`. Also available via the **Undo** button. |
| `organize_folder` | Automatically sorts files into `Images`, `Documents`, `Archives`, `Installers`, `Audio_Video`, `Code`, and `Other`. |
| `recycle_path` | Safely sends files or folders to the Windows Recycle Bin instead of permanent deletion. |
| `download_file` | Downloads files directly from a URL to `Downloads` or a specified path. |
| `git_tool` | Run `status`, `diff`, `log`, or `checkpoint` (auto-stage + commit) inside any local Git repository. |

### 3. Windows System, Apps, Power & Media
| Tool | Purpose |
| --- | --- |
| `run_powershell` | Executes PowerShell commands and returns exit code + stdout/stderr. |
| `open_app` / `open_url` / `quick_app` | Launches Windows apps (`vscode`, `chrome`, `notepad`, `terminal`, `explorer`, `calc`, `settings`, `taskmgr`) or quick sites (`youtube`, `whatsapp`, `spotify`, `gmail`). |
| `manage_window` | List visible windows, `focus`, `close`, `minimize_all`, or `snap` (`left`, `right`, `maximize`, `minimize`). |
| `system_stats` / `list_processes` / `kill_process` | Check CPU, RAM, and drive free space; list top memory processes; or terminate a process by name/PID. |
| `pc_power` / `set_brightness` / `media_control` | `lock_screen`, `sleep`, `display_off`, `empty_recycle_bin`, `battery_wifi`, monitor brightness (`0–100`), and media/volume keys (`mute`, `volume_up`, `volume_down`, `play_pause`, `next`, `prev`). |
| `clipboard_get` / `clipboard_set` / `clipboard_history` | Read/write clipboard and browse the last 25 copied snippets. |
| `windows_notify` | Displays native Windows balloon notifications. |

### 4. Chrome Tabs, Phone Remote, ADB & Automation
| Tool / Feature | Purpose |
| --- | --- |
| `browser_tab` | `list_tabs`, `open_tab`, `switch_tab`, `read_active_tab`, `tab_dom_links`, `tab_dom_click`, `tab_dom_type`, `tab_dom_scroll` (requires companion **HINA Bridge** Chrome Extension). |
| `android_adb` | Control an Android device over USB/Wi-Fi Debugging (`devices`, `tap`, `swipe`, `text`, `key`, `open_app`, `install_apk`, `screenshot`). |
| `save_memory` / `save_routine` / `save_skill` / `search_memory` | Persistent user notes, 1-click saved routines, learned recipes, and search across history/memory. |
| `schedule_task` / `watch_folder` | Persistent daily (`HH:MM`), interval, or one-shot Cron jobs plus folder watchers stored in `data/schedules.json`. |
| **Phone Remote PWA + Live Screen** | PIN-protected (`X-Body-Pin`) mobile web app (`Add to Home screen` as **HINA Remote**) + **Live** clickable screen viewer over local Wi-Fi. |
| **Telegram Bot Remote** | Optional long-polling Telegram bot (stdlib-only) to send commands and receive replies + `sendPhoto` screenshots on mobile data. |

---

## 🎮 Desktop Controls & Shortcuts

- **`Alt+Space`** — Global hotkey anywhere in Windows to show/hide HINA.
- **`Mini` / `Full`** — Toggle a compact `410×320` bottom-right floating corner HUD pinned above all windows.
- **`Pin`** — Keep the full window Always on Top.
- **System Tray** — Runs cleanly beside the Windows clock (**Open HINA**, **Toggle Mini HUD**, **Stop Active Tasks**, **Quit**).
- **Voice & Wake Word** — One-shot **🎙 Voice** button or **∞ Always Listen** filtered by `"Hey Hina ..."` (and legacy `"Hey Body ..."`) wake phrases.
- **Modes** — Switch Brain focus between **PC Pilot**, **Coder**, and **Researcher**.

---

## 🚀 Installation & Quick Start

### Option 1: Standalone Windows `.exe` (Recommended)
1. Download **`HINA.exe`** from [**Releases**](https://github.com/DynamicalStudios-Pvt-Ltd/HINA/releases/latest).
2. Double-click **`HINA.exe`** *(if Windows SmartScreen shows "Unknown publisher", click **More info → Run anyway**)*.
3. Click **AI App** → select your AI (**Gemini, ChatGPT, Claude, Grok, DeepSeek, or Perplexity**) → **Open / Sign In** once.
4. Type, speak, or tap a quick action!

### Option 2: Run From Source
```powershell
git clone https://github.com/DynamicalStudios-Pvt-Ltd/HINA.git
cd HINA
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python body_app.py
```

*(Optional Chrome Extension: open `chrome://extensions` → Developer mode → Load unpacked → `chrome_extension\`.)*

---

## 📁 Project Structure

```text
HINA/
├── body_app.py          # Core HTTP/LAN server, scheduler, tray, Dual-Brain & swarm orchestration
├── brain_webview.py     # Built-in multi-AI WebView2 runner, custom URL support & DOM injectors
├── llm_backends.py      # Local Ollama + Official OpenAI / Gemini / Anthropic REST API client
├── mcp_client.py        # Stdio & HTTP JSON-RPC 2.0 Model Context Protocol (MCP) client
├── plugin_loader.py     # Dynamic Python plugin SDK (`plugins/*.py`)
├── desktop_worker.py    # Win32 CreateDesktopW hidden Virtual Desktop process runner
├── selector_memory.py   # SQLite self-healing UIA & Chrome DOM selector database
├── macro_recorder.py    # "Watch Me Once" click/UIA workflow recorder -> HINA routine
├── updater.py           # GitHub Releases version check & 1-click self-updater
├── pc_tools.py          # UIA tree, cropped screen-diff, OCR self-healing, Win32, git, power, ADB
├── memory_store.py      # Adaptive preferences, custom prompts, routines marketplace & undo stack
├── telegram_bridge.py   # Stdlib Telegram Bot long-poller + sendPhoto
├── Launch_HINA.vbs      # Windowless source launcher
├── plugins/             # Drop-in custom Python tool scripts (`quick_hash.py`, `port_check.py`)
├── installer/           # Inno Setup Windows installer script (`HINA_Setup.iss`)
├── ui/
│   ├── index.html       # Pure-black UI, Onboarding, Ecosystem, Marketplace, 3D stage, Mobile PWA
│   ├── hina3d.js        # Three.js anime Hina rig, 8+ expressions, .vrm/.glb/.gltf as-is loader
│   ├── pet.html         # Transparent always-on-top Desktop Companion window
│   ├── vendor/          # Bundled offline Three.js + @pixiv/three-vrm runtime
│   └── manifest.webmanifest / app.ico / company_logo.png
└── chrome_extension/    # Optional HINA Bridge MV3 Chrome Extension with self-healing DOM control
```

---

## 🔒 Security & Privacy

- **100% Local State:** Saved logins (`data/webview_profile/`), Phone Remote PIN, Telegram credentials, backups, and screenshots remain strictly on your device.
- **PIN-Protected Wi-Fi Access:** Non-localhost requests require your 6-digit PIN (`X-Body-Pin`) and can be disabled anytime from the **Phone** panel.
- See our [**Security Policy**](https://github.com/DynamicalStudios-Pvt-Ltd/.github/blob/main/SECURITY.md).

---

<div align="center">
  Developed by <a href="https://github.com/DynamicalStudios-Pvt-Ltd"><strong>DynamicalStudios Private Limited</strong></a> · Founded by <a href="https://github.com/Luckyonegamer"><strong>Dynamic</strong></a> · MIT License
</div>
