<div align="center">

# ⚡ Web-AI Body

**Pure-black Windows AI Desktop Pilot with Built-in Multi-AI Windows, Hina Interactive Companion, Voice Control & Phone Remote**

*Built by **DynamicalStudios Private Limited***

[![Latest Release](https://img.shields.io/github/v/release/DynamicalStudios-Pvt-Ltd/web-ai-body?style=for-the-badge&color=ffffff&labelColor=000000)](https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-000000?style=for-the-badge&logo=windows)](https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.11%2B-000000?style=for-the-badge&logo=python)](https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body)
[![License: MIT](https://img.shields.io/badge/License-MIT-000000?style=for-the-badge)](LICENSE)

[**⬇️ Download `Web-AI Body.exe`**](https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body/releases/latest) · [**🐞 Report Issue**](https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body/issues)

</div>

---

## ✨ What Makes Web-AI Body Unique

Web-AI Body turns your favorite web AIs (**Gemini, ChatGPT, Claude, Grok, DeepSeek, and Perplexity**) into an autonomous desktop operator that can **see your screen, click UI elements, manage files, code, and run commands**—all wrapped in a sleek pure-black `#000000` app with **Hina**, an interactive animated anime companion.

### Core Capabilities

| Category | Features |
| --- | --- |
| 🧠 **Built-in Multi-AI Brains** | Run **Gemini, ChatGPT, Claude, Grok, DeepSeek, or Perplexity** right inside the app (`data/webview_profile` saves logins) — **no Chrome required** (Chrome Extension also included). |
| ⚡ **Dual-Brain Mode (Builder + Reviewer)** | Pair two different AI brains (e.g. **ChatGPT + Claude** or **2× Gemini**) to write, test, review, and refine code together, with **Steer** to chime in mid-run and **Stop** anytime. |
| 🌸 **Interactive Anime Companion (Hina)** | Blinking, mood-reactive SVG companion (`idle`, `thinking`, `working`, `clumsy`, `happy`) with speech-synced mouth animation, TTS replies, and clumsy poke reactions. |
| 🖥 **PC Takeover & Background UIA** | UI-tagged screenshots (`[1]`, `[2]`, `[3]`), background UI Automation (`InvokePattern` / `ValuePattern` without stealing your mouse), cursor/keyboard control, and offline **Windows OCR**. |
| 📂 **Files, Git & 1-Click Undo** | Automatic file checkpoints before edits + **Undo**, smart Downloads organizer, content search, `git_tool`, and file downloads. |
| 🌐 **Deep Chrome Tab Control** | Read active tabs, list/switch tabs, and click/fill/scroll DOM elements in Chrome via the companion extension. |
| 📱 **Phone Remote PWA + Live Screen** | PIN-locked Wi-Fi mobile web app (`Add to Home screen`) with a **Live Clickable Screen** viewer, **Telegram Bot** mobile-data remote, and **Android ADB** phone control. |
| 🎙 **Voice, Tray & Persistent Cron** | **Always Listen** (`"Hey Body"` wake word), TTS voice, System Tray icon, `Alt+Space` global toggle, `Mini` corner HUD, Start with Windows, and persistent Cron & Folder Watchers. |

---

## 🚀 Quick Start (Standalone `.exe`)

1. Download **`Web-AI Body.exe`** from the [**Latest Release**](https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body/releases/latest).
2. Double-click **`Web-AI Body.exe`** *(if Windows SmartScreen shows "Unknown publisher", click **More info → Run anyway**)*.
3. Click **AI App** in the top bar → pick your AI (**Gemini, ChatGPT, Claude, Grok, DeepSeek, or Perplexity**) → click **Open / Sign In** once.
4. Type or speak a command (or click **🖥 Screen** / **Live** / **Hina**)!

---

## 🛠 Run From Source (Developers)

```powershell
git clone https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body.git
cd web-ai-body
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python body_app.py
```

### Build the Standalone `.exe`
```powershell
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name "Web-AI Body" --icon "ui\app.ico" --add-data "ui;ui" --hidden-import pyttsx3.drivers --hidden-import pyttsx3.drivers.sapi5 --hidden-import pystray._win32 --hidden-import clr_loader --hidden-import pythonnet body_app.py
```

---

## 🔒 Privacy & Local Security

- All user logins (`data/webview_profile`), 6-digit Phone Remote PINs, Telegram credentials, backups, and screenshots are stored **locally on your machine** (`data/` and `screenshots/` are gitignored).
- Phone Remote access over LAN requires your 6-digit PIN and can be toggled off anytime in the **Phone** panel.

---

<div align="center">
Made with ⚡ by <strong>DynamicalStudios Private Limited</strong> · Licensed under <a href="LICENSE">MIT</a>
</div>
