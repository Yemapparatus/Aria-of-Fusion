# SRAM spike: sharing one 32 KiB save chip

Evidence behind `docs/design/m1-sram-findings.md`. Spikes are not the build. Outputs go to `build/sram/`.

| Script | What it does | Time |
|---|---|---|
| `sram_tracer.c` | Headless libmgba driver with an exact SRAM write trace (every store: frame, pc, lr, a stack call chain, offset, value, old byte) and an SRAM read profile per load instruction. `policy fusion` / `policy aria BASE` emulate the proposed patches inside the emulator. Built by `common.py` | build ~5 s |
| `common.py` | Builds the tracer into `build/sram/bin/` with the host `gcc` against the libmgba SDK next to the configured `GBA_RUNNER` (or `MGBA_SDK`); the client; the SRAM pattern; report helpers | |
| `fusion_sram.py` | Fusion scenarios F1-F7: cold boot over foreign data, new game, soft reset, valid file A with foreign bytes elsewhere, a live copy at the backup address, a bad main copy, L+R boot | ~12 s |
| `aria_sram.py` | Aria scenarios A1-A6: cold boot, boot with magic only, new game, statue save in 0:14, soft reset, reboot and load | ~6 s |
| `cross_sram.py` | X1-X4: does a 256-byte record at 0x0100 survive the other vanilla engine's boot | ~5 s |
| `sram_static.py` | Static map of SRAM literals, `movs/lsls` sites and calls into the save libraries in both ROMs; SHA-1 guards of the proposed patch sites; `build/sram/proposed-patches.json` | ~3 s |
| `layout_roundtrip.py` | R1-R5: Fusion and Aria alternating over the proposed layout with the patches emulated | ~14 s |
| `fusion_patch_check.py` | Applies patches F2 and F3 to a scratch ROM copy in `build/sram/tmp/` (guarded, deleted afterwards) and boots it over a live copy at the backup address | ~3 s |

Run them one at a time (each starts one tracer; every tracer has a 60 s wall-clock limit):

```sh
python3 tools/spikes/sram/fusion_sram.py
python3 tools/spikes/sram/aria_sram.py
python3 tools/spikes/sram/cross_sram.py
python3 tools/spikes/sram/sram_static.py
python3 tools/spikes/sram/layout_roundtrip.py
python3 tools/spikes/sram/fusion_patch_check.py   # needs fusion_sram.py's outputs
```

Each tracer session takes the machine-wide emulator lock of tools/emu.py, so it queues behind other emulator runs.
The tracer has been promoted to tools/sram_trace.c and tools/sram_trace.py (used by the save_* emulator checks);
this copy stays as the evidence behind the findings.

The tracer uses only the public libmgba API; nothing of the diamondsoul runner is copied. It links the static
`libmgba.a` (MPL-2.0) that the lead's diamondsoul checkout already holds; nothing is downloaded.
