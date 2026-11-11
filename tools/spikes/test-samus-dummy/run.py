"""test-samus-dummy: adversarial emulator runs of the samus-dummy test unit (reuses the samus-slot0 watcher driver).
Usage: python3 tools/spikes/test-samus-dummy/run.py IMAGE save|death   -> build/test-samus-dummy/<mode>/"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'spikes', 'samus-slot0'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import census, layout
from census import PLAYER, state

def main():
    rom, mode = sys.argv[1], sys.argv[2]
    od = os.path.join(ROOT, 'build', 'test-samus-dummy', mode); os.makedirs(od, exist_ok=True)
    delta = layout.load().to_combined('aria', 0x08001990) - 0x08001990
    e = census.W(rom, delta); log = []
    def L(tag): s = state(e); s['status'] = e.cmd('status'); log.append((tag, s)); print(tag, json.dumps(s)[:300], flush=True)
    try:
        census.new_game(e, True, True); L('control')
        if mode == 'walk':
            rooms = set()
            for i in range(60):
                e.cmd('keys RIGHT'); e.cmd('run 25'); e.press('RIGHT+UP', 8, 2)
                rooms.add(e.rd(0x02000088))
            L('walked'); log.append(('rooms_seen', len(rooms))); e.cmd('shot %s/walk.bmp' % od)
        if mode == 'death':
            e.cmd('write 0x0201327A 16 1')
            for i in range(30):
                e.cmd('keys RIGHT'); e.cmd('run 20')
                if e.rd(0x0201327A, 16) == 0: break
            L('hp0?'); e.cmd('shot %s/d1.bmp' % od)
            e.cmd('keys none'); e.cmd('run 400'); L('after400'); e.cmd('shot %s/d2.bmp' % od)
            for i in range(10): e.press('A', 4, 40)
            e.cmd('run 300'); L('afterA'); e.cmd('shot %s/d3.bmp' % od)
        if mode == 'save':
            st = e.rd(0x08001990 + delta); r20 = e.rd(e.rd(st + 3 * 4) + 20 * 4)
            e.cmd('write 0x020003F8 32 %d' % r20); e.cmd('write 0x020003FC 32 %d' % (48 << 16))
            e.cmd('write 0x02000400 32 %d' % (200 | (111 << 16))); e.cmd('write 0x02000065 8 0'); e.cmd('write 0x02000064 8 8')
            e.cmd('until 600 0x02000088 32 == %d' % r20); e.cmd('until 600 0x02000064 8 == 1'); e.cmd('run 30'); L('dance hall')
            e.cmd('keys RIGHT')
            for _ in range(20):
                e.cmd('run 20')
                if e.rd(0x02000088) != r20 and e.rd(0x02000064, 8) == 1: break
            e.cmd('keys none'); e.cmd('run 40'); L('save room')
            e.cmd('keys RIGHT')
            for _ in range(40):
                e.cmd('run 4')
                if e.rd(PLAYER + 0x40) >> 16 >= 112: break
            e.cmd('keys none'); e.cmd('run 20'); e.press('UP', 6, 60); e.cmd('shot %s/s1.bmp' % od)
            for _ in range(6): e.press('A', 4, 40)
            L('saved'); e.cmd('shot %s/s2.bmp' % od)
            # power cycle into Aria and continue the save
            e.cmd('write 0x02013266 8 0')
            e.cmd('keys SELECT'); e.cmd('reset'); e.cmd('run 20'); e.cmd('keys none')
            e.cmd('until 4000 0x02000010 8 == 1'); e.cmd('run 120')
            for i in range(80):
                if e.rd(0x02000010, 8) == 4 and e.rd(0x02000064, 8) == 1 and e.rd(PLAYER): break
                e.press('A', 4, 30)
                if i == 20: e.cmd('shot %s/s3.bmp' % od)
            e.cmd('run 60'); L('loaded'); e.cmd('shot %s/s4.bmp' % od)
            e.cmd('keys RIGHT'); e.cmd('run 60'); e.cmd('keys none'); L('loaded-walk'); e.cmd('shot %s/s5.bmp' % od)
    finally:
        e.close()
    json.dump(log, open(os.path.join(od, 'log.json'), 'w'), indent=1)

main()
