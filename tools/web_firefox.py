#!/usr/bin/env python3
"""The page's worker in a real browser: headless Firefox (round R3, W3 (1), (2), (4); docs/design/m16-web-python.md 8).

    python3 tools/web_firefox.py [--site DIR] [--viewport 390x844] [--firefox /usr/bin/firefox]   (make web-firefox)

Serves the site (default: the newest build/web/release/<version>/, else build/web/site/) on 127.0.0.1 with a test
harness beside it under /__harness/, which is never part of the site: a page that starts the site's own worker
(worker/rando-worker.js) and loads the site's site.js, and two addresses that hand it this machine's ROMs. Firefox runs
headless with a fresh profile in build/web-firefox/ (its own network services switched off) and a phone-sized window,
and the harness page: init; seed 1 with the default settings built from the ROMs; the image's SHA-1 taken with Web
Crypto; a seed code of another data version decoded (a "version" error) and the page's pointer for it
(site.js releaseAddress). The image's SHA-1 must be the command line's (python3 -m tools.rando patch --seed 1). The
memory of Firefox's processes is sampled throughout (their resident memory, summed, at its peak), and the worker's own
WebAssembly memory is read. Results: build/web-firefox/summary.json. Nothing is fetched from any other host.

First, the links (links_check; --links-only for them alone): the site under a server that answers as Cloudflare Pages
does (/x.html a 308 to /x), the service worker active, every link of the site followed in a frame (results:
build/web-firefox/links.json; breakage WEB_FIREFOX_MUTATE=sw-v1, the service worker of before).
"""
import argparse
import hashlib
import http.server
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time

_TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS)
import projconfig  # noqa: E402
from rando.gen import settings as S  # noqa: E402

ROOT = projconfig.ROOT
OUT = os.path.join(ROOT, "build", "web-firefox")
PREFS = """user_pref("app.update.enabled", false);
user_pref("app.update.auto", false);
user_pref("app.normandy.enabled", false);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("browser.safebrowsing.malware.enabled", false);
user_pref("browser.safebrowsing.phishing.enabled", false);
user_pref("browser.safebrowsing.downloads.enabled", false);
user_pref("browser.safebrowsing.downloads.remote.enabled", false);
user_pref("browser.newtabpage.enabled", false);
user_pref("browser.region.network.url", "");
user_pref("browser.search.update", false);
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("datareporting.healthreport.uploadEnabled", false);
user_pref("toolkit.telemetry.enabled", false);
user_pref("toolkit.telemetry.unified", false);
user_pref("extensions.update.enabled", false);
user_pref("extensions.getAddons.cache.enabled", false);
user_pref("network.captive-portal-service.enabled", false);
user_pref("network.connectivity-service.enabled", false);
user_pref("network.dns.disablePrefetch", true);
user_pref("network.prefetch-next", false);
user_pref("services.settings.server", "http://127.0.0.1:9/");
user_pref("geo.provider.network.url", "");
user_pref("dom.push.enabled", false);
"""
HARNESS = """<!doctype html><meta charset="utf-8"><title>web worker harness</title>
<script src="/site.js"></script>
<script>
"use strict";
const OLD_CODE = %(old)s;
const out = { ua: navigator.userAgent, viewport: [innerWidth, innerHeight] };
const post = (p, o) => fetch(p, { method: "POST", body: JSON.stringify(o) });
(async () => {
  try {
    const w = new Worker("/worker/rando-worker.js");
    const progress = [];
    let waiting = null;
    w.onmessage = (e) => {
      const m = e.data;
      if (m.type === "progress") { progress.push([m.stage, m.fraction, m.text, performance.now() / 1000]); return; }
      const f = waiting; waiting = null; if (f) f(m);
    };
    w.onerror = (e) => post("/__harness/result", { error: "the worker failed: " + e.message });
    const ask = (msg, tr) => new Promise((r) => { waiting = r; w.postMessage(msg, tr || []); });
    let t = performance.now();
    out.ready = await ask({ type: "init" });
    out.initSeconds = (performance.now() - t) / 1000;
    const [f, a] = await Promise.all(["fusion", "aria"].map((g) => fetch("/__harness/rom/" + g).then((r) => r.arrayBuffer())));
    t = performance.now();
    const d = await ask({ type: "build", fusion: f, aria: a, seed: 1, settings: {} }, [f, a]);
    out.buildSeconds = (performance.now() - t) / 1000;
    out.transferred = f.byteLength === 0 && a.byteLength === 0;
    if (d.type !== "done") out.build = d;
    else {
      const h = new Uint8Array(await crypto.subtle.digest("SHA-1", d.image));
      out.sha1 = Array.from(h, (b) => b.toString(16).padStart(2, "0")).join("");
      Object.assign(out, { workerSha1: d.sha1, code: d.code, filename: d.filename, bytes: d.image.byteLength,
                           wasmMemory: d.stats && d.stats.wasmMemory });
    }
    out.oldCode = await ask({ type: "decode", code: OLD_CODE });
    out.pointer = window.AOF_SITE.releaseAddress(out.oldCode.version || out.oldCode.dataVersion);
    out.progress = progress;
  } catch (e) { out.error = String((e && e.stack) || e); }
  await post("/__harness/result", out);
})();
</script>
"""
TYPES = {".wasm": "application/wasm", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
         ".zip": "application/zip", ".webp": "image/webp", ".whl": "application/zip"}


def newest_release():
    d = os.path.join(ROOT, "build", "web", "release")
    vs = [os.path.join(d, v) for v in os.listdir(d) if os.path.isdir(os.path.join(d, v))] if os.path.isdir(d) else []
    return max(vs, key=os.path.getmtime) if vs else os.path.join(ROOT, "build", "web", "site")


def tree_rss(pid):
    """Resident memory of pid and every process below it, in bytes (from /proc)."""
    kids, rss = {}, {}
    for p in os.listdir("/proc"):
        if not p.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % p) as f:
                st = f.read().rsplit(")", 1)[1].split()
            kids.setdefault(int(st[1]), []).append(int(p))
            rss[int(p)] = int(st[21]) * os.sysconf("SC_PAGE_SIZE")
        except (OSError, IndexError, ValueError):
            pass
    todo, total, biggest, n = [pid], 0, 0, 0
    while todo:
        p = todo.pop()
        total += rss.get(p, 0)
        biggest = max(biggest, rss.get(p, 0))
        n += 1
        todo.extend(kids.get(p, []))
    return total, biggest, n


def cli_seed1():
    out = os.path.join(OUT, "cli")
    subprocess.run([sys.executable, "-m", "tools.rando", "patch", "--seed", "1", "--out", out], cwd=ROOT, check=True,
                   capture_output=True, timeout=300)
    with open(os.path.join(out, "patch-report.json"), encoding="utf-8") as f:
        rep = json.load(f)
    return rep["sha1"]


# ---------------------------------------------------------------- the links, under a server like Cloudflare Pages
# (lane W1, 2026-11-24; m16-web-page.md 12.1). Pages answers /x.html with a 308 to /x and serves /x from x.html, and
# /dir/ from dir/index.html. The site is served under /r/ (as a release's folder), so its service worker's scope is
# /r/ and the harness page, at /__harness/, is outside it. The harness opens the site in a frame, lets the service
# worker install and take the frame, then follows the site's links in the frame, each judged by what it must show.
# WEB_FIREFOX_MUTATE=sw-v1 serves the service worker of before (pages from the cache, redirected responses kept as
# they are): the links fail.
LINKS_HARNESS = """<!doctype html><meta charset="utf-8"><title>links harness</title><body>
<script>
"use strict";
const out = { steps: [] };
const post = (o) => fetch("/__harness/result", { method: "POST", body: JSON.stringify(o) });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const f = document.createElement("iframe");
f.style.width = "390px"; f.style.height = "800px";
document.body.append(f);
const load = (go) => new Promise((r) => { f.onload = () => r(); go(); });
function look(expect) {
  try {
    const d = f.contentDocument;
    return { url: f.contentWindow.location.pathname + f.contentWindow.location.hash,
             ok: !!(d && (expect.startsWith("text:") ? d.body && d.body.textContent.includes(expect.slice(5))
                                                     : d.querySelector(expect))) };
  } catch (e) { return { ok: false, error: String(e) }; }
}
async function click(from, sel, expect) {
  const d = f.contentDocument, a = d && d.querySelector(sel);
  if (!a) { out.steps.push({ from, sel, ok: false, error: "no such link" }); return; }
  await load(() => a.click());
  await wait(300);
  out.steps.push(Object.assign({ from, sel }, look(expect)));
}
(async () => {
  try {
    await load(() => { f.src = "/r/"; });
    for (let i = 0; i < 120 && !(f.contentWindow.navigator.serviceWorker && f.contentWindow.navigator.serviceWorker.controller); i++) await wait(250);
    out.controlled = !!f.contentWindow.navigator.serviceWorker.controller;
    for (let i = 0; i < 120; i++) {
      const ks = await caches.keys();
      const n = ks.length ? (await (await caches.open(ks[0])).keys()).length : 0;
      if (n >= 12) { out.cached = n; break; }
      await wait(250);
    }
    // Chromium refuses a redirected response as a navigation's answer (Firefox lets it pass): so no cached response
    // may be one, whatever this browser does with it
    const red = [];
    for (const k of await caches.keys())
      for (const q of await (await caches.open(k)).keys())
        if ((await (await caches.open(k)).match(q)).redirected) red.push(new URL(q.url).pathname);
    out.steps.push({ from: "cache", sel: "no redirected response kept", ok: red.length === 0, error: red.join(" ") });
    await load(() => { f.src = "/r/index.html"; });
    out.steps.push(Object.assign({ from: "address", sel: "/r/index.html" }, look("#read-first")));
    await click("index", "#read-first", "#soma");
    await click("heroes", 'header a[href="index.html"]', "#read-first");
    await click("index", 'a[href="about.html#credit-mars"]', "#credit-mars");
    await click("about", 'header a[href="index.html"]', "#read-first");
    await click("index", 'footer a[href="about.html"]', "#licence-h");
    const src = f.contentDocument.querySelector("#source-line a");
    if (src) {
      const r = await f.contentWindow.fetch(src.href);
      const b = new Uint8Array(await r.arrayBuffer());
      out.steps.push({ from: "about", sel: "#source-line a (" + src.getAttribute("href") + ")",
                       ok: r.ok && b[0] === 0x50 && b[1] === 0x4B, bytes: b.length });
    } else out.steps.push({ from: "about", sel: "#source-line a", ok: false, error: "no source link" });
    await click("about", 'a[href="LICENSE.txt"]', "text:GNU GENERAL PUBLIC LICENSE");
    await load(() => { f.src = "/r/heroes"; });
    out.steps.push(Object.assign({ from: "address", sel: "/r/heroes" }, look("#soma")));
  } catch (e) { out.error = String((e && e.stack) || e); }
  await post(out);
})();
</script>
"""


def links_check(site, firefox, timeout, viewport):
    """The site's links under a Pages-like server with the service worker active; returns (problems, result)."""
    page = LINKS_HARNESS.encode()
    mutate = os.environ.get("WEB_FIREFOX_MUTATE")
    result, done, served = {}, threading.Event(), []

    class Pages(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kw):
            super().__init__(*args, directory=site, **kw)

        def log_message(self, *args):
            pass

        def guess_type(self, path):
            return TYPES.get(os.path.splitext(path)[1], super().guess_type(path))

        def _send(self, body, ctype, code=200, extra=()):
            if self.command == "GET" and not self.path.startswith("/__harness/"):
                served.append([self.path, code])             # what the server answered: which address, which code
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path, _, query = self.path.partition("?")
            if path == "/__harness/links.html":
                return self._send(page, "text/html; charset=utf-8")
            if path == "/r":
                return self._send(b"", "text/plain", 308, [("Location", "/r/")])
            if not path.startswith("/r/"):
                return self._send(b"not found", "text/plain", 404)
            rel = path[3:]
            if rel.endswith(".html"):                    # Pages: /x.html -> 308 /x, /index.html -> 308 ./
                to = "/r/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel[:-5])
                return self._send(b"", "text/plain", 308, [("Location", to + ("?" + query if query else ""))])
            fs = os.path.join(site, rel)
            if rel == "" or rel.endswith("/"):
                fs = os.path.join(fs, "index.html")
            elif not os.path.exists(fs) and os.path.exists(fs + ".html"):
                fs += ".html"
            if not os.path.isfile(fs):
                return self._send(b"not found", "text/plain", 404)
            with open(fs, "rb") as fh:
                body = fh.read()
            if mutate == "sw-v1" and rel == "sw.js":     # the breakage: pages from the cache, redirects kept
                body = body.replace(b"if (!r || !r.redirected) return r;", b"return r;")
                body = body.replace(b'if (!nav && !name.endsWith(":dev"))', b'if (!name.endsWith(":dev"))')
            return self._send(body, self.guess_type(fs))

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path == "/__harness/result":
                result.update(json.loads(body))
                done.set()
            self._send(b"{}", "application/json")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/__harness/links.html" % srv.server_address[1]
    prof = os.path.join(OUT, "profile-links")
    shutil.rmtree(prof, ignore_errors=True)
    os.makedirs(prof)
    with open(os.path.join(prof, "user.js"), "w", encoding="utf-8") as fh:
        fh.write(PREFS)
    w, h = viewport.split("x")
    env = dict(os.environ, MOZ_HEADLESS="1", MOZ_HEADLESS_WIDTH=w, MOZ_HEADLESS_HEIGHT=h)
    ff = subprocess.Popen([firefox, "--headless", "--no-remote", "--new-instance", "--profile", prof, url], env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    done.wait(timeout)
    try:
        os.killpg(ff.pid, signal.SIGTERM)
        ff.wait(10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        os.killpg(ff.pid, signal.SIGKILL)
    srv.shutdown()
    P = []
    if not result:
        P.append("links: no result from Firefox in %d s" % timeout)
    elif result.get("error"):
        P.append("links: the harness says: %s" % result["error"])
    else:
        if not result.get("controlled"):
            P.append("links: the service worker never took the page")
        for s in result.get("steps", []):
            if not s.get("ok"):
                P.append("links: %s -> %s failed (%s)" % (s["from"], s["sel"], s.get("url") or s.get("error")))
        if len(result.get("steps", [])) < 10:
            P.append("links: only %d steps ran" % len(result.get("steps", [])))
    result["served"] = served
    bad = [s for s in served if s[1] >= 400 and s[0].startswith("/r/")]   # the site's own addresses
    if bad:
        P.append("links: the server answered %s" % ", ".join("%s %d" % (u, c) for u, c in bad))
    return P, result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--site", default=None)
    ap.add_argument("--viewport", default="390x844")
    ap.add_argument("--firefox", default="/usr/bin/firefox")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--links-only", action="store_true", help="only the links under a Pages-like server")
    a = ap.parse_args(argv)
    site = os.path.abspath(a.site or newest_release())
    os.makedirs(OUT, exist_ok=True)
    LP, lres = links_check(site, a.firefox, 120, a.viewport)
    with open(os.path.join(OUT, "links.json"), "w", encoding="utf-8") as f:
        json.dump({"site": os.path.relpath(site, ROOT), "problems": LP, "result": lres}, f, indent=1)
    print("links under a Pages-like server, service worker active: %d steps, %s" % (
        len(lres.get("steps", [])), "FAIL" if LP else "all followed"))
    if a.links_only:
        if LP:
            print("FAIL:\n  " + "\n  ".join(LP))
            return 1
        print("PASS: every link works under a Pages-like server with the service worker")
        return 0
    with open(os.path.join(site, "py", "pack.json"), encoding="utf-8") as f:
        tag = json.load(f)["dataTag"]
    other = "0000" if tag != "0000" else "ffff"
    cfg = projconfig.load()
    roms = {g: projconfig.require(cfg, k) for g, k in (("fusion", "FUSION_ROM"), ("aria", "ARIA_ROM"))}
    page = (HARNESS % {"old": json.dumps(S.encode(1, {}, other))}).encode()
    result, done = {}, threading.Event()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kw):
            super().__init__(*args, directory=site, **kw)

        def log_message(self, *args):
            pass

        def guess_type(self, path):
            return TYPES.get(os.path.splitext(path)[1], super().guess_type(path))

        def _send(self, body, ctype):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/__harness/index.html":
                return self._send(page, "text/html; charset=utf-8")
            if path.startswith("/__harness/rom/") and path[15:] in roms:
                with open(roms[path[15:]], "rb") as f:
                    return self._send(f.read(), "application/octet-stream")
            return super().do_GET()

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path == "/__harness/result":
                result.update(json.loads(body))
                done.set()
            self._send(b"{}", "application/json")

    want = cli_seed1()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/__harness/index.html" % srv.server_address[1]
    prof = os.path.join(OUT, "profile")
    shutil.rmtree(prof, ignore_errors=True)
    os.makedirs(prof)
    with open(os.path.join(prof, "user.js"), "w", encoding="utf-8") as f:
        f.write(PREFS)
    w, h = a.viewport.split("x")
    env = dict(os.environ, MOZ_HEADLESS="1", MOZ_HEADLESS_WIDTH=w, MOZ_HEADLESS_HEIGHT=h)
    t0 = time.time()
    ff = subprocess.Popen([a.firefox, "--headless", "--no-remote", "--new-instance", "--profile", prof,
                           "--window-size=%s,%s" % (w, h), url], env=env, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True)
    peak = {"total": 0, "biggest": 0, "processes": 0}
    while not done.wait(0.25):
        tot, big, n = tree_rss(ff.pid)
        peak = {"total": max(peak["total"], tot), "biggest": max(peak["biggest"], big),
                "processes": max(peak["processes"], n)}
        if time.time() - t0 > a.timeout or ff.poll() is not None:
            break
    seconds = time.time() - t0
    try:
        os.killpg(ff.pid, signal.SIGTERM)
        ff.wait(10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        os.killpg(ff.pid, signal.SIGKILL)
    srv.shutdown()
    P = list(LP)
    if not result:
        P.append("no result from Firefox in %d s" % seconds)
    elif result.get("error") or result.get("build"):
        P.append("the harness says: %s" % (result.get("error") or result.get("build")))
    else:
        if result["sha1"] != want or result["workerSha1"] != want:
            P.append("seed 1 in Firefox is %s (worker says %s), the command line's %s" % (
                result["sha1"][:8], result["workerSha1"][:8], want[:8]))
        oc = result["oldCode"]
        if oc.get("kind") != "version" or oc.get("version") != other or result["pointer"] != "../%s/" % other:
            P.append("a code of data %s: %r, pointer %r" % (other, oc, result["pointer"]))
        if not result["transferred"]:
            P.append("the ROMs were copied, not transferred")
    summary = {"site": os.path.relpath(site, ROOT), "viewport": a.viewport, "cli_sha1": want, "seconds": round(seconds, 1),
               "firefox_memory_peak": peak, "result": {k: v for k, v in result.items() if k != "progress"},
               "progress": result.get("progress"), "problems": P}
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    if result.get("sha1"):
        print("Firefox (%s), window %s: init %.1f s, seed 1 built in %.1f s, SHA-1 %s (the command line's %s); "
              "Python's memory %d MiB; Firefox's processes at most %d MiB together (%d processes, the largest %d MiB)"
              % (result["ua"].split()[-1], "x".join(map(str, result["viewport"])), result["initSeconds"],
                 result["buildSeconds"], result["sha1"][:8], want[:8], (result.get("wasmMemory") or 0) >> 20,
                 peak["total"] >> 20, peak["processes"], peak["biggest"] >> 20))
        print("a code of data %s: %s error, pointer %s" % (other, result["oldCode"].get("kind"), result["pointer"]))
    if P:
        print("FAIL:\n  " + "\n  ".join(P))
        return 1
    print("PASS: Firefox builds the command line's image")
    return 0


if __name__ == "__main__":
    sys.exit(main())
