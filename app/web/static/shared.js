/* Shared helpers + app-shell behavior (demo banner, badges). Loaded on every page. */
"use strict";

const usd = (n) =>
  n.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
  });

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  let body = null;
  try {
    body = await res.json();
  } catch {
    throw new Error(`Unexpected response from ${url} (HTTP ${res.status})`);
  }
  if (!res.ok || !body.success) {
    throw new Error(
      body && body.error ? body.error : `Request failed (HTTP ${res.status})`,
    );
  }
  return body.data;
}

function esc(value) {
  const div = document.createElement("div");
  div.textContent = String(value);
  return div.innerHTML;
}

async function initShell() {
  const badge = document.getElementById("demo-badge");
  if (!badge) return; // pages without the app shell (landing) skip this
  try {
    const meta = await fetchJSON("/api/meta");
    if (meta.demo_mode) {
      badge.hidden = false;
      const banner = document.getElementById("demo-banner");
      banner.hidden = false;
      const resetBtn = document.getElementById("demo-reset-btn");
      resetBtn.addEventListener("click", async () => {
        resetBtn.disabled = true;
        resetBtn.textContent = "Resetting…";
        try {
          await fetchJSON("/api/demo/reset", { method: "POST" });
          window.location.reload();
        } catch (err) {
          resetBtn.textContent = "Reset failed";
          console.error(err);
        }
      });
    }
    if (!meta.ai_enabled) {
      document.getElementById("ai-badge").hidden = false;
    }
  } catch (err) {
    console.error("meta load failed", err);
  }
}

initShell();
