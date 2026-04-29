/* ── RansomWatch Dashboard ─────────────────────────────────────────────────── */

const POLL_INTERVAL = 2000;   // ms
let pollTimer = null;
let lastCount  = 0;

/* ── Fetch helpers ─────────────────────────────────────────────────────────── */
async function apiFetch(path, opts = {}) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

/* ── Status bar ────────────────────────────────────────────────────────────── */
function updateStatusUI(status) {
  const dot   = document.getElementById("pulseDot");
  const label = document.getElementById("statusLabel");
  const btnStart = document.getElementById("btnStart");
  const btnStop  = document.getElementById("btnStop");

  if (status.running) {
    dot.className   = "pulse-dot active";
    label.textContent = "Monitoring";
    label.style.color = "var(--safe)";
    btnStart.disabled = true;
    btnStop.disabled  = false;
  } else {
    dot.className   = "pulse-dot stopped";
    label.textContent = "Stopped";
    label.style.color = "var(--danger)";
    btnStart.disabled = false;
    btnStop.disabled  = true;
  }

  document.getElementById("statThreshold").textContent = status.threshold ?? "—";
}

/* ── Alert table render ────────────────────────────────────────────────────── */
function renderTable(alerts) {
  const tbody = document.getElementById("tableBody");

  if (!alerts || alerts.length === 0) {
    tbody.innerHTML = `
      <tr class="empty-row">
        <td colspan="6">
          <div class="empty-state">
            <div class="empty-icon">◈</div>
            <div>Waiting for file events…</div>
            <div class="empty-hint">Drop or modify files in the watched folder</div>
          </div>
        </td>
      </tr>`;
    return;
  }

  // Check if new suspicious events arrived — flash title
  const suspiciousCount = alerts.filter(a => a.status === "Suspicious").length;
  if (suspiciousCount > lastCount && lastCount !== 0) {
    document.title = "⚠️ ALERT — RansomWatch";
    setTimeout(() => { document.title = "RansomWatch — Entropy Monitor"; }, 3000);
  }
  lastCount = suspiciousCount;

  // Stats
  document.getElementById("statTotal").textContent      = alerts.length;
  document.getElementById("statSuspicious").textContent = suspiciousCount;
  document.getElementById("statSafe").textContent       = alerts.filter(a => a.status === "Safe").length;

  tbody.innerHTML = alerts.map(a => buildRow(a)).join("");
}

function buildRow(a) {
  const isSuspicious = a.status === "Suspicious";
  const isUnknown    = a.status === "Unknown";
  const rowClass     = isSuspicious ? "row-suspicious" : isUnknown ? "" : "row-safe";
  const badgeClass   = isSuspicious ? "badge-suspicious" : isUnknown ? "badge-unknown" : "badge-safe";
  const badgeIcon    = isSuspicious ? "⚠" : isUnknown ? "?" : "✓";

  const entropy  = typeof a.entropy === "number" ? a.entropy : -1;
  const pct      = entropy < 0 ? 0 : Math.min((entropy / 8) * 100, 100);
  const fillColor = entropy >= 4.5 ? "var(--danger)" : entropy >= 3.5 ? "var(--warn)" : "var(--safe)";

  const entropyDisplay = entropy < 0 ? "N/A" : entropy.toFixed(4);

  return `
    <tr class="${rowClass}">
      <td>
        <span class="badge ${badgeClass}">${badgeIcon} ${escHtml(a.status)}</span>
      </td>
      <td>
        <span class="file-name" title="${escHtml(a.path)}">${escHtml(a.filename)}</span>
      </td>
      <td>
        <div class="entropy-wrap">
          <div class="entropy-bar">
            <div class="entropy-fill" style="width:${pct}%;background:${fillColor}"></div>
          </div>
          <span class="entropy-val" style="color:${fillColor}">${entropyDisplay}</span>
        </div>
      </td>
      <td><span class="event-tag">${escHtml(a.event || "—")}</span></td>
      <td class="time-cell">${escHtml(a.timestamp)}</td>
      <td class="path-cell" title="${escHtml(a.path)}">${escHtml(a.path)}</td>
    </tr>`;
}

function escHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/* ── Polling ───────────────────────────────────────────────────────────────── */
async function poll() {
  try {
    const [status, alerts] = await Promise.all([
      apiFetch("/api/status"),
      apiFetch("/api/alerts"),
    ]);
    updateStatusUI(status);
    renderTable(alerts);
  } catch (err) {
    console.warn("Poll error:", err);
  }
}

function startPolling() {
  poll();
  pollTimer = setInterval(poll, POLL_INTERVAL);
}

/* ── Button actions ────────────────────────────────────────────────────────── */
async function startMonitor() {
  const threshold = parseFloat(document.getElementById("thresholdInput").value) || 4.5;
  const folder    = document.getElementById("folderInput").value.trim() || null;
  try {
    const data = await apiFetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ threshold, watched_folder: folder }),
    });
    updateStatusUI(data.status);
  } catch (err) {
    console.error("Start error:", err);
  }
}

async function stopMonitor() {
  try {
    const data = await apiFetch("/api/stop", { method: "POST" });
    updateStatusUI(data.status);
  } catch (err) {
    console.error("Stop error:", err);
  }
}

async function clearAlerts() {
  try {
    await apiFetch("/api/clear", { method: "POST" });
    document.getElementById("tableBody").innerHTML = "";
    document.getElementById("statTotal").textContent = "0";
    document.getElementById("statSuspicious").textContent = "0";
    document.getElementById("statSafe").textContent = "0";
    lastCount = 0;
    renderTable([]);
  } catch (err) {
    console.error("Clear error:", err);
  }
}

/* ── Boot ──────────────────────────────────────────────────────────────────── */
document.addEventListener("DOMContentLoaded", startPolling);
