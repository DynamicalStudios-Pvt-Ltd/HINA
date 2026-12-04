import json
import os
import shutil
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
    "copilot": ("Copilot", "https://copilot.microsoft.com/"),
    "mistral": ("Le Chat", "https://chat.mistral.ai/"),
    "qwen": ("Qwen", "https://chat.qwen.ai/"),
}

# Keep Brain 1 on the default profile so existing logins persist; isolate UI & Brain 2 cleanly.
PROFILE_NAMES = {
    "brain-1": None,
    "brain-2": "hina_brain_2",
}
_PROFILE_HOOK_INSTALLED = False


def get_hina_appdata_dir(fallback_base: str | None = None) -> str:
    """Return a stable per-user HINA directory so logins & settings survive exe moves/updates."""
    root = os.environ.get("LOCALAPPDATA") or (os.path.join(fallback_base, "data") if fallback_base else os.path.expanduser("~"))
    path = os.path.join(root, "HINA")
    os.makedirs(path, exist_ok=True)
    return path


def resolve_persistent_storage_dir(base_dir: str, appdata_root: str | None = None) -> str:
    """Use stable %LOCALAPPDATA%\\HINA\\webview_profile, migrating legacy BASE_DIR\\data\\webview_profile once."""
    root = appdata_root or get_hina_appdata_dir(base_dir)
    target = os.path.join(root, "webview_profile")
    legacy = os.path.join(base_dir, "data", "webview_profile")
    target_eb = os.path.join(target, "EBWebView")
    legacy_eb = os.path.join(legacy, "EBWebView")
    if not os.path.exists(target_eb) and os.path.isdir(legacy_eb):
        try:
            shutil.copytree(legacy, target, dirs_exist_ok=True)
        except Exception:
            os.makedirs(target, exist_ok=True)
    else:
        os.makedirs(target, exist_ok=True)
    return target


def install_profile_isolation_hook():
    """Ensure each pywebview window honors its optional _hina_profile_name in Edge WebView2."""
    global _PROFILE_HOOK_INSTALLED
    if _PROFILE_HOOK_INSTALLED:
        return
    try:
        import webview.platforms.edgechromium as ec
    except Exception:
        return
    orig_init = ec.EdgeChrome.__init__

    def _profile_aware_init(self, form, window, cache_dir):
        prof = getattr(window, "_hina_profile_name", None)
        if not prof and getattr(window, "title", "") in ("HINA", "Desktop Companion"):
            prof = "hina_ui"
        if not prof:
            orig_init(self, form, window, cache_dir)
            return
        orig_cls = ec.CoreWebView2CreationProperties

        def _make_props():
            p = orig_cls()
            p.ProfileName = prof
            return p

        ec.CoreWebView2CreationProperties = _make_props
        try:
            orig_init(self, form, window, cache_dir)
        finally:
            ec.CoreWebView2CreationProperties = orig_cls

    ec.EdgeChrome.__init__ = _profile_aware_init
    _PROFILE_HOOK_INSTALLED = True

JS_HELPER = r"""
window.__bodyAi = window.__bodyAi || (function() {
  const PROVIDERS = {
    gemini: {
      name: "Gemini",
      match: (h) => h.includes("gemini.google.com"),
      inputs: [
        'rich-textarea div.ql-editor[contenteditable="true"]',
        'rich-textarea div[contenteditable="true"]',
        'div[contenteditable="true"][aria-label*="Ask Gemini" i]',
        'div[contenteditable="true"][aria-label*="prompt" i]',
        'div[contenteditable="true"][role="textbox"]'
      ],
      sends: [
        'button[aria-label*="Send message" i]',
        'button[aria-label*="Send" i]',
        'button[aria-label*="Submit" i]',
        'button.send-button',
        '.send-button-container button',
        'button[mattooltip*="Send" i]',
        '[data-mat-icon-name="send"]',
        'mat-icon[fonticon="send"]'
      ],
      stops: ['button[aria-label*="Stop" i]', 'button.stop-button'],
      responses: [
        "model-response message-content",
        "model-response .markdown",
        "message-content .markdown",
        "message-content",
        ".model-response-text"
      ]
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
    },
    copilot: {
      name: "Copilot",
      match: (h) => h.includes("copilot.microsoft.com") || h.includes("copilot.com"),
      inputs: ["textarea#userInput", "textarea", 'div[contenteditable="true"]'],
      sends: ['button[aria-label*="Submit"]', 'button[data-testid="submit-button"]', 'button[type="submit"]'],
      stops: ['button[aria-label*="Stop"]'],
      responses: ['[data-content="ai-message"]', ".markdown", ".prose"]
    },
    mistral: {
      name: "Le Chat",
      match: (h) => h.includes("chat.mistral.ai"),
      inputs: ["textarea", 'div[contenteditable="true"]'],
      sends: ['button[type="submit"]', 'button[aria-label*="Send"]'],
      stops: ['button[aria-label*="Stop"]'],
      responses: [".prose", ".markdown", '[data-message-author-role="assistant"]']
    },
    qwen: {
      name: "Qwen",
      match: (h) => h.includes("chat.qwen.ai"),
      inputs: ["textarea", 'div[contenteditable="true"]'],
      sends: ['button[type="submit"]', 'button[aria-label*="Send"]'],
      stops: ['button[aria-label*="Stop"]'],
      responses: [".markdown-body", ".prose", ".markdown"]
    }
  };
  function getProvider() {
    const h = location.hostname.toLowerCase();
    for (const cfg of Object.values(PROVIDERS)) { if (cfg.match(h)) return cfg; }
    return {
      name: h,
      inputs: ['div[contenteditable="true"]', "textarea", '[role="textbox"]'],
      sends: ['button[aria-label*="Send" i]', 'button[aria-label*="Submit" i]', 'button[type="submit"]', '[data-mat-icon-name="send"]', 'mat-icon[fonticon="send"]'],
      stops: ['button[aria-label*="Stop" i]'],
      responses: [".markdown", ".prose", '[data-message-author-role="assistant"]', '[class*="assistant"]', "article"]
    };
  }
  function findAll(sel, allowShadow = false) {
    const direct = Array.from(document.querySelectorAll(sel));
    if (direct.length || !allowShadow) return direct;
    const out = [];
    try {
      // Only custom web components (tag contains '-') can host shadowRoots we care about; skip thousands of <span>/<div> code tokens
      const stack = [document];
      while (stack.length) {
        const cur = stack.pop();
        const nodes = cur.querySelectorAll("*");
        for (let i = 0; i < nodes.length; i++) {
          const el = nodes[i];
          if (el.tagName && el.tagName.indexOf("-") !== -1 && el.shadowRoot) {
            out.push(...el.shadowRoot.querySelectorAll(sel));
            stack.push(el.shadowRoot);
          }
        }
      }
    } catch (_e) {}
    return out;
  }
  function isVisible(el) {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return (r.width > 0 && r.height > 0);
  }
  function qFirst(sels) {
    for (const s of sels) {
      const els = findAll(s, true);
      for (const e of els) { if (isVisible(e)) return e; }
      if (els.length) return els[0];
    }
    return null;
  }
  function findSendBtn(p) {
    for (const s of p.sends) {
      const els = findAll(s, true);
      for (const el of els) {
        const btn = el.tagName === "BUTTON" ? el : (el.closest ? el.closest("button") : null);
        if (btn && !btn.disabled && btn.getAttribute("aria-disabled") !== "true" && isVisible(btn)) return btn;
      }
    }
    return null;
  }
  function getRespEls(p) {
    for (const s of p.responses) { const els = findAll(s, true); if (els.length) return els; }
    return [];
  }
  function anyVisible(sel) {
    const els = document.querySelectorAll(sel);
    for (let i = 0; i < els.length; i++) {
      if (isVisible(els[i])) return true;
    }
    return false;
  }
  function isAuthUrl() {
    const u = (location.hostname + location.pathname).toLowerCase();
    return /accounts\.google\.|auth\.openai\.|login\.microsoftonline\.|appleid\.apple\.|\/auth\/|\/login|\/sign_?in|oauth/.test(u);
  }
  function clickOrEnter(p, box) {
    const btn = findSendBtn(p);
    if (btn) { btn.click(); return true; }
    if (box) {
      box.focus();
      box.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true }));
    }
    return false;
  }
  return {
    state() {
      const p = getProvider();
      const els = getRespEls(p);
      const latest = els.length ? (els[els.length - 1].innerText || "").trim() : "";
      const busy = p.stops.some(s => anyVisible(s)) || anyVisible('[data-is-streaming="true"]');
      const isAuth = isAuthUrl();
      const hasSecureErr = isAuth && /browser or app may not be secure|couldn.t sign you in/i.test((document.body && document.body.innerText) || "");
      const needsLogin = anyVisible('a[href*="accounts.google.com/ServiceLogin"], a[href*="/auth/login"], button[data-testid="login-button"]');
      const box = !isAuth ? qFirst(p.inputs) : null;
      const ready = !isAuth && Boolean(box);
      const inputPending = Boolean(box && ((box.value !== undefined ? box.value : box.innerText) || "").trim().length > 0);
      return { provider: p.name, count: els.length, latest, busy, ready, isAuth, needsLogin, hasSecureErr, inputPending, href: location.href };
    },
    nudgeSubmit() {
      const p = getProvider();
      if (isAuthUrl()) return false;
      const box = qFirst(p.inputs);
      if (box) {
        try {
          box.focus();
          box.dispatchEvent(new InputEvent("input", { bubbles: true, cancelable: true, inputType: "insertText", data: "" }));
          box.dispatchEvent(new Event("change", { bubbles: true }));
        } catch (_e) {}
      }
      setTimeout(() => clickOrEnter(p, box), 120);
      return Boolean(box);
    },
    send(promptText, imageB64) {
      const p = getProvider();
      if (isAuthUrl()) return { ok: false, error: "Complete sign-in in the " + p.name + " window first." };
      const box = qFirst(p.inputs);
      if (!box) return { ok: false, error: "Sign in to " + p.name + " first." };
      const baseCount = getRespEls(p).length;
      box.focus();
      if (box.tagName === "TEXTAREA" || box.tagName === "INPUT") {
        const proto = box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
        Object.getOwnPropertyDescriptor(proto, "value").set.call(box, promptText);
        box.dispatchEvent(new Event("input", { bubbles: true }));
      } else {
        try {
          const sel = window.getSelection();
          const rng = document.createRange();
          rng.selectNodeContents(box);
          sel.removeAllRanges();
          sel.addRange(rng);
        } catch (_e) {}
        const inserted = document.execCommand("insertText", false, promptText);
        const curNow = (box.innerText || box.textContent || "").trim();
        if (!inserted || !curNow) {
          try {
            const dtText = new DataTransfer();
            dtText.setData("text/plain", promptText);
            box.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dtText, bubbles: true, cancelable: true }));
          } catch (_e) {}
        }
        if (!(box.innerText || box.textContent || "").trim()) {
          box.textContent = promptText;
        }
        try {
          box.dispatchEvent(new InputEvent("input", { bubbles: true, cancelable: true, inputType: "insertText", data: promptText }));
          box.dispatchEvent(new Event("change", { bubbles: true }));
        } catch (_e) {}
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
      const delays = hadImg ? [900, 1400] : [180, 500, 1000];
      delays.forEach((ms) => {
        setTimeout(() => {
          const txt = ((box.value !== undefined ? box.value : box.innerText) || "").trim();
          if (txt.length > 0) clickOrEnter(p, box);
        }, ms);
      });
      return { ok: true, provider: p.name, baseCount };
    }
  };
})();
"""


class BuiltInBrainManager:
    """Manages built-in pywebview AI windows so no Chrome browser is required."""

    def __init__(self, ctrl, extract_json_fn, prefs_path: str | None = None):
        self.ctrl = ctrl
        self.extract_json = extract_json_fn
        self.prefs_path = prefs_path or os.path.join(get_hina_appdata_dir(), "brain_prefs.json")
        self.windows: dict[str, object] = {}
        self.providers: dict[str, str] = {"brain-1": "gemini", "brain-2": "qwen"}
        self.custom_urls: dict[str, str] = {}
        self.visible: dict[str, bool] = {"brain-1": False, "brain-2": False}
        self.ready_flags: dict[str, bool] = {"brain-1": False, "brain-2": False}
        self.login_needed: dict[str, bool] = {"brain-1": False, "brain-2": False}
        self.last_diag: dict[str, str] = {"brain-1": "", "brain-2": ""}
        self._not_ready_since: dict[str, float] = {}
        self.waiting: dict[str, dict] = {}
        self._configured: set[str] = set()
        self._warned_secure_err: set[str] = set()
        self.quitting = False
        self._started = False
        self._load_prefs()

    def _load_prefs(self):
        try:
            if not os.path.isfile(self.prefs_path):
                return
            with open(self.prefs_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                return
            provs = data.get("providers")
            if isinstance(provs, dict):
                for bid in ("brain-1", "brain-2"):
                    val = provs.get(bid)
                    if val == "custom" or (isinstance(val, str) and val in AI_URLS):
                        self.providers[bid] = val
            urls = data.get("custom_urls")
            if isinstance(urls, dict):
                for bid in ("brain-1", "brain-2"):
                    u = urls.get(bid)
                    if isinstance(u, str) and u.startswith(("http://", "https://")):
                        self.custom_urls[bid] = u
            ub = data.get("use_builtin_by_brain")
            if isinstance(ub, dict) and hasattr(self.ctrl, "use_builtin_by_brain"):
                for bid in ("brain-1", "brain-2"):
                    if bid in ub:
                        self.ctrl.use_builtin_by_brain[bid] = bool(ub[bid])
                self.ctrl.use_builtin_ai = any(self.ctrl.use_builtin_by_brain.values())
        except Exception:
            pass

    def save_prefs(self):
        try:
            os.makedirs(os.path.dirname(self.prefs_path), exist_ok=True)
            payload = {
                "providers": dict(self.providers),
                "custom_urls": dict(self.custom_urls),
                "use_builtin_by_brain": dict(getattr(self.ctrl, "use_builtin_by_brain", {"brain-1": True, "brain-2": True})),
            }
            with open(self.prefs_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
        except Exception:
            pass

    def _initial_target(self, bid: str, default_pkey: str) -> tuple[str, str]:
        pkey = self.providers.get(bid, default_pkey)
        if pkey == "custom":
            url = (self.custom_urls.get(bid) or "").strip()
            if url.startswith(("http://", "https://")):
                return ("Custom AI", url)
            pkey = default_pkey
            self.providers[bid] = pkey
        return AI_URLS.get(pkey, AI_URLS[default_pkey])

    def create_initial_windows(self):
        for bid, default_pkey in (("brain-1", "gemini"), ("brain-2", "qwen")):
            label, url = self._initial_target(bid, default_pkey)
            win = webview.create_window(
                f"HINA · {bid.upper()} ({label})",
                url,
                width=980,
                height=720,
                hidden=True,
                background_color="#000000",
            )
            prof = PROFILE_NAMES.get(bid)
            if prof:
                win._hina_profile_name = prof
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

    def _configure_window(self, bid: str, win):
        if bid in self._configured:
            return
        try:
            native = getattr(win, "native", None)
            browser = getattr(native, "browser", None)
            wv = getattr(browser, "webview", None)
            if not wv:
                return
            from System import Action

            def on_ui():
                cw = getattr(wv, "CoreWebView2", None)
                if not cw:
                    return
                # Allow WebView2 native OAuth popups (keeps window.opener & shared cookies intact)
                try:
                    cw.NewWindowRequested -= browser.on_new_window_request
                except Exception:
                    pass
                try:
                    cw.Settings.IsPasswordAutosaveEnabled = True
                    cw.Settings.IsGeneralAutofillEnabled = True
                except Exception:
                    pass
                try:
                    # Keep hidden Brain windows responsive to focus(), execCommand(), and trusted key events
                    cw.CallDevToolsProtocolMethodAsync("Emulation.setFocusEmulationEnabled", json.dumps({"enabled": True}))
                except Exception:
                    pass
                self._configured.add(bid)

            wv.BeginInvoke(Action(on_ui))
        except Exception:
            pass

    def clear_waiting(self, brain_id: str | None = None):
        if brain_id is None:
            self.waiting.clear()
        else:
            self.waiting.pop(brain_id, None)

    def is_ready(self, brain_id: str) -> bool:
        return bool(self.ready_flags.get(brain_id))

    def open_brain(self, brain_id: str = "brain-1", provider_key: str | None = None, custom_url: str | None = None):
        win = self.windows.get(brain_id)
        if not win:
            return
        if hasattr(self.ctrl, "use_builtin_by_brain"):
            self.ctrl.use_builtin_by_brain[brain_id] = True
            self.ctrl.use_builtin_ai = True
        self.clear_waiting(brain_id)
        self._warned_secure_err.discard(brain_id)
        if provider_key == "custom":
            url = (custom_url or self.custom_urls.get(brain_id) or "").strip()
            if url.startswith(("http://", "https://")):
                self.providers[brain_id] = "custom"
                self.custom_urls[brain_id] = url
                win.set_title(f"HINA · {brain_id.upper()} (Custom AI)")
                win.load_url(url)
        elif provider_key and provider_key in AI_URLS:
            self.providers[brain_id] = provider_key
            label, url = AI_URLS[provider_key]
            win.set_title(f"HINA · {brain_id.upper()} ({label})")
            win.load_url(url)
        win.show()
        self.visible[brain_id] = True
        self.save_prefs()

    def hide_brain(self, brain_id: str = "brain-1"):
        win = self.windows.get(brain_id)
        if win:
            win.hide()
            self.visible[brain_id] = False

    def reset_profile(self, brain_id: str = "brain-1") -> bool:
        """Clear cookies & site storage only for this brain's isolated WebView2 profile."""
        win = self.windows.get(brain_id)
        if not win:
            return False
        self.clear_waiting(brain_id)
        self.ready_flags[brain_id] = False
        self.login_needed[brain_id] = True
        self._warned_secure_err.discard(brain_id)
        pkey = self.providers.get(brain_id, "gemini" if brain_id == "brain-1" else "qwen")
        if pkey == "custom" and self.custom_urls.get(brain_id):
            url = self.custom_urls[brain_id]
        else:
            _, url = AI_URLS.get(pkey, AI_URLS["gemini"])
        navigated = False
        cleared = threading.Event()
        try:
            native = getattr(win, "native", None)
            browser = getattr(native, "browser", None)
            wv = getattr(browser, "webview", None)
            if wv:
                from System import Action

                def on_ui():
                    nonlocal navigated
                    try:
                        cw = getattr(wv, "CoreWebView2", None)
                        if cw:
                            try:
                                cw.CookieManager.DeleteAllCookies()
                            except Exception:
                                pass
                            try:
                                from Microsoft.Web.WebView2.Core import CoreWebView2BrowsingDataKinds

                                kinds = (
                                    CoreWebView2BrowsingDataKinds.AllProfile
                                    | CoreWebView2BrowsingDataKinds.Cookies
                                    | CoreWebView2BrowsingDataKinds.AllDomStorage
                                )
                                t = cw.Profile.ClearBrowsingDataAsync(kinds)

                                def after_clear():
                                    nonlocal navigated
                                    try:
                                        cw.Navigate(url)
                                        navigated = True
                                    finally:
                                        cleared.set()

                                t.GetAwaiter().OnCompleted(Action(after_clear))
                                return
                            except Exception:
                                pass
                            try:
                                cw.Navigate(url)
                                navigated = True
                            except Exception:
                                pass
                    except Exception:
                        pass
                    cleared.set()

                wv.BeginInvoke(Action(on_ui))
                cleared.wait(timeout=6.0)
        except Exception:
            pass
        win.show()
        self.visible[brain_id] = True
        self.save_prefs()
        if not navigated:
            win.load_url(url)
        return True

    def start_loop(self):
        if self._started:
            return
        self._started = True
        for bid in ("brain-1", "brain-2"):
            threading.Thread(target=self._loop_brain, args=(bid,), daemon=True).start()

    def _exec_js(self, win, body_js: str, timeout: float = 5.0):
        """Execute JS directly via CoreWebView2.ExecuteScriptAsync (bypasses page CSP/TrustedTypes & _pywebviewready)."""
        native = getattr(win, "native", None)
        browser = getattr(native, "browser", None)
        wv = getattr(browser, "webview", None)
        if not wv:
            return None
        from System import Action

        ev = threading.Event()
        box = {"val": None, "err": None}

        def on_ui():
            try:
                cw = getattr(wv, "CoreWebView2", None)
                if not cw:
                    box["err"] = "CoreWebView2 initializing"
                    ev.set()
                    return
                t = cw.ExecuteScriptAsync(body_js)

                def on_done():
                    try:
                        raw = t.Result
                        box["val"] = json.loads(raw) if raw else None
                    except Exception as exc:
                        box["err"] = repr(exc)
                    finally:
                        ev.set()

                t.GetAwaiter().OnCompleted(Action(on_done))
            except Exception as exc:
                box["err"] = repr(exc)
                ev.set()

        wv.BeginInvoke(Action(on_ui))
        if not ev.wait(timeout=timeout):
            raise TimeoutError("CoreWebView2 script execution timed out")
        if box["err"]:
            raise RuntimeError(box["err"])
        return box["val"]

    def _send_trusted_enter(self, win, timeout: float = 2.0) -> bool:
        """Dispatch a real isTrusted=true Enter keypress via WebView2 CDP even when hidden."""
        native = getattr(win, "native", None)
        browser = getattr(native, "browser", None)
        wv = getattr(browser, "webview", None)
        if not wv:
            return False
        from System import Action

        ev = threading.Event()
        sent = {"ok": False}

        def on_ui():
            try:
                cw = getattr(wv, "CoreWebView2", None)
                if not cw:
                    ev.set()
                    return
                try:
                    cw.CallDevToolsProtocolMethodAsync(
                        "Emulation.setFocusEmulationEnabled",
                        json.dumps({"enabled": True}),
                    )
                except Exception:
                    pass
                kd = json.dumps({"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                ku = json.dumps({"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                t1 = cw.CallDevToolsProtocolMethodAsync("Input.dispatchKeyEvent", kd)

                def after_kd():
                    try:
                        t2 = cw.CallDevToolsProtocolMethodAsync("Input.dispatchKeyEvent", ku)
                        t2.GetAwaiter().OnCompleted(Action(lambda: (sent.__setitem__("ok", True), ev.set())))
                    except Exception:
                        ev.set()

                t1.GetAwaiter().OnCompleted(Action(after_kd))
            except Exception:
                ev.set()

        try:
            wv.BeginInvoke(Action(on_ui))
            ev.wait(timeout=timeout)
        except Exception:
            return False
        return sent["ok"]

    def _run_helper(self, win, call_expr: str, timeout: float = 5.0):
        wrapped = (
            "(function(){ try { "
            + JS_HELPER
            + "\nreturn {__ok:true, data: ("
            + call_expr
            + ")}; } catch(e) { return {__ok:false, err: String(e && e.message ? e.message : e)}; } })();"
        )
        res = self._exec_js(win, wrapped, timeout=timeout)
        if isinstance(res, dict) and "__ok" in res:
            if not res.get("__ok"):
                raise RuntimeError(res.get("err") or "JS helper error")
            return res.get("data")
        return res

    def _loop_brain(self, bid: str):
        while not self.quitting:
            time.sleep(0.6)
            win = self.windows.get(bid)
            if not win:
                continue
            if not self.ctrl.is_builtin_enabled(bid):
                self.ready_flags[bid] = False
                self.login_needed[bid] = False
                self.last_diag[bid] = "Built-in browser disabled for this brain (Chrome mode active)"
                continue
            try:
                self._configure_window(bid, win)
                st = self._run_helper(win, "window.__bodyAi.state()")
                if not isinstance(st, dict):
                    self.ready_flags[bid] = False
                    self.last_diag[bid] = "Waiting for WebView2 document load..."
                    continue
                prov_name = st.get("provider") or AI_URLS.get(self.providers.get(bid, "gemini"), ("AI",))[0]
                is_auth = bool(st.get("isAuth"))
                needs_login = bool(st.get("needsLogin"))
                has_secure_err = bool(st.get("hasSecureErr"))
                ready = bool(st.get("ready"))
                self.ready_flags[bid] = ready and not needs_login
                self.login_needed[bid] = bool((is_auth or needs_login) and not ready)
                if ready:
                    self._not_ready_since.pop(bid, None)
                    self.last_diag[bid] = f"{prov_name} ready"
                elif is_auth:
                    self._not_ready_since.pop(bid, None)
                    self.last_diag[bid] = f"Sign-in page ({prov_name})"
                else:
                    self._not_ready_since.setdefault(bid, time.time())
                    self.last_diag[bid] = f"Waiting for {prov_name} chat box ({st.get('href', '')[:48]})"

                if has_secure_err and bid not in self._warned_secure_err:
                    self._warned_secure_err.add(bid)
                    self.ctrl.add_event(
                        "AUTH",
                        "Google blocked sign-in inside the embedded browser window. Click 'AI App -> Open in Chrome' to connect using your signed-in Chrome browser instead!",
                    )
                elif not has_secure_err:
                    self._warned_secure_err.discard(bid)

                # Yield cleanly to Chrome Extension if user has Chrome ready and built-in window is not signed in
                if self.ctrl.is_extension_ready(bid) and not self.ready_flags[bid]:
                    continue

                if ready and not self.ctrl.is_extension_ready(bid):
                    suffix = " (App · Guest)" if needs_login else " (App)"
                    self.ctrl.mark_poll(bid, f"{prov_name}{suffix}")

                w = self.waiting.get(bid)
                if w:
                    now = time.time()
                    if is_auth:
                        self.waiting.pop(bid, None)
                        with self.ctrl.lock:
                            self.ctrl.current_status = "Idle · Ready"
                        self.ctrl.set_mascot_state("clumsy", "curious", "auth", reset_after=4.5)
                        self.ctrl.add_event("AI_WINDOW", f"Please complete sign-in in the {prov_name} window, then send your command again.")
                        continue
                    cur_text = st.get("latest") or ""
                    elapsed_start = now - w.get("started_at", now)
                    has_new = (st.get("count", 0) > w["base_count"]) or (
                        bool(cur_text) and cur_text != w["last_sent"]
                    )
                    if (has_new and cur_text != w["last_text"]) or st.get("busy"):
                        w["last_progress"] = now
                    if (now - w.get("last_progress", now)) > 75 or elapsed_start > 150:
                        self.waiting.pop(bid, None)
                        with self.ctrl.lock:
                            self.ctrl.current_status = "Idle · Ready"
                        self.ctrl.set_mascot_state("clumsy", "curious", "timeout", reset_after=4.5)
                        hint = " (prompt remained in input box)" if st.get("inputPending") else ""
                        self.ctrl.add_event("AI_WINDOW", f"{prov_name} timed out waiting for a reply{hint}. Open the AI window or try again.")
                        continue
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
                                self.ctrl.handle_plain_reply(bid, prov_name, cur_text)
                        continue
                    if not has_new and not st.get("busy") and st.get("inputPending"):
                        nudges = w.get("nudge_count", 0)
                        if (nudges == 0 and elapsed_start > 2.5) or (nudges == 1 and elapsed_start > 7.5):
                            w["nudge_count"] = nudges + 1
                            try:
                                self._run_helper(win, "window.__bodyAi.nudgeSubmit()")
                            except Exception:
                                pass
                            time.sleep(0.2)
                            try:
                                still = self._run_helper(win, "window.__bodyAi.state()")
                                if isinstance(still, dict) and still.get("inputPending") and not still.get("busy"):
                                    self._send_trusted_enter(win)
                            except Exception:
                                pass
                    continue

                if self.ctrl.cancelled:
                    continue

                if not ready and not is_auth:
                    # Wait briefly for initial page hydration before treating as unsigned-in
                    if (time.time() - self._not_ready_since.get(bid, time.time())) < 6.0:
                        continue

                prompt, img_b64 = self.ctrl.pop_prompt(bid)
                if prompt:
                    if is_auth:
                        self.ctrl.requeue_prompt(bid, prompt, img_b64)
                        if not self.visible.get(bid):
                            self.open_brain(bid)
                        self.ctrl.add_event(
                            "AI_WINDOW",
                            f"Please sign into {prov_name} in the opened window (or click 'AI App -> Open in Chrome' if Google blocks sign-in).",
                        )
                        time.sleep(3.0)
                        continue
                    try:
                        res = self._run_helper(
                            win,
                            f"window.__bodyAi.send({json.dumps(prompt)}, {json.dumps(img_b64)})",
                            timeout=10.0,
                        )
                    except Exception as send_exc:
                        self.ctrl.requeue_prompt(bid, prompt, img_b64)
                        with self.ctrl.lock:
                            self.ctrl.current_status = f"[{bid}] Retrying send..."
                        self.last_diag[bid] = f"Send retry ({str(send_exc)[:80]})"
                        time.sleep(1.5)
                        continue
                    if isinstance(res, dict) and res.get("ok"):
                        # If the prompt is still sitting in the box after initial JS click, fire a trusted CDP Enter
                        time.sleep(1.1 if img_b64 else 0.45)
                        try:
                            post = self._run_helper(win, "window.__bodyAi.state()")
                            if isinstance(post, dict) and post.get("inputPending") and not post.get("busy"):
                                self._send_trusted_enter(win)
                        except Exception:
                            pass
                        prev_sent = st.get("latest") or ""
                        now = time.time()
                        self.waiting[bid] = {
                            "base_count": res.get("baseCount", 0),
                            "last_text": prev_sent,
                            "last_sent": prev_sent,
                            "ticks": 0,
                            "nudge_count": 0,
                            "started_at": now,
                            "last_progress": now,
                        }
                    else:
                        self.ctrl.requeue_prompt(bid, prompt, img_b64)
                        if not self.visible.get(bid):
                            self.open_brain(bid)
                        self.ctrl.add_event("AI_WINDOW", f"Please sign into {prov_name} in the opened AI window (or switch to Chrome Bridge under AI App).")
                        time.sleep(3.0)
            except Exception as exc:
                self.ready_flags[bid] = False
                self.last_diag[bid] = str(exc)[:140]
                w = self.waiting.get(bid)
                if w and (time.time() - w.get("started_at", time.time())) > 90:
                    self.waiting.pop(bid, None)
                    with self.ctrl.lock:
                        self.ctrl.current_status = "Idle · Ready"
                    self.ctrl.set_mascot_state("clumsy", "curious", "timeout", reset_after=4.5)
                    self.ctrl.add_event("AI_WINDOW", f"{bid.upper()} stopped responding ({self.last_diag[bid]}). Re-open AI App or try again.")

    def _loop(self):
        # Backwards-compatible entry if anything invokes _loop directly in tests
        for bid in ("brain-1", "brain-2"):
            self._loop_brain_once_for_test(bid) if hasattr(self, "_loop_brain_once_for_test") else None
