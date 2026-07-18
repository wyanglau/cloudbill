/* Dashboard page: summary tiles, stacked daily-cost chart, recent anomalies. */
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
          callbacks: { label: (ctx) => ` ${ctx.dataset.label}: ${usd(ctx.parsed.y)}` },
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

async function loadAnomalies() {
  const tbody = document.querySelector("#anomalies-table tbody");
  try {
    const rows = await fetchJSON("/api/anomalies?days=30");
    tbody.innerHTML = "";
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty">No anomalies detected.</td></tr>`;
      return;
    }
    for (const a of rows.slice(0, 5)) {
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

loadSummary();
loadChart();
loadAnomalies();
