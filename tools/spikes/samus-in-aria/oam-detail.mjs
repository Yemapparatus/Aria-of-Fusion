#!/usr/bin/env node
// oam-detail.mjs - loads build/samus-in-aria/control.state (made by aria-probe.mjs) and lists every hardware OAM
// entry that is enabled, with position, size class, tile and palette, so Soma's own OAM footprint and the
// number of genuinely visible entries can be read off. Also prints OBJ palette row 0-3 colour counts.
// Usage: node oam-detail.mjs <aria.gba> <outDir>
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';

const RUNNER = process.env.DIAMONDSOUL_DIR + '/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0';
const [rom, outDir] = process.argv.slice(2);
const child = spawn(RUNNER, ['--rom', rom, '--stdin'], { stdio: ['pipe', 'pipe', 'inherit'] });
const rl = readline.createInterface({ input: child.stdout });
const q = []; const w = [];
rl.on('line', (l) => { const m = JSON.parse(l); if (w.length) w.shift()(m); else q.push(m); });
const next = () => (q.length ? Promise.resolve(q.shift()) : new Promise((r) => w.push(r)));
const cmd = async (l) => { child.stdin.write(l + '\n'); const r = await next(); if (r.fail) throw new Error(l + JSON.stringify(r.fail)); return r; };
await next();
await cmd(`loadstate "${path.join(outDir, 'control.state')}"`);
await cmd('run 1');
const o = Buffer.from((await cmd('readbytes 0x07000000 1024')).hex, 'hex');
const SIZES = [[[8, 8], [16, 16], [32, 32], [64, 64]], [[16, 8], [32, 8], [32, 16], [64, 32]], [[8, 16], [8, 32], [16, 32], [32, 64]]];
const rows = []; let visible = 0, enabled = 0;
for (let i = 0; i < 128; i++) {
  const a0 = o.readUInt16LE(i * 8), a1 = o.readUInt16LE(i * 8 + 2), a2 = o.readUInt16LE(i * 8 + 4);
  if ((a0 & 0x300) === 0x200) continue;
  enabled++;
  const shape = a0 >> 14, size = a1 >> 14; const [wd, ht] = SIZES[shape]?.[size] ?? [0, 0];
  let y = a0 & 0xFF; if (y >= 160) y -= 256; let x = a1 & 0x1FF; if (x >= 240) x -= 512;
  const vis = x + wd > 0 && x < 240 && y + ht > 0 && y < 160; if (vis) visible++;
  rows.push({ i, x, y, w: wd, h: ht, tile: a2 & 0x3FF, pal: a2 >> 12, prio: (a2 >> 10) & 3, vis });
}
const pal = Buffer.from((await cmd('readbytes 0x05000200 512')).hex, 'hex');
const palRows = []; for (let r = 0; r < 16; r++) { const s = new Set(); for (let c = 1; c < 16; c++) s.add(pal.readUInt16LE(r * 32 + c * 2)); palRows.push(s.size); }
child.stdin.write('quit\n');
const res = { enabled, visible, entries: rows, distinctColoursPerObjPalRow: palRows };
fs.writeFileSync(path.join(outDir, 'oam-detail.json'), JSON.stringify(res, null, 1));
console.log(JSON.stringify({ enabled, visible, palRows, pal0: rows.filter((r) => r.pal === 0), vis: rows.filter((r) => r.vis).map((r) => `${r.i}:${r.x},${r.y} ${r.w}x${r.h} t${r.tile.toString(16)} p${r.pal}`) }, null, 0));
