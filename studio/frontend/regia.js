// Regia: film → shot → clip Wan 2.2 → film montato.
const rg = { video: null, shots: [], audio: null, size: [1280, 544] };
const R = (s) => document.querySelector(s);

R("#rgSoglia").addEventListener("input", (e) => (R("#rgSogliaVal").textContent = e.target.value));

async function rgUpload(file) {
  const fd = new FormData();
  fd.append("file", file);
  return (await api("/api/upload", { method: "POST", body: fd })).image;
}

function rgErr(msg) { R("#rgErr").textContent = msg || ""; }

R("#rgTrova").addEventListener("click", async () => {
  const f = R("#rgVideo").files[0];
  if (!f) return rgErr("Scegli prima il film sorgente.");
  rgErr("");
  const btn = R("#rgTrova");
  btn.disabled = true;
  btn.textContent = "Carico e cerco i tagli…";
  try {
    rg.video = await rgUpload(f);
    rg.size = R("#rgFormato").value.split("x").map(Number);
    const d = await api("/api/shots", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ video: rg.video, threshold: +R("#rgSoglia").value, width: rg.size[0], height: rg.size[1] }),
    });
    rg.shots = d.shots.map((s) => ({ ...s, prompt: "", job: null, status: "", use: true }));
    rgRender();
    R("#rgAzioni").classList.remove("hidden");
  } catch (e) { rgErr(e.message); }
  btn.disabled = false;
  btn.textContent = "Trova gli shot";
});

function rgRender() {
  const box = R("#rgShots");
  box.innerHTML = "";
  rg.shots.forEach((s, i) => {
    const el = document.createElement("div");
    el.className = "shot";
    const media = s.video_url
      ? `<video src="${s.video_url}" muted loop playsinline controls></video>`
      : `<img src="${s.image_url}" alt="Shot ${i + 1}">`;
    el.innerHTML = `${media}
      <div class="meta"><span>Shot ${s.shot + 1}${s.part ? " · parte " + (s.part + 1) : ""}</span><span>${s.start.toFixed(2)}s · ${s.dur.toFixed(2)}s</span></div>
      <textarea placeholder="Cosa succede in questo shot (in inglese funziona meglio)…">${s.prompt}</textarea>
      <div class="acts"><button type="button">Genera</button><span>${s.status}</span>
        <label title="Se tolto, nel montaggio resta lo shot originale"><input type="checkbox" ${s.use ? "checked" : ""}>usa la clip</label></div>`;
    el.querySelector("textarea").addEventListener("input", (e) => (s.prompt = e.target.value));
    el.querySelector("input").addEventListener("change", (e) => (s.use = e.target.checked));
    el.querySelector("button").addEventListener("click", () => rgGenera(s));
    box.appendChild(el);
  });
}

async function rgGenera(s) {
  if (!s.prompt.trim()) { s.status = "scrivi un prompt"; return rgRender(); }
  const stile = R("#rgStile").value.trim();
  const aspect = rg.size[0] === 1280 && rg.size[1] === 544 ? "2.35:1" : rg.size[0] > rg.size[1] ? "16:9" : "9:16";
  try {
    const j = await api("/api/generate", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: stile ? `${s.prompt.trim()}. ${stile}` : s.prompt.trim(), model: "wan2.2-i2v-a14b", aspect,
        image: s.image, num_frames: s.frames, steps: +R("#rgPassi").value, fast: true, seed: 1975,
      }),
    });
    s.job = j.id;
    s.status = "in coda";
  } catch (e) { s.status = e.message; }
  rgRender();
}

R("#rgGeneraTutti").addEventListener("click", async () => {
  for (const s of rg.shots) if (s.use && !s.job && s.prompt.trim()) await rgGenera(s);
});

setInterval(async () => {
  let changed = false;
  for (const s of rg.shots) {
    if (!s.job || s.video_url) continue;
    const j = await api(`/api/jobs/${s.job}`).catch(() => null);
    if (!j) continue;
    const st = j.status === "done" ? "pronta" : j.status === "error" ? "errore: " + j.error : `${j.status} ${Math.round(j.progress * 100)}%`;
    if (j.video_url) s.video_url = j.video_url;
    if (st !== s.status || j.video_url) { s.status = st; changed = true; }
  }
  if (changed) rgRender();
}, 3000);

async function rgAudio() {
  const a = R("#rgAudio").files[0];
  if (!a) return rg.video;
  if (rg.audioFile !== a) { rg.audioFile = a; rg.audio = await rgUpload(a); }
  return rg.audio;
}

// taglia a ritmo: ogni confine tra shot va sul battito o sull'attacco più vicino della musica
R("#rgRitmo").addEventListener("click", async () => {
  rgErr("");
  if (!rg.shots.length) return rgErr("Prima trova gli shot.");
  try {
    let t = 0;
    const cuts = rg.shots.slice(0, -1).map((s) => (t += s.dur));
    const b = await api("/api/beats", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audio: await rgAudio(), cuts, tolerance: 0.4 }),
    });
    const fine = rg.shots.reduce((a, s) => a + s.dur, 0);
    const conf = [0, ...b.cuts, fine];
    rg.shots.forEach((s, i) => { s.dur = Math.max(0.3, +(conf[i + 1] - conf[i]).toFixed(3)); });
    R("#rgTempo").textContent = `♩ ${b.tempo} BPM · ${b.onsets.length} attacchi · tagli agganciati`;
    rgRender();
  } catch (e) { rgErr(e.message); }
});

R("#rgMonta").addEventListener("click", async () => {
  rgErr("");
  const segments = rg.shots.map((s) =>
    s.use && s.video_url ? { job: s.job, dur: s.dur } : { upload: rg.video, start: s.start, dur: s.dur });
  // più didascalie separate da ";" — testo · inizio · fine [· font · colore]
  const captions = [];
  for (const riga of R("#rgDidascalia").value.split(";")) {
    const d = riga.split("·").map((x) => x.trim());
    if (!d[0] || d.length < 3) continue;
    const c = { text: d[0], start: +d[1], end: +d[2], shadow: true };
    if (d[3]) { c.font = d[3]; c.size = 96; c.x = "(w-text_w)/2"; c.y = "h*0.70"; }
    if (d[4]) c.color = d[4];
    captions.push(c);
  }
  try {
    const audio = await rgAudio();
    let m = await api("/api/montage", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ segments, audio, captions, width: 1920, height: Math.round(1920 * rg.size[1] / rg.size[0] / 2) * 2 }),
    });
    const film = R("#rgFilm");
    film.classList.remove("hidden");
    while (m.status === "queued" || m.status === "running") {
      film.innerHTML = `<div class="empty"><p>Montaggio ${Math.round(m.progress * 100)}%…</p></div>`;
      await new Promise((r) => setTimeout(r, 2000));
      m = await api(`/api/montage/${m.id}`);
    }
    if (m.status === "error") throw new Error(m.error);
    film.innerHTML = `<video src="${m.video_url}" controls playsinline></video>`;
  } catch (e) { rgErr(e.message); }
});
