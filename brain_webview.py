import json
import threading
import time
import webview


AI_URLS = {
    "gemini": ("Gemini", "https://gemini.google.com/app"),
    "chatgpt": ("ChatGPT", "https://chatgpt.com/"),
    "claude": ("Claude", "https://claude.ai/"),
    "grok": ("Grok", "https://grok.com/"),
    "deepseek": ("DeepSeek", "https://chat.deepseek.com/"),
    "perplexity": ("Perplexity", "https://www.perplexity.ai/"),
}

JS_HELPER = r"""
window.__bodyAi = window.__bodyAi || (function() {
  const PROVIDERS = {
    gemini: {
      name: "Gemini",
      match: (h) => h.includes("gemini.google.com"),
      inputs: ['rich-textarea div[contenteditable="true"]', 'div[contenteditable="true"][role="textbox"]'],
      sends: ['button[aria-label*="Send"]', 'button.send-button'],
      stops: ['button[aria-label*="Stop"]'],
      responses: ["model-response message-content", "model-response .markdown", "message-content"]
    },
    chatgpt: {
      name: "ChatGPT",
      match: (h) => h.includes("chatgpt.com") || h.includes("chat.openai.com"),
      inputs: ["#prompt-textarea", 'div[contenteditable="true"][id="prompt-textarea"]', "textarea"],
      sends: ['button[data-testid="send-button"]', 'button[aria-label*="Send"]'],
      stops: ['button[data-testid="stop-button"]', 'button[aria-label*="Stop"]'],
      responses: ['[data-message-author-role="assistant"] .markdown', '[data-message-author-role="assistant"]']
    },
    claude: {
      name: "Claude",
      match: (h) => h.includes("claude.ai"),
      inputs: ['div.ProseMirror[contenteditable="true"]', 'div[contenteditable="true"]'],
      sends: ['button[aria-label*="Send"]', 'button[type="submit"]'],
      stops: ['button[aria-label*="Stop"]', 'button[aria-label*="stop"]'],
      responses: [".font-claude-response", ".font-claude-message", '[data-testid="assistant-message"]', ".prose"]
    },
    grok: {
      name: "Grok",
      match: (h) => h.includes("grok.com") || h.includes("x.com"),
      inputs: ["textarea", 'div[contenteditable="true"]'],
      sends: ['button[aria-label*="Send"]', 'button[aria-label*="Submit"]', 'button[type="submit"]'],
      stops: ['button[aria-label*="Stop"]'],
      responses: [".message-bubble .prose", ".markdown", '[data-testid="message-content"]']
    },
    deepseek: {
      name: "DeepSeek",
      match: (h) => h.includes("deepseek.com"),
      inputs: ["textarea#chat-input", "textarea", 'div[contenteditable="true"]'],
      sends: ['div[role="button"][aria-disabled="false"]', 'button[type="submit"]'],
      stops: ['button[aria-label*="Stop"]'],
      responses: [".ds-markdown", ".markdown-body"]
    },
    perplexity: {
      name: "Perplexity",
      match: (h) => h.includes("perplexity.ai"),
      inputs: ["textarea", 'div[contenteditable="true"]'],
      sends: ['button[aria-label*="Submit"]', 'button[type="submit"]'],
      stops: ['button[aria-label*="Stop"]'],
      responses: [".prose", ".markdown"]
    }
  };
  function getProvider() {
    const h = location.hostname.toLowerCase();
    for (const cfg of Object.values(PROVIDERS)) { if (cfg.match(h)) return cfg; }
    return { name: h, inputs: ['div[contenteditable="true"]', "textarea"], sends: ['button[aria-label*="Send"]', 'button[type="submit"]'], stops: ['button[aria-label*="Stop"]'], responses: [".markdown", ".prose"] };
  }
  function qFirst(sels) {
    for (const s of sels) { const e = document.querySelector(s); if (e) return e; }
    return null;
  }
  function getRespEls(p) {
    for (const s of p.responses) { const els = document.querySelectorAll(s); if (els.length) return Array.from(els); }
    return [];
  }
  return {
    state() {
      const p = getProvider();
      const els = getRespEls(p);
      const latest = els.length ? (els[els.length - 1].innerText || "").trim() : "";
      const busy = p.stops.some(s => Boolean(document.querySelector(s))) || Boolean(document.querySelector('[data-is-streaming="true"]'));
      const ready = Boolean(qFirst(p.inputs));
      return { provider: p.name, count: els.length, latest, busy, ready };
    },
    send(promptText, imageB64) {
      const p = getProvider();
      const box = qFirst(p.inputs);
      if (!box) return { ok: false, error: "Sign in to " + p.name + " first." };
      const baseCount = getRespEls(p).length;
      box.focus();
      if (box.tagName === "TEXTAREA" || box.tagName === "INPUT") {
        const proto = box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
        Object.getOwnPropertyDescriptor(proto, "value").set.call(box, promptText);
        box.dispatchEvent(new Event("input", { bubbles: true }));
      } else {
        document.execCommand("selectAll", false, null);
        if (!document.execCommand("insertText", false, promptText)) {
          box.textContent = promptText;
          box.dispatchEvent(new InputEvent("input", { bubbles: true, data: promptText }));
        }
      }
      let hadImg = false;
      if (imageB64) {
        try {
          const bin = atob(imageB64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          const dt = new DataTransfer();
          dt.items.add(new File([bytes], "screen.png", { type: "image/png" }));
          box.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
          hadImg = true;
        } catch (_e) {}
      }
      setTimeout(() => {
        for (const s of p.sends) {
          const btn = document.querySelector(s);
          if (btn && !btn.disabled && btn.getAttribute("aria-disabled") !== "true") { btn.click(); return; }
        }
        box.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", bubbles: true }));
      }, hadImg ? 1000 : 300);
      return { ok: true, provider: p.name, baseCount };
    }
  };
})();
"""


class BuiltInBrainManager:
    """Manages built-in pywebview AI windows so no Chrome browser is required."""

    def __init__(self, ctrl, extract_json_fn):
        self.ctrl = ctrl
        self.extract_json = extract_json_fn
        self.windows: dict[str, object] = {}
        self.providers: dict[str, str] = {"brain-1": "gemini", "brain-2": "claude"}
        self.visible: dict[str, bool] = {"brain-1": False, "brain-2": False}
        self.waiting: dict[str, dict] = {}
        self.quitting = False
        self._started = False

    def create_initial_windows(self):
        for bid, pkey in (("brain-1", "gemini"), ("brain-2", "claude")):
            label, url = AI_URLS[pkey]
            win = webview.create_window(
                f"Body AI · {bid.upper()} ({label})",
                url,
                width=980,
                height=720,
                hidden=True,
                background_color="#000000",
            )
            self._wire_close_to_hide(bid, win)
            self.windows[bid] = win

    def _wire_close_to_hide(self, bid: str, win):
        def on_closing():
            if self.quitting:
                return True
            win.hide()
            self.visible[bid] = False
            return False
        win.events.closing += on_closing

    def open_brain(self, brain_id: str = "brain-1", provider_key: str | None = None):
        win = self.windows.get(brain_id)
        if not win:
            return
        if provider_key and provider_key in AI_URLS:
            self.providers[brain_id] = provider_key
            label, url = AI_URLS[provider_key]
            win.set_title(f"Body AI · {brain_id.upper()} ({label})")
            win.load_url(url)
        win.show()
        self.visible[brain_id] = True

    def hide_brain(self, brain_id: str = "brain-1"):
        win = self.windows.get(brain_id)
        if win:
            win.hide()
            self.visible[brain_id] = False

    def start_loop(self):
        if self._started:
            return
        self._started = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while not self.quitting:
            time.sleep(0.6)
            if not self.ctrl.use_builtin_ai:
                continue
            for bid, win in list(self.windows.items()):
                if bid == "brain-2" and not self.ctrl.dual_brain and not self.visible.get(bid):
                    continue
                try:
                    st = win.evaluate_js(JS_HELPER + "\nwindow.__bodyAi.state();")
                    if not isinstance(st, dict):
                        continue
                    prov_name = st.get("provider") or AI_URLS.get(self.providers.get(bid, "gemini"), ("AI",))[0]
                    if st.get("ready"):
                        self.ctrl.mark_poll(bid, f"{prov_name} (App)")

                    w = self.waiting.get(bid)
                    if w:
                        cur_text = st.get("latest") or ""
                        has_new = (st.get("count", 0) > w["base_count"]) or (
                            cur_text and cur_text != w["last_sent"]
                        )
                        if has_new and not st.get("busy") and cur_text:
                            if cur_text == w["last_text"]:
                                w["ticks"] += 1
                            else:
                                w["ticks"] = 0
                                w["last_text"] = cur_text
                            if w["ticks"] >= 3:
                                w["last_sent"] = cur_text
                                self.waiting.pop(bid, None)
                                action = self.extract_json(cur_text)
                                if action:
                                    self.ctrl.handle_action(bid, action)
                                else:
                                    self.ctrl.add_event(
                                        bid.upper(),
                                        f"{prov_name} replied without JSON block:\n{cur_text[:500]}",
                                    )
                        continue

                    if self.ctrl.cancelled:
                        continue

                    prompt, img_b64 = self.ctrl.pop_prompt(bid)
                    if prompt:
                        js_call = (
                            JS_HELPER
                            + f"\nwindow.__bodyAi.send({json.dumps(prompt)}, {json.dumps(img_b64)});"
                        )
                        res = win.evaluate_js(js_call)
                        if isinstance(res, dict) and res.get("ok"):
                            prev_sent = st.get("latest") or ""
                            self.waiting[bid] = {
                                "base_count": res.get("baseCount", 0),
                                "last_text": "",
                                "last_sent": prev_sent,
                                "ticks": 0,
                            }
                        else:
                            # Re-queue and open built-in AI window so user can sign in
                            self.ctrl.requeue_prompt(bid, prompt, img_b64)
                            if not self.visible.get(bid):
                                self.open_brain(bid)
                            self.ctrl.add_event("AI_WINDOW", f"Please sign into {prov_name} in the opened AI window (one-time login).")
                            time.sleep(3.0)
                except Exception:
                    pass
