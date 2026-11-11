#!/usr/bin/env node
'use strict';
// juliusmode-sites.cjs - for every Thumb `ldr rX,[pc,#]` in Aria's code block that loads the JuliusMode
// offset 0x13266 (or the absolute 0x02013266), print the next N instructions so a reader can classify how
// the value is tested (== 0, != 0, used as an index, stored, ...). Read-only; prints to stdout.
// Usage: node juliusmode-sites.cjs <aria.gba> [window=10]
const fs = require('fs');
const { disasm, format } = require(process.env.DIAMONDSOUL_DIR + '/tools/re/thumb-disasm.js');
const rom = fs.readFileSync(process.argv[2]);
const WIN = Number(process.argv[3] || 10);
const B = 0x08000000, END = 0x080E0334;
const u16 = (a) => rom.readUInt16LE(a - B), u32 = (a) => rom.readUInt32LE(a - B);
const want = new Set([0x13266, 0x02013266]);
let n = 0;
for (let a = 0x080000C0; a < END; a += 2) {
  const hw = u16(a);
  if ((hw & 0xF800) !== 0x4800) continue; // ldr rd,[pc,#imm8*4]
  const lit = ((a + 4) & ~3) + (hw & 0xFF) * 4;
  if (lit >= END || !want.has(u32(lit))) continue;
  n++;
  const bytes = new Uint8Array(rom.subarray(a - B - 8, a - B + WIN * 2));
  console.log(`--- site ${n}: loader 0x${a.toString(16).toUpperCase()} literal 0x${lit.toString(16).toUpperCase()} = 0x${u32(lit).toString(16)}`);
  console.log(format(disasm(bytes, a - 8, { literalPools: false, readWord: (x) => (x >= B && x < B + rom.length - 3 ? u32(x) : undefined) })));
}
console.log(`total loaders: ${n}`);
