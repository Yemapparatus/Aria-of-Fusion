# samus-weapons spike scripts

Evidence behind `docs/design/m4-samus-weapons.md`. Outputs go to `build/samus-weapons/` (git-ignored). Each script
runs one tracer session of a few seconds. Run from the repository root.

| Script | What |
|---|---|
| `repro.py --tag baseline` | every weapon on the station, then in castle room 03-23, on the demo as it was (`AOF_BASELINE_DIR`, or `build/stage4-baseline`); `--image built --tag repaired` on the tree as it is |
| `show.py TAG` | prints a `repro.py` result, station against castle |
| `montage.py OUT.png A.png ...` | several screenshots in one picture |
| `oam_census.py` | which OBJ tiles and palette rows Fusion's own weapons use on the station |
| `aria_obj_survey.py` | which tile slots and palette rows the castle uses, 15 rooms, Soma native |
| `find_fusion.py` | locates `ParticleUpdate`, the common sprite sheet and its palette in the user's ROM (addresses only) |
| `pb_timeline.py` | Fusion's own power bomb on the station, frame by frame |
| `dbg_charge.py N`, `dbg_flare.py` | the charged shot's sprites and the flare's tiles in the castle (need `repro.py --image built` first) |
