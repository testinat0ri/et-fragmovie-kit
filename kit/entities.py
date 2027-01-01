"""entities.py: every snapshot of a stretch of a demo: your own position and view, and all entities (players, rockets, grenades, airstrike bombs).
This is the raw material for freecam paths: where the rocket flies, where the victims stand, where the bomb lands.
usage: py entities.py <demo.dm_84> <name> <from_ms> <to_ms>   ->  <work>/clips/_fy_<name>.json  {KE: entity field names, snaps: [[t, playerstate, {entnum: fields}], ...]}
Missiles are eType 3 with pos.trBase / pos.trDelta / pos.trTime (linear flight). Entity numbers below 64 are players."""
import json, os, sys, collections
from config import WORK
import demoparse as dp
dp.KEEP_ALL = True
PS = ('origin[0]', 'origin[1]', 'origin[2]', 'viewangles[0]', 'viewangles[1]', 'viewheight', 'weapon', 'velocity[0]', 'velocity[1]', 'velocity[2]', 'eFlags')

if __name__ == '__main__':
    demo, name, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); snaps = []
    def cb(t, ps, ents, cs, me):
        if a <= t <= b: snaps.append((t, {k: ps[k] for k in PS}, dict(ents)))
        if t > b: raise StopIteration
    try: dp.parse(demo, cb)
    except StopIteration: pass
    out = os.path.join(WORK, 'clips', '_fy_%s.json' % name); json.dump({'demo': demo, 'KE': dp.KEEP_ES, 'snaps': snaps}, open(out, 'w'))
    ix = {n: i for i, n in enumerate(dp.KEEP_ES)}; ty = collections.Counter(e[ix['eType']] for _, _, en in snaps for n, e in en.items() if int(n) >= 64)
    print(out, 'snaps', len(snaps), 'non-player entities by eType:', ty.most_common(8))
