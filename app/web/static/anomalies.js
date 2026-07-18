/* Anomalies page: filterable list. */
"use strict";

async function loadAnomalies() {
  const days = document.getElementById("filter-days").value;
  const provider = document.getElementById("filter-provider").value;
  const tbody = document.querySelector("#anomalies-table tbody");
  tbody.innerHTML = `<tr><td colspan="6" class="empty">Loading…</td></tr>`;
  try {
    let rows = await fetchJSON(`/api/anomalies?days=${encodeURIComponent(days)}`);
    if (provider) rows = rows.filter((a) => a.provider === provider);
    tbody.innerHTML = "";
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="empty">No anomalies in this window.</td></tr>`;
      return;
    }
    for (const a of rows) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${esc(a.date)}</td><td>${esc(a.provider)}</td><td>${esc(a.service)}</td>
        <td class="num">${usd(a.previous_amount)}</td>
        <td class="num">${usd(a.current_amount)}</td>
        <td class="num spike">▲ +${a.pct_change.toFixed(1)}%</td>`;
      tbody.appendChild(tr);
    }
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" class="empty">${esc(err.message)}</td></tr>`;
  }
}

document.getElementById("filter-days").addEventListener("change", loadAnomalies);
document.getElementById("filter-provider").addEventListener("change", loadAnomalies);
loadAnomalies();
