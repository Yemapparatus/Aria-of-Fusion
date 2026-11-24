"use strict";
/* Offline use (round R3, lane W1; docs/design/m16-web-page.md 12): the page, the builder (worker/rando-worker.js),
   Pyodide's files and our Python pack are kept in the browser's Cache Storage once loaded, so the page builds seeds
   with no network afterwards. Nothing the player picks is ever cached here: the ROMs are read from the player's files
   (or IndexedDB, when "Remember my ROMs" is ticked) and never fetched over the network.

   One cache per release: its name holds this script's scope, its own version (SW_VERSION) and the pack's data version
   (py/pack.json dataVersion), so a new release, or a new service worker, gets its own cache, and activating it removes
   the older caches of the same scope only.

   Version 2 (2026-11-24; m16-web-page.md 12.1): Cloudflare Pages answers /x.html with a 308 to /x ("pretty URLs").
   Version 1 cached what cache.add stored, a response marked "redirected", and a browser refuses a redirected response
   as the answer to a navigation: every link of the site failed. Now (1) a page (a navigation) goes to the network
   first, the cache standing in only when the network fails, and (2) nothing marked redirected is stored or served: it
   is copied into a fresh Response first. Without a pack (the development preview of web/) the version is "dev" and
   every request goes to the network first. */

const SW_VERSION = "v2";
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
  return { pack, name: PREFIX + SW_VERSION + ":" + (pack && pack.dataVersion ? pack.dataVersion : "dev") };
}

// A response a browser accepts for any request: a redirected one is copied into a new Response (not redirected).
async function plain(r) {
  if (!r || !r.redirected) return r;
  return new Response(await r.blob(), { status: r.status, statusText: r.statusText, headers: r.headers });
}

async function keep(cache, key, r) {
  if (r && r.status === 200 && r.type === "basic") {
    const p = await plain(r);
    await cache.put(key, p.clone());
    if (r.redirected && r.url !== key.toString()) await cache.put(r.url, p.clone());   // the pretty address too
  }
}

async function addAll(cache, rels) {
  // one by one: a file a development tree lacks (the pack, Pyodide) must not stop the rest
  await Promise.all(rels.map(async (rel) => {
    const u = new URL(rel, SCOPE);
    try {
      await keep(cache, u.toString(), await fetch(u, { cache: "no-store" }));
    } catch (e) { /* offline or missing: skipped */ }
  }));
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
  const keys = (await caches.keys()).filter((k) => k.startsWith(PREFIX + SW_VERSION + ":"));
  self.__aofCache = keys.length ? keys[keys.length - 1] : PREFIX + SW_VERSION + ":dev";
  return self.__aofCache;
}

// The addresses one page has under either server: x.html and x (Pages' pretty URL), dir/ and dir/index.html.
function aliases(url) {
  const u = new URL(url);
  u.search = "";
  u.hash = "";
  const p = u.pathname, out = [u.toString()];
  const add = (path) => { const v = new URL(u); v.pathname = path; out.push(v.toString()); };
  if (p.endsWith("/")) add(p + "index.html");
  else if (p.endsWith("/index.html")) add(p.slice(0, -"index.html".length));
  else if (p.endsWith(".html")) add(p.slice(0, -5));
  else if (!/\.[a-z0-9]+$/i.test(p)) add(p + ".html");
  return out;
}

async function fromCache(cache, req, nav) {
  for (const a of nav ? aliases(req.url) : [req.url]) {
    const r = await cache.match(a, { ignoreSearch: nav });
    if (r) return plain(r);
  }
  return nav ? plain(await cache.match(new URL("index.html", SCOPE).toString())) : null;
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || !req.url.startsWith(SCOPE)) return;
  if (/\.(gba|agb|bin|sav)$/i.test(new URL(req.url).pathname)) return;   // never a ROM or a save, even if asked for
  event.respondWith((async () => {
    const name = await cacheName();
    const cache = await caches.open(name);
    const nav = req.mode === "navigate";
    if (!nav && !name.endsWith(":dev")) {          // a release's files never change: the cache first
      const r = await fromCache(cache, req, false);
      if (r) return r;
    }
    try {
      const r = await fetch(req);                  // a page: the network first (its redirects are the browser's)
      keep(cache, req.url, r.clone()).catch(() => null);
      return r;
    } catch (e) {
      const r = await fromCache(cache, req, nav);
      if (r) return r;
      throw e;
    }
  })());
});
