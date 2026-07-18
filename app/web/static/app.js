/* Dashboard: loads data from the JSON API and renders the chart, tables, chat, digest. */
"use strict";

const DARK = window.matchMedia("(prefers-color-scheme: dark)").matches;
/* Validated categorical palette, fixed slot order (never cycled); >7 series fold into "Other". */
const SERIES = DARK
  ? ["#3987e5", "#008300", "#d55181", "#c98500", "#199e70", "#d95926", "#9085e9", "#e66767"]
  : ["#2a78d6", "#008300", "#e87ba4", "#eda100", "#1baf7a", "#eb6834", "#4a3aa7", "#e34948"];
const OTHER_COLOR = "#898781";
const SURFACE = DARK ? "#1a1a19" : "#fcfcfb";
const GRID = DARK ? "#2c2c2a" : "#e1e0d9";
const INK_MUTED = "#898781";
const MAX_SERIES = 7;

const usd = (n) =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 2 });

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  let body = null;
  try {
    body = await res.json();
  } catch {
    throw new Error(`Unexpected response from ${url} (HTTP ${res.status})`);
  }
  if (!res.ok || !body.success) {
    throw new Error(body && body.error ? body.error : `Request failed (HTTP ${res.status})`);
  }
  return body.data;
}

/* ---------- summary tiles ---------- */
async function loadSummary() {
  try {
    const s = await fetchJSON("/api/costs/summary?days=30");
    document.getElementById("tile-total").textContent = usd(s.total);
    document.getElementById("tile-providers").textContent = s.by_provider.length
      ? s.by_provider.map((p) => `${p.provider} ${usd(p.total)}`).join(" · ")
      : "no data yet";
    document.getElementById("tile-anomalies").textContent = String(s.anomaly_count);
    renderServicesTable(s.top_services);
  } catch (err) {
    console.error(err);
  }
}

function renderServicesTable(services) {
  const tbody = document.querySelector("#services-table tbody");
  tbody.innerHTML = "";
  for (const s of services) {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${esc(s.provider)}</td><td>${esc(s.service)}</td>
      <td class="num">${usd(s.total)}</td>`;
    tbody.appendChild(tr);
  }
}

/* ---------- stacked daily cost chart ---------- */
async function loadChart() {
  let rows;
  try {
    rows = await fetchJSON("/api/costs/daily?days=30");
  } catch (err) {
    console.error(err);
    return;
  }
  if (!rows.length) return;

  const dates = [...new Set(rows.map((r) => r.date))].sort();
  const totals = new Map();
  for (const r of rows) {
    const key = `${r.provider} / ${r.service}`;
    totals.set(key, (totals.get(key) || 0) + r.amount);
  }
  /* Top-N by total spend keep their fixed slot; the tail folds into "Other". */
  const ranked = [...totals.entries()].sort((a, b) => b[1] - a[1]).map(([k]) => k);
  const kept = ranked.slice(0, MAX_SERIES);
  const byKey = new Map(kept.map((k) => [k, new Array(dates.length).fill(0)]));
  const other = new Array(dates.length).fill(0);
  const dateIndex = new Map(dates.map((d, i) => [d, i]));
  for (const r of rows) {
    const key = `${r.provider} / ${r.service}`;
    const i = dateIndex.get(r.date);
    if (byKey.has(key)) byKey.get(key)[i] += r.amount;
    else other[i] += r.amount;
  }

  const datasets = kept.map((key, i) => ({
    label: key,
    data: byKey.get(key),
    backgroundColor: SERIES[i],
    borderColor: SURFACE, /* 1px surface gap between stacked segments */
    borderWidth: 1,
    maxBarThickness: 26,
  }));
  if (ranked.length > MAX_SERIES) {
    datasets.push({
      label: "Other",
      data: other,
      backgroundColor: OTHER_COLOR,
      borderColor: SURFACE,
      borderWidth: 1,
      maxBarThickness: 26,
    });
  }

  new Chart(document.getElementById("cost-chart"), {
    type: "bar",
    data: { labels: dates, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: INK_MUTED, boxWidth: 10, boxHeight: 10, font: { size: 11 } },
        },
        tooltip: {
          callbacks: {
            label: (ctx) => ` ${ctx.dataset.label}: ${usd(ctx.parsed.y)}`,
          },
        },
      },
      scales: {
        x: {
          stacked: true,
          grid: { display: false },
          ticks: { color: INK_MUTED, maxTicksLimit: 10, font: { size: 11 } },
        },
        y: {
          stacked: true,
          grid: { color: GRID },
          border: { display: false },
          ticks: { color: INK_MUTED, font: { size: 11 }, callback: (v) => usd(v) },
        },
      },
    },
  });
}

/* ---------- anomalies table ---------- */
async function loadAnomalies() {
  const tbody = document.querySelector("#anomalies-table tbody");
  try {
    const rows = await fetchJSON("/api/anomalies?days=30");
    tbody.innerHTML = "";
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty">No anomalies detected.</td></tr>`;
      return;
    }
    for (const a of rows) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${esc(a.date)}</td><td>${esc(a.provider)} / ${esc(a.service)}</td>
        <td class="num">${usd(a.previous_amount)}</td>
        <td class="num">${usd(a.current_amount)}</td>
        <td class="num spike">▲ +${a.pct_change.toFixed(1)}%</td>`;
      tbody.appendChild(tr);
    }
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" class="empty">${esc(err.message)}</td></tr>`;
  }
}

/* ---------- chat ---------- */
function appendMessage(text, cls) {
  const log = document.getElementById("chat-log");
  const div = document.createElement("div");
  div.className = `msg ${cls}`;
  div.textContent = text;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

document.getElementById("chat-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = document.getElementById("chat-input");
  const button = event.target.querySelector("button");
  const question = input.value.trim();
  if (!question) return;
  appendMessage(question, "user");
  input.value = "";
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
    input.focus();
  }
});

/* ---------- weekly digest ---------- */
document.getElementById("digest-btn").addEventListener("click", async (event) => {
  const button = event.target;
  const out = document.getElementById("digest-output");
  button.disabled = true;
  out.hidden = false;
  out.textContent = "Generating digest…";
  try {
    const d = await fetchJSON("/api/digest/weekly");
    out.textContent = d.narrative || "No digest content.";
  } catch (err) {
    out.textContent = `Failed to generate digest: ${err.message}`;
  } finally {
    button.disabled = false;
  }
});

function esc(value) {
  const div = document.createElement("div");
  div.textContent = String(value);
  return div.innerHTML;
}

loadSummary();
loadChart();
loadAnomalies();
