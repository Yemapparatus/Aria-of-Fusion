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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--site", default=None)
    ap.add_argument("--viewport", default="390x844")
    ap.add_argument("--firefox", default="/usr/bin/firefox")
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args(argv)
    site = os.path.abspath(a.site or newest_release())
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
    P = []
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
