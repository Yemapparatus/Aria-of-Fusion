# Spike: samus-mars (census of MARS's Samus patches)

Evidence for `docs/design/port-samus-mars.md`. Static reading; no emulator.

```sh
python3 tools/fusion_base.py write mars build/samus-mars/mars.gba   # MARS release 0.14.1 base patch applied
python3 tools/spikes/samus-mars/census.py --samus                   # Samus files only; drop --samus for all
```

`census.py` reads `ref/mars-fusion-asm` (commit 32a9896) in `src/main.s` include order with the release flags
(DEBUG 0, QOL 1, optional patches off), resolves every `.org` it can (numbers, `equ` symbols from `inc/`, MARS's
`mf_u.sym`, the reserved patcher pointer slots), records the `.area`/`.region` size and the vanilla function that
contains the address, and parses `.defineregion` (vanilla space MARS frees for its autoregions). It then diffs the
vanilla ROM against the MARS ROM and assigns every changed run to a site, a free region, or "unexplained". Last, it
counts word-aligned literal-pool references to MARS's RAM in both ROMs.

Output: `build/samus-mars/census.json` (sites, runs, RAM names per file, per-file totals) and the printed summary.
It prints addresses and counts only, never ROM or patch bytes.

Limits: a site without `.area` is assumed to run to the next site (at most 0x400 bytes); runs just past such a site
are attributed to it as a heuristic (`after_site_without_area`). 80 `.org` expressions stay unresolved (room data
and `readptr(...)` forms; in the Samus files only three pause-screen OAM entries in `menu-edits.s`).

Independent verification (port-samus-mars.md section 8):

```sh
python3 tools/fusion_base.py write mars build/verify-samus-mars/mars.gba
python3 tools/spikes/samus-mars/rerun_proto.py --fusion-base vanilla --narrow --draw --aria-clip --x 6 --floor 9
python3 tools/spikes/samus-mars/rerun_proto.py --fusion-base mars --narrow --draw --aria-clip --x 6 --floor 9
```

`rerun_proto.py` is a copy of `tools/spikes/samus-proto/run_proto.py` with only its output folder changed to
`build/verify-samus-mars/proto/` (one emulator session per run, under 60 s).
