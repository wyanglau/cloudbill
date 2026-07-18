/* Digest page: structured weekly digest + narrative. */
"use strict";

async function loadDigest() {
  const out = document.getElementById("digest-output");
  out.textContent = "Generating digest…";
  try {
    const d = await fetchJSON("/api/digest/weekly");
    document.getElementById("digest-total").textContent = usd(d.total_current);
    document.getElementById("digest-previous").textContent = usd(d.total_previous);
    document.getElementById("digest-change").textContent =
      d.pct_change === null ? "n/a" : `${d.pct_change >= 0 ? "+" : ""}${d.pct_change.toFixed(1)}%`;

    const drivers = document.querySelector("#drivers-table tbody");
    drivers.innerHTML = d.top_drivers.length
      ? ""
      : `<tr><td colspan="3" class="empty">No spend this week.</td></tr>`;
    for (const item of d.top_drivers) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${esc(item.provider)}</td><td>${esc(item.service)}</td>
        <td class="num">${usd(item.amount)}</td>`;
      drivers.appendChild(tr);
    }

    const changes = document.querySelector("#changes-table tbody");
    changes.innerHTML = d.biggest_changes.length
      ? ""
      : `<tr><td colspan="4" class="empty">No changes to report.</td></tr>`;
    for (const c of d.biggest_changes) {
      const pct = c.pct_change === null ? "new" : `${c.pct_change >= 0 ? "+" : ""}${c.pct_change.toFixed(1)}%`;
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${esc(c.provider)} / ${esc(c.service)}</td>
        <td class="num">${usd(c.previous)}</td><td class="num">${usd(c.current)}</td>
        <td class="num ${c.delta > 0 ? "spike" : ""}">${pct}</td>`;
      changes.appendChild(tr);
    }

    out.textContent = d.narrative || "No digest content.";
  } catch (err) {
    out.textContent = `Failed to generate digest: ${err.message}`;
  }
}

document.getElementById("digest-refresh").addEventListener("click", loadDigest);
loadDigest();
