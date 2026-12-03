# Changelog

## v1.2.1 — Clean Chat Replies, Adaptive Hermes Memory, Any-Chatbot Support & `.glb`/`.gltf` Characters

- **Clean Conversational Replies (`HINA` / `DONE`):** Replaced raw JSON cards and `"replied without JSON block"` warnings with natural conversational replies; non-JSON responses in both built-in AI windows and Chrome Extension now reset status cleanly to `Idle · Ready` and trigger animated `chat` reactions.
- **Any-Brain & Any-Chatbot Connector:** Added **Copilot** (`copilot.com` / `copilot.microsoft.com`), **Le Chat (Mistral)**, **Qwen**, and a **Custom Chatbot URL** option in **AI App** (`Built-in WebView` + Chrome Bridge), plus fixed `/sign_in` detection for **DeepSeek** (`isAuthUrl` regex `/sign_?in`).
- **Hermes-Style Preference Learning & Custom Prompt:** Hina passively learns preferences from natural chat (`learn_from_message`), tracks frequent tool stats (`tool_stats`), supports explicit management via `Settings` (`/ui/preferences`) and `learn_preference`, and injects user-defined persona rules (`custom_prompt` with one-click presets).
- **Richer 3D Emotions & `.vrm`/`.glb`/`.gltf` Preservation:** Added `smug`, `excited`, `curious`, `shy`, `proud`, and `sleepy` 3D facial expressions & body poses (`ui/hina3d.js`), unified avatar loading (`loadAvatar`) preserving user-uploaded `.vrm`, `.glb`, and `.gltf` meshes/materials/embedded animations as-is, and refined responsive top-bar layout for `980px` desktop windows.

## v1.2.0 — Interactive 3D Living & Working Hina (`Three.js` + `.vrm`)

- **Interactive 3D Anime Companion (`ui/hina3d.js`):** Replaced the flat 2D sprite with an articulated cel-shaded 3D anime **Hina** featuring twin buns, ribbons, headset, dynamic anime eye/mouth expressions, cursor tracking, blinking, and TTS lip-sync.
- **Walks, Sits & Works With Your PC:** Hina autonomously walks, sits swinging her legs on the composer ledge, vibes, reacts when dragged or poked, and summons glowing 3D **holo-laptop** (`coding`), **AR scanner** (`scanning`), **holo-phone** (`android_adb`), and **celebration sparkles** (`done`) synced live to backend tool execution.
- **Transparent Desktop Companion (`ui/pet.html`):** Toggleable frameless transparent overlay window (`Settings` / hover bar / System Tray) so Hina stays on your Windows screen while other apps run.
- **Custom `.vrm` Avatar Loader:** Upload any `.vrm` anime avatar in **Settings** (`/ui/avatar`) with automatic bone mapping and height normalization.
- **OAuth & Chrome Bridge Login Fixes:** Native WebView2 OAuth popup support, timeout recovery, and 1-click **Open in Chrome** fallback inside **AI App**.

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
