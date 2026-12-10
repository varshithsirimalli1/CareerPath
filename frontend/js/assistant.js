import { apiRequest } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, setButtonLoading, showToast } from "./ui.js";

const DEFAULT_PROMPTS = [
  "Which programming language should I learn first?",
  "Should I learn DSA in my first year?",
  "What should I do during summer vacation?",
  "Which project should I build next?",
  "How should I prepare for internships?",
];

function appendMessage(role, text) {
  const box = document.getElementById("chat-messages");
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${role}`;
  bubble.textContent = text;
  box.appendChild(bubble);
  box.scrollTop = box.scrollHeight;
}

function renderSuggestions(items) {
  const bar = document.getElementById("followup-bar");
  const list = items?.length ? items : DEFAULT_PROMPTS;
  bar.innerHTML = list
    .map(
      (q) =>
        `<button type="button" class="choice-chip chat-suggest-btn" style="font-size:0.78rem; padding:0.32rem 0.7rem;">${escapeHtml(q)}</button>`
    )
    .join("");
  bar.querySelectorAll(".chat-suggest-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("chat-input").value = btn.textContent;
      document.getElementById("chat-form").dispatchEvent(new Event("submit"));
    });
  });
}

async function loadHistory() {
  const box = document.getElementById("chat-messages");
  box.innerHTML = "";
  const history = await apiRequest("/api/ai/chat/history?conversation_id=default");
  if (!history.length) {
    appendMessage(
      "assistant",
      "Hi! I'm your CareerPath AI Mentor. I have your B.Tech profile and active roadmap as context. Ask me any engineering or career question!"
    );
  } else {
    for (const msg of history) {
      appendMessage(msg.role, msg.message);
    }
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  renderSuggestions(DEFAULT_PROMPTS);
  const [ctx] = await Promise.all([
    initAppShell("assistant", { requireProfile: true }),
    loadHistory().catch((err) => {
      showToast(err.message || "Failed to load chat history.", "error");
    }),
  ]);
  if (!ctx) return;

  document.getElementById("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("chat-input");
    const sendBtn = document.getElementById("chat-send-btn");
    const msg = input.value.trim();
    if (msg.length < 2) return;

    appendMessage("user", msg);
    input.value = "";
    setButtonLoading(sendBtn, true, "Thinking...");

    try {
      const res = await apiRequest("/api/ai/chat", {
        method: "POST",
        body: { conversation_id: "default", message: msg },
      });
      appendMessage("assistant", res.reply);
      if (res.suggested_followups?.length) {
        renderSuggestions(res.suggested_followups);
      }
    } catch (err) {
      showToast(err.message || "Mentor could not reply right now.", "error");
    } finally {
      setButtonLoading(sendBtn, false);
    }
  });

  document.getElementById("clear-chat-btn").addEventListener("click", async () => {
    if (!window.confirm("Clear your conversation history?")) return;
    try {
      await apiRequest("/api/ai/chat/history?conversation_id=default", { method: "DELETE" });
      await loadHistory();
      renderSuggestions(DEFAULT_PROMPTS);
      showToast("Conversation cleared.", "success");
    } catch (err) {
      showToast(err.message || "Could not clear history.", "error");
    }
  });

  refreshIcons();
});
