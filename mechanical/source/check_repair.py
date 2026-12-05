import sys, os, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import check_assembly as ca
import make_parts as mp, make_b2_repair as rp
import numpy as np
from mesh25d import Part
c = ca.c
# broken cover = original raised cover minus the B2 tube (break flush with the ceiling)
broken = ca.cover_r
x, y = mp.BTN_M['B2']
broken.sub(c.circle(x, y, mp.TUBE_OD + 0.2) & ~c.circle(x, y, mp.HOLE_D), mp.Z_TUBE_BOT - 1, mp.Z_CEIL)
# repair on the same canvas
orig = rp.Canvas
rp.Canvas = lambda *a, **k: c
rep = rp.bracket(0.40, 'Standard')
rp.Canvas = orig
rep.name = 'repair'
print('--- repair vs broken cover (only rib contact with B1/B4 tubes expected) ---')
v = ca.overlap(rep, broken); print('overlap mm^3: %.3f' % v)
# where is the overlap? split by tube
for k in ('B1', 'B4', 'B3'):
    tx, ty = mp.BTN_M[k]
    probe = Part(c, 'probe'); probe.add(c.circle(tx, ty, mp.TUBE_OD + 0.1), mp.Z_TUBE_BOT, mp.Z_CEIL)
    sub = Part(c, 'r'); sub.ops = [o for o in rep.ops]; sub.ops.append(('sub', ~c.circle(tx, ty, mp.TUBE_OD + 0.1), -100, 100))
    print(f'  overlap at {k} tube: %.3f' % ca.overlap(sub, broken))
print('--- repair vs components ---')
for q in ca.comps:
    o = ca.overlap(rep, q)
    if o > 1e-3: print('  COLLISION', q.name, round(o, 3))
print('--- repair vs extensions (shafts / flanges) ---')
for e in ca.exts:
    o = ca.overlap(rep, e)
    print(f'  {e.name}: %.3f' % o)
# gap to ESP32 keep-out and contact with ceiling
sl = rep.slabs()
print('repair Z range %.2f..%.2f (ceiling %.2f, tube bottom %.2f)' % (sl[0][0], sl[-1][1], mp.Z_CEIL, mp.Z_TUBE_BOT))
mx = max((c.x0 + (np.nonzero(m.any(1))[0].max() + 1) * c.h) for _, _, m in sl)
print('repair max X %.2f, ESP32 starts at %.2f -> gap %.2f' % (mx, mp.ESP_C[0] - mp.ESP_W / 2, mp.ESP_C[0] - mp.ESP_W / 2 - mx))
# B2 bore vs ceiling hole alignment (nominal)
print('new B2 bore %.2f vs ceiling hole %.2f vs shaft %.2f' % (rp.NEW_ID, mp.HOLE_D, mp.SHAFT_D))
print('flange gap below new tube: %.2f' % (mp.Z_TUBE_BOT - (mp.Z_EXT_BOT + mp.FLANGE_T)))
