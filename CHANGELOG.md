# Changelog

## v1.1.0 — Rebranded to HINA (DynamicalStudios Private Limited)

- **Rebranded as HINA (`HINA.exe`):** Renamed the desktop application, WebView windows (`HINA · BRAIN-1` / `HINA · BRAIN-2`), system tray, Chrome extension (`HINA Bridge`), PWA (`HINA Remote`), wake word (`"Hey Hina"` + legacy `"Hey Body"`), and repository (`DynamicalStudios-Pvt-Ltd/HINA`).
- **Updated CI Release Workflow:** Automated `HINA-Windows` artifact and `HINA.exe` GitHub Release uploads.

## v1.0.0 — Initial Public Release (DynamicalStudios Private Limited)

- **Standalone Windows App (`HINA.exe`, formerly `Web-AI Body.exe`):** Packaged pure-black `#000000` WebView2 desktop app with custom icon and Windows System Tray (`pystray`).
- **Built-in Multi-AI Brain Windows:** Supports **Gemini, ChatGPT, Claude, Grok, DeepSeek, and Perplexity** directly inside the app with persistent logins (`data/webview_profile`), plus optional Chrome Extension bridge with deep DOM tab actions.
- **Dual-Brain Mode:** Pair **Brain 1 (Builder)** + **Brain 2 (Reviewer)** with mid-run **Steer** and **Stop**.
- **Interactive Anime Companion (Hina):** Animated blinking, mood reactions, speech-synced mouth, and clumsy poke replies with TTS.
- **PC Takeover & Automation:** Numbered UI element tagging, Background UI Automation (`InvokePattern` / `ValuePattern`), offline Windows WinRT OCR, file auto-checkpoints + 1-click **Undo**, persistent **Cron & Folder Watchers**, `git_tool`, `pc_power`, and **Always Listen (`"Hey Hina"`)**.
- **Mobile & Anywhere Remote:** PIN-locked Phone Remote PWA with **Live Clickable Screen**, **Telegram Bot** (`sendPhoto` + remote commands), and **Android ADB** support.
