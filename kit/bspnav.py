# bspnav.py: is a camera position / path free of map geometry? (Testi 12-31: freecams never go through walls)
# Reads the map's BSP: a point is free when its leaf is inside the map (cluster >= 0) and it is in no solid brush of that leaf.
# usage: py -3.12 -P bspnav.py <map> <in.json> <out.json>    in: {"paths": {name: [[x,y,z,tx,ty,tz], ...]}, "routes": {name: [P0, P1]}}
import sys, os, glob, json, struct, zipfile, math
import numpy as np
from config import PK3_ROOTS as ROOTS

class BSP:
    def __init__(s, name):
        data = None
        for r in ROOTS:
            for p in glob.glob(os.path.join(r, '*.pk3')):
                try:
                    z = zipfile.ZipFile(p); n = next((n for n in z.namelist() if n.lower() == 'maps/%s.bsp' % name.lower()), None)
                    if n: data = z.read(n); break
                except zipfile.BadZipFile: pass
            if data: break
        assert data, 'no bsp for ' + name
        L = [struct.unpack_from('<ii', data, 8 + 8 * i) for i in range(17)]
        lump = lambda i, dt: np.frombuffer(data, dtype=dt, count=L[i][1] // np.dtype(dt).itemsize, offset=L[i][0])
        sh = lump(1, np.dtype([('n', 'S64'), ('sf', '<i4'), ('cf', '<i4')])); pl = lump(2, '<f4').reshape(-1, 4)
        s.P = [tuple(map(float, r)) for r in pl]   # ponytail: plain tuples, scalar numpy is slower than python floats here
        s.nodes = lump(3, '<i4').reshape(-1, 9)[:, :3].tolist(); s.leafs = lump(4, '<i4').reshape(-1, 12).tolist(); s.lb = lump(6, '<i4').tolist()
        br = lump(8, '<i4').reshape(-1, 3); bs = lump(9, '<i4').reshape(-1, 2)
        # glass and windows may be flown through (Testi 12-31): translucent contents or a glass/window shader do not count as wall
        glass = lambda t: bool(sh['cf'][t] & 0x20000000) or any(w in sh['n'][t].lower() for w in (b'glass', b'window'))
        s.brush = [(bs[f:f + n, 0].tolist(), bool(sh['cf'][t] & 1) and not glass(t)) for f, n, t in br]
    def leaf(s, p):
        i = 0; x, y, z = p; P = s.P
        while i >= 0:
            n = s.nodes[i]; a, b, c, d = P[n[0]]; i = n[1] if a * x + b * y + c * z - d >= 0 else n[2]
        return -(i + 1)
    def free1(s, p):
        x, y, z = map(float, p); lf = s.leafs[s.leaf((x, y, z))]; P = s.P
        if lf[0] < 0: return False
        for b in s.lb[lf[10]:lf[10] + lf[11]]:
            sides, solid = s.brush[b]
            if solid and sides and all(P[i][0] * x + P[i][1] * y + P[i][2] * z - P[i][3] <= 0 for i in sides): return False
        return True
    def free(s, p, m=14):   # the point and a small box round it (near clip plane, no wall right in the lens)
        p = np.asarray(p, float); return all(s.free1(p + d) for d in ([0, 0, 0], [m, 0, 0], [-m, 0, 0], [0, m, 0], [0, -m, 0], [0, 0, m], [0, 0, -m]))
    def seg(s, a, b, step=10, m=0):   # straight line a..b free?
        a = np.asarray(a, float); b = np.asarray(b, float); n = max(1, int(np.linalg.norm(b - a) / step))
        return all((s.free(a + (b - a) * i / n, m) if m else s.free1(a + (b - a) * i / n)) for i in range(n + 1))
    def bez(s, P0, C, P1, n=48): return [(1 - t) ** 2 * np.asarray(P0, float) + 2 * t * (1 - t) * np.asarray(C, float) + t * t * np.asarray(P1, float) for t in np.linspace(0, 1, n)]
    def route(s, P0, P1):
        """one smooth curve (quadratic Bezier) from P0 to P1 that stays inside the map; returns (length, control point) or None. Flattest clear one wins."""
        P0 = np.asarray(P0[:3], float); P1 = np.asarray(P1[:3], float); d = P1 - P0; L = np.linalg.norm(d); mid = (P0 + P1) / 2
        side = np.array([-d[1], d[0], 0.0]); side /= (np.linalg.norm(side) or 1)
        for h in (0, 60, 120, 200, 300, 420, 560, 720, 900, 1100):
            for w in (0, 150, -150, 320, -320, 520, -520, 760, -760, 1000, -1000):
                C = mid + side * w + np.array([0, 0, h]); pts = s.bez(P0, C, P1)
                if all(s.free(p, 10) for p in pts[2:-2]) and all(s.seg(a, b, 12) for a, b in zip(pts[2:-2], pts[3:-2])):
                    ln = sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:]))
                    return (float(ln), C.tolist())
        return None
if __name__ == '__main__':
    b = BSP(sys.argv[1]); q = json.load(open(sys.argv[2])); out = {'paths': {}, 'routes': {}}
    for k, pts in q.get('paths', {}).items():   # share of frames where the camera is in free space and sees its target
        ok = [b.free(p[:3]) and b.seg(p[:3], p[3:6], 16) for p in pts]; out['paths'][k] = [sum(ok) / len(ok), [i for i, o in enumerate(ok) if not o][:4]]
    for k, (P0, P1) in q.get('routes', {}).items(): out['routes'][k] = b.route(P0, P1)
    json.dump(out, open(sys.argv[3], 'w'))
