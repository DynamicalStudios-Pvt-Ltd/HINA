const BODY_URL = "http://127.0.0.1:8765";

async function getBrainId(tabId = null) {
  const res = await chrome.storage.local.get(["brain_id", "tab_roles"]);
  const map = res.tab_roles || {};
  if (tabId !== null && tabId !== undefined && map[String(tabId)]) {
    return map[String(tabId)];
  }
  return res.brain_id || "brain-1";
}

async function fetchJson(path, options = {}) {
  const res = await fetch(`${BODY_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {})
    }
  });
  return res.json();
}

async function runBrowserTask(task) {
  const action = task.action;
  try {
    if (action === "list_tabs") {
      const tabs = await chrome.tabs.query({});
      return {
        ok: true,
        result: tabs.map((t) => `[${t.id}] ${t.active ? "* " : ""}${t.title} (${t.url})`).join("\n")
      };
    }

    if (action === "open_tab") {
      const tab = await chrome.tabs.create({ url: task.url || "https://www.google.com" });
      return { ok: true, result: `Opened tab [${tab.id}]: ${task.url}` };
    }

    if (action === "switch_tab") {
      const q = (task.query || "").toLowerCase();
      const tabs = await chrome.tabs.query({});
      const match = tabs.find(
        (t) => (t.title || "").toLowerCase().includes(q) || (t.url || "").toLowerCase().includes(q)
      );
      if (!match) return { ok: false, result: `No tab matching '${task.query}'.` };
      await chrome.tabs.update(match.id, { active: true });
      await chrome.windows.update(match.windowId, { focused: true });
      return { ok: true, result: `Switched to tab: ${match.title}` };
    }

    const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    if (!tab || !tab.id) return { ok: false, result: "No active tab found." };
    if (!tab.url || tab.url.startsWith("chrome://") || tab.url.startsWith("edge://")) {
      return { ok: false, result: `Cannot access restricted browser page: ${tab.url}` };
    }

    if (action === "read_active_tab") {
      const [{ result }] = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        func: () => ({
          title: document.title,
          url: location.href,
          text: (document.body.innerText || "").slice(0, 4000)
        })
      });
      return { ok: true, result: `Title: ${result.title}\nURL: ${result.url}\n\n${result.text}` };
    }

    if (action === "tab_dom_links") {
      const [{ result }] = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        func: () => {
          const els = Array.from(document.querySelectorAll("a, button, input, textarea, select, [role='button']"));
          const out = [];
          let idx = 1;
          for (const el of els) {
            if (idx > 45) break;
            const rect = el.getBoundingClientRect();
            if (rect.width < 5 || rect.height < 5) continue;
            el.setAttribute("data-body-dom-id", String(idx));
            const label = (el.innerText || el.getAttribute("aria-label") || el.getAttribute("placeholder") || el.value || el.name || "").replace(/\s+/g, " ").trim().slice(0, 50);
            out.push(`[${idx}] <${el.tagName.toLowerCase()}> ${label}`);
            idx += 1;
          }
          return out.join("\n") || "(no visible interactive DOM elements)";
        }
      });
      return { ok: true, result };
    }

    if (action === "tab_dom_click") {
      const [{ result }] = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        args: [task.element_id || null, task.selector || "", task.query || ""],
        func: (eid, selector, query) => {
          let el = null;
          let usedFallback = false;
          if (eid) el = document.querySelector(`[data-body-dom-id="${eid}"]`);
          if (!el && selector) el = document.querySelector(selector);
          if (!el && query) {
            const q = query.toLowerCase();
            el = Array.from(document.querySelectorAll("a, button, [role='button'], input[type='submit']")).find(
              (c) => (c.innerText || c.getAttribute("aria-label") || c.value || "").toLowerCase().includes(q)
            );
            if (el && selector) usedFallback = true;
          }
          if (!el) return { ok: false, text: "Element not found in active tab." };
          el.scrollIntoView({ block: "center" });
          el.click();
          const healedSel = el.id ? `#${el.id}` : (el.getAttribute("aria-label") ? `${el.tagName.toLowerCase()}[aria-label="${el.getAttribute("aria-label")}"]` : "");
          return {
            ok: true,
            healed: usedFallback && Boolean(healedSel),
            host: location.hostname,
            label: (query || el.innerText || el.tagName).slice(0, 50),
            selector: healedSel,
            text: `Clicked DOM element${usedFallback ? " (self-healed)" : ""}: ${(el.innerText || el.tagName).slice(0, 50)}`
          };
        }
      });
      if (result && result.healed) {
        fetchJson("/extension/heal_selector", {
          method: "POST",
          body: JSON.stringify({ scope: "chrome_dom", app_key: result.host, label: result.label, css_selector: result.selector })
        }).catch(() => {});
      }
      return { ok: Boolean(result && result.ok), result: (result && result.text) || "No DOM result" };
    }

    if (action === "tab_dom_type") {
      const [{ result }] = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        args: [task.element_id || null, task.selector || "", task.text || "", Boolean(task.press_enter)],
        func: (eid, selector, text, pressEnter) => {
          let el = null;
          if (eid) el = document.querySelector(`[data-body-dom-id="${eid}"]`);
          if (!el && selector) el = document.querySelector(selector);
          if (!el) el = document.querySelector("input:not([type='hidden']), textarea");
          if (!el) return "Input element not found in active tab.";
          el.focus();
          el.value = text;
          el.dispatchEvent(new Event("input", { bubbles: true }));
          el.dispatchEvent(new Event("change", { bubbles: true }));
          if (pressEnter) {
            el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", bubbles: true }));
            if (el.form) el.form.requestSubmit ? el.form.requestSubmit() : el.form.submit();
          }
          return `Filled input (${text.length} chars) in active tab.`;
        }
      });
      return { ok: true, result };
    }

    if (action === "tab_dom_scroll") {
      const amt = Number(task.amount || 500);
      await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        args: [amt],
        func: (y) => window.scrollBy(0, y)
      });
      return { ok: true, result: `Scrolled active tab by ${amt}px.` };
    }

    return { ok: false, result: `Unknown browser task: ${action}` };
  } catch (err) {
    return { ok: false, result: `Browser task error: ${err.message}` };
  }
}

setInterval(async () => {
  try {
    const brainId = await getBrainId();
    if (brainId !== "brain-1") return;
    const data = await fetchJson("/extension/browser_task");
    if (data && data.task) {
      const out = await runBrowserTask(data.task);
      await fetchJson("/extension/browser_result", {
        method: "POST",
        body: JSON.stringify(out)
      });
    }
  } catch (_e) {}
}, 1500);

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  const senderTabId = (sender && sender.tab && sender.tab.id) ?? msg.tabId ?? null;
  if (msg.type === "GET_STATUS") {
    getBrainId(senderTabId).then((brainId) => {
      fetchJson(`/status?brain_id=${encodeURIComponent(brainId)}`)
        .then((data) => sendResponse({ ok: true, data, brainId }))
        .catch((err) => sendResponse({ ok: false, error: err.message, brainId }));
    });
    return true;
  }

  if (msg.type === "NEXT_PROMPT") {
    getBrainId(senderTabId).then((brainId) => {
      const prov = encodeURIComponent(msg.provider || "WebAI");
      const ready = msg.ready === false ? 0 : 1;
      fetchJson(`/extension/next_prompt?brain_id=${encodeURIComponent(brainId)}&provider=${prov}&ready=${ready}`)
        .then((data) => sendResponse({ ok: true, data, brainId }))
        .catch((err) => sendResponse({ ok: false, error: err.message }));
    });
    return true;
  }

  if (msg.type === "SEND_ACTION") {
    getBrainId(senderTabId).then((brainId) => {
      fetchJson("/extension/action", {
        method: "POST",
        body: JSON.stringify({ text: msg.text, brain_id: brainId, provider: msg.provider || "WebAI" })
      })
        .then((data) => sendResponse({ ok: true, data }))
        .catch((err) => sendResponse({ ok: false, error: err.message }));
    });
    return true;
  }
});
