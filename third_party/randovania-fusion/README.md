# Randovania's Fusion logic database, converted (GPL-3.0)

These files are **Randovania's** work (github.com/randovania/randovania, its contributors), under **GPL-3.0**, converted
to the combined randomizer's graph format. They are not relicensed by this project.

| File | What | Made by |
|---|---|---|
| `fusion-graph.json` | Randovania's Fusion database (`randovania/games/fusion/logic_database/*.json`, its pickup database and its default preset "Open Sector Hub") as one graph: every node, connection and dock, the pickups, the templates, the misc resources, the damage rules | `tools/rando/logic/convert_fusion.py` |
| `test-layouts.json` | Randovania's own Fusion test layouts (`test/test_files/log_files/fusion/*.rdvgame`) in our ids, with the answer Randovania's resolver test expects for each (`test/conftest.py` SOLO_RDVGAMES) | the same |

Pinned source: release **v12.0.0**, commit `f6634c913f5783e42a696d7a47acf79ef7994404` (2026-11-01), fetched as a
blobless sparse clone into `ref/randovania/` (git-ignored) on 2026-11-21 with the lead's approval (2026-11-21: "Randovania's
Fusion Database should be good"; R1's plan: "Go for it"). To move the pin: fetch the new commit there, set `PIN` in the
converter, rerun it, run `make test-unit`, and record the commit here and in `THIRD-PARTY.md`.

No game data is in these files (Randovania's database holds names, room numbers and requirements, not ROM bytes).
The format: `docs/design/m14-logic.md`.
