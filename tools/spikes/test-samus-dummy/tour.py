"""test-samus-dummy: teleport the dummy into room 1 of areas 0-11 in turn and walk each way; count room changes (doors)
and record crashes. Usage: tour.py IMAGE  -> build/test-samus-dummy/tour/"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'spikes', 'samus-slot0')); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import census, layout
from census import PLAYER, state
rom = sys.argv[1]; od = os.path.join(ROOT, 'build', 'test-samus-dummy', 'tour'); os.makedirs(od, exist_ok=True)
delta = layout.load().to_combined('aria', 0x08001990) - 0x08001990
e = census.W(rom, delta); log = []
try:
    census.new_game(e, True, True)
    st = e.rd(0x08001990 + delta)
    doors = 0
    for area in range(12):
        tbl = e.rd(st + area * 4)
        r = e.rd(tbl + 1 * 4)
        e.cmd('write 0x020003F8 32 %d' % r); e.cmd('write 0x020003FC 32 0')
        e.cmd('write 0x02000400 32 %d' % (120 | (80 << 16))); e.cmd('write 0x02000065 8 0'); e.cmd('write 0x02000064 8 8')
        a = e.cmd('until 600 0x02000088 32 == %d' % r); b = e.cmd('until 600 0x02000064 8 == 1'); e.cmd('run 20')
        seen = [e.rd(0x02000088)]
        e.cmd('shot %s/a%02d.bmp' % (od, area))
        for k in ('RIGHT', 'LEFT'):
            e.cmd('keys ' + k)
            for _ in range(14):
                e.cmd('run 15'); e.press(k + '+UP', 6, 1)
                rr = e.rd(0x02000088)
                if rr != seen[-1] and e.rd(0x02000064, 8) == 1: seen.append(rr)
        e.cmd('keys none'); e.cmd('run 10')
        s = state(e); s['status'] = e.cmd('status'); s['area'] = area; s['rooms'] = [hex(x) for x in seen]
        s['arrived'] = [a.get('met'), b.get('met')]; doors += len(seen) - 1
        log.append(s); print(json.dumps(s)[:330], flush=True)
        e.cmd('shot %s/b%02d.bmp' % (od, area))
    log.append({'doors': doors})
finally:
    e.close()
json.dump(log, open(os.path.join(od, 'log.json'), 'w'), indent=1); print('doors', doors)
