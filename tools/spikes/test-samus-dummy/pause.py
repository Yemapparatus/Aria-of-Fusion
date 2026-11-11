"""test-samus-dummy: open and close the pause menu with the dummy, then walk. Usage: pause.py IMAGE"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'spikes', 'samus-slot0')); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import census, layout
from census import state
od = os.path.join(ROOT, 'build', 'test-samus-dummy', 'pause' + os.environ.get("SD_SOMA", "")); os.makedirs(od, exist_ok=True)
e = census.W(sys.argv[1], layout.load().to_combined('aria', 0x08001990) - 0x08001990); log = []
try:
    census.new_game(e, True, os.environ.get("SD_SOMA") != "1"); log.append(('control', state(e)))
    e.press('START', 4, 60); log.append(('paused', state(e))); e.cmd('shot %s/p1.bmp' % od)
    e.press('RIGHT', 4, 30); e.press('A', 4, 60); e.cmd('shot %s/p2.bmp' % od)
    for _ in range(4): e.press('B', 4, 30)
    e.press('START', 4, 60); e.cmd('run 60'); log.append(('closed', state(e)))
    e.cmd('keys RIGHT'); e.cmd('run 90'); e.cmd('keys none'); e.cmd('run 10'); log.append(('walk', state(e), e.cmd('status')))
    e.cmd('shot %s/p3.bmp' % od)
finally:
    e.close()
for l in log: print(json.dumps(l)[:260])
json.dump(log, open(os.path.join(od, 'log.json'), 'w'), indent=1)
