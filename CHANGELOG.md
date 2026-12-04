# Changelog

## v2.0.0 — Full Autonomous Ecosystem, Hybrid LLM Routing & Background Execution

- **Ecosystem & Extensibility (`mcp_client.py`, `plugin_loader.py`, `plugins/`):**
  - **Native MCP Client:** Connects HINA to any stdio or HTTP JSON-RPC 2.0 Model Context Protocol server (`tools/list`, `tools/call`) via **Settings -> Plugins & MCP**.
  - **Drop-In Plugins SDK (`plugins/*.py`):** Drop a Python tool script with a docstring and `run(args)` into `plugins/` to expose custom tools automatically (`file_hash`, `port_check` included).
  - **Community Routine Marketplace & Packs:** 1-click install curated routines (`Auto-organize Downloads`, `Daily PC Health & Disk Report`, `Git PR & Code Review`, `Daily Recon Scan`, `Focus Desk Clean Sweep`), plus `.json` export & import inside **Routines**.
- **True Background & Multi-Task Execution (`desktop_worker.py`, `pc_tools.py`):**
  - **Hidden Windows Virtual Desktop Worker (`CreateDesktopW`):** Launch apps/scripts on an isolated desktop (`HINA_WorkerDesktop`) without touching your main screen (`hidden_desktop_run`).
  - **Parallel Sub-Agents (`spawn_subagents`):** Run up to 4 concurrent tool/LLM sub-tasks in parallel via `ThreadPoolExecutor`.
  - **UIA Tree First + Smart Screen-Diff (`get_ui_tree`, `screen_diff`):** Structured Windows UIA accessibility trees with zero image cost, plus `ImageChops.difference` cropped bounding-box screen diffs.
- **Persistent Intelligence & Learning (`selector_memory.py`, `macro_recorder.py`):**
  - **SQLite Self-Healing Selectors (`data/hina_selectors.db`):** Automatic WinRT OCR + DOM fallback when UI elements move/break, healing and persisting coordinates/CSS selectors automatically.
  - **"Watch Me Once" Macro Recorder (`⏺ Rec`):** Record desktop clicks/UIA elements and convert captured workflows straight into editable HINA Routines.
- **Hybrid Backends, Onboarding & Auto-Updater (`llm_backends.py`, `updater.py`, `installer/HINA_Setup.iss`):**
  - **Local Ollama + Official APIs + Free Browser WebUI:** Mix and match WebView2/Chrome Brains with offline **Ollama** (`127.0.0.1:11434`) or **OpenAI / Gemini / Anthropic** REST APIs, plus an optional Fast Ollama UI Router.
  - **30-Second Onboarding Wizard & Auto-Updater:** Auto-detects Ollama/WebUI/Plugins/Remote PIN on first launch, runs a safe system demo, checks GitHub Releases for updates (`/ui/update/check`), and includes an Inno Setup Windows installer recipe (`installer/HINA_Setup.iss`) ready for Authenticode signing.
- **Bridge Agent UI & Dual-Brain Connectivity (`ui/index.html`, `brain_webview.py`, `chrome_extension/`):**
  - **Collapsible AI Bridge Sidebar & Persistent Chats (`data/conversations.json`):** Sidebar workspace with `+ New Conversation`, workspace links (`AI Brains & Ollama`, `Automations & Cron`, `Routines & Macros`, `Plugins, MCP & Workers`, `Phone Remote & Bot`), clickable persistent **`Chats & History`** sessions, and bottom-pinned `Settings & Persona` + user/Pet footer.
  - **Independent Brain 1 & Brain 2 Routing:** Brain 1 and Brain 2 track Built-in WebView vs Chrome vs Ollama/API independently (`use_builtin_by_brain`), Brain 2 defaults to ready **Qwen** alongside clickable green/amber Bridge header pills, and Chrome Bridge supports **per-tab Brain 1 / Brain 2 roles**.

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
