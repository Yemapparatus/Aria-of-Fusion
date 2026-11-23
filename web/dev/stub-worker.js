"use strict";
/* A stand-in for the builder (lane W2's worker/rando-worker.js) while the page is developed: it answers the page's
   messages (docs/design/m16-web-page.md 4) with fixed data. No Python, no ROM bytes: the "image" it returns is 32 MiB
   of zeros, so the page's downloads and memory can be tried. Open index.html?worker=stub through `make web-serve`,
   which serves the real schema at dev/schema.json (tools/web_serve.py). Not part of a release.

   Its seed codes are its own ("AOF1-" + base64url of JSON [seed, settings that differ, "stub"]); real codes fail to
   decode here. "AOF1-OLDVERSION" answers with a version error, "AOF1-ROMERROR" builds fail with a ROM error. */

const DATA_VERSION = "stub-0000";
const MIB = 1024 * 1024;
let schema = null;

const post = (m, t) => self.postMessage(m, t || []);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b64url = (s) => btoa(unescape(encodeURIComponent(s))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64url = (s) => decodeURIComponent(escape(atob(s.replace(/-/g, "+").replace(/_/g, "/"))));

async function loadSchema() {
  if (schema) return schema;
  const r = await fetch("schema.json", { cache: "no-store" });
  if (!r.ok) throw new Error("dev/schema.json: HTTP " + r.status + " (serve the page with make web-serve)");
  schema = await r.json();
  return schema;
}

function encode(seed, settings) {
  const diff = {};
  for (const [k, v] of Object.entries(settings)) {
    if (JSON.stringify(v) !== JSON.stringify(schema.defaults[k])) diff[k] = v;
  }
  return schema.code_prefix + b64url(JSON.stringify([String(seed), diff, "stub"]));
}
function decode(code) {
  if (code === "AOF1-OLDVERSION") {
    throw { kind: "version", version: "0123abcd", text: "This seed code was made by another release of the " +
      "randomizer (data version 0123abcd); open it at that release's address." };
  }
  let seed, diff;
  try {
    [seed, diff] = JSON.parse(unb64url(code.slice(schema.code_prefix.length)));
  } catch (e) {
    throw { kind: "code", text: "That is not a seed code this builder can read (mistyped, or not a seed code)." };
  }
  return { seed: BigInt(seed) <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(seed) : BigInt(seed),
           settings: Object.assign(JSON.parse(JSON.stringify(schema.defaults)), diff) };
}

async function stages(list) {
  for (const [stage, text, steps] of list) {
    for (let i = 0; i <= steps; i++) {
      post({ type: "progress", stage, fraction: i / steps, text });
      await sleep(120);
    }
  }
}

async function build(m) {
  if (!(m.fusion instanceof ArrayBuffer) || !(m.aria instanceof ArrayBuffer) ||
      m.fusion.byteLength !== 8 * MIB || m.aria.byteLength !== 8 * MIB) {
    throw { kind: "rom", text: "The builder did not receive two 8 MiB ROMs." };
  }
  if (m.code === "AOF1-ROMERROR") throw { kind: "rom", text: "Your Metroid Fusion ROM failed the builder's check." };
  let seed, settings;
  if (m.code) ({ seed, settings } = decode(m.code));
  else { seed = m.seed; settings = m.settings; }
  if (seed === undefined || seed === null) seed = Math.floor(Math.random() * 2 ** 31);
  await stages([["generate", "Placing the items (stub)", 5], ["patch", "Writing the image (stub)", 5]]);
  const code = m.code || encode(seed, settings);
  const image = new ArrayBuffer(32 * MIB);
  const sha1 = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-1", image)),
                          (b) => b.toString(16).padStart(2, "0")).join("");
  const spoiler = "Stub spoiler (no seed was generated)\nseed " + String(seed) + "\ncode " + code + "\nsettings " +
    JSON.stringify(settings, null, 1) + "\n";
  post({ type: "done", image, spoiler, code, seed, sha1,
         filename: "Metroidvania - Aria of Fusion Randomizer " + code + ".gba" }, [image]);
}

self.onmessage = async (e) => {
  const m = e.data || {};
  try {
    if (m.type === "init") {
      await stages([["load", "Loading the builder (stub)", 4]]);
      await loadSchema();
      post({ type: "ready", dataVersion: DATA_VERSION, generator: "stub" });
    } else if (m.type === "schema") {
      post({ type: "schema", schema: await loadSchema() });
    } else if (m.type === "decode") {
      const d = decode(String(m.code || ""));
      post({ type: "decoded", settings: d.settings, seed: d.seed, dataVersion: DATA_VERSION });
    } else if (m.type === "build") {
      await build(m);
    } else {
      throw { kind: "internal", text: "unknown message " + JSON.stringify(m.type) };
    }
  } catch (err) {
    post({ type: "error", kind: err.kind || "internal", text: err.text || String(err && err.message || err),
           version: err.version });
  }
};
