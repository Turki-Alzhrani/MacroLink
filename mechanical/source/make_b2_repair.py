"""MacroLink B2 guide repair — bracket anchored on the intact B1 and B4 guide tubes.
Model frame (same as make_parts): Z up, ceiling underside at Z_CEIL.
Printed upside-down: the ceiling-contact face on the bed."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesh25d import Canvas, Part, write_stl, write_3mf
import make_parts as mp
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
B1, B2, B4 = mp.BTN_M['B1'], mp.BTN_M['B2'], mp.BTN_M['B4']
TUBE_OD = mp.TUBE_OD            # 11.5 intact tubes (from STL)
ZC = mp.Z_CEIL                  # 33.1
WEB = 2.0                       # plate thickness against the ceiling
RING_H = 7.0                    # grip length on B1 / B4
RING_BORE = TUBE_OD + 0.6       # 12.1 → 0.3 clearance per side before ribs
RING_WALL = 1.2
NEW_ID = mp.HOLE_D + 0.2        # 8.7: +0.1/side over the ceiling hole to tolerate small misalignment
NEW_OD = TUBE_OD                # 11.5 (same as original)
RELIEF_D, RELIEF_T = 13.6, 0.7  # pocket for leftover stub of the broken tube
X_MAX = mp.ESP_C[0] - mp.ESP_W / 2 - 0.8      # stay ≥0.8 mm from the ESP32 keep-out
RIB_W = 1.0


def bracket(rib_h, tag):
    c = Canvas(-3, 2, 32, 40, h=0.025)
    p = Part(c, 'b2_repair_' + tag)
    zw = ZC - WEB
    # web: triangle B1-B2-B4 (filled) + pads around each centre
    X, Y = c.X, c.Y
    def side(a, b):   # left-of test for edge a→b
        return (b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])
    tri = (side(B1, B4) <= 0) & (side(B4, B2) <= 0) & (side(B2, B1) <= 0)
    tri |= (side(B1, B4) >= 0) & (side(B4, B2) >= 0) & (side(B2, B1) >= 0)
    def bar(a, b, w):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = np.hypot(dx, dy)
        t = ((X - a[0]) * dx + (Y - a[1]) * dy) / L
        n = np.abs((X - a[0]) * dy - (Y - a[1]) * dx) / L
        return (t >= 0) & (t <= L) & (n <= w / 2)
    tri |= bar(B1, B2, 7.0) | bar(B2, B4, 7.0)
    web = tri | c.circle(*B1, RING_BORE + 2 * RING_WALL) | c.circle(*B4, RING_BORE + 2 * RING_WALL) | \
        c.circle(*B2, RELIEF_D + 2.4)
    clip = X <= X_MAX
    p.add(web & clip, zw, ZC)
    # rings on B1 / B4 with 3 crush ribs each
    for (cx, cy) in (B1, B4):
        ring = c.circle(cx, cy, RING_BORE + 2 * RING_WALL) & ~c.circle(cx, cy, RING_BORE)
        p.add(ring & clip, ZC - RING_H, ZC)
        for a in (90, 210, 330):
            t = np.radians(a)
            rx, ry = cx + (RING_BORE / 2 - rib_h / 2) * np.cos(t), cy + (RING_BORE / 2 - rib_h / 2) * np.sin(t)
            # rib: small box tangent-aligned (approx. by a circle of width RIB_W clipped to the band)
            rib = c.circle(rx, ry, max(RIB_W, rib_h + 0.2)) & ~c.circle(cx, cy, RING_BORE - 2 * rib_h) & c.circle(cx, cy, RING_BORE + 0.2)
            p.add(rib, ZC - RING_H + 1.0, ZC)          # ribs start 1 mm up → lead-in
        p.sub(c.circle(cx, cy, TUBE_OD), zw - 1, ZC + 1)   # tube passes through the web
    # new B2 guide tube
    p.add(c.circle(*B2, NEW_OD), mp.Z_TUBE_BOT, zw)
    p.sub(c.circle(*B2, NEW_ID), mp.Z_TUBE_BOT - 1, ZC + 1)
    p.sub(c.circle(*B2, RELIEF_D), ZC - RELIEF_T, ZC + 1)         # stub relief on ceiling face
    p.sub(c.circle(*B2, NEW_ID + 0.8), mp.Z_TUBE_BOT - 1, mp.Z_TUBE_BOT + 0.4)  # entry chamfer for the shaft
    return p


def to_print(v):
    """flip: ceiling-contact face onto the bed"""
    o = v.copy(); o[:, 1] = -v[:, 1]; o[:, 2] = ZC - v[:, 2]
    return o - np.array([o[:, 0].min(), o[:, 1].min(), 0])


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    variants = {'Loose': 0.30, 'Standard': 0.40, 'Tight': 0.50}
    meshes = {}
    for tag, rh in variants.items():
        v, t = bracket(rh, tag).mesh()
        meshes[tag] = (v, t)
        name = f'MacroLink_B2_Guide_Repair_{tag}'
        write_stl(os.path.join(OUT, name + '.stl'), to_print(v), t)
        write_3mf(os.path.join(OUT, name + '.3mf'), [(name, to_print(v), t)])
    np.savez(os.path.join(OUT, '_rep.npz'), v=meshes['Standard'][0], t=meshes['Standard'][1])
    # grip test rings: three 5 mm rings (1/2/3 notches = Loose/Standard/Tight) to try on an intact tube
    c = Canvas(-1, -1, 50, 18, h=0.025)
    rings = []
    for k, (tag, rh) in enumerate(variants.items()):
        cx, cy = 8 + k * 16, 8
        p = Part(c, 'ring_' + tag)
        p.add(c.circle(cx, cy, RING_BORE + 2 * RING_WALL) & ~c.circle(cx, cy, RING_BORE), 0, 5.0)
        for a in (90, 210, 330):
            t_ = np.radians(a)
            rx, ry = cx + (RING_BORE / 2 - rh / 2) * np.cos(t_), cy + (RING_BORE / 2 - rh / 2) * np.sin(t_)
            p.add(c.circle(rx, ry, max(RIB_W, rh + 0.2)) & ~c.circle(cx, cy, RING_BORE - 2 * rh)
                  & c.circle(cx, cy, RING_BORE + 0.2), 0, 5.0)
        n_notch = {'Loose': 1, 'Standard': 2, 'Tight': 3}[tag]
        for j in range(n_notch):      # notches on the outer rim, top edge
            ang = np.radians(-90 + (j - (n_notch - 1) / 2) * 25)
            nx, ny = cx + (RING_BORE / 2 + RING_WALL) * np.cos(ang), cy + (RING_BORE / 2 + RING_WALL) * np.sin(ang)
            p.sub(c.circle(nx, ny, 1.4), 3.8, 6)
        rings.append(p.mesh())
    V = np.concatenate([v for v, t in rings]); offs = np.cumsum([0] + [len(v) for v, t in rings[:-1]])
    T = np.concatenate([t + o for (v, t), o in zip(rings, offs)])
    write_stl(os.path.join(OUT, 'MacroLink_B2_Grip_Test_Rings.stl'), V, T)
    write_3mf(os.path.join(OUT, 'MacroLink_B2_Grip_Test_Rings.3mf'),
              [(n, v, t) for n, (v, t) in zip(['Ring_Loose_1notch', 'Ring_Standard_2notch', 'Ring_Tight_3notch'], rings)])
    for tag, rh in variants.items():
        print(f'{tag:8s} rib {rh:.2f} -> grip diameter {RING_BORE - 2 * rh:.2f} (tube design OD {TUBE_OD:.2f})')
