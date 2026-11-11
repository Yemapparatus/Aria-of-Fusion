"""For each base-plus-offset literal load in scan.txt, disassemble the next instructions and report byte/half/word
accesses that land on 0x02013266 (offset 0x13266 from the EWRAM base). Usage: classify.py ARIA_ROM scan.txt"""
import re, subprocess, sys
rom, scan = sys.argv[1], sys.argv[2]
OD = '.tools/arm-gnu-toolchain-14.3.rel1/bin/arm-none-eabi-objdump'
for line in open(scan):
    m = re.match(r'thumb (\w+) r(\d) <- \[\w+\] = (\w+)', line)
    if not m: continue
    pc, v = int(m.group(1), 16), int(m.group(3), 16)
    if v > 0x20000: continue
    want = 0x13266 - v
    if want < 0 or want > 31: continue
    out = subprocess.run([OD, '-D', '-b', 'binary', '-marm', '-M', 'force-thumb', '--adjust-vma=0x08000000',
        '--start-address=%d' % pc, '--stop-address=%d' % (pc + 24), rom], capture_output=True, text=True).stdout
    ins = [l.split('\t', 2)[-1] for l in out.splitlines() if re.match(r'\s+[0-9a-f]+:', l)]
    hit = []
    for i in ins[1:]:
        mm = re.match(r'(ldr|str)(b|h|sb|sh)?\s+r\d+, \[r\d+(?:, #(\d+))?\]', i)
        if mm:
            off = int(mm.group(3) or 0)
            if off == want or (want == 0 and ', r' in i):
                hit.append(i.strip())
        mm2 = re.match(r'(ldr|str)(b|h|sb|sh)?\s+r\d+, \[r\d+, r\d+\]', i)
        if mm2 and want == 0: hit.append(i.strip())
    if hit:
        print('%08X base %05X  %s  | %s' % (pc, v, hit[0], ' ; '.join(x.strip() for x in ins[1:8])))
