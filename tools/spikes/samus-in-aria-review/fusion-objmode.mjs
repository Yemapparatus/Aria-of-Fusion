#!/usr/bin/env node
// fusion-objmode.mjs - load a Fusion in-game savestate (made by the soma-in-fusion study; vanilla Fusion), run a few
// frames, and report DISPCNT (bit 6 = 1D OBJ mapping) plus the OAM entries whose tile index is < 128 (Samus's window
// in Fusion's layout) with their size and palette. Read-only. Usage: node fusion-objmode.mjs <fusion.gba> <state> <outDir>
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
const RUNNER = process.env.DIAMONDSOUL_DIR + '/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0';
const [rom, state, outDir] = process.argv.slice(2);
const child = spawn(RUNNER, ['--rom', rom, '--stdin', '--no-aos'], { stdio: ['pipe', 'pipe', 'inherit'] });
const rl = readline.createInterface({ input: child.stdout });
const q = []; const w = [];
rl.on('line', (l) => { const m = JSON.parse(l); if (w.length) w.shift()(m); else q.push(m); });
const next = () => (q.length ? Promise.resolve(q.shift()) : new Promise((r) => w.push(r)));
const cmd = async (l) => { child.stdin.write(l + '\n'); const r = await next(); if (r.fail) throw new Error(l + JSON.stringify(r.fail)); return r; };
await next();
await cmd(`loadstate "${state}"`);
const SIZES = [[[8, 8], [16, 16], [32, 32], [64, 64]], [[16, 8], [32, 8], [32, 16], [64, 32]], [[8, 16], [8, 32], [16, 32], [32, 64]]];
const samples = [];
for (const k of ['none', 'RIGHT', 'RIGHT', 'A', 'B', 'DOWN']) {
  await cmd(`keys ${k}`); await cmd('run 20 nostatus');
  const dispcnt = (await cmd('read 0x04000000 16')).value;
  const o = Buffer.from((await cmd('readbytes 0x07000000 1024')).hex, 'hex');
  const ents = [];
  for (let i = 0; i < 128; i++) {
    const a0 = o.readUInt16LE(i * 8), a1 = o.readUInt16LE(i * 8 + 2), a2 = o.readUInt16LE(i * 8 + 4);
    if ((a0 & 0x300) === 0x200) continue;
    const tile = a2 & 0x3FF; if (tile >= 128) continue;
    const [wd, ht] = SIZES[a0 >> 14]?.[a1 >> 14] ?? [0, 0];
    // tile columns covered in a 32-wide 2D grid
    const c0 = tile & 31, c1 = c0 + wd / 8 - 1;
    ents.push({ i, tile, w: wd, h: ht, pal: a2 >> 12, colStart: c0, colEnd: c1, crosses16: c0 < 16 && c1 >= 16 });
  }
  samples.push({ keys: k, dispcnt: '0x' + dispcnt.toString(16), obj1D: !!(dispcnt & 0x40), samusEntries: ents });
}
await cmd(`screenshot "${path.join(outDir, 'fusion-objmode.png')}"`);
child.stdin.write('quit\n');
fs.writeFileSync(path.join(outDir, 'fusion-objmode.json'), JSON.stringify(samples, null, 1));
console.log(JSON.stringify(samples.map((s) => ({ k: s.keys, d: s.dispcnt, obj1D: s.obj1D, n: s.samusEntries.length, cross16: s.samusEntries.filter((e) => e.crosses16).length, e: s.samusEntries.map((e) => `t${e.tile} ${e.w}x${e.h} p${e.pal}`).join(' ') }))));
