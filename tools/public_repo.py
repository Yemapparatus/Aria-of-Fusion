"""The public copy of the repository (the lead, 2026-11-28: "Full history, address replaced"; 00-lead-directives.md
"a public source repository").

    python3 tools/public_repo.py build            # m1's history, every author and committer address replaced
    python3 tools/public_repo.py check            # the copy against m1: same trees, same commit count, no old address
    python3 tools/public_repo.py push --remote URL  # push the copy's main to the public repository (the lead's go)

The copy is a bare repository under build/public-repo (git-ignored). It is made with `git fast-export` and
`git fast-import`: the stream is parsed (its `data` blocks are copied byte for byte, so no file and no message is
touched) and only the address in each `author` and `committer` line is replaced. Names, dates, messages and every
file stay as they are. The rewrite is deterministic: the same history gives the same commit hashes, so a later run
on a longer m1 only adds commits and the push is a fast-forward.

Configuration (config.local.env, never committed): PUBLIC_AUTHOR_EMAIL, the address written on every commit (the
lead's GitHub no-reply address); PUBLIC_DEPLOY_KEY, the private SSH key the push uses (a deploy key with write access
on the public repository). Optional: PUBLIC_SOURCE_REF (default m1/crossing-prototype).
"""
import argparse
import os
import re
import subprocess
import sys

_TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS)
import projconfig  # noqa: E402

ROOT = projconfig.ROOT
OUT = os.path.join(ROOT, "build", "public-repo")
DEFAULT_REF = "m1/crossing-prototype"
IDENT = re.compile(rb"^(author|committer|tagger) (.*) <[^>]*> (\d+ [+-]\d{4})\n$")


def rewrite(stream_in, stream_out, email):
    """Copy a fast-export stream, replacing the address of every author, committer and tagger line. `data N` blocks
    are copied as N raw bytes (blobs and messages), so nothing inside a file or a message can be changed."""
    new = email.encode("utf-8")
    count = 0
    while True:
        line = stream_in.readline()
        if not line:
            return count
        if line.startswith(b"data "):
            stream_out.write(line)
            arg = line[5:].strip()
            if arg.startswith(b"<<"):
                raise SystemExit("delimited data blocks are not expected from git fast-export")
            n = int(arg)
            stream_out.write(stream_in.read(n))
            continue
        m = IDENT.match(line)
        if m:
            line = b"%s %s <%s> %s\n" % (m.group(1), m.group(2), new, m.group(3))
            count += 1
        stream_out.write(line)


def git(*args, cwd=ROOT, **kw):
    return subprocess.run(["git", *args], cwd=cwd, check=True, **kw)


def build(ref, email, out=OUT):
    if not os.path.isdir(out):
        os.makedirs(out)
        git("init", "-q", "--bare", "--initial-branch=main", cwd=out)
    full = subprocess.run(["git", "rev-parse", "--symbolic-full-name", ref], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip() or ref
    exp = subprocess.Popen(["git", "fast-export", "--signed-tags=strip", "--tag-of-filtered-object=drop",
                            "--reencode=yes", "--refspec", "%s:refs/heads/main" % full, full],
                           cwd=ROOT, stdout=subprocess.PIPE)
    imp = subprocess.Popen(["git", "fast-import", "--quiet", "--force"], cwd=out, stdin=subprocess.PIPE)
    n = rewrite(exp.stdout, imp.stdin, email)
    imp.stdin.close()
    if exp.wait() or imp.wait():
        raise SystemExit("fast-export or fast-import failed")
    print("public copy: %s, main %s, %d identity lines rewritten" % (
        os.path.relpath(out, ROOT), rev(out, "main"), n))


def rev(repo, ref):
    return subprocess.run(["git", "rev-parse", ref], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()


def check(ref, email, out=OUT):
    """The copy's main has m1's tree at every commit (compared at the tip and by count), and every author and committer
    address is the configured one."""
    src_tree, pub_tree = rev(ROOT, ref + "^{tree}"), rev(out, "main^{tree}")
    src_n = subprocess.run(["git", "rev-list", "--count", ref], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.strip()
    pub_n = subprocess.run(["git", "rev-list", "--count", "main"], cwd=out, check=True, capture_output=True,
                           text=True).stdout.strip()
    src_trees = subprocess.run(["git", "log", "--format=%T", ref], cwd=ROOT, check=True, capture_output=True,
                               text=True).stdout.split()
    pub_trees = subprocess.run(["git", "log", "--format=%T", "main"], cwd=out, check=True, capture_output=True,
                               text=True).stdout.split()
    addrs = set(subprocess.run(["git", "log", "--format=%ae%n%ce", "main"], cwd=out, check=True, capture_output=True,
                               text=True).stdout.split())
    ok = src_tree == pub_tree and src_n == pub_n and src_trees == pub_trees and addrs == {email}
    print("check: tip tree %s (%s), commits %s / %s, every tree %s, addresses %s -> %s" % (
        pub_tree[:12], "same" if src_tree == pub_tree else "DIFFERENT", pub_n, src_n,
        "same" if src_trees == pub_trees else "DIFFERENT", "only the configured one" if addrs == {email} else
        "OTHERS PRESENT", "OK" if ok else "FAIL"))
    return ok


def push(remote, key, out=OUT):
    env = dict(os.environ, GIT_SSH_COMMAND="ssh -i %s -o IdentitiesOnly=yes" % key)
    subprocess.run(["git", "push", remote, "main:main"], cwd=out, check=True, env=env)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("build", "check", "push"))
    ap.add_argument("--remote", help="the public repository's SSH URL (push)")
    ap.add_argument("--out", default=OUT, help="the copy's folder (default build/public-repo)")
    a = ap.parse_args(argv)
    cfg = projconfig.load()
    for k in ("PUBLIC_AUTHOR_EMAIL", "PUBLIC_DEPLOY_KEY", "PUBLIC_SOURCE_REF"):   # the environment wins, as elsewhere
        if os.environ.get(k):
            cfg[k] = os.environ[k]
    email = cfg.get("PUBLIC_AUTHOR_EMAIL")
    if not email:
        raise SystemExit("PUBLIC_AUTHOR_EMAIL is not set in config.local.env")
    ref = cfg.get("PUBLIC_SOURCE_REF") or DEFAULT_REF
    if a.cmd == "build":
        build(ref, email, a.out)
        return 0 if check(ref, email, a.out) else 1
    if a.cmd == "check":
        return 0 if check(ref, email, a.out) else 1
    if not a.remote:
        raise SystemExit("push needs --remote")
    if not check(ref, email, a.out):
        raise SystemExit("the copy does not match m1: run build first")
    key = cfg.get("PUBLIC_DEPLOY_KEY")
    if not key:
        raise SystemExit("PUBLIC_DEPLOY_KEY is not set in config.local.env")
    push(a.remote, os.path.expanduser(key), a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
