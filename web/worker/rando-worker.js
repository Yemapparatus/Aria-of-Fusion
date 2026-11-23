/* The randomizer's web worker: Python in the browser (round R3, lane W2; docs/design/m16-web-python.md).
 *
 * Started by the page with `new Worker("worker/rando-worker.js")`. It loads Pyodide and our packed Python from the
 * page's own address (no other host), and answers the page's messages (the interface of R3's notes, recorded in
 * m16-web-python.md 2). Messages are handled one at a time, in the order they arrive.
 *
 * Page to worker:
 *   {type: "init"}                                       -> progress..., {type: "ready", dataVersion, dataTag, generator, pyodide}
 *   {type: "schema"}                                     -> {type: "schema", schema}
 *   {type: "decode", code}                               -> {type: "decoded", settings, seed, dataVersion, dataTag}
 *   {type: "build", fusion, aria, code}                  -> progress..., {type: "done", image, spoiler, code, seed, sha1,
 *   {type: "build", fusion, aria, settings, seed?}           filename, stats}
 * Worker to page, at any time:
 *   {type: "progress", stage, fraction, text}            fraction: 0..1 of the whole init or build
 *   {type: "error", kind: "rom"|"code"|"version"|"internal", text[, version, dataVersion]}
 * fusion, aria (ArrayBuffers) are transferred in; the image (an ArrayBuffer) is transferred out. A message other than
 * init starts the init first if it has not run. A seed code carries only its data version's first four hex digits
 * (the tag): a code of this data version is decoded with dataVersion this data version in full (as in ready); a code
 * of another is a "version" error whose version (and dataVersion) is that tag. seed: a number, or text beyond 2^53.
 */
"use strict";

const HERE = self.location.href;
const PYODIDE_DIR = "../pyodide/";
const PACK_INFO = "../py/pack.json";

let pyodide = null;
let api = null;
let ready = null;
let readyInfo = null;

function post(msg, transfer) {
  self.postMessage(msg, transfer || []);
}

function progress(stage, fraction, text) {
  post({ type: "progress", stage: stage, fraction: fraction, text: text });
}

class WorkerError extends Error {
  constructor(kind, text, extra) {
    super(text);
    this.kind = kind;
    this.extra = extra || {};
  }
}

function url(rel) {
  return new URL(rel, HERE).href;
}

// Pyodide's own files: by URL in a browser; by path when the worker runs from files (the headless check under Node).
function pyodideIndex() {
  const u = new URL(PYODIDE_DIR, HERE);
  return u.protocol === "file:" ? decodeURIComponent(u.pathname) : u.href;
}

async function fetchBytes(rel) {
  const r = await fetch(url(rel));
  if (!r.ok) throw new WorkerError("internal", "The randomizer's file " + rel + " could not be loaded (" + r.status + ").");
  return new Uint8Array(await r.arrayBuffer());
}

async function sha256hex(bytes) {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  return Array.from(d, (b) => b.toString(16).padStart(2, "0")).join("");
}

function wasmMemory() {
  try {
    return pyodide._module.HEAPU8.length;
  } catch (e) {
    return null;
  }
}

async function init() {
  if (!ready) {
    ready = (async () => {
      const t0 = Date.now();
      progress("load", 0.0, "Loading Python");
      importScripts(url(PYODIDE_DIR + "pyodide.js"));
      const packInfo = fetch(url(PACK_INFO)).then((r) => {
        if (!r.ok) throw new WorkerError("internal", "The randomizer's file list could not be loaded (" + r.status + ").");
        return r.json();
      });
      pyodide = await loadPyodide({ indexURL: pyodideIndex() });
      progress("load", 0.6, "Loading the randomizer");
      const pack = await packInfo;
      const zip = await fetchBytes("../" + pack.zip.path);
      if ((await sha256hex(zip)) !== pack.zip.sha256) {
        throw new WorkerError("internal", "The randomizer's files do not match each other (a mix of two versions?). Reload the page.");
      }
      await pyodide.loadPackage(pack.pyodide.packages, { messageCallback: () => {} });
      progress("load", 0.8, "Unpacking the randomizer");
      pyodide.unpackArchive(zip, "zip", { extractDir: pack.zip.root });
      pyodide.runPython("import sys; sys.path.insert(0, " + JSON.stringify(pack.zip.root + "/web/py") + ")");
      api = pyodide.pyimport("aof_web");
      const info = JSON.parse(api.init(pack.zip.root));
      if (info.dataVersion !== pack.dataVersion) {
        throw new WorkerError("internal", "The randomizer's data is version " + info.dataVersion + ", its file list says " +
                              pack.dataVersion + ". Reload the page.");
      }
      readyInfo = { dataVersion: info.dataVersion, dataTag: info.dataTag, generator: info.generator,
                    pyodide: pyodide.version, seconds: (Date.now() - t0) / 1000 };
      progress("load", 1.0, "Ready");
      return readyInfo;
    })();
    ready.catch(() => { ready = null; });        // a failed load can be tried again
  }
  return ready;
}

// One answer of aof_web (JSON text): its fields, or a WorkerError of the kind it names.
function answer(text) {
  const a = JSON.parse(text);
  if (!a.ok) {
    const e = a.error;
    const extra = {};
    if (e.version !== undefined) extra.version = e.version;
    if (e.dataVersion !== undefined) extra.dataVersion = e.dataVersion;
    throw new WorkerError(e.kind, e.text, extra);
  }
  delete a.ok;
  return a;
}

async function build(msg) {
  await init();
  const t0 = Date.now();
  const fusion = new Uint8Array(msg.fusion);
  const aria = new Uint8Array(msg.aria);
  const seed = msg.seed === undefined || msg.seed === null ? null : String(msg.seed);
  const kw = { code: msg.code || null, settings_json: msg.settings ? JSON.stringify(msg.settings) : null, seed: seed,
               progress: (stage, fraction, text) => progress(stage, fraction, text) };
  const res = api.build.callKwargs(fusion, aria, kw);
  let image = null;
  let info;
  try {
    const img = res.get(0);
    try {
      info = answer(res.get(1));
      // one copy out of Python's memory into an ArrayBuffer of its own, which is then transferred to the page
      const buf = img.getBuffer("u8");
      try {
        image = buf.data.slice().buffer;
      } finally {
        buf.release();
      }
    } finally {
      if (img && img.destroy) img.destroy();
    }
  } finally {
    res.destroy();
    pyodide.runPython("import gc; gc.collect()");
  }
  post({ type: "done", image: image, spoiler: info.spoiler, code: info.code, seed: info.seed, sha1: info.sha1,
         filename: info.filename,
         stats: { seconds: (Date.now() - t0) / 1000, wasmMemory: wasmMemory(), report: info.report } }, [image]);
}

async function handle(msg) {
  switch (msg && msg.type) {
    case "init": {
      const r = await init();
      post({ type: "ready", dataVersion: r.dataVersion, dataTag: r.dataTag, generator: r.generator, pyodide: r.pyodide,
             seconds: r.seconds, wasmMemory: wasmMemory() });
      return;
    }
    case "schema": {
      await init();
      post({ type: "schema", schema: answer(api.schema()).schema });
      return;
    }
    case "decode": {
      await init();
      const a = answer(api.decode(String(msg.code || "")));
      post({ type: "decoded", settings: a.settings, seed: a.seed, dataVersion: a.dataVersion, dataTag: a.dataTag });
      return;
    }
    case "build":
      if (!(msg.fusion instanceof ArrayBuffer) || !(msg.aria instanceof ArrayBuffer)) {
        throw new WorkerError("rom", "Both ROMs are needed: choose your Metroid Fusion and your Aria of Sorrow files.");
      }
      await build(msg);
      return;
    default:
      throw new WorkerError("internal", "Unknown request " + JSON.stringify(msg && msg.type) + ".");
  }
}

function report(e) {
  if (e instanceof WorkerError) {
    post(Object.assign({ type: "error", kind: e.kind, text: e.message }, e.extra));
    return;
  }
  // anything else (Python's own errors come as their traceback: its last line says what failed)
  const lines = String((e && e.message) || e).trim().split("\n");
  post({ type: "error", kind: "internal", text: "Something went wrong inside the randomizer: " + lines[lines.length - 1] });
}

let queue = Promise.resolve();
self.onmessage = (ev) => {
  queue = queue.then(() => handle(ev.data)).catch(report);
};
