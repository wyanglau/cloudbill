/* Providers page: connection status cards + manual ingest. */
"use strict";

const STATUS_LABELS = {
  ready: "Ready",
  needs_config: "Needs configuration",
};

async function loadProviders() {
  const container = document.getElementById("provider-cards");
  try {
    const providers = await fetchJSON("/api/providers");
    container.innerHTML = "";
    for (const p of providers) {
      container.appendChild(providerCard(p));
    }
  } catch (err) {
    container.innerHTML = `<p class="empty">${esc(err.message)}</p>`;
  }
}

function providerCard(p) {
  const card = document.createElement("article");
  card.className = "card";
  const ready = p.status === "ready";
  card.innerHTML = `
    <div class="card-head">
      <h3>${esc(p.name)}</h3>
      <span class="badge ${ready ? "badge-ok" : "badge-muted"}">
        ${esc(STATUS_LABELS[p.status] || p.status)}${p.mode === "demo" ? " · demo" : ""}
      </span>
    </div>
    <p class="help-text">${cardBlurb(p)}</p>
    <div class="card-actions">
      <button type="button" ${ready ? "" : "disabled"}>Ingest last 30 days</button>
      <span class="ingest-result" aria-live="polite"></span>
    </div>`;
  const button = card.querySelector("button");
  const result = card.querySelector(".ingest-result");
  button.addEventListener("click", async () => {
    button.disabled = true;
    result.textContent = "Ingesting…";
    try {
      const data = await fetchJSON(
        `/api/ingest/${encodeURIComponent(p.name)}?days=30`,
        {
          method: "POST",
        },
      );
      result.textContent = `${data.records_upserted} records, ${data.anomalies_detected} new anomalies.`;
    } catch (err) {
      result.textContent = err.message;
    } finally {
      button.disabled = false;
    }
  });
  return card;
}

function cardBlurb(p) {
  if (p.mode === "demo") {
    return "Serving deterministic synthetic data so every feature can be explored without credentials.";
  }
  if (p.name === "aws") {
    return "Live integration via Cost Explorer (read-only ce:GetCostAndUsage). Uses the standard AWS credential chain.";
  }
  if (p.name === "gcp") {
    return "Live integration via your BigQuery billing export. Set GCP_BILLING_TABLE (project.dataset.table); auth via Application Default Credentials.";
  }
  return "Live integration via the Cost Management Query API. Set AZURE_SUBSCRIPTION_ID plus service-principal credentials (Cost Management Reader role).";
}

loadProviders();
