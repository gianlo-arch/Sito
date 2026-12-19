const $ = (s) => document.querySelector(s);
const state = { mode: "t2v", camera: "static", style: "none", image: null, catalog: null, selected: null };

async function api(path, opts = {}) {
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    throw new Error(Array.isArray(d) ? d.map((x) => x.msg).join(", ") : d || res.statusText);
  }
  return data;
}

function chips(el, items, key) {
  el.innerHTML = "";
  for (const [id, label] of Object.entries(items)) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip" + (state[key] === id ? " on" : "");
    b.textContent = label;
    b.onclick = () => { state[key] = id; chips(el, items, key); };
    el.appendChild(b);
  }
}

function fillModels() {
  const sel = $("#model");
  const prev = sel.value;
  sel.innerHTML = "";
  for (const [id, m] of Object.entries(state.catalog.models)) {
    const ok = state.mode === "t2v" ? m.mode !== "i2v" : m.mode !== "t2v";
    if (!ok) continue;
    sel.add(new Option(m.label, id));
  }
  if ([...sel.options].some((o) => o.value === prev)) sel.value = prev;
}

async function init() {
  state.catalog = await api("/api/catalog");
  chips($("#cameras"), state.catalog.cameras, "camera");
  chips($("#styles"), state.catalog.styles, "style");
  for (const a of state.catalog.aspects) $("#aspect").add(new Option(a, a));
  fillModels();
  const badge = $("#badge");
  badge.textContent = state.catalog.mock ? "Modalità demo · nessuna GPU" : "Wan · GPU attiva";
  badge.classList.toggle("mock", state.catalog.mock);
  refresh();
  setInterval(refresh, 2000);
}

// --- tab ---
document.querySelectorAll(".tab").forEach((t) =>
  t.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    state.mode = t.dataset.mode;
    $("#drop").classList.toggle("hidden", state.mode !== "i2v");
    fillModels();
  })
);

// --- slider ---
const bind = (id, out, fmt = (v) => v) => {
  const el = $(id);
  const upd = () => ($(out).textContent = fmt(el.value));
  el.addEventListener("input", upd);
  upd();
};
bind("#seconds", "#secVal", (v) => v + "s");
bind("#steps", "#stepVal");
bind("#guidance", "#cfgVal");

// --- upload ---
const drop = $("#drop");
async function uploadFile(f) {
  if (!f) return;
  $("#err").textContent = "";
  const fd = new FormData();
  fd.append("file", f);
  try {
    $("#dropText").textContent = "Caricamento…";
    const r = await api("/api/upload", { method: "POST", body: fd });
    state.image = r.image;
    $("#preview").src = r.url;
    $("#preview").hidden = false;
    $("#dropText").hidden = true;
  } catch (e) {
    $("#dropText").textContent = "Trascina un'immagine o clicca per caricarla";
    $("#err").textContent = e.message;
  }
}
$("#file").addEventListener("change", (e) => uploadFile(e.target.files[0]));
drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
drop.addEventListener("dragleave", () => drop.classList.remove("over"));
drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); uploadFile(e.dataTransfer.files[0]); });

// --- submit ---
$("#form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("#err").textContent = "";
  if (state.mode === "i2v" && !state.image) {
    $("#err").textContent = "Carica prima un'immagine.";
    return;
  }
  const seed = $("#seed").value;
  const body = {
    prompt: $("#prompt").value,
    model: $("#model").value,
    camera: state.camera,
    style: state.style,
    aspect: $("#aspect").value,
    seconds: +$("#seconds").value,
    steps: +$("#steps").value,
    guidance: +$("#guidance").value,
    seed: seed === "" ? null : +seed,
    negative: $("#negative").value,
    image: state.mode === "i2v" ? state.image : null,
    lora: $("#lora").value.trim() || null,
    lora_scale: +$("#loraScale").value,
  };
  $("#go").disabled = true;
  try {
    const job = await api("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    state.selected = job.id;
    refresh();
  } catch (err) {
    $("#err").textContent = err.message;
  } finally {
    $("#go").disabled = false;
  }
});

// --- gallery ---
let lastSig = "";
async function refresh() {
  let jobs;
  try { jobs = await api("/api/jobs"); } catch { return; }
  const sig = JSON.stringify(jobs.map((j) => [j.id, j.status, Math.round(j.progress * 50), j.queue_position]));
  if (sig === lastSig) return;
  lastSig = sig;
  $("#count").textContent = jobs.length ? `${jobs.length} video` : "";
  const g = $("#gallery");
  g.innerHTML = "";
  for (const j of jobs) g.appendChild(card(j));
  const sel = jobs.find((j) => j.id === state.selected) || jobs.find((j) => j.status === "done");
  if (sel) show(sel);
}

function statusText(j) {
  if (j.status === "queued") return `In coda · posizione ${j.queue_position}`;
  if (j.status === "running") return `Generazione ${Math.round(j.progress * 100)}%`;
  if (j.status === "error") return "Errore";
  return `${j.width}×${j.height} · ${(j.frames / j.fps).toFixed(1)}s · seed ${j.seed}`;
}

function card(j) {
  const c = document.createElement("div");
  c.className = "card " + j.status;
  const thumb = document.createElement("div");
  thumb.className = "thumb";
  if (j.thumb_url) thumb.style.backgroundImage = `url(${j.thumb_url})`;
  else thumb.textContent = j.status === "error" ? j.error : statusText(j);
  const bar = document.createElement("div");
  bar.className = "bar";
  bar.innerHTML = `<i style="width:${j.status === "done" ? 100 : Math.round(j.progress * 100)}%"></i>`;
  const info = document.createElement("div");
  info.className = "info";
  const p = document.createElement("p");
  p.textContent = j.prompt;
  const s = document.createElement("small");
  s.textContent = statusText(j);
  info.append(p, s);
  const del = document.createElement("button");
  del.className = "del";
  del.title = "Elimina";
  del.textContent = "✕";
  del.onclick = async (e) => {
    e.stopPropagation();
    if (!confirm("Eliminare questo video?")) return;
    await api(`/api/jobs/${j.id}`, { method: "DELETE" });
    if (state.selected === j.id) state.selected = null;
    lastSig = "";
    refresh();
  };
  c.append(thumb, bar, info, del);
  c.onclick = () => { state.selected = j.id; show(j); reuse(j); };
  return c;
}

let shownId = null;
function show(j) {
  const v = $("#viewer");
  if (j.status !== "done") {
    shownId = null;
    v.innerHTML = `<div class="empty"><div class="orb"></div><p></p></div>`;
    v.querySelector("p").textContent = j.status === "error" ? j.error : statusText(j);
    return;
  }
  if (shownId === j.id) return;
  shownId = j.id;
  v.innerHTML = `<video controls autoplay loop muted playsinline></video><div class="meta"><p></p><a download>Scarica</a></div>`;
  v.querySelector("video").src = j.video_url;
  v.querySelector("p").textContent = j.final_prompt;
  v.querySelector("a").href = j.video_url;
}

// cliccando una card si ricaricano i parametri per rifarla o variarla
function reuse(j) {
  $("#prompt").value = j.prompt;
  state.camera = j.camera;
  state.style = j.style;
  chips($("#cameras"), state.catalog.cameras, "camera");
  chips($("#styles"), state.catalog.styles, "style");
  $("#aspect").value = j.aspect;
}

init().catch((e) => ($("#err").textContent = "Server non raggiungibile: " + e.message));
