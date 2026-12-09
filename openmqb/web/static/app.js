// SPDX-License-Identifier: GPL-3.0-only
// OpenMQB - Copyright (C) 2026 Pirrotto
const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.from(document.querySelectorAll(s));
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", "X-Lang": LANG },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { const err = new Error(data.detail || res.statusText); err.status = res.status; throw err; }
  return data;
}
const post = (path, body) => api(path, { method: "POST", body: body || {} });

// ---------------------------------------------------------------- tab
let activeTab = "diag";
$$("nav button").forEach((b) =>
  b.addEventListener("click", () => {
    $$("nav button").forEach((x) => x.classList.toggle("active", x === b));
    $$(".tab").forEach((t) => t.classList.toggle("active", t.id === "tab-" + b.dataset.tab));
    activeTab = b.dataset.tab;
    if (activeTab === "re") loadCaptures();
  })
);
$$(".subtabs button").forEach((b) =>
  b.addEventListener("click", () => {
    $$(".subtabs button").forEach((x) => x.classList.toggle("active", x === b));
    $$(".sub").forEach((t) => t.classList.toggle("active", t.id === "sub-" + b.dataset.sub));
    if (b.dataset.sub === "backup") loadBackups();
  })
);

// ---------------------------------------------------------------- stato
let status = {};
async function loadStatus() {
  status = await api("/api/status");
  $("#version").textContent = `OpenMQB ${status.version}`;
  const el = $("#status");
  el.textContent = (status.simulator ? t("simulator") + " · " : "") + (status.mode === "listen" ? t("listen") : t("obd")) + " · " + status.interface;
  el.classList.toggle("sim", status.simulator);
  $("#diag-disabled").classList.toggle("hidden", status.mode !== "listen");
  $("#scan").disabled = status.mode === "listen";
  $$(".write-off").forEach((e) => e.classList.toggle("hidden", status.write_enabled));
  $("#did-write").disabled = !status.write_enabled;
  $("#db-info").innerHTML = t("db_info", { bus: esc(status.bus), label: esc(status.bus_label), n: status.frames_in_db });
  if (status.simulator) {
    const box = $("#sim-controls");
    box.classList.remove("hidden");
    const on = new Set($$("#sim-controls input:checked").map((i) => i.dataset.sim));
    box.innerHTML = `<b>${t("sim_title")}</b>` + status.sim_controls.map((k) =>
      `<label><input type="checkbox" data-sim="${k}"${on.has(k) ? " checked" : ""}> ${esc(t("sim_" + k))}</label>`).join("");
    box.querySelectorAll("input").forEach((i) => i.addEventListener("change", () => post("/api/sim", { [i.dataset.sim]: i.checked })));
  }
}

// ---------------------------------------------------------------- diagnosi
let ecuState = {};
let currentEcu = null;
let currentPart = "";

async function loadEcus() { renderEcus(await api("/api/ecus")); }
function renderEcus(ecus) {
  $("#ecus tbody").innerHTML = ecus.map((e) => {
    const st = ecuState[e.address];
    const label = st === undefined ? `<span class='absent'>${t("not_scanned")}</span>` : st ? `<span class='ok'>${t("responds")}</span>` : `<span class='absent'>${t("no_response")}</span>`;
    return `<tr class="clickable" data-addr="${esc(e.address)}" data-name="${esc(e.name)}"><td class="mono">${esc(e.address)}</td><td>${esc(e.name)}${e.verified ? "" : ` <span class='hint'>${t("id_unverified")}</span>`}</td>
      <td class="mono">${esc(e.request)} → ${esc(e.response)}</td><td>${label}</td><td><button class="small">${t("open")}</button></td></tr>`;
  }).join("");
  $$("#ecus tr[data-addr]").forEach((tr) => tr.addEventListener("click", () => openEcu(tr.dataset.addr, tr.dataset.name)));
}

$("#scan").addEventListener("click", async () => {
  const btn = $("#scan");
  btn.disabled = true; btn.textContent = t("scanning");
  try {
    const res = await api("/api/ecus/scan");
    res.forEach((e) => (ecuState[e.address] = e.present));
    renderEcus(res);
  } catch (e) { alert(e.message); }
  btn.disabled = false; btn.textContent = t("scan");
});

const reminderDismissed = new Set();
async function openEcu(addr, name) {
  if (status.mode === "listen") return;
  currentEcu = addr;
  $("#ecu-detail").classList.remove("hidden");
  $("#ecu-title").textContent = `${addr} · ${name}`;
  $$("#ecus tr").forEach((tr) => tr.classList.toggle("selected", tr.dataset.addr === addr));
  $("#coding").classList.add("hidden"); $("#coding-write").classList.add("hidden"); $("#coding-reset").classList.add("hidden");
  $("#coding-orig").textContent = ""; $("#coding-diff").textContent = ""; $("#did-result").classList.add("hidden");
  $("#known-codings").classList.add("hidden"); known = []; currentPart = "";
  $("#backup-last").textContent = "";
  $("#backup-reminder").classList.toggle("hidden", !status.write_enabled || reminderDismissed.has(addr));
  $("#dids tbody").innerHTML = `<tr><td>${t("reading")}</td></tr>`;
  try {
    const dids = await api(`/api/ecus/${addr}/info`);
    currentPart = (dids.find((d) => d.did === "F187") || {}).value || "";
    $("#dids tbody").innerHTML = dids.map((d) =>
      `<tr><td class="mono">${esc(d.did)}</td><td>${esc(d.label || d.name)}</td><td class="mono">${d.error ? `<span class="err">${esc(d.error)}</span>` : esc(d.value)}</td></tr>`).join("");
  } catch (e) { $("#dids tbody").innerHTML = `<tr><td class="err">${esc(e.message)}</td></tr>`; }
  loadDtcs();
}

async function loadDtcs() {
  $("#dtcs tbody").innerHTML = `<tr><td colspan=3>${t("reading")}</td></tr>`;
  try {
    const dtcs = await api(`/api/ecus/${currentEcu}/dtcs`);
    $("#dtcs tbody").innerHTML = dtcs.length ? dtcs.map((d) =>
      `<tr><td class="mono">${esc(d.code)}</td><td class="mono">${esc(d.raw)}</td><td>${esc(d.status.summary)} <span class="hint mono">(${esc(d.status.raw)})</span></td></tr>`).join("")
      : `<tr><td colspan=3 class='ok'>${t("no_dtc")}</td></tr>`;
  } catch (e) { $("#dtcs tbody").innerHTML = `<tr><td colspan=3 class="err">${esc(e.message)}</td></tr>`; }
}
$("#dtc-reload").addEventListener("click", loadDtcs);
$("#dtc-clear").addEventListener("click", async () => {
  if (!confirm(t("dtc_confirm", { ecu: currentEcu }))) return;
  try { await post(`/api/ecus/${currentEcu}/dtcs/clear`, { confirm: true }); loadDtcs(); } catch (e) { alert(e.message); }
});

// Backup manuale del valore attuale (codifica lunga, DID 0600)
async function backupNow(did = "0600") {
  try {
    const r = await post(`/api/ecus/${currentEcu}/backup?did=${did}`, {});
    $("#backup-last").textContent = t("backup_last", { d: r.date });
    $("#backup-reminder").classList.add("hidden");
    reminderDismissed.add(currentEcu);
    if ($("#sub-backup").classList.contains("active")) loadBackups();
    return r;
  } catch (e) { alert(t("backup_failed", { e: e.message })); return null; }
}
// Prima di una scrittura: se non c'è un backup dello stato attuale, proponilo. false = interrompi.
async function ensureBackup(did) {
  try {
    const st = await api(`/api/ecus/${currentEcu}/backup-status?did=${did}`);
    if (st.saved) return true;
  } catch (e) { return true; } // se non si riesce a leggere, ci pensa la scrittura con il backup automatico
  if (!confirm(t("backup_ask", { did }))) return false;
  return !!(await backupNow(did));
}
$("#backup-now").addEventListener("click", async () => {
  const r = await backupNow();
  if (r) { alert(t("backup_made", { b: r.backup, v: r.value })); loadBackups(); }
});
$("#backup-reminder-now").addEventListener("click", async () => {
  const r = await backupNow();
  if (r) alert(t("backup_made", { b: r.backup, v: r.value }));
});
$("#backup-reminder-close").addEventListener("click", () => {
  reminderDismissed.add(currentEcu);
  $("#backup-reminder").classList.add("hidden");
});

function askConfirm(msg) {
  const w = t("confirm_word");
  const word = prompt(msg + "\n\n" + t("confirm_type", { word: w }));
  return word && word.trim().toUpperCase() === w ? w : null;
}

// --- codifica ---
let codingOrig = [], codingNow = [];
$("#coding-read").addEventListener("click", async () => {
  try {
    const r = await api(`/api/ecus/${currentEcu}/did/0600`);
    codingOrig = r.raw.split(" ").map((h) => parseInt(h, 16));
    codingNow = codingOrig.slice();
    $("#coding-orig").textContent = t("current_len", { v: r.raw, n: r.length });
    known = await api(`/api/ecus/${currentEcu}/codings?part=${encodeURIComponent(currentPart)}`).catch(() => []);
    renderCoding();
  } catch (e) { alert(e.message); }
});
const hex2 = (n) => n.toString(16).toUpperCase().padStart(2, "0");
function renderCoding() {
  $("#coding").classList.remove("hidden");
  $("#coding tbody").innerHTML = codingNow.map((v, i) => {
    const bits = [7, 6, 5, 4, 3, 2, 1, 0].map((b) =>
      {
        const k = known.filter((e) => e.byte === i && e.bits.includes(b));
        const cls = [((v ^ codingOrig[i]) >> b) & 1 ? "changed" : "", k.length ? "known" : ""].filter(Boolean).join(" ");
        const title = `byte ${i} bit ${b}` + k.map((e) => " · " + e.name).join("");
        return `<input type="checkbox" data-byte="${i}" data-bit="${b}" ${v >> b & 1 ? "checked" : ""} ${cls ? `class="${cls}"` : ""} title="${esc(title)}">`;
      }).join("");
    return `<tr><td class="mono">${i}</td><td><input class="mono" size="3" data-hex="${i}" value="${hex2(v)}"></td><td class="bits"><span class="bitbox">${bits}</span></td></tr>`;
  }).join("");
  $$("#coding input[data-bit]").forEach((c) => c.addEventListener("change", () => {
    const i = +c.dataset.byte, b = +c.dataset.bit;
    codingNow[i] = c.checked ? codingNow[i] | (1 << b) : codingNow[i] & ~(1 << b);
    renderCoding();
  }));
  $$("#coding input[data-hex]").forEach((c) => c.addEventListener("change", () => {
    const v = parseInt(c.value, 16);
    if (!isNaN(v) && v >= 0 && v <= 255) codingNow[+c.dataset.hex] = v;
    renderCoding();
  }));
  renderKnown();
  const changed = codingNow.some((v, i) => v !== codingOrig[i]);
  $("#coding-diff").textContent = changed ? t("new", { v: codingNow.map(hex2).join(" ") }) : "";
  $("#coding-write").classList.toggle("hidden", !changed);
  $("#coding-reset").classList.toggle("hidden", !changed);
  $("#coding-write").disabled = !status.write_enabled;
}
$("#coding-reset").addEventListener("click", () => { codingNow = codingOrig.slice(); renderCoding(); });

// --- codifiche provate dalla community ---
let known = [];
const isSet = (e, data) => e.byte < data.length && (data[e.byte] & parseInt(e.mask, 16)) === parseInt(e.value, 16);
const setBits = (byte, mask, value) => (byte & (0xFF ^ mask)) | value;
function renderKnown() {
  $("#known-codings").classList.toggle("hidden", !known.length);
  if (!known.length) return;
  $("#known tbody").innerHTML = known.map((e, i) => {
    const on = isSet(e, codingNow), was = isSet(e, codingOrig);
    const state = `${on ? `<span class="ok">${t("on")}</span>` : `<span class="absent">${t("off")}</span>`}${on !== was ? ` <span class="tag">${t("changed")}</span>` : ""}`;
    const tested = e.tested.map((x) => `${x.car}: ${t("res_" + x.result)}${x.by ? " (" + x.by + ")" : ""}`).join("\n");
    const applies = e.applies === false ? ` <span class="err">${t("other_part")}</span>` : e.applies === true ? ` <span class="ok">${t("same_part")}</span>` : "";
    const single = e.bits.length === 1;
    const btn = single ? (on ? t("disable") : t("enable")) : on ? t("restore_orig") : t("set");
    return `<tr><td><b>${esc(e.name)}</b>${e.effect ? `<div class="name">${esc(e.effect)}</div>` : ""}</td>
      <td class="mono">${esc(e.position)}</td><td>${state}</td>
      <td><span class="risk risk-${esc(e.risk)}">${t("risk_" + e.risk)}</span></td>
      <td title="${esc(tested)}">${e.tested.length ? t("tested_n", { n: e.works, total: e.tested.length }) : t("not_tested_yet")}${applies}</td>
      <td><button class="small" data-known="${i}">${btn}</button></td></tr>`;
  }).join("");
  $$("#known [data-known]").forEach((b) => b.addEventListener("click", () => {
    const e = known[+b.dataset.known], m = parseInt(e.mask, 16), v = parseInt(e.value, 16);
    const on = isSet(e, codingNow);
    if (e.bits.length === 1) codingNow[e.byte] = setBits(codingNow[e.byte], m, on ? 0 : v);
    else codingNow[e.byte] = setBits(codingNow[e.byte], m, on ? codingOrig[e.byte] & m : v);
    renderCoding();
  }));
}
$("#coding-write").addEventListener("click", async () => {
  if (!(await ensureBackup("0600"))) return;
  const diff = codingNow.map((v, i) => v !== codingOrig[i] ? `byte ${i}: ${hex2(codingOrig[i])} → ${hex2(v)}` : null).filter(Boolean).join("\n");
  const word = askConfirm(t("coding_confirm", { ecu: currentEcu, diff }));
  if (!word) return;
  const risky = known.filter((e) => e.risk === "high" && isSet(e, codingNow) !== isSet(e, codingOrig));
  if (risky.length && !confirm(t("risk_confirm", { names: risky.map((e) => e.name).join(", ") }))) return;
  try {
    const r = await post(`/api/ecus/${currentEcu}/did/0600/write`, { value: codingNow.map(hex2).join(""), confirm: word, note: t("coding_note"), risk_ack: risky.length > 0 });
    alert(r.changed ? t("coding_done", { b: r.backup }) : t("no_change"));
    codingOrig = codingNow.slice();
    $("#coding-orig").textContent = t("current", { v: codingNow.map(hex2).join(" ") });
    renderCoding();
  } catch (e) { alert(t("write_failed", { e: e.message })); }
});

// --- DID ---
$("#did-read").addEventListener("click", async () => {
  const did = $("#did-num").value.trim();
  if (!/^[0-9a-fA-F]{1,4}$/.test(did)) return alert(t("did_invalid"));
  try {
    const r = await api(`/api/ecus/${currentEcu}/did/${did}`);
    $("#did-result").classList.remove("hidden");
    $("#did-label").textContent = `${r.did}${r.label ? " · " + r.label : ""} (${r.length} ${t("bytes")}):`;
    $("#did-value").textContent = r.value !== r.raw ? `${r.value}  [${r.raw}]` : r.raw;
    $("#did-new").value = r.raw;
  } catch (e) { $("#did-result").classList.add("hidden"); alert(e.message); }
});
$("#did-write").addEventListener("click", async () => {
  const did = $("#did-num").value.trim();
  if (!(await ensureBackup(did.toUpperCase().padStart(4, "0")))) return;
  const word = askConfirm(t("did_confirm", { v: $("#did-new").value, did, ecu: currentEcu }));
  if (!word) return;
  try {
    const r = await post(`/api/ecus/${currentEcu}/did/${did}/write`, { value: $("#did-new").value, confirm: word, note: `DID ${did}` });
    alert(r.changed ? t("did_done", { b: r.backup }) : t("no_change"));
    $("#did-read").click();
  } catch (e) { alert(t("write_failed", { e: e.message })); }
});

// --- backup ---
async function loadBackups() {
  const list = await api(`/api/backups?address=${currentEcu}`);
  $("#backups tbody").innerHTML = list.length ? list.map((b) =>
    `<tr><td>${esc(b.date)}</td><td class="mono">${esc(b.did)}</td><td class="mono">${esc(b.value)}</td><td class="mono">${esc(b.part_number || "")}</td><td>${esc(b.note || "")}</td>
     <td><button class="small danger" data-restore="${esc(b.file)}">${t("restore")}</button></td></tr>`).join("")
    : `<tr><td colspan=6 class='hint'>${t("no_backup")}</td></tr>`;
  $$("#backups [data-restore]").forEach((btn) => btn.addEventListener("click", async () => {
    const word = askConfirm(t("restore_confirm", { f: btn.dataset.restore }));
    if (!word) return;
    try {
      const r = await post(`/api/ecus/${currentEcu}/restore`, { file: btn.dataset.restore, confirm: word });
      alert(r.changed ? t("restore_done", { b: r.backup }) : t("restore_same"));
      loadBackups();
    } catch (e) { alert(t("restore_failed", { e: e.message })); }
  }));
}

// ---------------------------------------------------------------- dati live
let selected = null; // {id_hex, ext}
function renderBytes(hex, recent) {
  if (!hex) return "";
  return hex.split(" ").map((b, i) => `<span class="byte${recent[i] ? " recent" : ""}">${b}</span>`).join(" ");
}
async function pollFrames() {
  if (activeTab === "live" || activeTab === "re") {
    try {
      const snap = await api("/api/frames");
      $("#live-stats").textContent = t("live_stats", { total: snap.total, ids: snap.ids, s: snap.uptime_s });
      if (snap.recording !== null) $("#rec-state").textContent = t("recording", { name: snap.recording, n: snap.recorded });
      if (activeTab === "live") {
        const f = $("#filter").value.trim().toUpperCase();
        const onlyUnknown = $("#only-unknown").checked;
        $("#frames tbody").innerHTML = snap.frames
          .filter((x) => (!f || x.id_hex.includes(f) || (x.name || "").toUpperCase().includes(f) || (x.label || "").toUpperCase().includes(f)) && (!onlyUnknown || !x.name))
          .map((x) => {
            const sel = selected && selected.id_hex === x.id_hex && selected.ext === x.extended;
            const long = x.dlc > 8 ? `<span class="tag">FD ${x.dlc}</span>` : "";
            return `<tr class="clickable${sel ? " selected" : ""}" data-id="${x.id_hex}" data-ext="${x.extended ? 1 : 0}"><td class="mono">${x.id_hex}</td>
             <td>${x.name ? esc(x.name) + (x.label ? `<div class="name">${esc(x.label)}</div>` : "") : `<span class='hint'>${t("unknown")}</span>`}</td>
             <td class="mono">${long}${renderBytes(x.data, x.recent)}</td><td>${x.period_ms ?? "—"}</td><td>${x.count}</td><td class="mono">${x.changed_mask}</td></tr>`;
          }).join("");
        $$("#frames tr[data-id]").forEach((tr) => tr.addEventListener("click", () => { selected = { id_hex: tr.dataset.id, ext: tr.dataset.ext === "1" }; refreshDecode(); }));
        if (selected) refreshDecode();
        refreshCharts();
      }
    } catch (e) { /* server non raggiungibile: riprova */ }
  }
  setTimeout(pollFrames, 300);
}
async function refreshDecode() {
  try {
    const d = await api(`/api/frames/${selected.id_hex}/decode?ext=${selected.ext}`);
    $("#decode-panel").classList.remove("hidden");
    $("#decode-title").textContent = `${d.id_hex} ${d.name || t("unknown_paren")}${d.label ? " · " + d.label : ""}`;
    $("#decode-source").textContent = d.name ? t("source", { s: d.source }) + (d.verified ? t("verified") : t("unverified")) : t("not_in_db");
    $("#decoded tbody").innerHTML = d.signals.map((s) => {
      const v = s.text ? `${s.value} <span class="hint">${esc(s.text)}</span>` : `${s.value} ${esc(s.units)}`;
      return `<tr><td>${s.label ? esc(s.label) + `<div class="name">${esc(s.name)} · ${esc(s.position)}</div>` : esc(s.name) + `<div class="name">${esc(s.position)}</div>`}</td>
        <td class="mono">${v}</td><td><button class="small" data-chart="${esc(s.name)}" title="${t("chart")}">📈</button></td></tr>`;
    }).join("") || `<tr><td colspan=3 class='hint'>${t("no_signal")}</td></tr>`;
    $$("#decoded [data-chart]").forEach((b) => b.addEventListener("click", () => addChart({ id_hex: d.id_hex, ext: selected.ext, signal: b.dataset.chart })));
  } catch (e) { /* frame non più presente */ }
}
$("#reset-changes").addEventListener("click", () => post("/api/frames/reset-changes"));
$("#clear-frames").addEventListener("click", () => post("/api/frames/clear"));

// --- grafici ---
const charts = [];
function addChart(spec) {
  const key = `${spec.id_hex}:${spec.signal || spec.start + "+" + spec.length}`;
  if (charts.some((c) => c.key === key)) return;
  const el = document.createElement("div");
  el.className = "chart";
  el.innerHTML = `<header><b class="title"></b><span class="hint value"></span><button class="small" style="margin-left:auto">✕</button></header><canvas></canvas>`;
  $("#charts").appendChild(el);
  const chart = { key, spec, el };
  el.querySelector("button").addEventListener("click", () => { el.remove(); charts.splice(charts.indexOf(chart), 1); });
  charts.push(chart);
  refreshCharts();
}
async function refreshCharts() {
  for (const c of charts) {
    const s = c.spec;
    const q = s.signal ? `signal=${encodeURIComponent(s.signal)}` : `start=${s.start}&length=${s.length}`;
    try {
      const r = await api(`/api/series?id_hex=${s.id_hex}&ext=${s.ext}&${q}&seconds=30`);
      c.el.querySelector(".title").textContent = `${s.id_hex} · ${r.label || r.name}${s.signal ? "" : ` (bit ${s.start}, ${s.length} bit)`}`;
      const last = r.points.length ? r.points[r.points.length - 1][1] : "—";
      c.el.querySelector(".value").textContent = `${last} ${r.units || ""}`;
      drawChart(c.el.querySelector("canvas"), r.points);
    } catch (e) { /* ignora */ }
  }
}
function drawChart(canvas, pts) {
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  canvas.width = w * dpr; canvas.height = h * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, w, h);
  const css = getComputedStyle(document.body);
  ctx.strokeStyle = css.getPropertyValue("--line"); ctx.fillStyle = css.getPropertyValue("--muted"); ctx.font = "11px system-ui";
  const pad = { l: 46, r: 8, t: 8, b: 18 };
  ctx.beginPath(); ctx.moveTo(pad.l, pad.t); ctx.lineTo(pad.l, h - pad.b); ctx.lineTo(w - pad.r, h - pad.b); ctx.stroke();
  ctx.fillText("-30 s", pad.l, h - 4); ctx.fillText(t("now"), w - pad.r - 22, h - 4);
  if (!pts.length) return;
  let min = Math.min(...pts.map((p) => p[1])), max = Math.max(...pts.map((p) => p[1]));
  if (min === max) { min -= 1; max += 1; }
  ctx.fillText(String(+max.toFixed(2)), 2, pad.t + 8); ctx.fillText(String(+min.toFixed(2)), 2, h - pad.b);
  const x = (t) => pad.l + ((t + 30) / 30) * (w - pad.l - pad.r);
  const y = (v) => h - pad.b - ((v - min) / (max - min)) * (h - pad.t - pad.b);
  ctx.strokeStyle = css.getPropertyValue("--accent"); ctx.lineWidth = 1.6; ctx.beginPath();
  pts.forEach((p, i) => (i ? ctx.lineTo(x(p[0]), y(p[1])) : ctx.moveTo(x(p[0]), y(p[1]))));
  ctx.stroke();
}

// ---------------------------------------------------------------- reverse engineering
$("#rec-start").addEventListener("click", async () => {
  await post("/api/record/start", { name: $("#rec-name").value || t("capture") });
  $("#rec-start").disabled = true; $("#rec-stop").disabled = false;
});
$("#rec-stop").addEventListener("click", async () => {
  try {
    const r = await post("/api/record/stop");
    $("#rec-state").textContent = t("saved_file", { f: r.file });
  } catch (e) { alert(e.message); }
  $("#rec-start").disabled = false; $("#rec-stop").disabled = true;
  loadCaptures();
});
async function loadCaptures() {
  const caps = await api("/api/captures");
  const keep = (sel) => new Set(Array.from($(sel).selectedOptions).map((o) => o.value));
  const b = keep("#cmp-base"), a = keep("#cmp-action");
  $("#cmp-base").innerHTML = caps.map((c) => `<option ${b.has(c.file) ? "selected" : ""}>${esc(c.file)}</option>`).join("");
  $("#cmp-action").innerHTML = caps.map((c) => `<option ${a.has(c.file) ? "selected" : ""}>${esc(c.file)}</option>`).join("");
}
let candidates = [];
$("#compare").addEventListener("click", async () => {
  const sel = (s) => Array.from($(s).selectedOptions).map((o) => o.value);
  try {
    const r = await post("/api/compare", { baselines: sel("#cmp-base"), actions: sel("#cmp-action") });
    candidates = r.candidates;
    $("#candidates tbody").innerHTML = candidates.length ? candidates.map((c, i) =>
      `<tr><td class="mono">${esc(c.id_hex)}${c.new_id ? ` <span class='hint'>${t("only_action")}</span>` : ""}</td>
       <td class="mono">${esc(c.bits.join(", ") || "—")}</td><td>${c.distinct_values}</td><td>${c.toggles}</td>
       <td>${c.known.length ? esc(c.known.join(", ")) : `<span class='hint'>${t("no")}</span>`}</td>
       <td>${c.suggest ? `<button class="small" data-plot="${i}">📈</button> <button class="small" data-save="${i}">${t("save_signal")}</button>` : ""}</td></tr>`).join("")
      : `<tr><td colspan=6>${t("no_diff")}</td></tr>`;
    $$("#candidates [data-save]").forEach((b) => b.addEventListener("click", () => openSaveForm(candidates[+b.dataset.save])));
    $$("#candidates [data-plot]").forEach((b) => b.addEventListener("click", () => {
      const c = candidates[+b.dataset.plot];
      addChart({ id_hex: c.id_hex, ext: c.extended, start: c.suggest.start, length: c.suggest.length });
      $("nav button[data-tab=live]").click();
    }));
  } catch (e) { alert(e.message); }
});
let saving = null;
function openSaveForm(c) {
  saving = c;
  $("#save-form").classList.remove("hidden");
  $("#sf-frame").textContent = `${c.id_hex} (${c.length} byte)`;
  $("#sf-start").value = c.suggest.start; $("#sf-length").value = c.suggest.length;
  $("#sf-msg").textContent = "";
  $("#save-form").scrollIntoView({ behavior: "smooth" });
}
$("#sf-cancel").addEventListener("click", () => $("#save-form").classList.add("hidden"));
$("#sf-save").addEventListener("click", async () => {
  try {
    const r = await post("/api/signals", {
      id: saving.id, extended: saving.extended, frame_length: saving.length, frame_name: $("#sf-frame-name").value || null,
      name: $("#sf-name").value.trim(), start: +$("#sf-start").value, length: +$("#sf-length").value,
      factor: +$("#sf-factor").value, offset: +$("#sf-offset").value, units: $("#sf-units").value,
      label_it: $("#sf-label").value, comment_it: $("#sf-comment").value,
    });
    $("#sf-msg").innerHTML = `<span class="ok">${esc(t("saved_in", { f: r.file }))}</span>`;
  } catch (e) { $("#sf-msg").innerHTML = `<span class="err">${esc(e.message)}</span>`; }
});

// ---------------------------------------------------------------- database
let searchTimer = null;
$("#db-q").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    const res = await api(`/api/signals/search?q=${encodeURIComponent($("#db-q").value)}`);
    $("#db-results tbody").innerHTML = res.map((r) =>
      `<tr><td class="mono">${esc(r.id_hex)}</td><td>${esc(r.frame)}</td><td class="mono">${esc(r.signal)}</td><td>${esc(r.label)}</td><td class="mono">${esc(r.position)}</td><td>${esc(r.units)}</td></tr>`).join("")
      || `<tr><td colspan=6 class='hint'>${t("no_results")}</td></tr>`;
  }, 250);
});

// ---------------------------------------------------------------- piattaforma
async function loadPlatforms() {
  const res = await api("/api/platforms");
  const sel = $("#platform");
  sel.innerHTML = res.platforms.map((p) =>
    `<option value="${esc(p.id)}"${p.id === res.current ? " selected" : ""}>${esc(p.label)}</option>`).join("");
}
$("#platform").addEventListener("change", async (ev) => {
  try {
    await post("/api/platform", { platform: ev.target.value });
    $("#ecu-detail").classList.add("hidden");
    await loadStatus();
    await loadEcus();
  } catch (e) {
    alert(e.message);
    loadPlatforms();
  }
});

// ---------------------------------------------------------------- lingua
$("#language").addEventListener("change", async (ev) => {
  localStorage.setItem("openmqb-lang", ev.target.value);
  applyLanguage(ev.target.value);
  try { await post("/api/language", { language: LANG }); } catch (e) { /* resta la scelta del browser */ }
  await loadStatus();
  await loadEcus();
  loadPlatforms();
  if (currentEcu && !$("#ecu-detail").classList.contains("hidden")) openEcu(currentEcu, $(`#ecus tr[data-addr="${currentEcu}"]`)?.dataset.name || "");
  if (activeTab === "re") loadCaptures();
  if ($("#db-q").value) $("#db-q").dispatchEvent(new Event("input"));
});

async function start() {
  applyLanguage(localStorage.getItem("openmqb-lang") || "it");
  await loadStatus();
  if (!localStorage.getItem("openmqb-lang") && status.language !== LANG) {
    applyLanguage(status.language);
    await loadStatus();
  }
  $("#language").value = LANG;
  await loadEcus();
  loadPlatforms();
  pollFrames();
}
start();
