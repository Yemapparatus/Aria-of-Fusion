#!/usr/bin/env node
// ewram-canary.mjs - from the samus-in-aria control savestate (vanilla Aria, Soma in the first room), report
// non-zero bytes in EWRAM 0x02025554-0x0203FFFF, then fill 0x02025560-0x0203FFFF with 0xA5, play a short
// scripted sequence (walk, jump, pause menu, map, door transition, walk back) and report which ranges vanilla
// overwrote. Read-only on the ROM; writes only a JSON summary. Usage: node ewram-canary.mjs <aria.gba> <stateDir> <outDir>
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
const RUNNER = process.env.DIAMONDSOUL_DIR + '/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0';
const [rom, stateDir, outDir] = process.argv.slice(2);
const child = spawn(RUNNER, ['--rom', rom, '--stdin'], { stdio: ['pipe', 'pipe', 'inherit'] });
const rl = readline.createInterface({ input: child.stdout });
const q = []; const w = [];
rl.on('line', (l) => { const m = JSON.parse(l); if (w.length) w.shift()(m); else q.push(m); });
const next = () => (q.length ? Promise.resolve(q.shift()) : new Promise((r) => w.push(r)));
const cmd = async (l) => { child.stdin.write(l + '\n'); const r = await next(); if (r.fail) throw new Error(l + JSON.stringify(r.fail)); return r; };
const LO = 0x02025554, FILL = 0x02025560, HI = 0x02040000;
const bytes = async (a, n) => Buffer.from((await cmd(`readbytes 0x${a.toString(16)} ${n}`)).hex, 'hex');
const runs = (buf, base, pred) => { const out = []; let s = -1; for (let i = 0; i <= buf.length; i++) { const p = i < buf.length && pred(buf[i]); if (p && s < 0) s = i; if (!p && s >= 0) { out.push([base + s, i - s]); s = -1; } } return out; };
await next();
await cmd(`loadstate "${path.join(stateDir, 'control.state')}"`);
const before = await bytes(LO, HI - LO);
const nz = runs(before, LO, (b) => b !== 0);
await cmd(`fill 0x${FILL.toString(16)} ${HI - FILL} 0xA5`);
const log = [];
const step = async (l) => { const r = await cmd(l); log.push([l, r.frame]); return r; };
await step('keys RIGHT'); await step('run 90');
await step('press A 20 10'); await step('press A 20 10');
await step('keys none'); await step('run 10');
await step('press START 4 60'); await step('press B 4 60');
await step('press SELECT 4 90'); await step('press B 4 60');
await step('keys RIGHT'); await step('run 900');
await step('keys LEFT'); await step('run 600');
await step('keys none'); await step('run 30');
const status = (await cmd('status')).status;
const after = await bytes(FILL, HI - FILL);
const changed = runs(after, FILL, (b) => b !== 0xA5);
await cmd(`screenshot "${path.join(outDir, 'ewram-canary-end.png')}"`);
child.stdin.write('quit\n');
const res = { nonZeroAtControl: nz.map(([a, n]) => [`0x${a.toString(16)}`, n]), changedAfterPlay: changed.map(([a, n]) => [`0x${a.toString(16)}`, n]), changedBytes: changed.reduce((s, r) => s + r[1], 0), endStatus: status?.aos, log };
fs.writeFileSync(path.join(outDir, 'ewram-canary.json'), JSON.stringify(res, null, 1));
console.log(JSON.stringify({ nonZeroRuns: res.nonZeroAtControl.length, nz: res.nonZeroAtControl.slice(0, 20), changedRuns: res.changedAfterPlay.length, changed: res.changedAfterPlay.slice(0, 30), changedBytes: res.changedBytes, end: status?.aos }));
