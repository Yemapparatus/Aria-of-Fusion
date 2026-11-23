/* The headless half of tools/web_equal.py (round R3, lane W2; docs/design/m16-web-python.md 5).
 *
 *   node tools/web_equal_node.js JOB.json
 *
 * Runs the page's worker (SITE/worker/rando-worker.js, as `make web-pack` gathers it) in a Node worker thread, with the
 * few things a browser's worker has and Node's lacks: self, self.location (the script's file URL), postMessage and
 * onmessage, importScripts, and fetch for the site's own files (file: URLs only; nothing else is fetched). Pyodide is
 * the site's own copy. Then it sends what the page sends (init, schema, decode, build) and writes each image and a
 * result file. JOB: {site, fusion, aria, out, builds: [{seed} | {code}], decode: [codes], badRom: true}.
 * Every message of the worker is recorded; the peak memory is the process's (resourceUsage maxRSS) and Python's
 * (the WebAssembly memory, which only grows).
 */
"use strict";
const fs = require("fs");
const path = require("path");
const { Worker } = require("worker_threads");

const BOOT = `
const { parentPort, workerData } = require("worker_threads");
const fs = require("fs");
const vm = require("vm");
const { pathToFileURL, fileURLToPath } = require("url");
const script = workerData.script;
globalThis.self = globalThis;
self.location = new URL(pathToFileURL(script).href);
self.postMessage = (msg, transfer) => parentPort.postMessage(msg, transfer);
self.importScripts = (...urls) => { for (const u of urls) Object.assign(globalThis, require(fileURLToPath(u))); };
globalThis.fetch = async (u) => {
  const s = String(u);
  if (!s.startsWith("file:")) throw new Error("the headless check fetches nothing from the network: " + s);
  try { return new Response(fs.readFileSync(fileURLToPath(s))); } catch (e) { return new Response(null, { status: 404 }); }
};
parentPort.on("message", (data) => {
  if (data && data.type === "__probe") {        // the check's own question, not the page's: what Python loaded
    const py = vm.runInThisContext("pyodide");
    const r = py.runPython(\`
import json, sys
mods = {n: getattr(m, "__file__", None) for n, m in list(sys.modules.items())}
json.dumps({"native": sorted(n for n, f in mods.items() if f and f.endswith((".so", ".pyd", ".wasm"))),
            "blocked_present": sorted(n for n in mods if n.split(".")[0] in ("rpds", "jsonschema", "referencing")),
            "modules": len(mods), "python": sys.version.split()[0]})\`);
    parentPort.postMessage({ type: "__probe", result: JSON.parse(r), loadedPackages: Object.keys(py.loadedPackages) });
    return;
  }
  self.onmessage({ data: data });
});
vm.runInThisContext(fs.readFileSync(script, "utf8"), { filename: script });
`;

function main() {
  const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const script = path.resolve(job.site, "worker", "rando-worker.js");
  const w = new Worker(BOOT, { eval: true, workerData: { script: script } });
  const log = [];
  const start = Date.now();
  let waiting = null;
  w.on("message", (m) => {
    const rec = Object.assign({}, m, { t: Date.now() });
    if (m.image) rec.image = m.image.byteLength;
    if (m.spoiler) rec.spoiler = m.spoiler.length;
    log.push(rec);
    if (m.type !== "progress" && waiting) {
      const f = waiting;
      waiting = null;
      f(m);
    }
  });
  w.on("error", (e) => { console.error("worker failed:", e); process.exit(2); });
  const ask = (msg, transfer) => new Promise((resolve) => { waiting = resolve; w.postMessage(msg, transfer || []); });
  const rom = (p) => { const b = fs.readFileSync(p); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };

  (async () => {
    const res = { builds: [], decodes: [] };
    let t = Date.now();
    res.ready = await ask({ type: "init" });
    res.initSeconds = (Date.now() - t) / 1000;
    res.schema = await ask({ type: "schema" });
    for (const b of job.builds) {
      const f = rom(job.fusion);
      const a = rom(job.aria);
      t = Date.now();
      const msg = Object.assign({ type: "build", fusion: f, aria: a }, b);
      const d = await ask(msg, [f, a]);
      const seconds = (Date.now() - t) / 1000;
      const out = { asked: b, seconds: seconds, transferredIn: f.byteLength === 0 && a.byteLength === 0 };
      if (d.type === "done") {
        const file = path.join(job.out, "web-" + (b.code ? "code-" : "seed-") + String(d.seed) + ".gba");
        fs.writeFileSync(file, Buffer.from(d.image));
        fs.writeFileSync(file.replace(/\.gba$/, ".spoiler.txt"), d.spoiler);
        Object.assign(out, { type: d.type, file: file, sha1: d.sha1, code: d.code, seed: d.seed, filename: d.filename,
                             bytes: d.image.byteLength, stats: { seconds: d.stats.seconds, wasmMemory: d.stats.wasmMemory } });
      } else {
        out.answer = d;
      }
      res.builds.push(out);
    }
    for (const c of job.decode || []) res.decodes.push({ code: c, answer: await ask({ type: "decode", code: c }) });
    if (job.badRom) {
      const a = rom(job.aria);
      res.badRom = await ask({ type: "build", fusion: new ArrayBuffer(16), aria: a, seed: 1 }, [a]);
    }
    res.probe = await ask({ type: "__probe" });
    res.maxRSS = process.resourceUsage().maxRSS * 1024;
    res.progress = log.filter((m) => m.type === "progress").map((m) => [m.stage, m.fraction, m.text,
                                                                        (m.t - start) / 1000]);
    fs.writeFileSync(path.join(job.out, "web-result.json"), JSON.stringify(res, null, 1));
    await w.terminate();
  })().catch((e) => { console.error(e); process.exit(1); });
}

main();
