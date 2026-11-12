#!/bin/sh
# Disassemble a vanilla ROM range as Thumb: dis.sh aria|fusion START STOP (bus addresses). Output only on the
# terminal (ROM-derived text is never written into the repository).
set -e
cd "$(dirname "$0")/../../.."
case "$1" in
  aria) rom="roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba" ;;
  fusion) rom="roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba" ;;
  *) echo "usage: dis.sh aria|fusion START STOP"; exit 1 ;;
esac
od=.tools/arm-gnu-toolchain-14.3.rel1/bin/arm-none-eabi-objdump
"$od" -D -b binary -marm -Mforce-thumb --adjust-vma=0x08000000 --start-address="$2" --stop-address="$3" "$rom" | tail -n +8
