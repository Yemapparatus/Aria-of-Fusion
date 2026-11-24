"use strict";
/* Offline use (round R3, lane W1; docs/design/m16-web-page.md 12): the page, the builder (worker/rando-worker.js),
   Pyodide's files and our Python pack are kept in the browser's Cache Storage once loaded, so the page builds seeds
   with no network afterwards. Nothing the player picks is ever cached here: the ROMs are read from the player's files
   (or IndexedDB, when "Remember my ROMs" is ticked) and never fetched over the network.

   One cache per release: its name holds this script's scope and the pack's data version (py/pack.json dataVersion),
   so a new release (a new data version, or its own versioned folder) gets its own cache, and activating it removes
   the older caches of the same scope only. A release's files never change, so they are served cache-first. Without a
   pack (the development preview of web/), the version is "dev" and every request goes to the network first, the cache
   only standing in when the network fails. */

const SCOPE = self.registration.scope;
const PREFIX = "aof:" + SCOPE + ":";
const SHELL = ["./", "index.html", "app.js", "style.css", "site.js", "about.html", "heroes.html", "LICENSE.txt",
               "art/title-source.webp", "worker/rando-worker.js", "py/pack.json"];
const PYODIDE = "pyodide/";
const PYODIDE_CORE = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json",
                      "package.json"];

async function json(rel) {
  try {
    const r = await fetch(new URL(rel, SCOPE), { cache: "no-store" });
    return r.ok ? await r.json() : null;
  } catch (e) {
    return null;
  }
}

async function version() {
  const pack = await json("py/pack.json");
  return { pack, name: PREFIX + (pack && pack.dataVersion ? pack.dataVersion : "dev") };
}

async function addAll(cache, rels) {
  // one by one: a file a development tree lacks (the pack, Pyodide) must not stop the rest
  await Promise.all(rels.map((rel) => cache.add(new URL(rel, SCOPE)).catch(() => null)));
}

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const { pack, name } = await version();
    const cache = await caches.open(name);
    const files = SHELL.slice();
    if (pack) {
      files.push(pack.zip.path);
      for (const f of PYODIDE_CORE) files.push(PYODIDE + f);
      const lock = await json(PYODIDE + "pyodide-lock.json");
      for (const p of (pack.pyodide && pack.pyodide.packages) || []) {
        const entry = lock && lock.packages && lock.packages[p];
        if (entry && entry.file_name) files.push(PYODIDE + entry.file_name);
      }
    }
    await addAll(cache, files);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const { name } = await version();
    for (const key of await caches.keys()) {
      if (key.startsWith(PREFIX) && key !== name) await caches.delete(key);
    }
    self.__aofCache = name;
    await self.clients.claim();
  })());
});

async function cacheName() {
  if (self.__aofCache) return self.__aofCache;
  const keys = (await caches.keys()).filter((k) => k.startsWith(PREFIX));
  self.__aofCache = keys.length ? keys[keys.length - 1] : PREFIX + "dev";
  return self.__aofCache;
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || !req.url.startsWith(SCOPE)) return;
  if (/\.(gba|agb|bin|sav)$/i.test(new URL(req.url).pathname)) return;   // never a ROM or a save, even if asked for
  event.respondWith((async () => {
    const name = await cacheName();
    const cache = await caches.open(name);
    const dev = name.endsWith(":dev");
    const nav = req.mode === "navigate";
    const hit = () => cache.match(req, { ignoreSearch: nav }).then((r) => r || (nav ? cache.match("index.html") : null));
    if (!dev) {
      const r = await hit();
      if (r) return r;
    }
    try {
      const r = await fetch(req);
      if (r.status === 200 && r.type === "basic") cache.put(req, r.clone()).catch(() => null);
      return r;
    } catch (e) {
      const r = await hit();
      if (r) return r;
      throw e;
    }
  })());
});
