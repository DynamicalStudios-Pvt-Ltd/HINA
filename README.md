<div align="center">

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

**HINA** transforms your favorite web AI accounts (**Gemini, ChatGPT, Claude, Grok, DeepSeek, and Perplexity**) into a local-first Windows desktop operator—without requiring paid API tokens.

Your chosen AI acts as the **Brain**, while HINA's local Windows engine (`body_app.py` / `HINA.exe`) executes real actions on your PC, reads your screen via Windows UI Automation & offline OCR, manages files with automatic undo backups, and reports results back in a loop until the task is complete.

---

## 🧠 Supported AI Brains (Built-in + Chrome)

| Provider | Built-in App Window | Chrome Extension | Persistent Login |
| --- | :---: | :---: | :---: |
| **Google Gemini** | ✅ | ✅ | ✅ |
| **OpenAI ChatGPT** | ✅ | ✅ | ✅ |
| **Anthropic Claude** | ✅ | ✅ | ✅ |
| **xAI Grok** | ✅ | ✅ | ✅ |
| **DeepSeek** | ✅ | ✅ | ✅ |
| **Perplexity** | ✅ | ✅ | ✅ |

- **Standalone Mode (Default):** Sign in once inside **HINA** (**AI App → Open / Sign In**). Sessions persist locally in `data/webview_profile/`.
- **⚡ Dual-Brain Mode:** Pair **Brain 1 (Builder)** + **Brain 2 (Reviewer)**—even across different AI providers (e.g., **ChatGPT + Claude** or **2× Gemini**)—to write, run, test, and refine code automatically over configurable rounds, with **Steer** to chime in mid-run and **Stop** anytime.

---

## 🌸 Meet Hina (Interactive 3D Anime Companion)

- **3D Cel-Shaded Stage (`Three.js` + `@pixiv/three-vrm`):** Full-body articulated 3D anime **Hina** walks across the composer bar, sits dangling her legs, tracks your mouse cursor, blinks naturally, and lip-syncs during speech.
- **Synced Live to PC Work:** Opens a glowing **holo-laptop** when running PowerShell/code (`coding`), activates an **AR scanner visor** during `screenshot`/`ocr_screen`, pulls out a **holo-phone** for `android_adb`, floats thinking cubes, and celebrates completions (`done`).
- **Playful & Interactive:** Drag her across the stage, click/poke her for anime comedy expressions (`>_<`), use quick behavior pills (`Walk` / `Sit` / `Vibe`), enable the **transparent Desktop Companion** window (even over other apps), or load your own custom **`.vrm`** anime avatar in **Settings**.

---

## 🛠 Complete Tool Reference

### 1. Screen Vision, UI Automation & Input
| Tool | Purpose |
| --- | --- |
| `screenshot` | Captures primary monitor or active/named window, overlays `[1]`, `[2]`, `[3]` labels on buttons/inputs via Windows UI Automation, and attaches PNG to the AI. |
| `bg_click_element` | Triggers Windows UIA `InvokePattern` / `TogglePattern` / `SelectionItemPattern` **in the background without moving your physical mouse** (auto-falls back to cursor click if unsupported). |
| `bg_type_element` | Sets input text via Windows UIA `ValuePattern` without stealing keyboard focus. |
| `click_element` | Clicks any UI-tagged `[id]` element (`left`, `right`, `double`). |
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
├── body_app.py          # Core HTTP/LAN server, scheduler, tray, Dual-Brain orchestration, WebView2 launcher
├── brain_webview.py     # Built-in multi-AI WebView runner & JS DOM injectors
├── pc_tools.py          # Win32 input, UIA background control, WinRT OCR, git, power, ADB, live JPEG
├── memory_store.py      # Persistent notes, routines, skills, history, undo checkpoints, schedules
├── telegram_bridge.py   # Stdlib Telegram Bot long-poller + sendPhoto
├── Launch_HINA.vbs      # Windowless source launcher
├── ui/
│   ├── index.html       # Pure-black UI, interactive 3D Hina stage, Live Screen, modals, mobile PWA
│   ├── hina3d.js        # Three.js cel-shaded anime Hina rig, holo-props, locomotion & .vrm loader
│   ├── pet.html         # Transparent always-on-top Desktop Companion window
│   ├── vendor/          # Bundled offline Three.js + @pixiv/three-vrm runtime
│   ├── manifest.webmanifest
│   ├── icon.svg / app.ico / company_logo.png
└── chrome_extension/    # Optional HINA Bridge MV3 Chrome Extension for multi-AI + active tab DOM control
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
