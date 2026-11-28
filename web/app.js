"use strict";
/* The randomizer's page (round R3, lane W1; docs/design/m16-web-page.md). Plain JavaScript, no framework.

   The page checks the player's two ROMs by SHA-1, builds its settings form from the generator's schema (the worker's
   `schema` answer, tools/rando/schema.py), and hands the build to the web worker (lane W2, worker/rando-worker.js; the
   message interface is m16-web-page.md 4). Nothing the player picks leaves the browser. For developing the page
   without Python, open index.html?worker=stub (dev/stub-worker.js). */

// The clean dumps `make verify-roms` checks (layout.json "games"; tools/tests/test_web.py keeps these equal).
const ROMS = {
  fusion: { label: "Metroid Fusion (USA)", game: "Metroid Fusion",
            sha1: "ca33f4348c2c05dd330d37b97e2c5a69531dfe87", size: 8388608, code: "AMTE" },
  aria: { label: "Castlevania: Aria of Sorrow (USA)", game: "Castlevania: Aria of Sorrow",
          sha1: "abd71fe01ebb201bcc133074db1dd8c5253776c7", size: 8388608, code: "A2CE" },
};
const IMAGE_PREFIX = "Metroidvania - Aria of Fusion Randomizer ";   // tools/rando/patch_cli.py NAME
const RANDO_GAME_CODE = "AOFE";                                     // the randomizer image's header code
const REGIONS = { E: "USA", P: "European", J: "Japanese", C: "Chinese", K: "Korean", D: "German", F: "French",
                  I: "Italian", S: "Spanish", U: "Australian" };
const STAGES = { load: "Loading the builder", generate: "Placing the items", patch: "Writing the image" };
const STORE = { flag: "aof-remember-roms", db: "aof-randomizer", objects: "roms" };

const $ = (id) => document.getElementById(id);
const state = {
  roms: { fusion: null, aria: null },   // {blob, name, sha1} once checked
  schema: null, fields: {}, controls: [],
  settings: null,                       // the working settings: full, as the generator takes them
  invalid: new Set(),                   // fields (and "seed") whose input cannot be used
  fromCode: null,                       // {code, settings, seed}: the form still shows this seed code
  ready: false, busy: false, failed: null, info: null,
  urls: [],                             // object URLs of the last image and spoiler
};

// ------------------------------------------------------------------------------------------------ small helpers
const clone = (v) => (v === undefined ? undefined : JSON.parse(JSON.stringify(v)));
function stable(v) {
  if (Array.isArray(v)) return "[" + v.map(stable).join(",") + "]";
  if (v && typeof v === "object") {
    return "{" + Object.keys(v).sort().map((k) => JSON.stringify(k) + ":" + stable(v[k])).join(",") + "}";
  }
  return JSON.stringify(v === undefined ? null : v);
}
const same = (a, b) => stable(a) === stable(b);
function getPath(o, path) {
  for (const p of path) {
    if (o === null || typeof o !== "object" || Array.isArray(o) || !(p in o)) return [undefined, false];
    o = o[p];
  }
  return [o, true];
}
function setPath(o, path, v) {
  let x = o;
  for (const p of path.slice(0, -1)) {
    if (x[p] === null || typeof x[p] !== "object" || Array.isArray(x[p])) x[p] = {};
    x = x[p];
  }
  x[path[path.length - 1]] = v;
}
function delPath(o, path) {
  const [parent, there] = getPath(o, path.slice(0, -1));
  if (there && parent && typeof parent === "object") delete parent[path[path.length - 1]];
}
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v; else if (k === "text") e.textContent = v; else e.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids) if (k !== null && k !== undefined) e.append(k);
  return e;
}
const fmtBytes = (n) => n.toLocaleString("en-US") + " bytes";
function hex(buf) { return Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, "0")).join(""); }
async function sha1Hex(buf) { return hex(await crypto.subtle.digest("SHA-1", buf)); }

// ------------------------------------------------------------------------------------------------ the ROMs
function gbaHeader(b) {
  if (b.length < 0xC0) return null;
  const ascii = (a, z) => String.fromCharCode(...b.subarray(a, z));
  const code = ascii(0xAC, 0xB0), title = ascii(0xA0, 0xAC).replace(/\0+$/, "");
  if (!/^[A-Z0-9]{4}$/.test(code) || !/^[\x20-\x7e]*$/.test(title) || b[0xB2] !== 0x96) return null;
  return { code, title, version: b[0xBC] };
}
function archiveKind(b) {
  if (b[0] === 0x50 && b[1] === 0x4B && b[2] === 0x03 && b[3] === 0x04) return "a zip archive";
  if (b[0] === 0x37 && b[1] === 0x7A && b[2] === 0xBC && b[3] === 0xAF) return "a 7-Zip archive";
  if (b[0] === 0x52 && b[1] === 0x61 && b[2] === 0x72 && b[3] === 0x21) return "a RAR archive";
  if (b[0] === 0x1F && b[1] === 0x8B) return "a gzip archive";
  return null;
}
const otherGame = (game) => (game === "fusion" ? "aria" : "fusion");
function familyOf(code) {
  return Object.keys(ROMS).find((g) => ROMS[g].code.slice(0, 3) === code.slice(0, 3)) || null;
}

// What is wrong with a file that is not the clean dump, in plain words.
function explain(game, size, h) {
  const want = ROMS[game];
  if (h && h.code === RANDO_GAME_CODE) {
    return "This is a randomizer image, not the original game. Pick your own dump of " + want.label + ".";
  }
  if (h) {
    const fam = familyOf(h.code);
    if (fam && fam !== game) {
      const region = REGIONS[h.code[3]] ? " (" + REGIONS[h.code[3]] + " version)" : "";
      return "This is " + ROMS[fam].game + region + ", not " + want.game + ". It belongs in the other box" +
        (h.code === ROMS[fam].code ? ", but it is not the clean dump either." : ".");
    }
    if (fam === game) {
      if (h.code !== want.code) {
        const r = REGIONS[h.code[3]];
        return "This is the " + (r ? r + " version" : "version with game code " + h.code) + " of " + want.game +
          ". The randomizer needs the USA version (game code " + want.code + ").";
      }
      if (size !== want.size) {
        return "This is " + want.label + ", but the file is " + fmtBytes(size) + " instead of " + fmtBytes(want.size) +
          ": a bad or trimmed dump, or a modified ROM.";
      }
      if (h.version) {
        return "This is a later revision (1." + h.version + ") of " + want.label + ". The randomizer needs the " +
          "first release.";
      }
      return "This is " + want.label + ", but its contents differ from the clean dump: a modified ROM (a patch, a " +
        "hack or another randomizer applied) or a bad dump. A clean dump's SHA-1 is " + want.sha1 + ".";
    }
    return "This is not " + want.label + ": its header names “" + h.title + "” (game code " + h.code + ").";
  }
  if (size !== want.size) {
    return "This does not look like a GBA ROM: it has no GBA header and is " + fmtBytes(size) + ". A dump of " +
      want.label + " is exactly " + fmtBytes(want.size) + " (8 MiB).";
  }
  return "This does not look like a GBA ROM: it has no GBA header. It may be a bad dump.";
}

// {ok, sha1} or {ok: false, text, belongsTo}
async function checkRom(game, blob) {
  const want = ROMS[game], other = otherGame(game);
  if (blob.size === 0) return { ok: false, text: "The file is empty." };
  const head = new Uint8Array(await blob.slice(0, 0xC0).arrayBuffer());
  const arc = archiveKind(head);
  if (arc) return { ok: false, text: "This is " + arc + ". Unpack it first and pick the .gba file inside." };
  let sha = null;
  if (blob.size === want.size || blob.size === ROMS[other].size) sha = await sha1Hex(await blob.arrayBuffer());
  if (sha === want.sha1) return { ok: true, sha1: sha };
  if (sha === ROMS[other].sha1) return { ok: false, belongsTo: other, sha1: sha };
  return { ok: false, text: explain(game, blob.size, gbaHeader(head)) };
}

function romStatus(game, text, kind) {
  const p = document.querySelector('.rom[data-game="' + game + '"] .rom-status');
  p.textContent = text;
  p.className = "rom-status" + (kind ? " " + kind : "");
}

async function pickRom(game, file, how) {
  romStatus(game, "Checking " + file.name + " …");
  state.roms[game] = null;
  updateBuild();
  let r;
  try {
    r = await checkRom(game, file);
  } catch (e) {
    r = { ok: false, text: "The file could not be read (" + (e && e.message || e) + ")." };
  }
  if (r.belongsTo) {
    const other = r.belongsTo;
    romStatus(game, "That file was " + ROMS[other].label + ": it is now in its own box. Pick " +
      ROMS[game].label + " here.", "bad");
    setRom(other, file, r.sha1, "Checked: the clean dump (moved here from the other box).");
    return;
  }
  if (!r.ok) {
    romStatus(game, file.name + ": " + r.text, "bad");
    return;
  }
  setRom(game, file, r.sha1, how || "Checked: the clean dump.");
}

function setRom(game, blob, sha1, text) {
  state.roms[game] = { blob, name: blob.name || game + ".gba", sha1 };
  romStatus(game, "✓ " + state.roms[game].name + ". " + text, "ok");
  if ($("remember").checked) rememberRoms();
  updateBuild();
}

// ------------------------------------------------------------------------------------------------ remembered ROMs
// Only when the player ticks the box (the lead, 2026-11-21): a flag in localStorage and the files in IndexedDB. Off
// by default; unticking deletes both.
function openDb() {
  return new Promise((resolve, reject) => {
    const r = indexedDB.open(STORE.db, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE.objects);
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error);
  });
}
async function dbRun(mode, fn) {
  const db = await openDb();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE.objects, mode);
      const req = fn(tx.objectStore(STORE.objects));
      tx.oncomplete = () => resolve(req && req.result);
      tx.onerror = tx.onabort = () => reject(tx.error);
    });
  } finally {
    db.close();
  }
}
async function rememberRoms() {
  try {
    localStorage.setItem(STORE.flag, "1");
    for (const game of Object.keys(ROMS)) {
      const r = state.roms[game];
      if (r) await dbRun("readwrite", (st) => st.put({ blob: r.blob, name: r.name, sha1: r.sha1 }, game));
    }
    $("remember-note").textContent = "Your ROMs are kept in this browser's own storage on this device. Untick to " +
      "forget them.";
  } catch (e) {
    $("remember-note").textContent = "This browser would not keep the files (" + (e && e.message || e) + ").";
  }
}
async function forgetRoms() {
  try { localStorage.removeItem(STORE.flag); } catch (e) { /* storage blocked: nothing was kept */ }
  try {
    await new Promise((resolve) => {
      const r = indexedDB.deleteDatabase(STORE.db);
      r.onsuccess = r.onerror = r.onblocked = () => resolve();
    });
  } catch (e) { /* nothing to forget */ }
  $("remember-note").textContent = "Forgotten. Nothing of your ROMs is kept in this browser.";
}
async function restoreRoms() {
  let on = false;
  try { on = localStorage.getItem(STORE.flag) === "1"; } catch (e) { on = false; }
  if (!on) return;
  $("remember").checked = true;
  for (const game of Object.keys(ROMS)) {
    try {
      const rec = await dbRun("readonly", (st) => st.get(game));
      if (!rec || !rec.blob) continue;
      const blob = rec.blob.name ? rec.blob : new File([rec.blob], rec.name || game + ".gba");
      await pickRom(game, blob, "Remembered from your last visit, checked again.");
    } catch (e) {
      romStatus(game, "The remembered file could not be read; pick it again.", "bad");
    }
  }
}

// ------------------------------------------------------------------------------------------------ the worker
let worker = null;
const waiting = [];   // [{type, resolve, reject}]: one answer each, in order

function ask(msg, replyType, transfer) {
  return new Promise((resolve, reject) => {
    if (!worker) { reject({ kind: "internal", text: "The builder is not running." }); return; }
    waiting.push({ type: replyType, resolve, reject });
    worker.postMessage(msg, transfer || []);
  });
}
function onWorkerMessage(e) {
  const m = e.data || {};
  if (m.type === "progress") { showProgress(m); return; }
  if (m.type === "error") {
    const w = waiting.shift();
    if (w) w.reject(m); else showError(m);
    return;
  }
  const i = waiting.findIndex((w) => w.type === m.type);
  if (i >= 0) waiting.splice(i, 1)[0].resolve(m);
}
function workerFailed(text) {
  state.ready = false;
  state.failed = text;
  hideProgress();
  if (!state.schema) $("settings-loading").textContent = "The settings come from the builder, which did not load.";
  while (waiting.length) waiting.shift().reject({ kind: "internal", text });
  envNotice(text);
  $("version-line").textContent = "builder not loaded";
  updateBuild();
}
function workerUrl() {
  return new URLSearchParams(location.search).get("worker") === "stub" ? "dev/stub-worker.js" : "worker/rando-worker.js";
}

async function startWorker() {
  const url = workerUrl();
  try {
    worker = new Worker(url);
  } catch (e) {
    workerFailed("The builder could not be started (" + (e && e.message || e) + ").");
    return;
  }
  worker.onmessage = onWorkerMessage;
  worker.onerror = (e) => {
    e.preventDefault();
    workerFailed("The builder (" + url + ") could not be started, or it stopped" +
      (e.message ? ": " + e.message : "") + ". Reload the page to try again.");
  };
  showProgress({ stage: "load", fraction: 0, text: "Loading the builder" });
  try {
    const ready = await ask({ type: "init" }, "ready");
    state.info = ready;
    const r = await ask({ type: "schema" }, "schema");
    setSchema(r.schema);
    state.ready = true;
    hideProgress();
    $("version-line").textContent = versionLine();
    const code = codeFromHash();
    if (code) await loadCode(code);
  } catch (err) {
    hideProgress();
    if (!state.failed) showError(err);
  }
  updateBuild();
}
function versionLine() {
  const site = window.AOF_SITE || {};
  const parts = [];
  if (site.release) parts.push("release " + site.release);
  if (state.info && state.info.generator) parts.push("builder " + state.info.generator);
  if (state.info && state.info.dataVersion) parts.push("data version " + state.info.dataVersion);
  return parts.join(", ") || "builder loaded";
}

// ------------------------------------------------------------------------------------------------ settings
// The schema's rule for object settings (tools/rando/schema.py normalise, which test_web checks): the same choices
// always give the same object, so the same seed code and the same image.
function effective(s, key) {
  const f = state.fields[key];
  const [v, there] = getPath(s, f.path);
  if (there) return clone(v);
  if (f.default_by) {
    const d = f.default_by.values[effective(s, f.default_by.key)];
    return d === undefined ? null : clone(d);
  }
  return f.default === undefined ? null : clone(f.default);
}
function objectFields(top) { return state.schema.fields.filter((f) => f.path[0] === top && f.path.length === 2); }
function isLocked(s, top) {
  const cur = s[top];
  if (!state.schema.objects[top] || !cur || typeof cur !== "object" || Array.isArray(cur)) return false;
  const known = new Set(objectFields(top).map((f) => f.path[1]));
  return Object.keys(cur).some((k) => !known.has(k));
}
function normalise(s) {
  const out = clone(s), d = state.schema.defaults;
  for (const [top, rule] of Object.entries(state.schema.objects)) {
    if (isLocked(out, top)) continue;
    const fs = objectFields(top);
    if (fs.every((f) => same(effective(out, f.key), effective(d, f.key)))) { out[top] = clone(d[top]); continue; }
    const obj = {};
    for (const f of fs) {
      const v = effective(out, f.key);
      if (f.kind === "const" || !rule.partial) obj[f.path[1]] = v;
      else if (!same(v, effective({ [top]: clone(obj) }, f.key))) obj[f.path[1]] = v;
    }
    out[top] = obj;
  }
  return out;
}
function presetSettings(p) {
  return normalise(Object.assign(clone(state.schema.defaults), clone(p.settings)));
}

function setSchema(schema) {
  state.schema = schema;
  state.fields = {};
  for (const f of schema.fields) state.fields[f.key] = f;
  state.settings = clone(schema.defaults);
  renderForm();
  $("settings-loading").hidden = true;
  $("settings-form").hidden = false;
}

function renderForm() {
  const sc = state.schema;
  const preset = $("preset");
  preset.textContent = "";
  for (const p of sc.presets) preset.append(el("option", { value: p.id, text: p.label }));
  preset.append(el("option", { value: "", text: "Custom" }));
  preset.onchange = () => {
    const p = sc.presets.find((x) => x.id === preset.value);
    if (!p) return;
    state.settings = presetSettings(p);
    state.basePreset = p;
    clearFieldErrors();
    settingsChanged();
    syncGroups(true);
  };
  const box = $("fields");
  box.textContent = "";
  state.controls = [];
  // The lead (2026-11-23): an accordion for every settings group but the preset; closed by default, open where a value
  // differs from the preset's.
  state.groups = [];
  state.basePreset = sc.presets[0];
  for (const sec of sc.sections) {
    const fs = sc.fields.filter((f) => f.section === sec.id && f.kind !== "const" && !f.hidden);
    if (!fs.length) continue;
    const set = el("details", { class: "group" }, el("summary", { text: sec.label }));
    if (sec.help) set.append(el("p", { class: "help", text: sec.help }));
    const more = el("details", { class: "more" }, el("summary", { text: "More options" }));
    for (const f of fs) (f.advanced ? more : set).append(makeControl(f));
    if (more.children.length > 1) set.append(more);
    box.append(set);
    state.groups.push({ details: set, more, fields: fs, advanced: fs.filter((f) => f.advanced) });
  }
  refreshForm();
  syncGroups(true);
}

// Open a group (and its "More options") where a value differs from the preset last chosen; `force` also closes the
// others (a preset chosen, a code loaded). A group the player opened stays open otherwise.
function syncGroups(force) {
  const base = presetSettings(state.basePreset || state.schema.presets[0]);
  const differs = (fs) => fs.some((f) => !same(effective(state.settings, f.key), effective(base, f.key)));
  for (const g of state.groups || []) {
    const d = differs(g.fields), m = differs(g.advanced);
    if (force || d) g.details.open = d;
    if (force || m) g.more.open = m;
  }
}

function makeControl(f) {
  const id = "f-" + f.key.replace(/[^a-z0-9]+/gi, "-");
  const wrap = el("div", { class: "field" });
  const help = el("p", { class: "help" });
  const err = el("p", { class: "field-error", hidden: true });
  const ctl = { field: f, wrap, inputs: [], write: null };
  const fail = (text) => {
    err.textContent = text;
    err.hidden = !text;
    state.invalid[text ? "add" : "delete"](f.key);
    if (text) updateBuild();
  };
  ctl.fail = fail;
  const commit = (v) => { fail(""); change(f.key, v); };

  if (f.kind === "choice") {
    const sel = el("select", { id });
    for (const c of f.choices) sel.append(el("option", { value: c.value, text: c.label }));
    sel.onchange = () => commit(sel.value);
    ctl.inputs.push(sel);
    ctl.write = (v) => {
      sel.value = v;
      const c = f.choices.find((x) => x.value === v);
      help.textContent = [c && c.help, f.help].filter(Boolean).join(" ");
    };
    wrap.append(el("label", { for: id, text: f.label }), sel, help);
  } else if (f.kind === "multi") {
    const list = el("div", { class: "choices", role: "group", "aria-labelledby": id });
    const boxes = f.choices.map((c) => {
      const cb = el("input", { type: "checkbox", value: c.value });
      cb.onchange = () => {
        const v = boxes.filter((b) => b.checked).map((b) => b.value);
        if (v.length < (f.min_count || 0)) { fail("Choose at least " + f.min_count + "."); return; }
        commit(v);
      };
      list.append(el("label", { class: "tick" }, cb,
        el("span", {}, c.label, c.help ? el("span", { class: "help", text: " — " + c.help }) : null)));
      return cb;
    });
    ctl.inputs.push(...boxes);
    ctl.write = (v) => { boxes.forEach((b) => { b.checked = (v || []).includes(b.value); }); };
    help.textContent = f.help || "";
    wrap.append(el("span", { id, class: "label", text: f.label }), list, help);
  } else if (f.kind === "int") {
    const inp = el("input", { id, type: "text", inputmode: "numeric", autocomplete: "off",
                              placeholder: f.optional ? "empty" : null });
    inp.onchange = () => {
      const t = inp.value.trim();
      if (!t && f.optional) { commit(null); return; }
      const n = Number(t);
      if (!/^\d+$/.test(t) || n < f.min || n > f.max) { fail("A whole number from " + f.min + " to " + f.max + "."); return; }
      commit(n);
    };
    ctl.inputs.push(inp);
    const base = (f.help ? f.help + " " : "") + "From " + f.min + " to " + f.max + ".";
    // `total` (the Metroids: the vampire one behind Graham on top of the scattered ones): the sum beside the range
    const total = (v) => !f.total || typeof v !== "number" ? "" :
      " " + f.total.text.replace("{n}", String(v === 0 ? f.total.add_at_zero : v + f.total.add));
    ctl.write = (v) => {
      inp.value = v === null || v === undefined ? "" : String(v);
      help.textContent = base + total(v);
    };
    help.textContent = base;
    wrap.append(el("label", { for: id, text: f.label }), inp, help);
  } else if (f.kind === "bool") {
    const cb = el("input", { id, type: "checkbox" });
    cb.onchange = () => commit(cb.checked);
    ctl.inputs.push(cb);
    ctl.write = (v) => { cb.checked = !!v; };
    help.textContent = f.help || "";
    wrap.append(el("label", { class: "tick", for: id }, cb, el("span", { text: f.label })), help);
  } else if (f.kind === "names") {
    const inp = el("input", { id, type: "text", autocomplete: "off", placeholder: "none" });
    inp.onchange = () => commit(inp.value.split(",").map((x) => x.trim()).filter(Boolean));
    ctl.inputs.push(inp);
    ctl.write = (v) => { inp.value = (v || []).join(", "); };
    help.textContent = (f.help ? f.help + " " : "") + "Separate names with commas.";
    wrap.append(el("label", { for: id, text: f.label }), inp, help);
  } else {   // json
    const ta = el("textarea", { id, spellcheck: "false" });
    ta.onchange = () => {
      try { commit(JSON.parse(ta.value || "null")); } catch (e) { fail("Not valid JSON: " + e.message); }
    };
    ctl.inputs.push(ta);
    ctl.write = (v) => { ta.value = JSON.stringify(v); };
    help.textContent = f.help || "";
    wrap.append(el("label", { for: id, text: f.label }), ta, help);
  }
  wrap.append(err);
  state.controls.push(ctl);
  return wrap;
}

function clearFieldErrors() {
  for (const c of state.controls) c.fail("");
}

function change(key, value) {
  const f = state.fields[key];
  const s = clone(state.settings);
  setPath(s, f.path, value);
  for (const g of state.schema.fields) if (g.default_by && g.default_by.key === key) delPath(s, g.path);
  state.settings = normalise(s);
  settingsChanged();
}

function refreshForm() {
  const s = state.settings;
  for (const c of state.controls) {
    const locked = isLocked(s, c.field.path[0]);
    c.write(effective(s, c.field.key));
    c.inputs.forEach((i) => { i.disabled = locked || state.busy; });
    c.wrap.classList.toggle("locked", locked);
    c.wrap.title = locked ? "Set by the seed code as it is; it cannot be changed here." : "";
  }
  const norm = normalise(s);
  const p = state.schema.presets.find((x) => same(presetSettings(x), norm));
  $("preset").value = p ? p.id : "";
  $("preset-help").textContent = p ? p.help : "Your own choice of settings.";
  $("preset").disabled = state.busy;
  $("seed").disabled = $("new-seed").disabled = state.busy;
}

function settingsChanged() {
  refreshForm();
  syncGroups(false);
  checkFromCode();
  updateBuild();
}

// The seed field: empty means random. A string, so seeds above 2^53 stay exact; sent as a Number when safe.
function readSeed() {
  const t = $("seed").value.trim();
  const err = $("seed-error");
  const fail = (text) => { err.textContent = text; err.hidden = !text; state.invalid[text ? "add" : "delete"]("seed"); };
  if (!t) { fail(""); return null; }
  const max = BigInt(state.schema.max_seed);   // a string in the schema: JSON.parse would round 2^63 - 1
  if (!/^\d+$/.test(t) || BigInt(t) > max) { fail("A whole number from 0 to " + max + ", or empty."); return undefined; }
  fail("");
  return t.replace(/^0+(?=\d)/, "");
}
function seedForWorker(t) {
  const b = BigInt(t);
  return b <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(b) : b;
}
function randomSeed() {
  const a = new Uint32Array(2);
  crypto.getRandomValues(a);
  return String((a[0] & 0x1FFFFF) * 4294967296 + a[1]);   // below 2^53: exact in JavaScript and in Python
}

// ------------------------------------------------------------------------------------------------ the seed code
function codeFromHash() {
  let h = location.hash.slice(1);
  try { h = decodeURIComponent(h); } catch (e) { /* keep it as it is */ }
  h = h.trim();
  const prefix = state.schema ? state.schema.code_prefix : "AOF";
  return h && h.startsWith(prefix) ? h : null;
}
function setHash(code) {
  history.replaceState(null, "", location.pathname + location.search + (code ? "#" + code : ""));
}
function checkFromCode() {
  const fc = state.fromCode;
  if (!fc) return;
  if (!same(state.settings, fc.settings) || readSeed() !== fc.seed) {
    state.fromCode = null;
    setHash(null);
    $("from-code").hidden = true;
  }
}
function fromCodeNotice(text, link) {
  const n = $("from-code");
  n.textContent = text;
  if (link) { n.append(" "); n.append(el("a", { href: link, text: "Open that release" })); n.append("."); }
  n.hidden = false;
  n.classList.remove("error");
}

async function loadCode(code) {
  state.busy = true;
  updateBuild();
  try {
    const d = await ask({ type: "decode", code }, "decoded");
    const seed = String(d.seed);
    state.settings = clone(d.settings);
    clearFieldErrors();
    $("seed").value = seed;
    state.fromCode = { code, settings: clone(d.settings), seed };
    let text = "Settings and seed filled in from the seed code " + code + ".";
    let link = null;
    if (d.dataVersion && state.info && state.info.dataVersion && d.dataVersion !== state.info.dataVersion) {
      text += " It was made with data version " + d.dataVersion + " and this builder is " +
        state.info.dataVersion + ": the image may differ.";
      link = releaseAddress(d.dataVersion);
    }
    fromCodeNotice(text, link);
    const norm = normalise(state.settings);
    state.basePreset = state.schema.presets.find((x) => same(presetSettings(x), norm)) || state.schema.presets[0];
    syncGroups(true);
  } catch (err) {
    showError(err, "That seed code could not be used: ");
  } finally {
    state.busy = false;
    refreshForm();
    updateBuild();
  }
}
function releaseAddress(v) {
  const site = window.AOF_SITE || {};
  try { return typeof site.releaseAddress === "function" ? site.releaseAddress(v) : null; } catch (e) { return null; }
}

// ------------------------------------------------------------------------------------------------ build
function updateBuild() {
  const btn = $("build-btn"), why = $("build-why");
  const missing = Object.keys(ROMS).filter((g) => !state.roms[g]).map((g) => ROMS[g].label);
  let reason = "";
  if (state.busy) reason = "Working…";
  else if (state.failed) reason = "The builder is not available (see the message at the top).";
  else if (!state.ready) reason = "Waiting for the builder to load.";
  else if (missing.length) reason = "Pick " + missing.join(" and ") + " first.";
  else if (state.invalid.size) reason = "Fix the settings marked in red first.";
  btn.disabled = !!reason;
  why.textContent = reason;
  if (state.schema) refreshFormLock();
}
function refreshFormLock() {
  for (const c of state.controls) {
    const locked = isLocked(state.settings, c.field.path[0]);
    c.inputs.forEach((i) => { i.disabled = locked || state.busy; });
  }
  $("preset").disabled = state.busy;
  $("seed").disabled = $("new-seed").disabled = state.busy;
}

function releaseOutput() {
  for (const u of state.urls) URL.revokeObjectURL(u);
  state.urls = [];
  $("result").hidden = true;
  $("dl-image").removeAttribute("href");
  $("dl-spoiler").removeAttribute("href");
}

function safeName(name, code) {
  const clean = String(name).replace(/[\\/:*?"<>|\x00-\x1f]/g, "_");
  if (clean.length <= 180) return clean;
  return IMAGE_PREFIX + code.slice(0, 40) + (clean.endsWith(".gba") ? ".gba" : ".txt");
}

async function build() {
  clearError();
  const seedText = readSeed();
  if (seedText === undefined) return;
  releaseOutput();                       // the last image's 32 MiB is let go before the next is made
  state.busy = true;
  updateBuild();
  const t0 = performance.now();
  try {
    const fusion = await state.roms.fusion.blob.arrayBuffer();
    const aria = await state.roms.aria.blob.arrayBuffer();
    const msg = { type: "build", fusion, aria };
    const fc = state.fromCode;
    if (fc && same(state.settings, fc.settings) && seedText === fc.seed) {
      msg.code = fc.code;                // exactly the shared code: the worker decodes it itself
    } else {
      msg.settings = clone(state.settings);
      msg.seed = seedForWorker(seedText === null ? randomSeed() : seedText);
    }
    showProgress({ stage: "generate", fraction: 0, text: "Starting" });
    const done = await ask(msg, "done", [fusion, aria]);
    showResult(done, (performance.now() - t0) / 1000);
  } catch (err) {
    showError(err);
  } finally {
    state.busy = false;
    hideProgress();
    updateBuild();
  }
}

function showResult(done, seconds) {
  const image = new Blob([done.image], { type: "application/octet-stream" });
  const spoiler = new Blob([done.spoiler || ""], { type: "text/plain;charset=utf-8" });
  const iu = URL.createObjectURL(image), su = URL.createObjectURL(spoiler);
  state.urls = [iu, su];
  const code = String(done.code);
  const a = $("dl-image"), s = $("dl-spoiler");
  a.href = iu;
  a.download = safeName(done.filename || IMAGE_PREFIX + code + ".gba", code);
  s.href = su;
  s.download = safeName(IMAGE_PREFIX + code + " spoiler.txt", code);
  $("code").textContent = code;
  const seed = String(done.seed);
  $("seed").value = seed;
  $("seed-error").hidden = true;
  state.invalid.delete("seed");
  state.fromCode = { code, settings: clone(state.settings), seed };
  $("from-code").hidden = true;
  setHash(code);
  $("result-facts").textContent = "Seed " + seed + ". Image " + fmtBytes(image.size) +
    (done.sha1 ? ", SHA-1 " + done.sha1 : "") + ". Built in " + seconds.toFixed(1) + " s.";
  $("result").hidden = false;
}

// ------------------------------------------------------------------------------------------------ progress, errors
function showProgress(m) {
  $("progress-box").hidden = false;
  const f = typeof m.fraction === "number" ? Math.max(0, Math.min(1, m.fraction)) : null;
  const bar = $("progress");
  if (f === null) bar.removeAttribute("value"); else bar.value = f;
  $("progress-text").textContent = m.text || STAGES[m.stage] || m.stage || "";
}
function hideProgress() { $("progress-box").hidden = true; }

function clearError() { $("error").hidden = true; $("error").textContent = ""; }
function showError(err, lead) {
  const box = $("error");
  box.textContent = "";
  const kinds = { rom: "Your ROMs: ", code: "The seed code: ", version: "Another release: ", internal: "" };
  const text = (err && (err.text || err.message)) || String(err);
  box.append((lead || kinds[err && err.kind] || "") + text);
  if (err && err.kind === "version") {
    const link = releaseAddress(err.version || err.dataVersion);
    if (link) { box.append(" "); box.append(el("a", { href: link, text: "Open that release" })); box.append("."); }
  }
  if (err && err.kind === "internal") box.append(" This is a fault of the page, not of your files.");
  box.hidden = false;
}
function envNotice(text) { const n = $("env-notice"); n.textContent = text; n.hidden = false; }

// ------------------------------------------------------------------------------------------------ start
function init() {
  if (!window.isSecureContext || !window.crypto || !crypto.subtle || typeof Worker === "undefined") {
    envNotice("This page needs a secure address (https://, or http://localhost when previewing) and a browser " +
      "with Web Workers and Web Crypto. Opened as a file, it cannot check ROMs or build.");
    return;
  }
  for (const game of Object.keys(ROMS)) {
    const input = $("rom-" + game);
    input.onchange = () => { if (input.files[0]) pickRom(game, input.files[0]); input.value = ""; };
  }
  $("remember").onchange = () => { if ($("remember").checked) rememberRoms(); else forgetRoms(); };
  $("seed").onchange = () => { readSeed(); checkFromCode(); updateBuild(); };
  $("seed").oninput = () => { readSeed(); checkFromCode(); updateBuild(); };
  $("new-seed").onclick = () => { $("seed").value = ""; readSeed(); checkFromCode(); updateBuild(); };
  $("build-btn").onclick = build;
  $("copy-link").onclick = async () => {
    try { await navigator.clipboard.writeText(location.href); $("copy-link").textContent = "Link copied"; }
    catch (e) { $("copy-link").textContent = "Copy it from the address bar"; }
    setTimeout(() => { $("copy-link").textContent = "Copy the link"; }, 2500);
  };
  window.addEventListener("hashchange", () => {
    const c = codeFromHash();
    if (c && state.ready && !state.busy && (!state.fromCode || state.fromCode.code !== c)) loadCode(c);
  });
  updateBuild();
  restoreRoms();
  // Offline use (web/sw.js): the page, the builder, Pyodide and the pack kept once loaded; never a ROM
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => null);
  startWorker();
}
init();
