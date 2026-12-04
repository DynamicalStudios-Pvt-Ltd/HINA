# HINA — User Guide & FAQ (`v2.0.0`)

> Maintained by [**DynamicalStudios Private Limited**](https://github.com/DynamicalStudios-Pvt-Ltd) · Founded by [**Dynamic**](https://github.com/Luckyonegamer)

---

## 1. First Launch & 30-Second Onboarding Wizard

1. Download **`HINA.exe`** from [**Releases**](https://github.com/DynamicalStudios-Pvt-Ltd/HINA/releases/latest) *(or build from source)*.
2. Double-click **`HINA.exe`**. *(If Windows SmartScreen shows "Unknown publisher", click **More info -> Run anyway**. Once a commercial Authenticode certificate is applied to `installer/HINA_Setup.iss` / `HINA.exe`, SmartScreen clears automatically.)*
3. On first launch, the **30-Second Onboarding Wizard** automatically:
   - Probes your system for local **Ollama** (`127.0.0.1:11434`), **Built-in WebView2 Brains**, loaded **`plugins/`**, and **MCP servers**.
   - Shows your **6-digit Phone Remote PWA PIN** & Wi-Fi URL.
   - Offers a **1-click Safe System Health Demo** to test Hina end-to-end immediately.

---

## 2. Connecting AI Brains (Sidebar -> `AI Brains & Ollama` or Click Top Pills)

Click **`Brain 1`** / **`Brain 2`** in the header or **`⚡ AI Brains & Ollama`** in the left sidebar:

- **Option A — Built-in Free AI Windows (Independent Per Brain):** Pick **Gemini, ChatGPT, Claude, Grok, DeepSeek, Perplexity, Copilot, Le Chat, Qwen**, or **Custom Chatbot URL...** -> click **Open App**. Brain 2 starts on **Qwen** (ready immediately) while Brain 1 and Brain 2 operate independently!
- **Option B — Chrome Bridge (Mix With Built-in or Use Per-Tab Roles):** Click **Chrome** next to Brain 1 or Brain 2, load `chrome_extension/` once in `chrome://extensions` -> **Load unpacked**, and pick **`Brain 1` or `Brain 2` per tab** from the extension popup—Brain 1 in Chrome and Brain 2 in Built-in App (or a second Chrome tab) run simultaneously!
- **Option C — Local Ollama (Offline, ~0.2s–2s Routing):** Set Brain 1 or Brain 2 backend to **`Local Ollama (Offline)`** (or check **Fast Ollama Router**).
- **Option D — Official REST APIs:** Set backend to **`Official API`**, choose **OpenAI / Compatible**, **Google Gemini API**, or **Anthropic Claude API**, and enter your key & model.

> **Workspace Navigation & Chat History:** Use **`+ New Conversation`** in the left sidebar to start a fresh thread; previous tasks are saved automatically under **`Chats & History`** so you can reopen or delete past threads anytime, and **`Settings & Persona`** sits cleanly at the bottom-left.

---

## 3. Customizing 3D Hina, Expressions, Prompt & Preferences

- **Interactive 3D Companion:** Drag Hina across the composer, click/poke her (`clumsy`), or hover to trigger quick actions (`Walk`, `Sit`, `Smug`, `Excited`, `Shy`, `Sleepy`, `Desktop Pet`).
- **Load Your Own 3D Character As-Is:** Open **Settings -> Custom 3D Character** -> click **Load 3D** and select any **`.vrm`, `.glb`, or `.gltf`** file. HINA preserves your model's original geometry, textures, materials, and embedded animations while scaling it to the stage. Click **Reset** anytime to restore built-in Hina.
- **Custom Persona Prompt & Learned Preferences:** In **Settings**, edit **Custom Hina Prompt** (or tap a preset like **Anime Partner** / **Senior Dev**) and view/manage **Learned Preferences**—Hina also learns your name, tools, and style automatically from chat!

---

## 4. Plugins SDK (`plugins/`), MCP Servers & Community Routines

- **Drop-In Python Plugins:** Open **Settings -> Plugins & MCP -> Open Folder** (`plugins/`). Drop any `.py` file defining `TOOL_NAME`, `TOOL_DESCRIPTION` (or docstring), and `def run(args: dict) -> str`—click **Reload** and all AI Brains can call your tool immediately. Starter plugins included: `file_hash` (`quick_hash.py`) and `port_check` (`port_check.py`).
- **MCP Servers:** In **Settings -> Plugins & MCP**, add any stdio MCP command (e.g., `npx @modelcontextprotocol/server-filesystem C:\Projects`) or HTTP JSON-RPC URL, then click **Test** to inspect discovered tools.
- **Routine Marketplace & Macro Recorder:** Open **Routines** to 1-click install curated packs, **Export / Import `.json`** routine packs, or click **⏺ Rec** (**Watch Me Once**) to record a manual click workflow and convert it straight into an editable Routine.

---

## 5. True Background Execution, Dual-Brain & Parallel Sub-Agents

- **⚡ Dual-Brain Mode:** Pair **Brain 1 (Builder)** + **Brain 2 (Reviewer)** across any backends/providers. Use **Steer** to guide mid-run or **Stop** to halt cleanly.
- **Parallel Sub-Agents (`spawn_subagents`):** Brains can fan out up to 4 independent subtasks concurrently (e.g., hashing/port checks, file reads, or sub-LLM calls).
- **Hidden Virtual Desktop (`CreateDesktopW`):** Launch apps/scripts completely off-screen on `HINA_WorkerDesktop` via **Plugins & MCP** or the `hidden_desktop_run` tool without stealing focus from your main desktop.
- **UIA Tree First + Self-Healing:** HINA queries `get_ui_tree` before heavy screenshots and automatically heals shifted UI/Chrome buttons using WinRT OCR + `data/hina_selectors.db` SQLite memory.

---

## 6. Phone Remote PWA, Telegram Bot & Android ADB

1. **Same Wi-Fi PWA:** Click **Phone** -> open the LAN URL on your phone in Chrome -> enter the 6-digit PIN -> **Add to Home screen** for **HINA Remote** + **Live** clickable screen viewer.
2. **Telegram Anywhere Remote:** Create a bot via `@BotFather`, get your Chat ID via `@userinfobot`, and save both in **Phone** for remote commands + `sendPhoto` screenshots on mobile data.
3. **Android ADB:** Install Android Platform Tools (`winget install Google.PlatformTools`), enable USB/Wireless Debugging, and ask HINA *"Check connected Android devices via ADB"*.

---

## 7. Updates & Troubleshooting

- **In-App Updates:** Open **Settings -> Check Updates** to query GitHub Releases and 1-click update + restart `HINA.exe`.
- **Voice Always-Listen:** Enable **Wake Word ("Hey Hina")** in **Settings** and start voice commands with `"Hey Hina..."`.
- **Undo Mistakes:** Click **Undo** in the header (or **History -> Undo Last Edit**) to restore any file changed by `write_file`.
