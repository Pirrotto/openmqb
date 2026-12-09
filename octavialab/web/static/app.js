const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

// --- tab ---
let activeTab = "diag";
document.querySelectorAll("nav button").forEach((b) =>
  b.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((x) => x.classList.toggle("active", x === b));
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.id === "tab-" + b.dataset.tab));
    activeTab = b.dataset.tab;
    if (activeTab === "re") loadCaptures();
  })
);

// --- stato ---
let status = {};
async function loadStatus() {
  status = await api("/api/status");
  const el = $("#status");
  el.textContent = (status.simulator ? "SIMULATORE · " : "") + (status.mode === "listen" ? "solo ascolto" : "diagnosi OBD") + " · " + status.interface;
  el.classList.toggle("sim", status.simulator);
  $("#diag-disabled").classList.toggle("hidden", status.mode !== "listen");
  $("#scan").disabled = status.mode === "listen";
  $("#sim-controls").classList.toggle("hidden", !status.simulator);
}

// --- diagnosi ---
let ecuState = {};
let currentEcu = null;

async function loadEcus() {
  const ecus = await api("/api/ecus");
  renderEcus(ecus);
}
function renderEcus(ecus) {
  $("#ecus tbody").innerHTML = ecus.map((e) => {
    const st = ecuState[e.address];
    const label = st === undefined ? "<span class='absent'>non cercata</span>" : st ? "<span class='ok'>risponde</span>" : "<span class='absent'>nessuna risposta</span>";
    return `<tr class="clickable" data-addr="${esc(e.address)}"><td class="mono">${esc(e.address)}</td><td>${esc(e.name)}${e.verified ? "" : " <span class='hint'>(ID da verificare)</span>"}</td>
      <td class="mono">${esc(e.request)} → ${esc(e.response)}</td><td>${label}</td><td><button class="small">Apri</button></td></tr>`;
  }).join("");
  document.querySelectorAll("#ecus tr[data-addr]").forEach((tr) => tr.addEventListener("click", () => openEcu(tr.dataset.addr, tr.children[1].textContent)));
}

$("#scan").addEventListener("click", async () => {
  const btn = $("#scan");
  btn.disabled = true; btn.textContent = "Ricerca in corso…";
  try {
    const res = await api("/api/ecus/scan");
    res.forEach((e) => (ecuState[e.address] = e.present));
    renderEcus(res);
  } catch (e) { alert(e.message); }
  btn.disabled = false; btn.textContent = "Cerca centraline";
});

async function openEcu(addr, name) {
  if (status.mode === "listen") return;
  currentEcu = addr;
  $("#ecu-detail").classList.remove("hidden");
  $("#ecu-title").textContent = `${addr} · ${name}`;
  $("#dids tbody").innerHTML = "<tr><td>lettura…</td></tr>";
  try {
    const dids = await api(`/api/ecus/${addr}/info`);
    $("#dids tbody").innerHTML = dids.map((d) =>
      `<tr><td class="mono">${esc(d.did)}</td><td>${esc(d.label || d.name)}</td><td class="mono">${d.error ? `<span class="err">${esc(d.error)}</span>` : esc(d.value)}</td></tr>`).join("");
  } catch (e) { $("#dids tbody").innerHTML = `<tr><td class="err">${esc(e.message)}</td></tr>`; }
  loadDtcs();
}

async function loadDtcs() {
  $("#dtcs tbody").innerHTML = "<tr><td colspan=3>lettura…</td></tr>";
  try {
    const dtcs = await api(`/api/ecus/${currentEcu}/dtcs`);
    $("#dtcs tbody").innerHTML = dtcs.length ? dtcs.map((d) =>
      `<tr><td class="mono">${esc(d.code)}</td><td class="mono">${esc(d.raw)}</td><td>${esc(d.status.summary)} <span class="hint mono">(${esc(d.status.raw)})</span></td></tr>`).join("")
      : "<tr><td colspan=3 class='ok'>Nessun codice guasto</td></tr>";
  } catch (e) { $("#dtcs tbody").innerHTML = `<tr><td colspan=3 class="err">${esc(e.message)}</td></tr>`; }
}
$("#dtc-reload").addEventListener("click", loadDtcs);
$("#dtc-clear").addEventListener("click", async () => {
  if (!confirm(`Cancellare tutti i codici guasto della centralina ${currentEcu}?\n\nAnnota prima i codici: una volta cancellati non si recuperano.`)) return;
  try { await api(`/api/ecus/${currentEcu}/dtcs/clear`, { method: "POST", body: { confirm: true } }); loadDtcs(); }
  catch (e) { alert(e.message); }
});

// --- dati live ---
function renderBytes(hex, recent) {
  if (!hex) return "";
  return hex.split(" ").map((b, i) => `<span class="byte${recent[i] ? " recent" : ""}">${b}</span>`).join(" ");
}
async function pollFrames() {
  if (activeTab === "live" || activeTab === "re") {
    try {
      const snap = await api("/api/frames");
      $("#live-stats").textContent = `${snap.total} frame · ${snap.ids} ID · ${snap.uptime_s} s`;
      if (snap.recording !== null) $("#rec-state").textContent = `Registrazione "${snap.recording}": ${snap.recorded} frame`;
      if (activeTab === "live") {
        const f = $("#filter").value.trim().toUpperCase();
        $("#frames tbody").innerHTML = snap.frames.filter((x) => !f || x.id_hex.includes(f)).map((x) =>
          `<tr><td class="mono">${x.id_hex}</td><td>${x.dlc}</td><td class="mono">${renderBytes(x.data, x.recent)}</td>
           <td>${x.period_ms ?? "—"} ms</td><td>${x.count}</td><td class="mono">${x.changed_mask}</td></tr>`).join("");
      }
    } catch (e) { /* server non raggiungibile: riprova */ }
  }
  setTimeout(pollFrames, 250);
}
$("#reset-changes").addEventListener("click", () => api("/api/frames/reset-changes", { method: "POST" }));
$("#clear-frames").addEventListener("click", () => api("/api/frames/clear", { method: "POST" }));

// --- reverse engineering ---
$("#rec-start").addEventListener("click", async () => {
  await api("/api/record/start", { method: "POST", body: { name: $("#rec-name").value || "cattura" } });
  $("#rec-start").disabled = true; $("#rec-stop").disabled = false;
});
$("#rec-stop").addEventListener("click", async () => {
  try {
    const r = await api("/api/record/stop", { method: "POST" });
    $("#rec-state").textContent = `Salvata: ${r.file}`;
  } catch (e) { alert(e.message); }
  $("#rec-start").disabled = false; $("#rec-stop").disabled = true;
  loadCaptures();
});
async function loadCaptures() {
  const caps = await api("/api/captures");
  const opts = caps.map((c) => `<option>${esc(c.file)}</option>`).join("");
  $("#cmp-base").innerHTML = opts; $("#cmp-action").innerHTML = opts;
  if (caps.length > 1) { $("#cmp-base").selectedIndex = 1; $("#cmp-action").selectedIndex = 0; }
}
$("#compare").addEventListener("click", async () => {
  try {
    const r = await api("/api/compare", { method: "POST", body: { baseline: $("#cmp-base").value, action: $("#cmp-action").value } });
    $("#candidates tbody").innerHTML = r.candidates.length ? r.candidates.map((c) =>
      `<tr><td class="mono">${esc(c.id_hex)}${c.new_id ? " <span class='hint'>(ID nuovo)</span>" : ""}</td>
       <td class="mono">${esc(c.bits.join(", ") || "—")}</td><td class="mono">${esc(c.mask)}</td><td>${c.new_values}</td></tr>`).join("")
      : "<tr><td colspan=4>Nessuna differenza trovata</td></tr>";
  } catch (e) { alert(e.message); }
});
["brake", "indicator"].forEach((k) =>
  $("#sim-" + k).addEventListener("change", (ev) => api("/api/sim", { method: "POST", body: { [k]: ev.target.checked } })));

loadStatus().then(loadEcus);
pollFrames();
