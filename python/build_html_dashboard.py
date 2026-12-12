"""
Builds a self-contained, zero-dependency interactive HTML dashboard preview
(dashboard_preview/index.html) embedded with exact processed dataset telemetry.
Works directly via file:// in any browser without CORS or external CDNs.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Credit Card Transaction & Fraud Pattern Analysis — Power BI Preview</title>
<style>
  :root {
    --bg: #f1f5f9;
    --surface: #ffffff;
    --border: #e2e8f0;
    --ink: #0f172a;
    --muted: #475569;
    --navy: #1e293b;
    --teal: #0f766e;
    --blue: #0284c7;
    --rose: #e11d48;
    --amber: #d97706;
    --emerald: #059669;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.45;
  }
  header {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #ffffff;
    padding: 16px 24px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.2);
  }
  header h1 { font-size: 1.25rem; font-weight: 700; letter-spacing: -0.01em; }
  header p { font-size: 0.82rem; color: #cbd5e1; margin-top: 2px; }
  .tabs { display: flex; gap: 8px; flex-wrap: wrap; }
  .tab-btn {
    background: rgba(255,255,255,0.12);
    border: 1px solid rgba(255,255,255,0.22);
    color: #ffffff;
    padding: 7px 14px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 0.85rem;
    font-weight: 600;
    transition: background 0.15s;
  }
  .tab-btn.active { background: #ffffff; color: #0f172a; }
  main { max-width: 1440px; margin: 18px auto; padding: 0 18px 36px; }
  .slicers {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.04);
  }
  .slicer label {
    display: block;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted);
    margin-bottom: 4px;
  }
  .slicer select, .slicer input {
    width: 100%;
    padding: 6px 8px;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    font-size: 0.85rem;
    background: #f8fafc;
    color: var(--ink);
  }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }
  .kpi-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 4px solid var(--blue);
    border-radius: 10px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.04);
  }
  .kpi-card.rose { border-left-color: var(--rose); }
  .kpi-card.amber { border-left-color: var(--amber); }
  .kpi-card.emerald { border-left-color: var(--emerald); }
  .kpi-card.teal { border-left-color: var(--teal); }
  .kpi-title { font-size: 0.75rem; font-weight: 700; text-transform: uppercase; color: var(--muted); }
  .kpi-value { font-size: 1.55rem; font-weight: 800; margin: 4px 0 2px; color: var(--ink); }
  .kpi-sub { font-size: 0.76rem; color: var(--muted); }
  .chart-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
    gap: 16px;
    margin-bottom: 16px;
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.04);
  }
  .card h2 {
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--navy);
    margin-bottom: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
  }
  .badge-TP { background: #dcfce7; color: #166534; }
  .badge-FP { background: #fef3c7; color: #92400e; }
  .badge-FN { background: #ffe4e6; color: #9f1239; }
  .badge-info { background: #e0f2fe; color: #075985; }
  table { width: 100%; border-collapse: collapse; font-size: 0.83rem; }
  th, td { padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }
  th {
    background: #f8fafc;
    color: var(--muted);
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    position: sticky;
    top: 0;
  }
  tr:hover td { background: #f8fafc; }
  .table-wrap { max-height: 460px; overflow: auto; border: 1px solid var(--border); border-radius: 8px; }
  .clickable-row { cursor: pointer; }
  .pagination {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 10px;
    font-size: 0.82rem;
    color: var(--muted);
  }
  .btn {
    background: var(--navy);
    color: #fff;
    border: none;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 0.8rem;
    cursor: pointer;
  }
  .btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .hidden { display: none; }
  .modal-backdrop {
    position: fixed; inset: 0; background: rgba(15, 23, 42, 0.55);
    display: flex; align-items: center; justify-content: center; z-index: 50;
  }
  .modal-backdrop.hidden { display: none; }
  .modal {
    background: #ffffff; width: min(680px, 94vw); border-radius: 12px;
    padding: 20px; box-shadow: 0 20px 50px rgba(0,0,0,0.25);
  }
  .modal-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 14px 0; font-size: 0.86rem; }
  .modal-item { background: #f8fafc; padding: 8px 10px; border-radius: 6px; border: 1px solid var(--border); }
  .modal-item span { display: block; font-size: 0.72rem; color: var(--muted); text-transform: uppercase; }
  svg text { font-family: "Segoe UI", sans-serif; }
  .export-bar {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 16px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 16px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.04);
  }
  .export-bar-title { font-size: 0.82rem; font-weight: 700; color: var(--navy); }
  .export-actions { display: flex; flex-wrap: wrap; gap: 8px; }
  .btn-export {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #0f172a;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 7px 12px;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    text-decoration: none;
  }
  .btn-export.pdf { background: #e11d48; }
  .btn-export.teal { background: #0f766e; }
  .btn-export.blue { background: #0284c7; }
  .btn-export.amber { background: #d97706; }
  .btn-export.slate { background: #475569; }
  .btn-export:hover { opacity: 0.92; }
  .upload-bar {
    background: #ffffff;
    border: 1px dashed #94a3b8;
    border-radius: 10px;
    padding: 10px 16px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 16px;
  }
  .upload-status { font-size: 0.82rem; color: #334155; }
  .print-banner { display: none; margin-bottom: 12px; padding: 10px 14px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 0.82rem; color: #334155; }
  @media print {
    @page { size: landscape; margin: 10mm; }
    body { background: #ffffff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    header { box-shadow: none; padding: 10px 16px; }
    .tabs, .slicers, .export-bar, .upload-bar, .pagination, #searchBox, .modal-backdrop { display: none !important; }
    .print-banner { display: block !important; }
    #tab-overview, #tab-flagged, #tab-dq { display: block !important; }
    .card { break-inside: avoid; page-break-inside: avoid; margin-bottom: 12px; box-shadow: none; }
    .table-wrap { max-height: none !important; overflow: visible !important; }
  }
</style>
</head>
<body>
<header>
  <div>
    <h1>Credit Card Transaction &amp; Fraud Pattern Analysis</h1>
    <p>Interactive Power BI Model Preview &bull; Python Outlier &amp; Rule Engine + Oracle SQL Window Functions</p>
  </div>
  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('overview', this)">1. Executive Overview</button>
    <button class="tab-btn" onclick="switchTab('flagged', this)">2. Flagged Transaction View</button>
    <button class="tab-btn" onclick="switchTab('dq', this)">3. Rule Matrix &amp; Data Quality</button>
  </div>
</header>

<main>
  <section class="slicers">
    <div class="slicer">
      <label for="fChannel">Channel</label>
      <select id="fChannel" onchange="applyFilters()"><option value="ALL">All Channels</option></select>
    </div>
    <div class="slicer">
      <label for="fTier">Card Tier</label>
      <select id="fTier" onchange="applyFilters()"><option value="ALL">All Tiers</option></select>
    </div>
    <div class="slicer">
      <label for="fCategory">Merchant Category</label>
      <select id="fCategory" onchange="applyFilters()"><option value="ALL">All Categories</option></select>
    </div>
    <div class="slicer">
      <label for="fRule">Rule Triggered</label>
      <select id="fRule" onchange="applyFilters()">
        <option value="ALL">Any Rule / All</option>
        <option value="R1">R1: High-Amount Outlier</option>
        <option value="R2">R2: Cross-Midnight Velocity</option>
        <option value="R3">R3: Geo-Velocity Jump</option>
        <option value="R4">R4: Midnight High-Value CNP</option>
        <option value="R5">R5: Card Testing Sequence</option>
        <option value="MULTI">Multi-Rule (&gt;=2 Rules)</option>
      </select>
    </div>
    <div class="slicer">
      <label for="fMidnight">Time Window</label>
      <select id="fMidnight" onchange="applyFilters()">
        <option value="ALL">All 24 Hours</option>
        <option value="1">Midnight Edge (23:30–00:30)</option>
        <option value="0">Non-Midnight Hours</option>
      </select>
    </div>
    <div class="slicer">
      <label for="fOutcome">Outcome Filter (Table)</label>
      <select id="fOutcome" onchange="applyFilters()">
        <option value="ALL">All Flagged &amp; Fraud</option>
        <option value="TP">TP — True Positives</option>
        <option value="FP">FP — False Positives</option>
        <option value="FN">FN — Missed Fraud</option>
      </select>
    </div>
  </section>

  <section class="upload-bar" id="uploadBar">
    <div>
      <div class="export-bar-title">Upload Custom Dataset Manually (Client-Side Cleaning, Dedup &amp; R1–R5 Scoring)</div>
      <div class="upload-status" id="uploadStatus">Active Dataset: <strong>Built-in Banking Dataset (50,038 clean txns)</strong> &bull; Upload any CSV with <code>card_id</code>, <code>amount</code>, <code>txn_timestamp</code> (optional: <code>transaction_id</code>, <code>merchant_id</code>, <code>channel</code>, <code>merchant_category</code>, <code>is_fraud</code>).</div>
    </div>
    <div class="export-actions">
      <input type="file" id="csvUploadInput" accept=".csv,text/csv" class="hidden" onchange="handleCSVUpload(this.files[0])" />
      <button class="btn-export amber" onclick="document.getElementById('csvUploadInput').click()">Upload CSV Dataset</button>
      <button class="btn-export slate" onclick="downloadSampleTemplate()">Download CSV Template</button>
      <button class="btn-export hidden" id="resetDatasetBtn" onclick="resetToDefaultDataset()">Reset to Built-in Dataset</button>
    </div>
  </section>

  <section class="export-bar">
    <div class="export-bar-title">Export Power BI Data, Graphs &amp; Reports</div>
    <div class="export-actions">
      <button class="btn-export pdf" onclick="exportDashboardPDF()">Export Filtered Dashboard &amp; Graphs (PDF)</button>
      <a class="btn-export blue" href="../reports/Credit_Card_Fraud_Executive_Report.pdf" download="Credit_Card_Fraud_Executive_Report.pdf" target="_blank">Download Executive Report (PDF)</a>
      <button class="btn-export teal" onclick="exportFilteredCSV()">Export Filtered Data (CSV)</button>
      <button class="btn-export" onclick="exportRulesCSV()">Export Rule Matrix (CSV)</button>
      <button class="btn-export" onclick="exportSummaryJSON()">Export Slice Telemetry (JSON)</button>
    </div>
  </section>

  <div class="print-banner" id="printBanner"></div>

  <section class="kpi-grid" id="kpiGrid"></section>

  <!-- TAB 1: OVERVIEW -->
  <div id="tab-overview">
    <div class="chart-grid">
      <div class="card">
        <h2>Rule Precision vs. Recall (%) <span class="badge badge-info">Global Rule Benchmark</span></h2>
        <div id="chartRulePR"></div>
      </div>
      <div class="card">
        <h2>Hourly Fraud Rate (%) &amp; Midnight Risk Surge <span class="badge badge-FN">23:00–04:00 Peak</span></h2>
        <div id="chartHourly"></div>
      </div>
      <div class="card">
        <h2>Filtered Flagged vs. Labelled Fraud by Category <span class="badge badge-info">Interactive Slice</span></h2>
        <div id="chartCategory"></div>
      </div>
      <div class="card">
        <h2>Filtered Flagged Outcomes (TP / FP / FN) <span class="badge badge-info">Confusion Breakdown</span></h2>
        <div id="chartOutcome"></div>
      </div>
    </div>
  </div>

  <!-- TAB 2: FLAGGED TRANSACTION VIEW -->
  <div id="tab-flagged" class="hidden">
    <div class="card">
      <h2>
        Flagged &amp; Labelled-Fraud Investigation Grid
        <input id="searchBox" type="text" placeholder="Search TXN ID, Card ID, City, Rule..." oninput="applyFilters()" style="width:280px;padding:5px 9px;border:1px solid #cbd5e1;border-radius:6px;font-size:0.82rem;font-weight:400;" />
      </h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Transaction ID</th>
              <th>Card ID</th>
              <th>Timestamp</th>
              <th>Category</th>
              <th>Channel</th>
              <th>Amount</th>
              <th>10m Vel</th>
              <th>Geo km</th>
              <th>Risk</th>
              <th>Triggered Rules</th>
              <th>Outcome</th>
            </tr>
          </thead>
          <tbody id="flaggedTableBody"></tbody>
        </table>
      </div>
      <div class="pagination">
        <span id="pageInfo"></span>
        <div>
          <button class="btn" id="prevBtn" onclick="changePage(-1)">Prev</button>
          <button class="btn" id="nextBtn" onclick="changePage(1)">Next</button>
        </div>
      </div>
    </div>
  </div>

  <!-- TAB 3: RULE MATRIX & DATA QUALITY -->
  <div id="tab-dq" class="hidden">
    <div class="chart-grid">
      <div class="card">
        <h2>Fraud Rule Precision, Recall &amp; Prevented Loss</h2>
        <div class="table-wrap" style="max-height:none;">
          <table>
            <thead>
              <tr>
                <th>Rule</th>
                <th>Description</th>
                <th>Flagged</th>
                <th>Labelled</th>
                <th>TP</th>
                <th>FP</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1</th>
                <th>Prevented ($)</th>
              </tr>
            </thead>
            <tbody id="ruleMatrixBody"></tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <h2>Data Quality &amp; Cleaning Audit Funnel</h2>
        <div class="table-wrap" style="max-height:none;">
          <table>
            <thead><tr><th>Audit Check</th><th>Count / Value</th></tr></thead>
            <tbody id="dqBody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</main>

<div id="txnModal" class="modal-backdrop hidden" onclick="if(event.target===this) closeModal()">
  <div class="modal">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <h3 id="modalTitle" style="font-size:1.05rem;">Transaction Drill-Down</h3>
      <button class="btn" onclick="closeModal()">Close</button>
    </div>
    <div class="modal-grid" id="modalBody"></div>
  </div>
</div>

<script id="fraud-data" type="application/json">__EMBEDDED_JSON__</script>
<script>
const DEFAULT_DATA = JSON.parse(document.getElementById("fraud-data").textContent);
let DATA = DEFAULT_DATA;
let filteredRows = [];
let currentPage = 1;
const PAGE_SIZE = 25;

function initSlicers() {
  populateSlicerOptions();
  renderStaticTables();
  renderRulePRChart();
  renderHourlyChart();
  applyFilters();
}

function populateSlicerOptions() {
  const channels = [...new Set(DATA.slice_cube.map(d => d.channel))].sort();
  const tiers = [...new Set(DATA.slice_cube.map(d => d.card_tier))].sort();
  const cats = [...new Set(DATA.slice_cube.map(d => d.merchant_category))].sort();
  fillSelect("fChannel", channels, "All Channels");
  fillSelect("fTier", tiers, "All Tiers");
  fillSelect("fCategory", cats, "All Categories");
}

function fillSelect(id, items, defaultLabel) {
  const sel = document.getElementById(id);
  sel.innerHTML = `<option value="ALL">${defaultLabel}</option>`;
  items.forEach(v => {
    const o = document.createElement("option");
    o.value = v; o.textContent = v;
    sel.appendChild(o);
  });
}

function switchTab(name, btn) {
  ["overview", "flagged", "dq"].forEach(t => {
    document.getElementById("tab-" + t).classList.toggle("hidden", t !== name);
  });
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
}

function ruleMatches(row, ruleFilter) {
  if (ruleFilter === "ALL") return true;
  if (ruleFilter === "MULTI") return row.rules_triggered_count >= 2;
  return (row.triggered_rules_label || "").includes(ruleFilter + "_");
}

function applyFilters() {
  const ch = document.getElementById("fChannel").value;
  const tr = document.getElementById("fTier").value;
  const ct = document.getElementById("fCategory").value;
  const rl = document.getElementById("fRule").value;
  const md = document.getElementById("fMidnight").value;
  const oc = document.getElementById("fOutcome").value;
  const q = (document.getElementById("searchBox").value || "").trim().toLowerCase();

  // Compute slice universe totals from slice_cube
  let totalTxns = 0, totalVol = 0;
  DATA.slice_cube.forEach(s => {
    if ((ch === "ALL" || s.channel === ch) &&
        (tr === "ALL" || s.card_tier === tr) &&
        (ct === "ALL" || s.merchant_category === ct) &&
        (md === "ALL" || String(s.is_midnight_edge_window) === md)) {
      totalTxns += s.total_txns;
      totalVol += s.total_amount;
    }
  });

  const baseSlice = DATA.flagged_and_fraud_rows.filter(r =>
    (ch === "ALL" || r.channel === ch) &&
    (tr === "ALL" || r.card_tier === tr) &&
    (ct === "ALL" || r.merchant_category === ct) &&
    (md === "ALL" || String(r.is_midnight_edge_window) === md)
  );

  // Metrics calculated over baseSlice with selected Rule
  let flagged = 0, labelledFraud = 0, tp = 0, fp = 0, fn = 0, preventedAmt = 0;
  baseSlice.forEach(r => {
    const isFraud = r.is_fraud === 1;
    const isFlag = rl === "ALL" ? r.is_flagged_any_rule === 1 : ruleMatches(r, rl);
    if (isFraud) labelledFraud++;
    if (isFlag) flagged++;
    if (isFlag && isFraud) { tp++; preventedAmt += r.amount; }
    else if (isFlag && !isFraud) fp++;
    else if (!isFlag && isFraud) fn++;
  });

  const prec = flagged > 0 ? (tp / flagged) * 100 : 0;
  const rec = labelledFraud > 0 ? (tp / labelledFraud) * 100 : 0;
  const fraudRate = totalTxns > 0 ? (labelledFraud / totalTxns) * 100 : 0;

  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi-card"><div class="kpi-title">Total Transactions</div><div class="kpi-value">${totalTxns.toLocaleString("en-US")}</div><div class="kpi-sub">$${Math.round(totalVol).toLocaleString("en-US")} total volume</div></div>
    <div class="kpi-card rose"><div class="kpi-title">Labelled Fraud</div><div class="kpi-value">${labelledFraud.toLocaleString("en-US")}</div><div class="kpi-sub">${fraudRate.toFixed(2)}% fraud incidence</div></div>
    <div class="kpi-card amber"><div class="kpi-title">Flagged Alerts</div><div class="kpi-value">${flagged.toLocaleString("en-US")}</div><div class="kpi-sub">${tp.toLocaleString("en-US")} TP &bull; ${fp.toLocaleString("en-US")} FP</div></div>
    <div class="kpi-card"><div class="kpi-title">Precision</div><div class="kpi-value">${prec.toFixed(1)}%</div><div class="kpi-sub">True positives / Flagged</div></div>
    <div class="kpi-card teal"><div class="kpi-title">Recall</div><div class="kpi-value">${rec.toFixed(1)}%</div><div class="kpi-sub">${fn.toLocaleString("en-US")} missed fraud (FN)</div></div>
    <div class="kpi-card emerald"><div class="kpi-title">Prevented Loss</div><div class="kpi-value">$${Math.round(preventedAmt).toLocaleString("en-US")}</div><div class="kpi-sub">Flagged true fraud volume</div></div>
  `;

  window.__currentSliceSummary = {
    filters: { channel: ch, card_tier: tr, merchant_category: ct, rule: rl, midnight_window: md, outcome: oc, search: q },
    kpis: { total_transactions: totalTxns, total_volume_usd: Number(totalVol.toFixed(2)), labelled_fraud: labelledFraud, fraud_rate_pct: Number(fraudRate.toFixed(2)), flagged_alerts: flagged, tp, fp, fn, precision_pct: Number(prec.toFixed(2)), recall_pct: Number(rec.toFixed(2)), prevented_loss_usd: Number(preventedAmt.toFixed(2)) }
  };
  document.getElementById("printBanner").innerHTML = `<strong>Active Filters:</strong> Channel: ${ch} | Tier: ${tr} | Category: ${ct} | Rule: ${rl} | Time Window: ${md === "1" ? "Midnight Edge (23:30-00:30)" : md === "0" ? "Non-Midnight" : "All 24h"} | Outcome: ${oc} | Matching Flagged Rows: ${flagged.toLocaleString("en-US")}`;

  filteredRows = baseSlice.filter(r => {
    const isFlag = rl === "ALL" ? true : ruleMatches(r, rl);
    if (!isFlag) return false;
    if (oc !== "ALL" && r.flag_outcome !== oc) return false;
    if (q) {
      const hay = `${r.transaction_id} ${r.card_id} ${r.txn_city} ${r.merchant_category} ${r.triggered_rules_label}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  currentPage = 1;
  renderCategoryChart(baseSlice, rl);
  renderOutcomeChart(tp, fp, fn);
  renderTable();
}

function renderRulePRChart() {
  const rules = DATA.rule_evaluation;
  const w = 580, h = 250, padL = 50, padB = 34, padT = 18;
  const chartW = w - padL - 20, chartH = h - padB - padT;
  const groupW = chartW / rules.length;
  let svg = `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;">`;
  [0, 25, 50, 75, 100].forEach(p => {
    const y = padT + chartH * (1 - p / 100);
    svg += `<line x1="${padL}" y1="${y}" x2="${w-15}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="3,3"/>`;
    svg += `<text x="${padL-6}" y="${y+4}" text-anchor="end" font-size="10" fill="#64748b">${p}%</text>`;
  });
  rules.forEach((r, i) => {
    const gx = padL + i * groupW + groupW * 0.16;
    const bw = groupW * 0.30;
    const ph = (r.precision * chartH), rh = (r.recall * chartH);
    svg += `<rect x="${gx}" y="${padT + chartH - ph}" width="${bw}" height="${ph}" fill="#0284c7" rx="3"><title>${r.rule_code} Precision: ${(r.precision*100).toFixed(1)}%</title></rect>`;
    svg += `<rect x="${gx + bw + 3}" y="${padT + chartH - rh}" width="${bw}" height="${rh}" fill="#e11d48" rx="3"><title>${r.rule_code} Recall: ${(r.recall*100).toFixed(1)}%</title></rect>`;
    svg += `<text x="${gx + bw}" y="${h - 12}" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">${r.rule_code}</text>`;
  });
  svg += `<rect x="${w-170}" y="4" width="10" height="10" fill="#0284c7" rx="2"/><text x="${w-156}" y="13" font-size="10" fill="#334155">Precision</text>`;
  svg += `<rect x="${w-95}" y="4" width="10" height="10" fill="#e11d48" rx="2"/><text x="${w-81}" y="13" font-size="10" fill="#334155">Recall</text>`;
  svg += `</svg>`;
  document.getElementById("chartRulePR").innerHTML = svg;
}

function renderHourlyChart() {
  const hrs = DATA.hourly;
  const maxRate = Math.max(...hrs.map(d => d.total_txns > 0 ? (d.fraud_txns / d.total_txns) * 100 : 0), 1);
  const w = 580, h = 250, padL = 44, padB = 28, padT = 18;
  const chartW = w - padL - 16, chartH = h - padB - padT;
  const bw = chartW / 24;
  let svg = `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;">`;
  hrs.forEach(d => {
    const rate = d.total_txns > 0 ? (d.fraud_txns / d.total_txns) * 100 : 0;
    const bh = (rate / maxRate) * chartH;
    const x = padL + d.txn_hour * bw + 2;
    const isNight = [23, 0, 1, 2, 3, 4].includes(d.txn_hour);
    const col = isNight ? "#e11d48" : "#475569";
    svg += `<rect x="${x}" y="${padT + chartH - bh}" width="${bw-4}" height="${bh}" fill="${col}" rx="2"><title>Hour ${String(d.txn_hour).padStart(2,'0')}: ${rate.toFixed(2)}% fraud (${d.fraud_txns}/${d.total_txns})</title></rect>`;
    if (d.txn_hour % 2 === 0) {
      svg += `<text x="${x + (bw-4)/2}" y="${h-10}" text-anchor="middle" font-size="9.5" fill="#64748b">${String(d.txn_hour).padStart(2,'0')}</text>`;
    }
  });
  svg += `<text x="${padL-6}" y="${padT+8}" text-anchor="end" font-size="10" fill="#64748b">${maxRate.toFixed(0)}%</text>`;
  svg += `<text x="${padL-6}" y="${padT+chartH}" text-anchor="end" font-size="10" fill="#64748b">0%</text>`;
  svg += `</svg>`;
  document.getElementById("chartHourly").innerHTML = svg;
}

function renderCategoryChart(slice, rl) {
  const map = {};
  slice.forEach(r => {
    if (!map[r.merchant_category]) map[r.merchant_category] = { cat: r.merchant_category, fraud: 0, flagged: 0 };
    if (r.is_fraud === 1) map[r.merchant_category].fraud++;
    const isFlag = rl === "ALL" ? r.is_flagged_any_rule === 1 : ruleMatches(r, rl);
    if (isFlag) map[r.merchant_category].flagged++;
  });
  const rows = Object.values(map).sort((a, b) => (b.fraud + b.flagged) - (a.fraud + a.flagged)).slice(0, 7);
  const maxV = Math.max(...rows.map(r => Math.max(r.fraud, r.flagged)), 1);
  const w = 580, h = 240, padL = 165, padR = 20;
  const barArea = w - padL - padR;
  let svg = `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;">`;
  rows.forEach((r, idx) => {
    const y = 14 + idx * 31;
    const fw = (r.flagged / maxV) * barArea;
    const lw = (r.fraud / maxV) * barArea;
    svg += `<text x="${padL-8}" y="${y+13}" text-anchor="end" font-size="10.5" fill="#334155">${r.cat.slice(0,24)}</text>`;
    svg += `<rect x="${padL}" y="${y}" width="${fw}" height="10" fill="#0284c7" rx="2"><title>Flagged: ${r.flagged}</title></rect>`;
    svg += `<rect x="${padL}" y="${y+12}" width="${lw}" height="10" fill="#e11d48" rx="2"><title>Labelled Fraud: ${r.fraud}</title></rect>`;
    svg += `<text x="${padL + Math.max(fw, lw) + 5}" y="${y+14}" font-size="9.5" fill="#64748b">${r.flagged} / ${r.fraud}</text>`;
  });
  svg += `</svg>`;
  document.getElementById("chartCategory").innerHTML = svg;
}

function renderOutcomeChart(tp, fp, fn) {
  const maxV = Math.max(tp, fp, fn, 1);
  const items = [
    { label: "True Positives (Caught Fraud)", val: tp, color: "#059669" },
    { label: "False Positives (Legit Flagged)", val: fp, color: "#d97706" },
    { label: "False Negatives (Missed Fraud)", val: fn, color: "#e11d48" }
  ];
  const w = 580, h = 220, padL = 195, barArea = w - padL - 70;
  let svg = `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;">`;
  items.forEach((it, idx) => {
    const y = 30 + idx * 55;
    const bw = (it.val / maxV) * barArea;
    svg += `<text x="${padL-10}" y="${y+16}" text-anchor="end" font-size="11.5" font-weight="600" fill="#334155">${it.label}</text>`;
    svg += `<rect x="${padL}" y="${y}" width="${bw}" height="24" fill="${it.color}" rx="4"></rect>`;
    svg += `<text x="${padL + bw + 8}" y="${y+17}" font-size="12" font-weight="700" fill="#0f172a">${it.val.toLocaleString()}</text>`;
  });
  svg += `</svg>`;
  document.getElementById("chartOutcome").innerHTML = svg;
}

function renderTable() {
  const start = (currentPage - 1) * PAGE_SIZE;
  const pageRows = filteredRows.slice(start, start + PAGE_SIZE);
  const tbody = document.getElementById("flaggedTableBody");
  tbody.innerHTML = pageRows.map((r, idx) => `
    <tr class="clickable-row" onclick="openModal(${start + idx})">
      <td><strong>${r.transaction_id}</strong></td>
      <td>${r.card_id}</td>
      <td>${r.txn_ts_str}</td>
      <td>${r.merchant_category}</td>
      <td>${r.channel}</td>
      <td><strong>$${r.amount.toFixed(2)}</strong></td>
      <td>${r.txn_count_10m}</td>
      <td>${r.dist_from_prev_km.toFixed(0)}</td>
      <td>${r.fraud_risk_score}</td>
      <td style="font-size:0.75rem;">${r.triggered_rules_label}</td>
      <td><span class="badge badge-${r.flag_outcome}">${r.flag_outcome}</span></td>
    </tr>
  `).join("");
  const totalPages = Math.max(1, Math.ceil(filteredRows.length / PAGE_SIZE));
  document.getElementById("pageInfo").textContent = `Showing ${filteredRows.length ? start+1 : 0}-${Math.min(start+PAGE_SIZE, filteredRows.length)} of ${filteredRows.length.toLocaleString()} records (Page ${currentPage}/${totalPages}) — Click any row to drill down`;
  document.getElementById("prevBtn").disabled = currentPage <= 1;
  document.getElementById("nextBtn").disabled = currentPage >= totalPages;
}

function changePage(delta) {
  currentPage += delta;
  renderTable();
}

function openModal(idx) {
  const r = filteredRows[idx];
  document.getElementById("modalTitle").textContent = `Drill-Down: ${r.transaction_id} (${r.flag_outcome})`;
  const fields = [
    ["Card ID / Tier", `${r.card_id} (${r.card_tier})`],
    ["Timestamp", r.txn_ts_str],
    ["Merchant Category", r.merchant_category],
    ["Location / Channel", `${r.txn_city}, ${r.txn_country} (${r.channel})`],
    ["Amount", `$${r.amount.toFixed(2)}`],
    ["10-Min Velocity Count", r.txn_count_10m],
    ["Geo Distance From Prev", `${r.dist_from_prev_km.toFixed(1)} km`],
    ["Card Spend Z-Score", r.amount_zscore_card.toFixed(2)],
    ["Midnight Edge (23:30-00:30)", r.is_midnight_edge_window ? "YES" : "NO"],
    ["Triggered Rules", r.triggered_rules_label],
    ["Risk Score (0-100)", r.fraud_risk_score],
    ["Ground-Truth Scenario", `${r.is_fraud ? "FRAUD" : "LEGIT"} (${r.fraud_scenario})`]
  ];
  document.getElementById("modalBody").innerHTML = fields.map(([k, v]) => `<div class="modal-item"><span>${k}</span><strong>${v}</strong></div>`).join("");
  document.getElementById("txnModal").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("txnModal").classList.add("hidden");
}

function renderStaticTables() {
  document.getElementById("ruleMatrixBody").innerHTML = DATA.rule_evaluation.map(r => `
    <tr>
      <td><strong>${r.rule_code}</strong></td>
      <td>${r.rule_name}</td>
      <td>${r.flagged_count.toLocaleString()}</td>
      <td>${r.labelled_fraud_count.toLocaleString()}</td>
      <td>${r.true_positives.toLocaleString()}</td>
      <td>${r.false_positives.toLocaleString()}</td>
      <td><strong>${(r.precision*100).toFixed(2)}%</strong></td>
      <td><strong>${(r.recall*100).toFixed(2)}%</strong></td>
      <td>${r.f1_score.toFixed(3)}</td>
      <td>$${Math.round(r.prevented_fraud_amount).toLocaleString()}</td>
    </tr>
  `).join("");

  const labels = {
    raw_row_count: "Raw Transactions Ingested",
    raw_fraud_count: "Raw Labelled Fraud Records",
    channel_casing_whitespace_fixed: "Channel Casing & Whitespace Fixed",
    midnight_24h_timestamps_fixed: "Invalid '24:00:00' Midnight Rollovers Fixed",
    missing_amounts_dropped: "Missing Amount Rows Dropped",
    non_positive_amounts_dropped: "Negative/Zero Amount Rows Dropped",
    exact_duplicate_ids_removed: "Exact Duplicate Transaction IDs Removed",
    near_duplicate_double_taps_removed: "Near-Duplicate Double-Taps Removed (<=20s)",
    clean_row_count: "Clean Deduplicated Fact Rows",
    clean_fraud_count: "Clean Labelled Fraud Rows",
    fraud_rate_pct: "Clean Fraud Rate (%)",
    imbalance_ratio: "Class Imbalance Ratio (Legit : Fraud)",
    midnight_edge_txn_count: "Midnight Edge Window Txns (23:30-00:30)",
    midnight_edge_fraud_count: "Midnight Edge Fraud Txns"
  };
  document.getElementById("dqBody").innerHTML = Object.entries(labels).map(([k, lbl]) => `
    <tr><td>${lbl}</td><td><strong>${typeof DATA.audit[k] === "number" ? DATA.audit[k].toLocaleString() : DATA.audit[k]}</strong></td></tr>
  `).join("");
}

function downloadBlob(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function csvEscape(v) {
  const s = String(v ?? "");
  return (s.includes(",") || s.includes('"') || s.includes("\n")) ? `"${s.replace(/"/g, '""')}"` : s;
}

function exportFilteredCSV() {
  const cols = [
    "transaction_id", "card_id", "card_tier", "merchant_id", "merchant_category",
    "txn_date", "txn_ts_str", "txn_hour", "amount", "channel", "txn_city", "txn_country",
    "is_midnight_edge_window", "txn_count_10m", "dist_from_prev_km", "amount_zscore_card",
    "rules_triggered_count", "fraud_risk_score", "triggered_rules_label",
    "is_flagged_any_rule", "is_fraud", "fraud_scenario", "flag_outcome"
  ];
  const lines = [cols.join(",")];
  filteredRows.forEach(r => lines.push(cols.map(c => csvEscape(r[c])).join(",")));
  downloadBlob("flagged_transactions_filtered.csv", lines.join("\n"), "text/csv;charset=utf-8;");
}

function exportRulesCSV() {
  const cols = [
    "rule_code", "rule_name", "total_transactions", "labelled_fraud_count",
    "flagged_count", "true_positives", "false_positives", "false_negatives",
    "precision", "recall", "f1_score", "prevented_fraud_amount", "missed_fraud_amount"
  ];
  const lines = [cols.join(",")];
  DATA.rule_evaluation.forEach(r => lines.push(cols.map(c => csvEscape(r[c])).join(",")));
  downloadBlob("fraud_rule_evaluation.csv", lines.join("\n"), "text/csv;charset=utf-8;");
}

function exportSummaryJSON() {
  const payload = {
    generated_at: new Date().toISOString(),
    active_slice: window.__currentSliceSummary,
    audit_metrics: DATA.audit,
    rule_evaluation: DATA.rule_evaluation
  };
  downloadBlob("fraud_analytics_slice_export.json", JSON.stringify(payload, null, 2), "application/json;charset=utf-8;");
}

function exportDashboardPDF() {
  window.print();
}

function exportDashboardPDF() {
  window.print();
}

function parseCSVText(text) {
  const rows = [];
  let row = [], val = "", inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"' && text[i + 1] === '"') { val += '"'; i++; }
      else if (ch === '"') inQuotes = false;
      else val += ch;
    } else {
      if (ch === '"') inQuotes = true;
      else if (ch === ",") { row.push(val.trim()); val = ""; }
      else if (ch === "\n" || ch === "\r") {
        if (ch === "\r" && text[i + 1] === "\n") i++;
        row.push(val.trim());
        if (row.some(c => c !== "")) rows.push(row);
        row = []; val = "";
      } else val += ch;
    }
  }
  if (val.length || row.length) {
    row.push(val.trim());
    if (row.some(c => c !== "")) rows.push(row);
  }
  if (rows.length < 2) return [];
  const headers = rows[0].map(h => h.toLowerCase().trim());
  return rows.slice(1).map(cols => {
    const obj = {};
    headers.forEach((h, idx) => { obj[h] = cols[idx] !== undefined ? cols[idx] : ""; });
    return obj;
  });
}

function parseMidnightSafeTS(rawStr) {
  const s = String(rawStr || "").trim();
  const is24 = s.endsWith(" 24:00:00");
  const normalized = is24 ? s.slice(0, 10) + " 00:00:00" : s;
  const iso = normalized.includes("T") ? normalized : normalized.replace(" ", "T");
  const d = new Date(iso);
  if (isNaN(d.getTime())) return { date: null, is24: false };
  if (is24) d.setDate(d.getDate() + 1);
  return { date: d, is24 };
}

function formatTS(d) {
  const p = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

function haversineKmJS(lat1, lon1, lat2, lon2) {
  const rad = Math.PI / 180, R = 6371;
  const dLat = (lat2 - lat1) * rad, dLon = (lon2 - lon1) * rad;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.asin(Math.min(1, Math.sqrt(a)));
}

function processUploadedDataset(rawRows, fileName) {
  const HIGH_RISK = new Set(["Online Gaming & Betting", "Jewelry & Luxury Goods", "Electronics & Appliances", "Airlines & Travel", "Crypto & Wire Transfers"]);
  const audit = {
    raw_row_count: rawRows.length,
    raw_fraud_count: 0,
    channel_casing_whitespace_fixed: 0,
    midnight_24h_timestamps_fixed: 0,
    invalid_timestamps_dropped: 0,
    missing_amounts_dropped: 0,
    non_positive_amounts_dropped: 0,
    exact_duplicate_ids_removed: 0,
    near_duplicate_double_taps_removed: 0,
    clean_row_count: 0,
    clean_fraud_count: 0,
    clean_legit_count: 0,
    fraud_rate_pct: 0,
    imbalance_ratio: 0,
    midnight_edge_txn_count: 0,
    midnight_edge_fraud_count: 0
  };

  let cleaned = [];
  rawRows.forEach((r, idx) => {
    const rawFraud = Number(r.is_fraud || 0) === 1 ? 1 : 0;
    if (rawFraud === 1) audit.raw_fraud_count++;

    const rawChan = String(r.channel || "ONLINE");
    const normChan = rawChan.trim().toUpperCase() || "ONLINE";
    if (rawChan !== normChan && r.channel !== undefined) audit.channel_casing_whitespace_fixed++;

    const tsField = r.txn_timestamp || r.txn_ts || r.timestamp || "";
    const parsed = parseMidnightSafeTS(tsField);
    if (!parsed.date) { audit.invalid_timestamps_dropped++; return; }
    if (parsed.is24) audit.midnight_24h_timestamps_fixed++;

    const amtRaw = r.amount !== undefined ? r.amount : r.amt;
    if (amtRaw === "" || amtRaw === undefined || isNaN(Number(amtRaw))) { audit.missing_amounts_dropped++; return; }
    const amt = Number(amtRaw);
    if (amt <= 0) { audit.non_positive_amounts_dropped++; return; }

    const cat = String(r.merchant_category || "General Retail").trim() || "General Retail";
    const isCnp = r.is_card_not_present !== undefined && r.is_card_not_present !== ""
      ? Number(r.is_card_not_present) === 1
      : normChan.includes("ONLINE");
    const isHighRisk = r.is_high_risk_mcc !== undefined && r.is_high_risk_mcc !== ""
      ? Number(r.is_high_risk_mcc) === 1
      : HIGH_RISK.has(cat);

    cleaned.push({
      transaction_id: String(r.transaction_id || `CSV_TXN_${idx + 1}`),
      card_id: String(r.card_id || "CARD_CUSTOM"),
      card_tier: String(r.card_tier || "CLASSIC").toUpperCase(),
      merchant_id: String(r.merchant_id || `MERCH_${cat.slice(0, 8)}`),
      merchant_category: cat,
      is_high_risk_mcc: isHighRisk ? 1 : 0,
      txn_date_obj: parsed.date,
      txn_date: formatTS(parsed.date).slice(0, 10),
      txn_ts_str: formatTS(parsed.date),
      epoch_sec: Math.floor(parsed.date.getTime() / 1000),
      txn_hour: parsed.date.getHours(),
      amount: amt,
      channel: normChan,
      is_card_not_present: isCnp ? 1 : 0,
      txn_city: String(r.txn_city || "Unknown"),
      txn_country: String(r.txn_country || "US"),
      txn_lat: isNaN(Number(r.txn_lat)) || r.txn_lat === "" ? 40.7128 : Number(r.txn_lat),
      txn_lon: isNaN(Number(r.txn_lon)) || r.txn_lon === "" ? -74.006 : Number(r.txn_lon),
      is_fraud: rawFraud,
      fraud_scenario: String(r.fraud_scenario || (rawFraud ? "LABELLED_FRAUD" : "LEGIT"))
    });
  });

  // Exact duplicate transaction_id removal (chronological)
  cleaned.sort((a, b) => a.epoch_sec - b.epoch_sec);
  const seenIds = new Set();
  const afterExact = [];
  cleaned.forEach(r => {
    if (seenIds.has(r.transaction_id)) audit.exact_duplicate_ids_removed++;
    else { seenIds.add(r.transaction_id); afterExact.push(r); }
  });

  // Near-duplicate double-taps (same card + merchant + amount within <= 20s)
  afterExact.sort((a, b) => (a.card_id + a.merchant_id + a.amount).localeCompare(b.card_id + b.merchant_id + b.amount) || a.epoch_sec - b.epoch_sec);
  const finalRows = [];
  for (let i = 0; i < afterExact.length; i++) {
    const cur = afterExact[i];
    const prev = finalRows.length ? finalRows[finalRows.length - 1] : null;
    if (prev && prev.card_id === cur.card_id && prev.merchant_id === cur.merchant_id && prev.amount === cur.amount && (cur.epoch_sec - prev.epoch_sec) <= 20) {
      audit.near_duplicate_double_taps_removed++;
    } else {
      finalRows.push(cur);
    }
  }

  // Sort by card_id, epoch_sec for velocity & geo checks
  finalRows.sort((a, b) => a.card_id.localeCompare(b.card_id) || a.epoch_sec - b.epoch_sec || a.transaction_id.localeCompare(b.transaction_id));

  // Cardholder stats & Category MAD stats
  const cardAmts = {}, catAmts = {};
  finalRows.forEach(r => {
    (cardAmts[r.card_id] = cardAmts[r.card_id] || []).push(r.amount);
    (catAmts[r.merchant_category] = catAmts[r.merchant_category] || []).push(r.amount);
  });
  const cardStats = {};
  Object.entries(cardAmts).forEach(([k, arr]) => {
    const mean = arr.reduce((s, x) => s + x, 0) / arr.length;
    const sd = arr.length > 1 ? Math.sqrt(arr.reduce((s, x) => s + (x - mean) ** 2, 0) / (arr.length - 1)) : 1;
    cardStats[k] = { count: arr.length, mean, sd: Math.max(sd, 1) };
  });
  const catStats = {};
  Object.entries(catAmts).forEach(([k, arr]) => {
    const sorted = [...arr].sort((a, b) => a - b);
    const med = sorted[Math.floor(sorted.length / 2)];
    const devs = sorted.map(x => Math.abs(x - med)).sort((a, b) => a - b);
    const mad = Math.max(devs[Math.floor(devs.length / 2)], 1);
    catStats[k] = { med, mad };
  });

  let left10 = 0, left1h = 0;
  for (let i = 0; i < finalRows.length; i++) {
    const r = finalRows[i];
    if (i === 0 || finalRows[i - 1].card_id !== r.card_id) {
      left10 = i; left1h = i;
      r.dist_from_prev_km = 0; r.mins_since_prev_txn = 999999;
      r.prev_is_micro = false;
    } else {
      const prev = finalRows[i - 1];
      r.dist_from_prev_km = haversineKmJS(prev.txn_lat, prev.txn_lon, r.txn_lat, r.txn_lon);
      r.mins_since_prev_txn = (r.epoch_sec - prev.epoch_sec) / 60;
      r.prev_is_micro = prev.amount <= 5 && prev.is_card_not_present === 1 && r.mins_since_prev_txn <= 15;
    }
    while (finalRows[left10].card_id !== r.card_id || r.epoch_sec - finalRows[left10].epoch_sec > 600) left10++;
    while (finalRows[left1h].card_id !== r.card_id || r.epoch_sec - finalRows[left1h].epoch_sec > 3600) left1h++;
    r.txn_count_10m = i - left10 + 1;
    r.txn_count_1h = i - left1h + 1;

    const secs = r.txn_date_obj.getHours() * 3600 + r.txn_date_obj.getMinutes() * 60 + r.txn_date_obj.getSeconds();
    r.is_midnight_edge_window = (secs >= 23 * 3600 + 1800 || secs <= 1800) ? 1 : 0;
    const isLateNight = (secs >= 23 * 3600 + 1800 || secs <= 4 * 3600 + 1800);

    const cs = cardStats[r.card_id];
    const ms = catStats[r.merchant_category];
    r.amount_zscore_card = (r.amount - cs.mean) / cs.sd;
    const modZ = (0.6745 * (r.amount - ms.med)) / ms.mad;

    r.r1 = (cs.count >= 5 && r.amount_zscore_card >= 3.2 && r.amount >= 750) || (modZ >= 5.5 && r.amount >= 1100) ? 1 : 0;
    r.r2 = (r.txn_count_10m >= 3 || r.txn_count_1h >= 4) ? 1 : 0;
    r.r3 = (r.mins_since_prev_txn <= 60 && r.dist_from_prev_km > 500) ? 1 : 0;
    r.r4 = (isLateNight && r.is_card_not_present === 1 && r.is_high_risk_mcc === 1 && r.amount >= 500) ? 1 : 0;
    r.r5 = (r.prev_is_micro && r.amount >= 300 && r.is_card_not_present === 1) ? 1 : 0;

    const labels = [];
    if (r.r3) labels.push("R3_GEO_VELOCITY");
    if (r.r5) labels.push("R5_CARD_TESTING");
    if (r.r2) labels.push("R2_VELOCITY_BURST");
    if (r.r4) labels.push("R4_MIDNIGHT_CNP");
    if (r.r1) labels.push("R1_AMOUNT_OUTLIER");

    r.rules_triggered_count = r.r1 + r.r2 + r.r3 + r.r4 + r.r5;
    r.is_flagged_any_rule = r.rules_triggered_count >= 1 ? 1 : 0;
    r.is_flagged_multi_rule = r.rules_triggered_count >= 2 ? 1 : 0;
    r.fraud_risk_score = Math.min(100, r.r1 * 25 + r.r2 * 40 + r.r3 * 45 + r.r4 * 35 + r.r5 * 45);
    r.triggered_rules_label = labels.length ? labels.join("|") : "NONE";
    r.flag_outcome = (r.is_flagged_any_rule && r.is_fraud) ? "TP" : (r.is_flagged_any_rule && !r.is_fraud) ? "FP" : (!r.is_flagged_any_rule && r.is_fraud) ? "FN" : "TN";

    if (r.is_fraud) audit.clean_fraud_count++; else audit.clean_legit_count++;
    if (r.is_midnight_edge_window) {
      audit.midnight_edge_txn_count++;
      if (r.is_fraud) audit.midnight_edge_fraud_count++;
    }
  }

  audit.clean_row_count = finalRows.length;
  audit.fraud_rate_pct = finalRows.length ? Number(((audit.clean_fraud_count / finalRows.length) * 100).toFixed(4)) : 0;
  audit.imbalance_ratio = Number((audit.clean_legit_count / Math.max(1, audit.clean_fraud_count)).toFixed(2));

  const evalRule = (code, name, predFn) => {
    let flagged = 0, tp = 0, fp = 0, fn = 0, prevAmt = 0, missAmt = 0;
    finalRows.forEach(r => {
      const f = predFn(r);
      if (f) flagged++;
      if (f && r.is_fraud) { tp++; prevAmt += r.amount; }
      else if (f && !r.is_fraud) fp++;
      else if (!f && r.is_fraud) { fn++; missAmt += r.amount; }
    });
    const prec = flagged ? tp / flagged : 0;
    const rec = audit.clean_fraud_count ? tp / audit.clean_fraud_count : 0;
    const f1 = (prec + rec) ? (2 * prec * rec) / (prec + rec) : 0;
    return {
      rule_code: code, rule_name: name, total_transactions: finalRows.length,
      labelled_fraud_count: audit.clean_fraud_count, flagged_count: flagged,
      true_positives: tp, false_positives: fp, false_negatives: fn,
      precision: Number(prec.toFixed(4)), recall: Number(rec.toFixed(4)), f1_score: Number(f1.toFixed(4)),
      prevented_fraud_amount: Number(prevAmt.toFixed(2)), missed_fraud_amount: Number(missAmt.toFixed(2))
    };
  };

  const rule_evaluation = [
    evalRule("R1", "High-Amount Statistical Outlier (Z-Score/MAD)", r => r.r1 === 1),
    evalRule("R2", "Cross-Midnight Rapid Velocity Burst (10m/1h)", r => r.r2 === 1),
    evalRule("R3", "Impossible Geo-Velocity (>500 km in <=60m)", r => r.r3 === 1),
    evalRule("R4", "Midnight High-Value CNP at High-Risk MCC", r => r.r4 === 1),
    evalRule("R5", "Card Testing Micro-Probe & Cashout Pair", r => r.r5 === 1),
    evalRule("ANY_RULE", "Combined Policy (>= 1 Rule Triggered)", r => r.is_flagged_any_rule === 1),
    evalRule("MULTI_RULE", "High-Confidence Policy (>= 2 Rules Triggered)", r => r.is_flagged_multi_rule === 1),
  ];

  const hourly = Array.from({ length: 24 }, (_, h) => ({ txn_hour: h, total_txns: 0, flagged_txns: 0, fraud_txns: 0 }));
  const sliceMap = {};
  finalRows.forEach(r => {
    const h = hourly[r.txn_hour];
    h.total_txns++;
    if (r.is_flagged_any_rule) h.flagged_txns++;
    if (r.is_fraud) h.fraud_txns++;
    const sk = `${r.channel}|${r.card_tier}|${r.merchant_category}|${r.is_midnight_edge_window}`;
    if (!sliceMap[sk]) sliceMap[sk] = { channel: r.channel, card_tier: r.card_tier, merchant_category: r.merchant_category, is_midnight_edge_window: r.is_midnight_edge_window, total_txns: 0, total_amount: 0 };
    sliceMap[sk].total_txns++;
    sliceMap[sk].total_amount += r.amount;
  });

  const flagged_and_fraud_rows = finalRows
    .filter(r => r.is_flagged_any_rule === 1 || r.is_fraud === 1)
    .sort((a, b) => b.fraud_risk_score - a.fraud_risk_score || b.amount - a.amount);

  DATA = {
    audit,
    rule_evaluation,
    hourly,
    slice_cube: Object.values(sliceMap),
    flagged_and_fraud_rows
  };

  populateSlicerOptions();
  renderStaticTables();
  renderRulePRChart();
  renderHourlyChart();
  applyFilters();

  const dropped = audit.invalid_timestamps_dropped + audit.missing_amounts_dropped + audit.non_positive_amounts_dropped + audit.exact_duplicate_ids_removed + audit.near_duplicate_double_taps_removed;
  document.getElementById("uploadStatus").innerHTML = `Active Custom Dataset: <strong>${fileName}</strong> (${audit.raw_row_count.toLocaleString("en-US")} raw &rarr; <strong>${audit.clean_row_count.toLocaleString("en-US")} clean</strong>, ${dropped} invalid/duplicate rows removed, ${audit.midnight_24h_timestamps_fixed} '24:00:00' fixed)`;
  document.getElementById("resetDatasetBtn").classList.remove("hidden");
}

function handleCSVUpload(file) {
  if (!file) return;
  const reader = new FileReader();
  reader.onload = e => {
    const parsed = parseCSVText(String(e.target.result || ""));
    if (!parsed.length) {
      alert("Could not parse CSV rows. Ensure your file has a header row and at least 1 data row.");
      return;
    }
    const keys = Object.keys(parsed[0]);
    if (!keys.includes("card_id") || (!keys.includes("amount") && !keys.includes("amt")) || (!keys.includes("txn_timestamp") && !keys.includes("txn_ts") && !keys.includes("timestamp"))) {
      alert("Required columns missing. CSV must include: card_id, amount, and txn_timestamp (or txn_ts).");
      return;
    }
    processUploadedDataset(parsed, file.name);
  };
  reader.readAsText(file);
}

function resetToDefaultDataset() {
  DATA = DEFAULT_DATA;
  document.getElementById("csvUploadInput").value = "";
  document.getElementById("uploadStatus").innerHTML = `Active Dataset: <strong>Built-in Banking Dataset (50,038 clean txns)</strong> &bull; Upload any CSV with <code>card_id</code>, <code>amount</code>, <code>txn_timestamp</code> (optional: <code>transaction_id</code>, <code>merchant_id</code>, <code>channel</code>, <code>merchant_category</code>, <code>is_fraud</code>).`;
  document.getElementById("resetDatasetBtn").classList.add("hidden");
  initSlicers();
}

function downloadSampleTemplate() {
  const sample = [
    "transaction_id,card_id,card_tier,merchant_id,merchant_category,txn_timestamp,amount,channel,is_card_not_present,txn_city,txn_country,txn_lat,txn_lon,is_fraud",
    "TXN_U001,CARD_9001,GOLD,M_101,Online Gaming & Betting,2026-04-01 23:55:10,2.50,ONLINE,1,New York,US,40.7128,-74.0060,1",
    "TXN_U002,CARD_9001,GOLD,M_102,Crypto & Wire Transfers,2026-04-02 00:02:15,1450.00,ONLINE,1,London,UK,51.5074,-0.1278,1",
    "TXN_U003,CARD_9001,GOLD,M_102,Crypto & Wire Transfers,2026-04-02 00:02:25,1450.00,online ,1,London,UK,51.5074,-0.1278,1",
    "TXN_U004,CARD_9002,CLASSIC,M_103,Grocery & Supermarkets,2026-04-01 24:00:00,64.20,POS_CHIP,0,Chicago,US,41.8781,-87.6298,0",
    "TXN_U005,CARD_9002,CLASSIC,M_103,Grocery & Supermarkets,2026-04-02 12:15:00,48.90,POS_CHIP,0,Chicago,US,41.8781,-87.6298,0"
  ].join("\n");
  downloadBlob("sample_transactions_upload_template.csv", sample, "text/csv;charset=utf-8;");
}

initSlicers();
</script>
</body>
</html>
"""


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    proc_dir = root / "data" / "processed"
    out_dir = root / "dashboard_preview"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = json.loads((proc_dir / "dashboard_summary.json").read_text(encoding="utf-8"))
    df_clean = pd.read_csv(proc_dir / "transactions_clean.csv")

    slice_cube = (
        df_clean.groupby(["channel", "card_tier", "merchant_category", "is_midnight_edge_window"])
        .agg(
            total_txns=("transaction_id", "count"),
            total_amount=("amount", "sum"),
        )
        .reset_index()
        .to_dict(orient="records")
    )
    summary["slice_cube"] = slice_cube

    embedded_json = json.dumps(summary)
    html_out = HTML_TEMPLATE.replace("__EMBEDDED_JSON__", embedded_json)
    out_file = out_dir / "index.html"
    out_file.write_text(html_out, encoding="utf-8")
    print(f"Generated interactive HTML dashboard preview: {out_file} ({out_file.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
