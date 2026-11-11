#!/bin/sh
# Renders the bridged world and three generated seeds with tools/world_page.py into build/world-page/.
# Run from the repository root. Seeds are generated into build/, never into crossings/.
set -e
O=build/world-page
mkdir -p "$O"
python3 tools/world_page.py build --out "$O" --name world_page
python3 tools/world_page.py render --out "$O" --name bridged-9 --discovered 9 --here 0 --cursor 3,4 --scale 3
python3 tools/world_page.py render --out "$O" --name bridged-none --cursor 0,0 --scale 3
python3 tools/world_page.py render --out "$O" --name bridged-all --discovered all --cursor 11,0 --here 11 --scale 3
for s in 7 42 1234; do
  python3 tools/world_links.py gen --seed $s --out "$O/links-seed$s.json" > "$O/links-seed$s.txt"
  python3 tools/world_page.py build "$O/links-seed$s.json" --out "$O" --name seed$s
  python3 tools/world_page.py render "$O/links-seed$s.json" --out "$O" --name seed$s-half --discovered 13 --here 15 --cursor 4,0 --scale 3
done
