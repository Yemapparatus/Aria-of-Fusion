# fusecv's Aria of Sorrow relink lists

`relink-data.json` in this folder is the work of **fusecv**, author of the Aria of Sorrow Randomizer 2
(<https://aosrando.surge.sh/>). It lists, for the USA release of Castlevania: Aria of Sorrow, every place in the ROM
that holds an absolute pointer into the ROM (`pointerSites`, 36,384 entries) and every cross-function `BL` call site
(`blSites`, 22,896 entries), plus the bounds of the game's code and data blocks.

## Why it is here

Moving Aria of Sorrow to a different address inside the combined cartridge image means adding a constant to every
absolute ROM pointer, and to nothing else. This list says exactly where those pointers are. Without it the relocation
either hangs or silently corrupts graphics (see `docs/design/feasibility-combined-rom.md`, experiments E5 to E7).
`tools/reloc_aria.py` reads the `pointerSites` field only.

## Permission and credit

- fusecv approved this project's use of the lists. The project lead relayed that approval on 2026-11-10, and on
  2026-11-11 said the lists are fine to commit to this repository, with credit to **fusecv**.
- There is no written statement from fusecv on file; the record is `docs/design/00-lead-directives.md`.
- The lists carry no published licence. They are included here by permission and are **not relicensed** by this
  project: the GPL that covers the rest of this repository does not extend to this file. If you want to use the lists
  in another project, ask fusecv.

## Where the file came from

It is a byte-identical copy of the file the lead's diamondsoul project extracts from fusecv's randomizer bundle. The
`note` and `source` fields inside it are diamondsoul's own bookkeeping and refer to paths in that project.

## Do not edit

The build checks this file's SHA-256, entry count and block bounds against `layout.json` and stops on any difference.
Its expected SHA-256 is `59182f48aa9e4d6c158edee0a4ad0acbc8dccd772195f5ed8213ee9f71460201`.
