import {
  coverageSummary, coverageMeta, findQuote, safeDoiUrl, panelRect, statusLabel, isUnfinished,
} from "./logic.js";

const FIXTURE = new URLSearchParams(location.search).get("fixture") === "1";
const FIXTURE_ID = "sample591";
const PROFILES = [["undergraduate", "Undergraduate"], ["phd", "PhD"], ["expert", "Expert"]];
const POLL_MS = 3000;

const $ = (sel) => document.querySelector(sel);
const state = {
  papers: [], selected: null, result: null, resultFor: null, profile: "phd",
  step: 0, pdfNames: new Set(), resending: new Set(), loadingResult: false, health: null,
  fixture: null, pollTimer: null, lastKey: "",
};

/* ---------- tiny DOM helper ---------- */
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "dataset") for (const [dk, dv] of Object.entries(v)) el.dataset[dk] = dv;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  return el;
}
function say(msg, kind = "") {
  const n = $("#notices");
  n.replaceChildren(msg ? h("div", { class: "box " + kind }, msg) : "");
}

/* ---------- preferences ---------- */
const prefs = { fs: Number(localStorage.getItem("rt.fs")) || 17, dys: localStorage.getItem("rt.dys") === "1" };
function applyPrefs() {
  document.documentElement.style.setProperty("--fs", prefs.fs + "px");
  document.body.classList.toggle("dys", prefs.dys);
  $("#dys").setAttribute("aria-pressed", String(prefs.dys));
  localStorage.setItem("rt.fs", String(prefs.fs));
  localStorage.setItem("rt.dys", prefs.dys ? "1" : "0");
}

/* ---------- IndexedDB: the reader's PDFs never leave the browser except for analysis ---------- */
let dbp = null;
function idb() {
  if (!dbp) dbp = new Promise((res, rej) => {
    const r = indexedDB.open("reteach-paper", 1);
    r.onupgradeneeded = () => r.result.createObjectStore("pdfs");
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
  return dbp;
}
async function pdfPut(id, blob, name) {
  try {
    const db = await idb();
    await new Promise((res, rej) => { const t = db.transaction("pdfs", "readwrite"); t.objectStore("pdfs").put({ blob, name }, id); t.oncomplete = res; t.onerror = () => rej(t.error); });
    state.pdfNames.add(id);
  } catch (e) { say("This browser would not store the PDF, so figures cannot be drawn after a reload.", "warn"); }
}
async function pdfGet(id) {
  try {
    const db = await idb();
    return await new Promise((res, rej) => { const q = db.transaction("pdfs").objectStore("pdfs").get(id); q.onsuccess = () => res(q.result || null); q.onerror = () => rej(q.error); });
  } catch (e) { return null; }
}
async function pdfDelete(id) {
  try {
    const db = await idb();
    await new Promise((res) => { const t = db.transaction("pdfs", "readwrite"); t.objectStore("pdfs").delete(id); t.oncomplete = res; t.onerror = res; });
  } catch (e) { /* nothing stored */ }
  state.pdfNames.delete(id); docCache.delete(id);
}
async function pdfKeys() {
  try {
    const db = await idb();
    return await new Promise((res) => { const q = db.transaction("pdfs").objectStore("pdfs").getAllKeys(); q.onsuccess = () => res(q.result); q.onerror = () => res([]); });
  } catch (e) { return []; }
}

/* ---------- pdf.js (vendored, Apache-2.0) ---------- */
let pdfjsP = null;
function pdfjs() {
  if (!pdfjsP) pdfjsP = import("./vendor/pdfjs/pdf.min.js").then((m) => {
    m.GlobalWorkerOptions.workerSrc = new URL("./vendor/pdfjs/pdf.worker.min.js", import.meta.url).href;
    return m;
  });
  return pdfjsP;
}
const docCache = new Map();
function getDoc(id) {
  if (!docCache.has(id)) {
    docCache.set(id, (async () => {
      const rec = await pdfGet(id);
      if (!rec) return null;
      const lib = await pdfjs();
      return lib.getDocument({ data: await rec.blob.arrayBuffer() }).promise;
    })().catch((e) => { docCache.delete(id); throw e; }));
  }
  return docCache.get(id);
}
/** Draw a rect of one page (PDF points, top-left origin) into a canvas, sharp at devicePixelRatio. */
async function drawRect(doc, pageIndex, rect, canvas, cssWidth) {
  const page = await doc.getPage(pageIndex + 1);
  const [x0, y0, x1, y1] = rect;
  const w = x1 - x0;
  const hgt = y1 - y0;
  const dpr = window.devicePixelRatio || 1;
  const scale = (cssWidth / w) * dpr;
  canvas.width = Math.max(1, Math.round(w * scale));
  canvas.height = Math.max(1, Math.round(hgt * scale));
  const viewport = page.getViewport({ scale, offsetX: -x0 * scale, offsetY: -y0 * scale });
  await page.render({ canvasContext: canvas.getContext("2d"), viewport, background: "#ffffff" }).promise;
}

/* ---------- API ---------- */
async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok && r.status !== 204) {
    let detail = "";
    try { detail = (await r.json()).detail || ""; } catch (e) { /* not json */ }
    throw new Error(`${r.status} ${detail}`.trim());
  }
  return r.status === 204 ? null : r.json();
}
async function loadFixture() {
  if (!state.fixture) state.fixture = await (await fetch("fixture.json")).json();
  return state.fixture;
}
function fixtureItem(fx) {
  return { paper_id: FIXTURE_ID, name: "Sample paper (fixture)", title: fx.paper.title, status: fx.status, stage: fx.status, done: 0, total: 0, note: "", error: "", queue_position: 0, profile: fx.profile, added_at: "" };
}

async function refreshPapers() {
  try {
    if (FIXTURE) { state.papers = [fixtureItem(await loadFixture())]; }
    else state.papers = await api("/api/papers");
    state.offline = false;
  } catch (e) { state.offline = true; }
  if (!state.selected && state.papers.length) state.selected = state.papers[0].paper_id;
  if (state.selected && !state.papers.some((p) => p.paper_id === state.selected)) { state.selected = state.papers[0] ? state.papers[0].paper_id : null; state.result = null; }
  renderLibrary();
  autoResend();
  const cur = currentItem();
  const moving = cur && (cur.status === "running" || cur.status === "queued");
  const key = cur ? [cur.paper_id, cur.status, state.profile, moving ? `${cur.stage}:${cur.done}` : ""].join("|") : "";
  if (key !== state.lastKey) { state.lastKey = key; await loadResult(); }
  schedulePoll();
}
function schedulePoll() {
  clearTimeout(state.pollTimer);
  if (FIXTURE) return;
  if (state.papers.some(isUnfinished) || state.offline) state.pollTimer = setTimeout(refreshPapers, POLL_MS);
}
function currentItem() { return state.papers.find((p) => p.paper_id === state.selected) || null; }

async function loadResult() {
  const cur = currentItem();
  if (!cur) { state.result = null; renderMain(); return; }
  try {
    if (FIXTURE) { state.result = await loadFixture(); }
    else {
      const r = await api(`/api/papers/${encodeURIComponent(cur.paper_id)}?profile=${encodeURIComponent(state.profile)}`);
      state.result = r.result;
    }
  } catch (e) { state.result = null; }
  if (state.resultFor !== cur.paper_id) state.step = 0;
  state.resultFor = cur.paper_id;
  state.step = Math.min(state.step, Math.max(0, stepsOf(state.result).length - 1));
  renderMain();
}
function stepsOf(r) { return (r && r.walkthrough && r.walkthrough.steps) || []; }

async function autoResend() {
  for (const p of state.papers) {
    if (p.status !== "needs_upload" || state.resending.has(p.paper_id)) continue;
    const rec = await pdfGet(p.paper_id);
    if (!rec) continue;
    state.resending.add(p.paper_id);
    const fd = new FormData(); fd.append("file", rec.blob, rec.name || p.name || "paper.pdf");
    try { await api(`/api/papers/${encodeURIComponent(p.paper_id)}/resend`, { method: "POST", body: fd }); setTimeout(refreshPapers, 500); }
    catch (e) { say("Could not send your saved PDF again: " + e.message, "bad"); state.resending.delete(p.paper_id); }
  }
}

/* ---------- uploads ---------- */
async function addFiles(fileList) {
  const files = [...fileList].filter((f) => f.type === "application/pdf" || /\.pdf$/i.test(f.name));
  if (!files.length) { say("Those were not PDF files.", "warn"); return; }
  if (FIXTURE) {
    await pdfPut(FIXTURE_ID, files[0], files[0].name);
    docCache.delete(FIXTURE_ID);
    say("Attached for the sample paper. Figures are drawn from your copy.", "ok");
    state.selected = FIXTURE_ID; renderMain(); return;
  }
  const fd = new FormData();
  for (const f of files) fd.append("files", f, f.name);
  fd.append("profile", state.profile);
  say(`Uploading ${files.length} PDF${files.length > 1 ? "s" : ""}…`);
  try {
    const r = await api("/api/papers", { method: "POST", body: fd });
    const rej = new Set((r.rejected || []).map((x) => x.name));
    const accepted = files.filter((f) => !rej.has(f.name));
    for (let i = 0; i < r.papers.length; i++) {
      const f = accepted.length === r.papers.length ? accepted[i] : files.find((x) => x.name === r.papers[i].name);
      if (f) await pdfPut(r.papers[i].paper_id, f, f.name);
    }
    if (r.papers[0]) { state.selected = r.papers[0].paper_id; state.result = null; state.lastKey = ""; }
    say((r.rejected || []).length ? "Not accepted: " + r.rejected.map((x) => `${x.name} (${x.reason})`).join("; ") : "", "warn");
  } catch (e) { say("Upload failed: " + e.message, "bad"); }
  await refreshPapers();
}
async function attachFor(id, file) {
  await pdfPut(id, file, file.name); docCache.delete(id);
  const cur = currentItem();
  if (cur && cur.status === "needs_upload" && !FIXTURE) { state.resending.delete(id); await autoResend(); await refreshPapers(); }
  else renderMain();
}
function pickPdf(cb, multiple = false) {
  const inp = h("input", { type: "file", accept: "application/pdf,.pdf", hidden: true });
  if (multiple) inp.multiple = true;
  inp.addEventListener("change", () => inp.files.length && cb(inp.files));
  document.body.append(inp); inp.click(); setTimeout(() => inp.remove(), 60000);
}

/* ---------- library ---------- */
function renderLibrary() {
  const ul = $("#library");
  ul.replaceChildren(...state.papers.map((p) => {
    const bad = ["failed", "blocked"].includes(p.status);
    const ok = ["done", "partial"].includes(p.status);
    const pct = p.status === "running" && p.total ? Math.round((100 * p.done) / p.total) : null;
    const row = h("li", { class: "lib-row" + (p.paper_id === state.selected ? " current" : "") },
      h("button", { type: "button", class: "lib-open", "aria-current": p.paper_id === state.selected ? "true" : false, onclick: () => selectPaper(p.paper_id) },
        h("span", { class: "lib-title", text: p.title || p.name || p.paper_id }),
        h("span", { class: "lib-status " + (bad ? "bad" : ok ? "ok" : "") }, (bad ? "⚠ " : ok ? "✔ " : "") + statusLabel(p)),
        pct != null ? h("span", { class: "bar", role: "progressbar", "aria-valuenow": pct, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": "Progress" }, h("i", { style: `width:${pct}%` })) : null),
      h("button", { type: "button", class: "lib-del", "aria-label": "Remove " + (p.title || p.name), title: "Remove", onclick: () => removePaper(p) }, "×"));
    return row;
  }));
  const hl = $("#health");
  hl.textContent = FIXTURE ? "Sample mode: no server needed." : state.offline ? "The server is not answering. Retrying." : "";
}
async function selectPaper(id) {
  state.selected = id; state.result = null; state.step = 0; state.lastKey = "";
  document.body.classList.remove("lib-open");
  const cur = currentItem(); if (cur && cur.profile) state.profile = cur.profile;
  renderLibrary(); renderMain(); await refreshPapers();
}
async function removePaper(p) {
  if (!confirm(`Remove "${p.title || p.name}" from your library? Your copy of the PDF is deleted from this browser too.`)) return;
  if (FIXTURE) { await pdfDelete(p.paper_id); renderMain(); return; }
  try { await api(`/api/papers/${encodeURIComponent(p.paper_id)}`, { method: "DELETE" }); } catch (e) { say("Could not remove it: " + e.message, "bad"); return; }
  await pdfDelete(p.paper_id);
  if (state.selected === p.paper_id) { state.selected = null; state.result = null; }
  state.lastKey = "x"; await refreshPapers(); renderMain();
}

/* ---------- main view ---------- */
function renderMain() {
  const main = $("#main");
  const cur = currentItem();
  main.replaceChildren();
  if (!cur) { main.append(emptyState()); return; }
  const r = state.result;
  const alive = cur.status === "running" || cur.status === "queued";
  if (!r || (r.status === "working" && !alive)) { main.append(pendingView(cur)); return; }
  main.append(paperView(cur, r));
  drawAllFigures();
}

function emptyState() {
  const dz = h("div", { class: "dropzone", role: "button", tabindex: "0", "aria-label": "Drop PDFs here, or press Enter to choose files", onclick: () => pickPdf(addFiles, true),
    onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pickPdf(addFiles, true); } } },
    h("strong", { text: "Drop one or more scientific papers (PDF) here" }), h("span", { text: "or click to choose files" }));
  return h("div", { class: "empty" },
    h("p", { class: "lead", text: "ReTeach Paper reads a scientific paper the way a senior researcher would and teaches it to you step by step, figure by figure, so you understand it without reading every page." }),
    dz, h("p", { class: "privacy", text: "Your PDF stays in this browser; the server analyses it and deletes it." }));
}

function pendingView(cur) {
  const box = h("div", {});
  const s = cur.status;
  box.append(h("h2", { class: "title", text: cur.title || cur.name }));
  if (s === "needs_upload") {
    box.append(h("div", { class: "box warn" }, h("h3", { text: "The server needs your PDF again" }),
      h("p", { text: "It has no copy of this paper any more, and your browser has none saved either. Choose the PDF to continue." }),
      h("button", { type: "button", class: "btn primary", onclick: () => pickPdf((fl) => resendFile(cur, fl[0])) }, "Choose the PDF")));
  } else if (s === "failed" || s === "blocked") {
    box.append(h("div", { class: "box bad" }, h("h3", { text: s === "blocked" ? "This paper could not be taught" : "Something went wrong reading this paper" }),
      h("p", { text: (s === "blocked" ? "The analysis was blocked. " : "The analysis stopped before it finished. ") + (cur.note || "") }),
      cur.error ? h("pre", { style: "white-space:pre-wrap;font-size:.8rem", text: cur.error }) : null,
      h("button", { type: "button", class: "btn", onclick: () => pickPdf((fl) => resendFile(cur, fl[0])) }, "Try again with a PDF")));
  } else {
    const pct = cur.total ? Math.round((100 * cur.done) / cur.total) : null;
    box.append(h("div", { class: "box", role: "status" }, h("h3", { text: statusLabel(cur) }),
      cur.note ? h("p", { text: cur.note }) : null,
      pct != null ? h("div", { class: "bar" }, h("i", { style: `width:${pct}%` })) : null,
      h("p", { class: "loading", text: "This can take several minutes for a long paper. You can add more papers or switch away; this page updates by itself." })));
  }
  return box;
}
async function resendFile(cur, file) {
  await pdfPut(cur.paper_id, file, file.name); state.resending.add(cur.paper_id);
  const fd = new FormData(); fd.append("file", file, file.name);
  try { await api(`/api/papers/${encodeURIComponent(cur.paper_id)}/resend`, { method: "POST", body: fd }); }
  catch (e) { say("Could not send the PDF: " + e.message, "bad"); }
  state.resending.delete(cur.paper_id); await refreshPapers();
}

/* ---------- paper view ---------- */
function paperView(cur, r) {
  const w = r.walkthrough || {};
  const root = h("div", {});
  root.append(header(cur, r));
  if (r.status === "working") {
    root.append(workingBanner(cur, w));
    if (w.steps && w.steps.length) root.append(stepSection(r));
    return root;
  }
  root.append(...warnings(cur, r));
  if (!w.steps || !w.steps.length) {
    root.append(h("div", { class: "box warn" }, h("h3", { text: "No walkthrough was produced" }), h("p", { text: "The analysis ended without any teaching steps. See the notes above." })));
    return root;
  }
  root.append(triage(r), needToKnow(r), stepSection(r), coverageSection(r), assessmentSection(r), exportBar(r));
  return root;
}

function workingBanner(cur, w) {
  const pct = cur.total ? Math.round((100 * cur.done) / cur.total) : null;
  const taught = w.taught || 0;
  const lead = taught
    ? `${taught} step${taught === 1 ? "" : "s"} fully taught so far. The rest show each figure's own caption until their teaching is written.`
    : "While the paper is read, each figure is shown with its own caption. Each step is replaced by its full teaching as soon as it is written.";
  return h("div", { class: "box", role: "status" }, h("h3", { text: "Still working: " + statusLabel(cur) }),
    h("p", { text: lead }),
    pct != null ? h("div", { class: "bar" }, h("i", { style: `width:${pct}%` })) : null,
    h("p", { class: "meta", text: "This page updates by itself. You can switch to another paper meanwhile." }));
}

function header(cur, r) {
  const p = r.paper || {};
  const doi = safeDoiUrl(p.doi);
  const authors = (p.authors || []).slice(0, 4).map((a) => `${a[1] || ""} ${a[0] || ""}`.trim()).join(", ") + ((p.authors || []).length > 4 ? " et al." : "");
  const prof = h("div", { class: "profile", role: "radiogroup", "aria-label": "Reader profile" },
    PROFILES.map(([k, label]) => h("button", { type: "button", role: "radio", "aria-checked": String(k === state.profile), onclick: () => setProfile(k) }, label)));
  return h("header", {},
    h("h2", { class: "title", id: "paper-title", text: p.title || cur.title || cur.name }),
    h("div", { class: "meta" },
      authors ? h("span", { text: authors }) : null,
      p.journal ? h("span", { text: p.journal }) : null,
      p.year ? h("span", { text: String(p.year) }) : null,
      doi ? h("a", { href: doi, target: "_blank", rel: "noopener noreferrer", text: "DOI" }) : null,
      p.licence ? h("span", { text: "Licence: " + p.licence }) : null),
    h("p", {}, h("span", { class: "meta" }, "Explained for: "), prof));
}
async function setProfile(k) {
  if (k === state.profile) return;
  state.profile = k;
  if (FIXTURE) { say("The sample has one prepared version; a real paper is re-taught for each profile.", ""); renderMain(); return; }
  const cur = currentItem(); if (!cur) return;
  try { await api(`/api/papers/${encodeURIComponent(cur.paper_id)}/profile`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ profile: k }) }); } catch (e) { say("Could not switch profile: " + e.message, "bad"); }
  state.lastKey = ""; await refreshPapers();
}

function warnings(cur, r) {
  const out = [];
  const p = r.paper || {};
  const w = (t, items, kind = "warn") => out.push(h("div", { class: "box " + kind, role: kind === "bad" ? "alert" : null }, h("h3", { text: t }), h("ul", {}, items.map((x) => h("li", { text: x })))));
  if (r.fixture) out.push(h("div", { class: "box warn" }, h("h3", { text: "Sample data" }), h("p", { text: "This is a short, fixed sample used to test the page. It teaches two steps; the sentences are quoted from an open-access paper." }), h("p", { text: "Attach your own copy of the PDF to see the figures drawn." }), h("button", { type: "button", class: "btn", onclick: () => pickPdf(addFiles) }, "Attach the PDF")));
  if (r.status === "blocked") w("This paper was blocked", ["The tool would not teach this paper. " + (cur.note || "") ].concat(r.problems || []), "bad");
  else if (r.status === "failed") w("The analysis failed", ["Something went wrong, so what follows is incomplete or missing. " + (cur.error || cur.note || "")].concat(r.problems || []), "bad");
  else if (r.status === "partial") out.push(h("div", { class: "box warn" }, h("h3", { text: "Partly finished" }), h("p", { text: "Some parts could not be completed. Anything missing is marked, never silently skipped." })));
  if (p.may_display_figures === false) w("Figures are not shown", ["The paper's licence does not let us display its figures. Open the paper to see them; the steps still refer to each panel."]);
  if ((p.gaps || []).length) w("Gaps in what we could read", p.gaps.map((g) => g.detail || g.kind));
  const sup = (p.supplementary || []).filter((s) => !s.available);
  if (sup.length) w("Supplementary material we do not have", sup.map((s) => `${s.label}: ${s.description || ""}`));
  const probs = (r.problems || []).filter((x) => r.status !== "blocked" && r.status !== "failed");
  if (probs.length) w("Problems found", probs);
  const dropped = ((r.analysis && r.analysis.dropped) || []);
  if (dropped.length) w("Statements we removed because they failed a check", dropped.map((d) => `${d.text} (${d.problem})`));
  return out;
}

function triage(r) {
  const t = r.walkthrough.triage || {};
  return h("section", { class: "block", "aria-labelledby": "h-triage" }, h("h3", { id: "h-triage", text: "The paper in brief" }),
    h("div", { class: "triage" }, [["What", "what"], ["Why it matters", "why"], ["How they did it", "how"]].map(([label, k]) => h("div", { class: "box" }, h("h4", { text: label }), sentences(r, t[k] || [])))));
}
function needToKnow(r) {
  const items = r.walkthrough.need_to_know || [];
  if (!items.length) return h("span");
  return h("section", { class: "block", "aria-labelledby": "h-ntk" }, h("h3", { id: "h-ntk", text: "What you need to know first" }),
    items.map((it) => h("div", { class: "box" }, h("h4", { text: it.term }), sentences(r, it.explanation || []))));
}

/* ---------- sentences, provenance, "I didn't get this" ---------- */
const FALLBACK_LABEL = { caption: "figure caption", body: "the paper's text", methods: "Methods", image: "read from the figure image (approximate)", supplement: "supplementary material", assessment: "our assessment", background: "background" };
function sentences(r, list, opts = {}) {
  const wrap = h("div", { class: "sents" });
  for (const s of list) wrap.append(sentence(r, s, opts));
  return wrap;
}
function sentence(r, s, opts) {
  const ev = s.evidence || "body";
  const label = s.label || FALLBACK_LABEL[ev] || ev;
  const id = "prov-" + Math.random().toString(36).slice(2, 9);
  const chip = h("button", { type: "button", class: "chip " + ev, "aria-expanded": "false", "aria-controls": id, title: "Where this comes from" },
    (ev === "image" ? "≈ " : ev === "assessment" ? "★ " : "") + label + (s.approximate && ev !== "image" ? " (approximate)" : ""));
  const el = h("div", { class: "sent", "data-evidence": ev, "data-fact-ids": (s.facts || []).join(" "), "data-panel": opts.panelId || false },
    h("span", { class: "txt", text: s.text }), chip);
  let panel = null;
  chip.addEventListener("click", () => {
    if (panel) { panel.remove(); panel = null; chip.setAttribute("aria-expanded", "false"); return; }
    panel = provPanel(r, s, ev, id); el.after(panel); chip.setAttribute("aria-expanded", "true");
  });
  return el;
}
function provPanel(r, s, ev, id) {
  const box = h("div", { class: "prov", id, role: "group", "aria-label": "Source of this sentence" });
  const facts = (s.facts || []).map((f) => (r.facts || {})[f]).filter(Boolean);
  if (!facts.length) box.append(h("p", { class: "nofact", text: "No fact is attached to this sentence." }));
  if (ev === "image") box.append(h("p", { class: "note", text: "Read from the figure image by a model. Values are approximate. Check the figure yourself." }));
  if (ev === "assessment") box.append(h("p", { class: "note", text: "Our assessment, not a statement made by the paper's authors." }));
  for (const f of facts) {
    const part = h("div", {}, h("div", {}, h("strong", { text: f.label || FALLBACK_LABEL[f.evidence] || f.evidence }), f.about ? ` · about ${f.about}` : ""));
    const spans = (f.span_ids || []).map((i) => (r.spans || {})[i]).filter(Boolean);
    if (!spans.length) part.append(h("p", { text: f.evidence === "background" ? "Background knowledge or an analogy, not a quotation from the paper." : "No passage of the paper is quoted for this." }));
    for (const sp of spans) {
      const q = findQuote(sp.text, f.quote);
      const bq = h("blockquote", {});
      if (q) bq.append(sp.text.slice(0, q[0]), h("mark", { text: sp.text.slice(q[0], q[1]) }), sp.text.slice(q[1]));
      else bq.append(sp.text);
      part.append(h("div", { class: "meta", text: "Source passage" + (sp.section ? " (" + sp.section + ")" : "") }), bq);
      if (f.quote && !q) part.append(h("p", { class: "nofact", text: "The quoted words were not found verbatim in this passage." }));
    }
    box.append(part);
  }
  box.append(didntGet(s.facts || [], "this sentence"));
  return box;
}
function didntGet(factIds, what) {
  const out = h("span", {});
  const btn = h("button", { type: "button", class: "btn link dig", "data-fact-ids": factIds.join(" "), onclick: () => explainInto(out, factIds) }, "I didn't get this");
  return h("div", {}, btn, out);
}

/* ---------- step navigator ---------- */
function stepSection(r) {
  const steps = stepsOf(r);
  const sec = h("section", { class: "block", "aria-labelledby": "h-steps", id: "steps" });
  const body = h("div", { class: "step", id: "step-body", tabindex: "-1" });
  const list = h("ol", { class: "steplist", "aria-label": "All steps" });
  const count = h("span", { class: "count", "aria-live": "polite" });
  const prev = h("button", { type: "button", class: "btn", onclick: () => go(state.step - 1) }, "← Previous");
  const next = h("button", { type: "button", class: "btn primary", onclick: () => go(state.step + 1) }, "Next →");
  function go(i, focus = true) {
    if (i < 0 || i >= steps.length) return;
    state.step = i; paint(); drawAllFigures();
    if (focus) body.focus({ preventScroll: false });
  }
  function paint() {
    count.textContent = `Step ${state.step + 1} of ${steps.length}`;
    prev.disabled = state.step === 0; next.disabled = state.step === steps.length - 1;
    list.replaceChildren(...steps.map((s, i) => h("li", {}, h("button", { type: "button", "aria-current": i === state.step ? "step" : false, onclick: () => go(i) },
      h("span", { class: "n", text: s.number + "." }), s.question))));
    body.replaceChildren(stepBody(r, steps[state.step]));
  }
  sec._go = go;
  paint();
  sec.append(h("h3", { id: "h-steps", text: "The walkthrough" }),
    h("div", { class: "stepnav" }, prev, count, next, h("span", { class: "meta", text: "Tip: use the left and right arrow keys." })),
    list, body);
  return sec;
}

function stepBody(r, s) {
  const box = h("article", { "aria-label": `Step ${s.number}` });
  box.append(h("h3", { text: `${s.number}. ${s.question}` }));
  if (s.status === "preview") box.append(h("div", { class: "box warn" }, h("h4", { text: "Preview: the caption only" }), h("p", { text: "This is the figure's own caption, word for word. The step that teaches it is still being written." })));
  if (s.status === "facts_only") box.append(h("div", { class: "box warn" }, h("h4", { text: "Plain facts only" }), h("p", { text: "The written explanation for this step did not pass our checks, so only the verified facts are shown, without the connecting prose." })));
  for (const p of s.problems || []) box.append(h("div", { class: "box warn" }, p));
  const part = (title, list) => list && list.length ? h("div", { class: "part" }, h("h4", { text: title }), sentences(r, list)) : null;
  box.append(...[part("Why this follows", s.why_it_follows), part("What they did", s.design)].filter(Boolean));
  for (const f of s.figures || []) box.append(figureBlock(r, s, f));
  box.append(...[part("What this step shows", s.shows), part("n and statistics", s.n_and_stats), part("Caveats", s.caveats), part("In one sentence", s.in_one_sentence)].filter(Boolean));
  const all = [];
  for (const k of ["why_it_follows", "design", "shows", "n_and_stats", "caveats", "in_one_sentence"]) for (const x of s[k] || []) all.push(...(x.facts || []));
  box.append(h("div", { class: "part" }, didntGet([...new Set(all)], "this step")));
  return box;
}

/* ---------- the figure, taught ---------- */
let renderToken = 0;
function figureBlock(r, step, f) {
  const fig = (r.figures || []).find((x) => x.key === f.key);
  const wrap = h("div", { class: "fig", "data-fig": f.key });
  if (!fig) { wrap.append(h("p", { class: "nopos", text: `Figure ${f.key} is not in the figure list for this paper.` })); return wrap; }
  wrap.append(h("h4", { text: fig.label }));
  const panelMap = new Map((fig.panels || []).map((p) => [p.id, p]));
  const left = h("div", { class: "fig-left" });
  const region = fig.region;
  const canShow = region && (r.paper || {}).may_display_figures !== false;
  const holder = h("div", { class: "figure-holder", "data-need-draw": canShow ? "1" : false });
  if (!region) holder.append(h("p", { class: "nopos", text: "We could not locate this figure on its page, so the panels below are explained from the text and the caption only." }));
  else if (!canShow) holder.append(h("p", { class: "nopos", text: "This paper's licence does not let us display the figure. Open the paper to see it." }));
  left.append(holder);
  const list = h("ol", { class: "callouts", "aria-label": "Numbered panel notes" });
  for (const c of f.callouts || []) {
    const p = panelMap.get(c.panel_id) || { id: c.panel_id, label: c.panel_id.split(":")[1] || c.panel_id, caption: "", box: null };
    const located = !!(p.box && region);
    const li = h("li", { class: "callout", "data-panel": p.id, tabindex: "0", "aria-label": `Note ${c.n}, panel ${p.label}` },
      h("div", { class: "callout-head" }, h("span", { class: "badge", "aria-hidden": "true", text: String(c.n) }), h("span", { class: "pl", text: p.label === "*" ? "Whole figure" : "Panel " + p.label }),
        located ? null : h("span", { class: "nopos", text: "position not located" }),
        located && canShow ? h("button", { type: "button", class: "btn link", onclick: () => zoomPanel(r, fig, p) }, "Enlarge") : null),
      p.caption ? h("div", { class: "capfrag", text: "Caption: " + p.caption }) : null,
      sentences(r, c.look || [], { panelId: p.id }));
    list.append(li);
  }
  const side = h("div", { class: "fig-right" }, list);
  wrap.append(h("div", { class: "fig-grid" }, left, side));
  wrap._cfg = { fig, f, panelMap, canShow };
  holder._ctx = { r, fig, f, panelMap, canShow };
  wrap.addEventListener("mouseover", linkHandler(wrap, true));
  wrap.addEventListener("mouseout", linkHandler(wrap, false));
  wrap.addEventListener("focusin", linkHandler(wrap, true));
  wrap.addEventListener("focusout", linkHandler(wrap, false));
  return wrap;
}
function linkHandler(wrap, on) {
  return (e) => {
    const t = e.target.closest("[data-panel]");
    if (!t || !wrap.contains(t)) return;
    const pid = t.dataset.panel;
    wrap.querySelectorAll("[data-panel]").forEach((el) => { if (el.dataset.panel === pid) el.classList.toggle("linked", on); });
  };
}

async function drawAllFigures() {
  const token = ++renderToken;
  const holders = [...document.querySelectorAll(".figure-holder[data-need-draw]")];
  for (const holder of holders) {
    const { r, fig, f, panelMap } = holder._ctx;
    holder.replaceChildren(h("p", { class: "loading", text: "Drawing the figure from your copy of the PDF…" }));
    const id = state.selected;
    let doc = null;
    try { doc = await getDoc(id); } catch (e) { holder.replaceChildren(h("p", { class: "nopos", text: "Your saved PDF could not be opened: " + e.message })); continue; }
    if (token !== renderToken) return;
    if (!doc) {
      holder.replaceChildren(h("div", { class: "missing-pdf" }, h("p", { text: "The figure is drawn from your own copy of the PDF, and this browser does not have it." }),
        h("button", { type: "button", class: "btn primary", onclick: () => pickPdf((fl) => attachFor(id, fl[0])) }, "Attach your copy of the PDF")));
      continue;
    }
    const [x0, y0, x1, y1] = fig.region.rect;
    const wrap = h("div", { class: "canvas-wrap", style: `aspect-ratio:${(x1 - x0).toFixed(2)}/${(y1 - y0).toFixed(2)}` });
    const canvas = h("canvas", { role: "img", "aria-label": `${fig.label}, drawn from your PDF. The numbered notes beside it explain each panel.` });
    wrap.append(canvas);
    for (const c of f.callouts || []) {
      const p = panelMap.get(c.panel_id);
      if (!p || !p.box) continue;
      const [a, b, c2, d2] = p.box;
      const btn = h("button", { type: "button", class: "pbox", "data-panel": p.id, "aria-label": `Panel ${p.label}, note ${c.n}. Enlarge.`,
        style: `left:${a * 100}%;top:${b * 100}%;width:${(c2 - a) * 100}%;height:${(d2 - b) * 100}%`, onclick: () => zoomPanel(r, fig, p) }, h("span", { class: "badge", "aria-hidden": "true", text: String(c.n) }));
      wrap.append(btn);
    }
    holder.replaceChildren(wrap, h("p", { class: "fig-render-note", text: "Drawn in your browser from your copy. Boxes show where each panel is." }));
    try { await drawRect(doc, fig.region.page, fig.region.rect, canvas, wrap.clientWidth || 600); }
    catch (e) { holder.prepend(h("p", { class: "nopos", text: "The figure could not be drawn: " + e.message })); }
  }
}

async function zoomPanel(r, fig, p) {
  const dlg = $("#zoom");
  $("#zoom-title").textContent = `${fig.label}, ${p.label === "*" ? "whole figure" : "panel " + p.label}`;
  const body = $("#zoom-body");
  body.replaceChildren(h("p", { class: "loading", text: "Drawing…" }));
  dlg.showModal();
  try {
    const doc = await getDoc(state.selected);
    if (!doc) { body.replaceChildren(h("p", { text: "Attach your PDF to enlarge panels." })); return; }
    const rect = p.box ? panelRect(fig.region, p.box) : fig.region.rect;
    const canvas = h("canvas", { role: "img", "aria-label": `${fig.label} panel ${p.label}, enlarged` });
    body.replaceChildren(...[canvas, p.caption ? h("p", { class: "capfrag", text: "Caption: " + p.caption }) : null].filter(Boolean));
    await drawRect(doc, fig.region.page, rect, canvas, Math.min(1100, window.innerWidth * 0.85));
  } catch (e) { body.replaceChildren(h("p", { text: "Could not draw it: " + e.message })); }
}

async function explainInto(out, factIds) {
  const cur = currentItem();
  if (!cur || FIXTURE || !factIds.length) { out.replaceChildren(h("span", { role: "status", text: " A simpler explanation is not available here." })); return; }
  out.replaceChildren(h("span", { role: "status", class: "loading", text: " Writing a simpler version from the paper's own facts… this can take a minute." }));
  try {
    const r = await api(`/api/papers/${encodeURIComponent(cur.paper_id)}/explain`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ fact_ids: factIds, profile: state.profile }) });
    const box = h("div", { class: "box explain" }, h("h4", { text: "In simpler words" }));
    if (r.note) box.append(h("p", { class: "meta", text: r.note }));
    box.append(sentences(state.result, r.sentences || []));
    out.replaceChildren(box);
  } catch (e) { out.replaceChildren(h("span", { role: "status", text: " Could not explain this just now: " + e.message })); }
}

/* ---------- coverage ---------- */
function coverageSection(r) {
  const cs = coverageSummary(r);
  const sec = h("section", { class: "block", "aria-labelledby": "h-cov" }, h("h3", { id: "h-cov", text: "Coverage map" }),
    h("p", { class: "cov-total", text: `${cs.explained} of ${cs.total} panels explained` }),
    h("p", { class: "meta", text: "Every panel the tool found is listed. A panel counts as explained only when a step teaches it." }));
  for (const g of cs.groups) {
    if (!g.rows.length) continue;
    sec.append(h("div", { class: "cov-fig" }, h("h4", { text: g.label }),
      h("div", { class: "cov-grid" }, g.rows.map((row) => {
        const m = row.status === "unaccounted" ? { icon: "?", text: "Not accounted for", tone: "bad" } : coverageMeta(row.status);
        const cell = h("div", { class: "cov-cell " + m.tone },
          h("span", { class: "st" }, `${m.icon} `, `${row.panel.label === "*" ? "Whole figure" : "Panel " + row.panel.label}: ${m.text}`),
          row.reason ? h("span", { class: "why", text: row.reason }) : null);
        if (row.status === "explained" && row.step) {
          cell.append(h("button", { type: "button", class: "btn link", onclick: () => { const s = $("#steps"); s._go(row.step - 1); s.scrollIntoView(); } }, `Go to step ${row.step}`));
        }
        return cell;
      }))));
  }
  return sec;
}

/* ---------- assessment and export ---------- */
function assessmentSection(r) {
  const a = r.walkthrough.assessment || [];
  return h("section", { class: "block", "aria-labelledby": "h-ass" }, h("h3", { id: "h-ass", text: "Our assessment" }),
    h("p", { class: "meta", text: "This is our own appraisal, not something the authors wrote." }),
    a.length ? sentences(r, a) : h("p", { class: "meta", text: "No assessment was produced for this paper." }));
}
function exportBar(r) {
  const md = r.walkthrough.markdown;
  return h("div", { class: "exportbar" }, h("button", { type: "button", class: "btn", disabled: !md, onclick: () => {
    const url = URL.createObjectURL(new Blob([md], { type: "text/markdown;charset=utf-8" }));
    const a = h("a", { href: url, download: "walkthrough.markdown" }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 5000);
  } }, "Export walkthrough.markdown"));
}

/* ---------- wiring ---------- */
function wire() {
  $("#add-btn").addEventListener("click", () => pickPdf(addFiles, true));
  $("#lib-toggle").addEventListener("click", () => { const o = document.body.classList.toggle("lib-open"); $("#lib-toggle").setAttribute("aria-expanded", String(o)); });
  $("#fs-up").addEventListener("click", () => { prefs.fs = Math.min(28, prefs.fs + 2); applyPrefs(); });
  $("#fs-down").addEventListener("click", () => { prefs.fs = Math.max(13, prefs.fs - 2); applyPrefs(); });
  $("#dys").addEventListener("click", () => { prefs.dys = !prefs.dys; applyPrefs(); });
  $("#zoom-close").addEventListener("click", () => $("#zoom").close());
  $("#zoom").addEventListener("click", (e) => { if (e.target === $("#zoom")) $("#zoom").close(); });
  let depth = 0;
  const veil = $("#drop-veil");
  addEventListener("dragenter", (e) => { if ([...(e.dataTransfer?.types || [])].includes("Files")) { depth++; veil.hidden = false; } });
  addEventListener("dragleave", () => { depth = Math.max(0, depth - 1); if (!depth) veil.hidden = true; });
  addEventListener("dragover", (e) => e.preventDefault());
  addEventListener("drop", (e) => { e.preventDefault(); depth = 0; veil.hidden = true; if (e.dataTransfer?.files?.length) addFiles(e.dataTransfer.files); });
  addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || $("#zoom").open) return;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    const sec = $("#steps"); if (!sec) return;
    if (e.key === "ArrowRight") { sec._go(state.step + 1, false); }
    else if (e.key === "ArrowLeft") { sec._go(state.step - 1, false); }
  });
  addEventListener("resize", debounce(() => { if (state.result) drawAllFigures(); }, 300));
}
function debounce(fn, ms) { let t; return () => { clearTimeout(t); t = setTimeout(fn, ms); }; }

async function init() {
  applyPrefs(); wire();
  if (!FIXTURE) {
    try { state.health = await api("/api/health"); if (!state.health.model_ready) say(state.health.message || "The language model is not ready yet; papers will wait in the queue.", "warn"); } catch (e) { /* offline banner comes from polling */ }
  }
  (await pdfKeys()).forEach((k) => state.pdfNames.add(k));
  await refreshPapers();
  renderMain();
}
init();
