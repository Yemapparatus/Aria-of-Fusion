#!/usr/bin/env node
// vcount-probe.mjs - runs the measurement-only build aria-vcount.gba (vcount-hook.asm) from the savestate that
// aria-probe.mjs made at Soma's first control frame, and reports at which scanline Aria's main loop finishes its
// work (REG_VCOUNT on entry to Wait4Blank), idle and while walking/jumping. Lines 160-227 are VBlank.
// Usage: node vcount-probe.mjs <aria-vcount.gba> <dir with control.state>
import { spawn } from 'node:child_process';
import path from 'node:path';
import readline from 'node:readline';

const RUNNER = process.env.DIAMONDSOUL_DIR + '/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0';
const [rom, dir] = process.argv.slice(2);
const child = spawn(RUNNER, ['--rom', rom, '--stdin'], { stdio: ['pipe', 'pipe', 'inherit'] });
const rl = readline.createInterface({ input: child.stdout });
const q = []; const w = [];
rl.on('line', (l) => { const m = JSON.parse(l); if (w.length) w.shift()(m); else q.push(m); });
const next = () => (q.length ? Promise.resolve(q.shift()) : new Promise((r) => w.push(r)));
const cmd = async (l) => { child.stdin.write(l + '\n'); const r = await next(); if (r.fail) throw new Error(l + JSON.stringify(r.fail)); return r; };
await next();
await cmd(`loadstate "${path.join(dir, 'control.state')}"`);
async function measure(label, script) {
  await cmd('fill 0x0203F800 456 0');
  for (const l of script) await cmd(l);
  const h = Buffer.from((await cmd('readbytes 0x0203F800 456')).hex, 'hex');
  const hist = []; let n = 0;
  for (let v = 0; v < 228; v++) { const c = h.readUInt16LE(v * 2); if (c) { hist.push([v, c]); n += c; } }
  // the loop wakes at VBlank start (line 160); lines of work = (vcount - 160) mod 228
  const used = hist.flatMap(([v, c]) => Array(c).fill((v - 160 + 228) % 228)).sort((a, b) => a - b);
  const pct = (x) => used[Math.min(used.length - 1, Math.floor(x * used.length))];
  console.log(JSON.stringify({ label, waits: n, usedLines: { min: used[0], p50: pct(0.5), p95: pct(0.95), max: used[used.length - 1] }, ofFrame: `${((100 * used[used.length - 1]) / 228).toFixed(0)}% max`, raw: hist }));
}
await measure('idle 300 frames', ['run 300 nostatus']);
await measure('walk/jump 300 frames', ['keys RIGHT', 'run 60 nostatus', 'keys RIGHT+A', 'run 40 nostatus', 'keys LEFT', 'run 80 nostatus', 'keys LEFT+A', 'run 40 nostatus', 'keys B', 'run 40 nostatus', 'keys none', 'run 40 nostatus']);
await cmd('report');
child.stdin.write('quit\n');
