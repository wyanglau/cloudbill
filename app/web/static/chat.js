/* Chat page: full-height Q&A against POST /chat. */
"use strict";

function appendMessage(text, cls) {
  const log = document.getElementById("chat-log");
  const div = document.createElement("div");
  div.className = `msg ${cls}`;
  div.textContent = text;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

async function ask(question) {
  const button = document.querySelector("#chat-form button");
  appendMessage(question, "user");
  button.disabled = true;
  try {
    const data = await fetchJSON("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    appendMessage(data.answer, "bot");
  } catch (err) {
    appendMessage(err.message, "bot error");
  } finally {
    button.disabled = false;
    document.getElementById("chat-input").focus();
  }
}

document.getElementById("chat-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const input = document.getElementById("chat-input");
  const question = input.value.trim();
  if (!question) return;
  input.value = "";
  ask(question);
});

document.getElementById("chat-suggestions").addEventListener("click", (event) => {
  const chip = event.target.closest(".chip");
  if (chip) ask(chip.textContent.trim());
});
