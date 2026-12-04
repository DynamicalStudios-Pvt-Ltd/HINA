(() => {
  const POLL_MS = 1200;
  let waitingForResponse = false;
  let waitStartedAt = 0;
  let baselineCount = 0;
  let lastSentText = "";

  function isAuthUrl() {
    const u = (location.hostname + location.pathname).toLowerCase();
    return /accounts\.google\.|auth\.openai\.|login\.microsoftonline\.|appleid\.apple\.|\/auth\/|\/login|\/sign_?in|oauth/.test(u);
  }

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
    for (const cfg of Object.values(PROVIDERS)) {
      if (cfg.match(h)) return cfg;
    }
    return {
      name: h,
      inputs: ['div[contenteditable="true"]', "textarea", '[role="textbox"]'],
      sends: ['button[aria-label*="Send" i]', 'button[aria-label*="Submit" i]', 'button[type="submit"]', '[data-mat-icon-name="send"]', 'mat-icon[fonticon="send"]'],
      stops: ['button[aria-label*="Stop" i]'],
      responses: [".markdown", ".prose", '[data-message-author-role="assistant"]', '[class*="assistant"]', "article"]
    };
  }

  function queryFirst(selectors) {
    for (const sel of selectors) {
      const el = document.querySelector(sel);
      if (el) return el;
    }
    return null;
  }

  function findSendButton(provider) {
    for (const sel of provider.sends) {
      const els = document.querySelectorAll(sel);
      for (const el of els) {
        const btn = el.tagName === "BUTTON" ? el : (el.closest ? el.closest("button") : null);
        if (btn && !btn.disabled && btn.getAttribute("aria-disabled") !== "true") return btn;
      }
    }
    return null;
  }

  function isVisible(el) {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return (r.width > 0 && r.height > 0);
  }

  function isGenerating(provider) {
    for (const sel of provider.stops) {
      const els = document.querySelectorAll(sel);
      for (const el of els) { if (isVisible(el)) return true; }
    }
    const streams = document.querySelectorAll('[data-is-streaming="true"]');
    for (const el of streams) { if (isVisible(el)) return true; }
    return false;
  }

  function getResponseElements(provider) {
    for (const sel of provider.responses) {
      const els = document.querySelectorAll(sel);
      if (els.length > 0) return Array.from(els);
    }
    return [];
  }

  function getLatestResponseText(provider) {
    const els = getResponseElements(provider);
    if (els.length === 0) return "";
    return (els[els.length - 1].innerText || "").trim();
  }

  function setNativeInputValue(el, text) {
    if (el.tagName === "TEXTAREA" || el.tagName === "INPUT") {
      const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      const setter = Object.getOwnPropertyDescriptor(proto, "value").set;
      setter.call(el, text);
      el.dispatchEvent(new Event("input", { bubbles: true }));
    } else {
      el.focus();
      try {
        const sel = window.getSelection();
        const rng = document.createRange();
        rng.selectNodeContents(el);
        sel.removeAllRanges();
        sel.addRange(rng);
      } catch (_e) {}
      const inserted = document.execCommand("insertText", false, text);
      if (!inserted || !(el.innerText || el.textContent || "").trim()) {
        try {
          const dtText = new DataTransfer();
          dtText.setData("text/plain", text);
          el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dtText, bubbles: true, cancelable: true }));
        } catch (_e) {}
      }
      if (!(el.innerText || el.textContent || "").trim()) {
        el.textContent = text;
      }
      try {
        el.dispatchEvent(new InputEvent("input", { bubbles: true, cancelable: true, inputType: "insertText", data: text }));
        el.dispatchEvent(new Event("change", { bubbles: true }));
      } catch (_e) {}
    }
  }

  function attachBase64Png(box, imageB64) {
    try {
      const bin = atob(imageB64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const file = new File([bytes], "screen.png", { type: "image/png" });
      const dt = new DataTransfer();
      dt.items.add(file);
      box.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
      return true;
    } catch (err) {
      console.warn("[HINA] Failed to attach screenshot:", err);
      return false;
    }
  }

  function insertPromptAndSend(promptText, imageB64 = null) {
    const provider = getProvider();
    const box = queryFirst(provider.inputs);
    if (!box) {
      console.warn(`[HINA] Input box not found on ${provider.name}.`);
      return false;
    }

    baselineCount = getResponseElements(provider).length;
    box.focus();
    setNativeInputValue(box, promptText);

    const hadImage = imageB64 ? attachBase64Png(box, imageB64) : false;
    const delayMs = hadImage ? 1000 : 300;

    setTimeout(() => {
      const sendBtn = findSendButton(provider);
      if (sendBtn) {
        sendBtn.click();
      } else {
        box.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", bubbles: true }));
      }
      waitingForResponse = true;
      waitStartedAt = Date.now();
      watchForCompletion(provider);
    }, delayMs);

    return true;
  }

  function watchForCompletion(provider) {
    let lastText = "";
    let stableTicks = 0;

    const timer = setInterval(() => {
      if (!waitingForResponse) {
        clearInterval(timer);
        return;
      }

      if (waitingForResponse && Date.now() - waitStartedAt > 120000) {
        clearInterval(timer);
        waitingForResponse = false;
        return;
      }
      const els = getResponseElements(provider);
      const currentText = getLatestResponseText(provider);
      const hasNew = els.length > baselineCount || (currentText && currentText !== lastSentText);
      if (!hasNew) return;

      const stillGenerating = isGenerating(provider);
      if (!stillGenerating && currentText && currentText === lastText) {
        stableTicks += 1;
      } else {
        stableTicks = 0;
        lastText = currentText;
      }

      if (stableTicks >= 3) {
        clearInterval(timer);
        waitingForResponse = false;
        if (currentText && currentText !== lastSentText) {
          lastSentText = currentText;
          chrome.runtime.sendMessage(
            { type: "SEND_ACTION", text: currentText, provider: provider.name },
            (resp) => {
              if (!resp || !resp.ok) {
                console.warn(`[HINA] Action parse/send skipped on ${provider.name}:`, resp);
              }
            }
          );
        }
      }
    }, 500);
  }

  setInterval(() => {
    if (waitingForResponse) {
      if (Date.now() - waitStartedAt > 120000) waitingForResponse = false;
      else return;
    }
    const provider = getProvider();
    const ready = !isAuthUrl() && Boolean(queryFirst(provider.inputs));
    chrome.runtime.sendMessage({ type: "NEXT_PROMPT", provider: provider.name, ready }, (resp) => {
      if (chrome.runtime.lastError || !resp || !resp.ok) return;
      const prompt = resp.data && resp.data.prompt;
      const imageB64 = resp.data && resp.data.image_b64;
      if (prompt && ready) {
        insertPromptAndSend(prompt, imageB64 || null);
      }
    });
  }, POLL_MS);

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (msg.type === "MANUAL_SEND_LATEST") {
      const provider = getProvider();
      const text = getLatestResponseText(provider);
      if (!text) {
        sendResponse({ ok: false, error: `No ${provider.name} response found on page.` });
        return;
      }
      chrome.runtime.sendMessage({ type: "SEND_ACTION", text, provider: provider.name }, (resp) => {
        sendResponse(resp || { ok: false, error: "No response from background." });
      });
      return true;
    }
  });
})();
