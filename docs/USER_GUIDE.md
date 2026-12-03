# Web-AI Body — User Guide & FAQ

> Maintained by [**DynamicalStudios Private Limited**](https://github.com/DynamicalStudios-Pvt-Ltd)

## 1. First Launch (`Web-AI Body.exe`)

1. Download **`Web-AI Body.exe`** from [**Releases**](https://github.com/DynamicalStudios-Pvt-Ltd/web-ai-body/releases/latest).
2. Double-click the `.exe`. If Windows SmartScreen says *"Windows protected your PC"*, click **More info → Run anyway** (the binary is currently unsigned; you can also build directly from source).
3. Click **AI App** in the top bar → select your preferred AI (**Gemini, ChatGPT, Claude, Grok, DeepSeek, or Perplexity**) → click **Open / Sign In**.
4. Log in once inside that window. Closing the AI window hides it in the background while keeping your session signed in.

---

## 2. Using Dual-Brain Mode (2 AIs Collaborating)

1. Click **AI App** and sign into **both** **Brain 1** (Builder) and **Brain 2** (Reviewer) — for example, **Gemini** + **Claude** or **ChatGPT** + **Grok**.
2. Click **⚡ Dual-Brain** in the composer bar.
3. Send a coding or multi-step task (e.g., *"Create a Python FastAPI server in C:\Projects\api, write tests, and verify it runs"*).
4. Watch Brain 1 write & test, and Brain 2 inspect & push refinements automatically.
5. Type in the box and click **Steer** anytime to guide them mid-run, or click **Stop** to halt immediately.

---

## 3. Phone Remote Control (Same Wi-Fi PWA + Live Screen)

1. Click **Phone** in the top bar of the PC app.
2. Copy or open the **Phone URL** (`http://<your-PC-LAN-IP>:8765`) on your phone's Chrome browser (both devices on the same Wi-Fi).
3. Enter the **6-digit PIN** (or use the one-tap `?pin=` link).
4. Tap **⋮ → Add to Home screen** in Chrome on Android to install it as a full-screen pure-black remote app.
5. Tap **Live** anytime on your phone to see your PC screen live and tap anywhere to click that spot.

---

## 4. Telegram Bot (Control Over Mobile Data Away From Home)

1. Message `@BotFather` on Telegram → `/newbot` → copy the **Bot Token**.
2. Message `@userinfobot` on Telegram to get your numeric **Chat ID**.
3. Open **Phone** inside Web-AI Body on your PC → paste your Bot Token & Chat ID → click **Save Bot**.
4. Now you can message your Telegram bot from anywhere in the world (and screenshots taken during Telegram tasks are sent back as photos!).

---

## 5. Android Phone Control (ADB)

1. Install Android Platform Tools on Windows:
   ```powershell
   winget install Google.PlatformTools
   ```
2. Enable **Developer Options → USB Debugging** (or Wireless Debugging) on your Android phone and connect it.
3. Ask Web-AI Body: *"Check connected Android devices via ADB"* or *"Take a screenshot of my Android phone"*.

---

## 6. Troubleshooting

- **Voice Always-Listen triggers unexpectedly:** Make sure **Wake Word ("Hey Body")** is checked in **Settings**, and start commands with *"Hey Body..."*.
- **Phone can’t reach the LAN URL:** Allow Python / `Web-AI Body.exe` through Windows Defender Firewall on **Private** networks, and confirm both phone and PC are on the same Wi-Fi subnet.
- **UI element click missed on a custom app/game:** Ask the AI to run `ocr_screen` (offline Windows OCR) or `screenshot` and use `mouse_click` coordinates.
- **Want to undo an AI file change:** Click **Undo** in the header (or **History → Undo Last Edit**).
