#!/usr/bin/env node
// aria-probe.mjs - samus-in-aria spike: boots vanilla Aria (USA) to Soma's first controllable frame in the headless
// runner and measures what a foreign player character has to live with:
//   1. display mode (DISPCNT OBJ mapping), OBJ VRAM slot table, OBJ palette rows in use, shadow-OAM entries in use;
//   2. the collision layer: which bgInfo layer the collision code reads, the per-8-px collision bytes of the room,
//      and whether 32x32 blocks are internally non-uniform (i.e. whether 8 px is the real granularity);
//   3. Soma's walk and jump trajectory (16.16 screen position + camera), to calibrate units.
// Writes only under build/samus-in-aria/. One runner process, well under 60 s. Uses the lead's prebuilt runner.
// Usage: node aria-probe.mjs <aria.gba> <outDir>
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';

const RUNNER = process.env.DIAMONDSOUL_DIR + '/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0';
const [rom, outDir] = process.argv.slice(2);
fs.mkdirSync(outDir, { recursive: true });
const hex = (v, d = 8) => '0x' + (v >>> 0).toString(16).toUpperCase().padStart(d, '0');
const t0 = Date.now();

const child = spawn(RUNNER, ['--rom', rom, '--stdin'], { stdio: ['pipe', 'pipe', 'inherit'] });
const rl = readline.createInterface({ input: child.stdout });
const queue = []; const waiters = [];
rl.on('line', (l) => { const m = JSON.parse(l); if (waiters.length) waiters.shift()(m); else queue.push(m); });
const next = () => (queue.length ? Promise.resolve(queue.shift()) : new Promise((r) => waiters.push(r)));
async function cmd(line) {
  child.stdin.write(line + '\n');
  const r = await next();
  if (r.fail) throw new Error(`${line}: ${JSON.stringify(r.fail)}`);
  return r;
}
const read = async (a, s = 32) => (await cmd(`read ${hex(a)} ${s}`)).value;
const bytes = async (a, n) => Buffer.from((await cmd(`readbytes ${hex(a)} ${n}`)).hex, 'hex');
const out = {};

await next(); // ready
// ---------------------------------------------------------------- boot to control (same conditions as aos-flow.mjs)
await cmd('until 3000 0x02000010 8 == 1');
await cmd('until 3000 0x0200001B 8 == 0');
await cmd('run 120 nostatus');
for (let i = 0; i < 40 && (await read(0x02000010, 8)) !== 2; i++) await cmd('press A 4 30');
await cmd('press A 4 40'); await cmd('press A 4 40');
for (let i = 0; i < 6; i++) {
  await cmd('press START 4 40');
  const r = await cmd('until 300 0x02000010 8 == 4');
  if (r.met) break;
  await cmd('press A 4 40');
}
const inControl = (s) => s && s.gameState === 4 && s.menuState === 1 && s.inputLock === 0 && s.hp > 0;
for (let spent = 0; spent < 12000;) {
  const st = (await cmd('status')).status.aos;
  if (inControl(st)) { const r = await cmd('run 60'); if (inControl(r.status.aos)) break; spent += 60; continue; }
  const r = await cmd(st.menuState === 6 ? 'press B 4 30' : 'press A 2 10'); spent += 12;
}
out.controlFrame = (await cmd('status')).frame;
await cmd(`savestate "${path.join(outDir, 'control.state')}"`);
await cmd(`screenshot "${path.join(outDir, 'control.png')}"`);

// ---------------------------------------------------------------- 1. display / OBJ budgets
const dispcnt = await read(0x04000000, 16);
out.dispcnt = { raw: hex(dispcnt, 4), mode: dispcnt & 7, obj1D: !!(dispcnt & 0x40), objOn: !!(dispcnt & 0x1000) };
out.bgcnt = [];
for (let i = 0; i < 4; i++) out.bgcnt.push(hex(await read(0x04000008 + 2 * i, 16), 4));
const slotTab = await bytes(0x02012FF0, 0x84);
out.objSlotTable = []; for (let i = 0; i < 16; i++) out.objSlotTable.push(slotTab.subarray(i * 8, i * 8 + 8).toString('hex'));
out.objSlotCount = slotTab[0x80];
const vram = await bytes(0x06010000, 0x8000);
fs.writeFileSync(path.join(outDir, 'objvram.bin'), vram);
out.objVramNonzeroTilesPerSlot = [];
for (let s = 0; s < 16; s++) { let n = 0; for (let t = 0; t < 64; t++) { const o = s * 0x800 + t * 32; if (vram.subarray(o, o + 32).some((b) => b)) n++; } out.objVramNonzeroTilesPerSlot.push(n); }
const pal = await bytes(0x05000200, 0x200);
out.objPalRowsNonzero = []; for (let r = 0; r < 16; r++) out.objPalRowsNonzero.push(pal.subarray(r * 32 + 2, r * 32 + 32).some((b) => b) ? 1 : 0);
async function oamUse(addr) {
  const o = await bytes(addr, 0x400); let used = 0; const pals = new Set(); const tiles = new Set();
  for (let i = 0; i < 128; i++) {
    const a0 = o.readUInt16LE(i * 8), a2 = o.readUInt16LE(i * 8 + 4);
    if ((a0 & 0x300) === 0x200) continue; // disabled
    const y = a0 & 0xFF; if (y >= 160 && y < 224) continue; // off screen (rough)
    used++; pals.add(a2 >> 12); tiles.add(a2 & 0x3FF);
  }
  return { used, palettes: [...pals].sort((a, b) => a - b), minTile: Math.min(...tiles), maxTile: Math.max(...tiles) };
}
out.oamHardware = await oamUse(0x07000000);
out.oamShadow = await oamUse(0x03000C58);

// ---------------------------------------------------------------- 2. collision layer
const player = await bytes(0x020004E4, 0x84);
const camX = await read(0x0200A09A, 16), camY = await read(0x0200A09E, 16);
const px = player.readInt16LE(0x42) + camX, py = player.readInt16LE(0x46) + camY;
out.soma = { screenX: player.readInt16LE(0x42), screenY: player.readInt16LE(0x46), camX, camY, roomX: px, roomY: py, state: player[0x0A] };
const roomPtr = await read(0x02000088);
const bgInfo = await bytes(0x0200A078, 0x70);
out.bgInfoMetaPtrs = [0, 1, 2, 3].map((i) => hex(bgInfo.readUInt32LE(i * 0x1C)));
const layerList = await read(roomPtr + 8);
out.room = { ptr: hex(roomPtr), layerList: hex(layerList), layerMeta: [] };
for (let i = 0; i < 3; i++) out.room.layerMeta.push(hex(await read(layerList + i * 12 + 8)));
const meta = bgInfo.readUInt32LE(0x1C); // what FUN_08001A00 reads: [0x0200A094]
const m = await bytes(meta, 0x10);
const W = m[0], H = m[1], flags = m.readUInt16LE(2), collPtr = m.readUInt32LE(8), tilePtr = m.readUInt32LE(12);
out.collisionLayer = { meta: hex(meta), wScreens: W, hScreens: H, flags: hex(flags, 4), collPtr: hex(collPtr), tilePtr: hex(tilePtr), collSource: flags & 2 ? 'EWRAM 0x0200E0D0' : 'collPtr' };
const coll = flags & 2 ? await bytes(0x0200E0D0, 0x2000) : await bytes(collPtr, 0x2000);
const bw = W * 8, bh = H * 8; // 32-px blocks
const tiles = await bytes(tilePtr, bw * bh * 2);
// mirror of FUN_08001800 + FUN_08001A00 (without the dynamic 16-px box bitmap): collision byte at room pixel (x,y)
function cellByte(x, y) {
  const cx = x >> 3, cy = y >> 3; const bx = cx >> 2, by = cy >> 2;
  const t = tiles.readUInt16LE((bx + by * bw) * 2); const idx = t & 0x3FFF; if (!idx) return 0;
  let sx = cx & 3, sy = cy & 3; if (t & 0x4000) sx = 3 - sx; if (t & 0x8000) sy = 3 - sy;
  let b = coll[(idx - 1) * 16 + sx + sy * 4];
  if ((t & 0x4000) && (b & 0xC0)) b ^= 4; // h-flip mirrors slope direction (bit 2), as FUN_08001A00 does
  return b;
}
let blocks = 0, nonUniform = 0; const shapes = {};
for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++) {
  const vals = new Set();
  for (let sy = 0; sy < 4; sy++) for (let sx = 0; sx < 4; sx++) { const b = cellByte(bx * 32 + sx * 8, by * 32 + sy * 8); vals.add(b); shapes[hex(b, 2)] = (shapes[hex(b, 2)] || 0) + 1; }
  blocks++; if (vals.size > 1) nonUniform++;
}
out.collisionStats = { blocks, nonUniformBlocks: nonUniform, cellByteHistogram: shapes };
// ASCII map of the room at 8 px cells ('#' solid-ish bit1, '=' top-only bit0, '/' slope (shape>=4), '~' water, '.' air)
const rows = [];
for (let cy = 0; cy < bh * 4; cy++) {
  let s = '';
  for (let cx = 0; cx < bw * 4; cx++) {
    const b = cellByte(cx * 8, cy * 8);
    s += (cx === px >> 3 && cy === py >> 3) ? 'S' : (b >> 4) >= 4 ? '/' : b & 2 ? '#' : b & 1 ? '=' : b & 8 ? '~' : b ? '?' : '.';
  }
  rows.push(s);
}
fs.writeFileSync(path.join(outDir, 'room0-collision-8px.txt'), rows.join('\n') + '\n');
out.feetColumn = []; for (let dy = -40; dy <= 16; dy += 4) out.feetColumn.push(`${py + dy}:${hex(cellByte(px, py + dy), 2)}`);

// ---------------------------------------------------------------- 3. walk and jump trajectory (screen pos + camera)
const sample = async (keys, n) => {
  const trace = [];
  for (let i = 0; i < n; i++) {
    const r = await cmd(`step ${keys} 1 0x020004E4 0x84 0x0200A098 8`);
    const e = Buffer.from(r.regions[0], 'hex'), c = Buffer.from(r.regions[1], 'hex');
    trace.push([((e.readInt32LE(0x40) + c.readInt32LE(0)) / 65536).toFixed(3), ((e.readInt32LE(0x44) + c.readInt32LE(4)) / 65536).toFixed(3), e[0x0A]]);
  }
  return trace;
};
out.walkRight = await sample('RIGHT', 40);
await cmd('step none 20');
out.jumpHoldA = await sample('A', 70);
out.report = (await cmd('report')).result ?? 'see runner';
child.stdin.write('quit\n');
out.wallMs = Date.now() - t0;
fs.writeFileSync(path.join(outDir, 'aria-probe.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ...out, walkRight: out.walkRight.slice(0, 3).concat(out.walkRight.slice(-2)), jumpHoldA: undefined }, null, 1));
