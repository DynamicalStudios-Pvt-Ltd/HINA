const statusEl = document.getElementById("status");
const msgEl = document.getElementById("msg");
const brainSelect = document.getElementById("brainSelect");

const AI_HOSTS = [
  "gemini.google.com",
  "chatgpt.com",
  "chat.openai.com",
  "claude.ai",
  "grok.com",
  "x.com",
  "deepseek.com",
  "perplexity.ai",
  "copilot.microsoft.com",
  "copilot.com",
  "chat.mistral.ai",
  "chat.qwen.ai",
  "poe.com",
  "meta.ai"
];

chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
  const activeTab = tabs[0];
  const tabKey = activeTab && activeTab.id ? String(activeTab.id) : null;

  chrome.storage.local.get(["brain_id", "tab_roles"], (res) => {
    const map = res.tab_roles || {};
    brainSelect.value = (tabKey && map[tabKey]) || res.brain_id || "brain-1";
  });

  brainSelect.addEventListener("change", () => {
    chrome.storage.local.get(["tab_roles"], (res) => {
      const map = res.tab_roles || {};
      if (tabKey) map[tabKey] = brainSelect.value;
      chrome.storage.local.set({ tab_roles: map, brain_id: brainSelect.value }, () => {
        msgEl.textContent = `Set this tab to ${brainSelect.value.toUpperCase()}.`;
      });
    });
  });

  chrome.runtime.sendMessage({ type: "GET_STATUS", tabId: activeTab ? activeTab.id : null }, (resp) => {
    if (resp && resp.ok) {
      statusEl.textContent = `HINA App: Connected (${resp.brainId.toUpperCase()})`;
      statusEl.classList.add("ok");
    } else {
      statusEl.textContent = "HINA App: Offline (launch HINA.exe or Launch_HINA.vbs)";
    }
  });
});

document.getElementById("sendLatest").addEventListener("click", () => {
  msgEl.textContent = "Sending...";
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    const tab = tabs[0];
    const url = (tab && tab.url) || "";
    if (!AI_HOSTS.some((h) => url.includes(h))) {
      msgEl.textContent = "Open Gemini, ChatGPT, Claude, Grok, DeepSeek, or Perplexity first.";
      return;
    }
    chrome.tabs.sendMessage(tab.id, { type: "MANUAL_SEND_LATEST" }, (resp) => {
      if (chrome.runtime.lastError) {
        msgEl.textContent = "Refresh the AI tab and try again.";
        return;
      }
      if (resp && resp.ok) {
        msgEl.textContent = `Sent tool: ${resp.data.received_tool}`;
      } else {
        msgEl.textContent = (resp && resp.error) || "No valid JSON found.";
      }
    });
  });
});
