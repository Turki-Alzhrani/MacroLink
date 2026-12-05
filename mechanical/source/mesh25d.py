"""
mesh25d — tiny exact 2.5D CSG mesher (no external CAD needed).

A part is a stack of horizontal slabs. In every slab the cross-section is a
binary mask on a fine XY pixel grid (default 0.05 mm). Walls follow pixel
edges, caps are decomposed into rectangles, and every edge is split at every
vertex lying on it, so the output is a conforming, closed, consistently
oriented triangle mesh (watertight / 2-manifold), written as binary STL / 3MF.
Curves become 0.05 mm stair-steps — far below what a 0.4 mm nozzle resolves.
"""
import struct, zipfile, bisect
from collections import defaultdict
import numpy as np


class Canvas:
    """Defines the XY pixel grid shared by all features of one part."""

    def __init__(self, xmin, ymin, xmax, ymax, h=0.05):
        self.h = h
        self.x0 = xmin - 2 * h
        self.y0 = ymin - 2 * h
        self.nx = int(np.ceil((xmax - xmin) / h)) + 4
        self.ny = int(np.ceil((ymax - ymin) / h)) + 4
        xs = self.x0 + (np.arange(self.nx) + 0.5) * h
        ys = self.y0 + (np.arange(self.ny) + 0.5) * h
        self.X, self.Y = np.meshgrid(xs, ys, indexing='ij')

    # ---------- 2D primitives (pixel centres inside → True) ----------
    def empty(self):
        return np.zeros((self.nx, self.ny), bool)

    def rect(self, x0, y0, x1, y1):
        X, Y = self.X, self.Y
        return (X >= min(x0, x1)) & (X <= max(x0, x1)) & (Y >= min(y0, y1)) & (Y <= max(y0, y1))

    def rect_c(self, cx, cy, w, l):
        return self.rect(cx - w / 2, cy - l / 2, cx + w / 2, cy + l / 2)

    def rrect(self, x0, y0, x1, y1, r):
        xa, xb = min(x0, x1), max(x0, x1)
        ya, yb = min(y0, y1), max(y0, y1)
        r = max(0.0, min(r, (xb - xa) / 2, (yb - ya) / 2))
        X, Y = self.X, self.Y
        dx = np.maximum(np.maximum(xa + r - X, X - (xb - r)), 0)
        dy = np.maximum(np.maximum(ya + r - Y, Y - (yb - r)), 0)
        inside = (X >= xa) & (X <= xb) & (Y >= ya) & (Y <= yb)
        return inside & (dx * dx + dy * dy <= r * r)

    def rrect_c(self, cx, cy, w, l, r):
        return self.rrect(cx - w / 2, cy - l / 2, cx + w / 2, cy + l / 2, r)

    def circle(self, cx, cy, d):
        return (self.X - cx) ** 2 + (self.Y - cy) ** 2 <= (d / 2) ** 2

    def ring(self, cx, cy, d_out, d_in):
        return self.circle(cx, cy, d_out) & ~self.circle(cx, cy, d_in)

    def text(self, s, cx, cy, height, font_path=None, mirror=False, bold=False, tracking=0.0, thicken=0.0):
        """Rasterise text so its cap height ~= height (mm), centred on cx,cy."""
        from PIL import Image, ImageDraw, ImageFont
        h = self.h
        px = max(8, int(round(height / h * 1.38)))
        fp = font_path or ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold
                           else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
        font = ImageFont.truetype(fp, px)
        trk = int(round(tracking / h))
        l, t, r, b = font.getbbox(s)
        W = int(sum(font.getlength(ch) for ch in s)) + trk * len(s) + 8
        img = Image.new('L', (W + r - l, b - t + 4), 0)
        dr = ImageDraw.Draw(img)
        x = 2 - l
        for ch in s:
            dr.text((x, 2 - t), ch, fill=255, font=font)
            x += font.getlength(ch) + trk
        a = (np.array(img) > 127)          # rows = image y (down), cols = x
        cols = np.nonzero(a.any(0))[0]
        a = a[:, max(cols.min() - 2, 0):cols.max() + 3]
        if thicken > 0:
            from scipy import ndimage
            a = np.pad(a, int(np.ceil(thicken / h)) + 1)
            a = ndimage.binary_dilation(a, iterations=int(round(thicken / h)))
        a = a[::-1, :].T                    # → [x, y] with y up
        if mirror:
            a = a[::-1, :]
        out = self.empty()
        w, hh = a.shape
        ix = int(round((cx - self.x0) / h - w / 2))
        iy = int(round((cy - self.y0) / h - hh / 2))
        xs0, ys0 = max(ix, 0), max(iy, 0)
        xs1, ys1 = min(ix + w, self.nx), min(iy + hh, self.ny)
        out[xs0:xs1, ys0:ys1] = a[xs0 - ix:xs1 - ix, ys0 - iy:ys1 - iy]
        return out


class Part:
    """2.5D CSG: ordered list of ('add'|'sub', mask, z0, z1)."""

    def __init__(self, canvas, name='part'):
        self.c = canvas
        self.ops = []
        self.name = name

    def add(self, mask, z0, z1):
        self.ops.append(('add', mask, float(z0), float(z1)))
        return self

    def sub(self, mask, z0, z1):
        self.ops.append(('sub', mask, float(z0), float(z1)))
        return self

    def slabs(self):
        zs = sorted(set(round(z, 6) for _, _, a, b in self.ops for z in (a, b)))
        out = []
        for za, zb in zip(zs[:-1], zs[1:]):
            zm = (za + zb) / 2
            m = self.c.empty()
            for kind, mask, a, b in self.ops:
                if a < zm < b:
                    if kind == 'add':
                        m |= mask
                    else:
                        m &= ~mask
            out.append((za, zb, m))
        # merge identical neighbouring slabs, drop empty ends
        merged = []
        for za, zb, m in out:
            if merged and np.array_equal(merged[-1][2], m):
                merged[-1] = (merged[-1][0], zb, m)
            else:
                merged.append((za, zb, m))
        while merged and not merged[0][2].any():
            merged.pop(0)
        while merged and not merged[-1][2].any():
            merged.pop()
        return merged

    def mesh(self):
        return build_mesh(self.c, self.slabs())


# ---------------------------------------------------------------------------
def fix_checkerboard(m):
    """Remove diagonal-only pixel contacts (would create non-manifold edges)."""
    for _ in range(10):
        a, b = m[:-1, :-1], m[1:, 1:]
        c, d = m[1:, :-1], m[:-1, 1:]
        bad1 = a & b & ~c & ~d
        bad2 = c & d & ~a & ~b
        if not (bad1.any() or bad2.any()):
            break
        ii, jj = np.nonzero(bad1)
        m[ii + 1, jj] = True   # fill the empty pixels of the 2x2 block
        m[ii, jj + 1] = True
        ii, jj = np.nonzero(bad2)
        m[ii, jj] = True
        m[ii + 1, jj + 1] = True
    return m


def _runs_1d(bits):
    """Return list of (start, end) runs where bits True (end exclusive)."""
    if not bits.any():
        return []
    d = np.diff(np.concatenate([[0], bits.astype(np.int8), [0]]))
    st = np.nonzero(d == 1)[0]
    en = np.nonzero(d == -1)[0]
    return list(zip(st.tolist(), en.tolist()))


def _walls(m):
    """Wall runs of mask m. Returns list of (axis, line, a, b, sign).
    axis 'x': wall on line x=line spanning y∈[a,b]; sign +1 → normal +x."""
    p = np.pad(m, 1)
    out = []
    # x-facing: between pixel i-1 and i  (padded index shift +1)
    dx = p[1:, 1:-1].astype(np.int8) - p[:-1, 1:-1].astype(np.int8)  # line i = 0..nx
    for sign, val in ((+1, -1), (-1, +1)):   # in→out (+x normal) means p[i-1]=1,p[i]=0 → d=-1
        hit = dx == val
        for i in np.nonzero(hit.any(1))[0]:
            for a, b in _runs_1d(hit[i]):
                out.append(('x', int(i), a, b, sign))
    dy = p[1:-1, 1:].astype(np.int8) - p[1:-1, :-1].astype(np.int8)  # line j = 0..ny
    for sign, val in ((+1, -1), (-1, +1)):
        hit = dy == val
        for j in np.nonzero(hit.any(0))[0]:
            for a, b in _runs_1d(hit[:, j]):
                out.append(('y', int(j), a, b, sign))
    return out


def _rects(m):
    """Decompose mask into axis-aligned rectangles (i0,i1,j0,j1), end-exclusive."""
    rects = []
    open_ = {}  # (j0,j1) -> i0
    nx = m.shape[0]
    prev = set()
    for i in range(nx + 1):
        cur = set(_runs_1d(m[i])) if i < nx else set()
        for run in prev - cur:
            rects.append((open_.pop(run), i, run[0], run[1]))
        for run in cur - prev:
            open_[run] = i
        prev = cur
    return rects


def build_mesh(canvas, slabs):
    h, x0, y0 = canvas.h, canvas.x0, canvas.y0
    slabs = [(za, zb, fix_checkerboard(m.copy())) for za, zb, m in slabs]
    levels = [slabs[0][0]] + [s[1] for s in slabs]
    L = len(levels)
    walls = [_walls(m) for _, _, m in slabs]
    caps = []   # per level: list of (rect, up?)
    for k in range(L):
        below = slabs[k - 1][2] if k > 0 else None
        above = slabs[k][2] if k < len(slabs) else None
        cl = []
        if below is not None:
            U = below & ~above if above is not None else below
            cl += [(r, True) for r in _rects(U)]
        if above is not None:
            D = above & ~below if below is not None else above
            cl += [(r, False) for r in _rects(D)]
        caps.append(cl)
    # register points on lines per level
    xl = [defaultdict(set) for _ in range(L)]   # x-line i -> set of j
    yl = [defaultdict(set) for _ in range(L)]   # y-line j -> set of i

    def reg(k, i, j):
        xl[k][i].add(j)
        yl[k][j].add(i)
    for s, wl in enumerate(walls):
        for axis, line, a, b, sign in wl:
            for k in (s, s + 1):
                if axis == 'x':
                    reg(k, line, a); reg(k, line, b)
                else:
                    reg(k, a, line); reg(k, b, line)
    for k, cl in enumerate(caps):
        for (i0, i1, j0, j1), up in cl:
            for i, j in ((i0, j0), (i1, j0), (i0, j1), (i1, j1)):
                reg(k, i, j)
    xs = [{key: sorted(v) for key, v in d.items()} for d in xl]
    ys = [{key: sorted(v) for key, v in d.items()} for d in yl]

    def between(lst, a, b):
        lo, hi = (a, b) if a < b else (b, a)
        i0 = bisect.bisect_right(lst, lo)
        i1 = bisect.bisect_left(lst, hi)
        mid = lst[i0:i1]
        return mid if a < b else mid[::-1]

    vid = {}
    verts = []

    def V(i, j, k):
        key = (i, j, k)
        r = vid.get(key)
        if r is None:
            r = len(verts)
            vid[key] = r
            verts.append((x0 + i * h, y0 + j * h, levels[k]))
        return r

    def Vf(x, y, z):
        verts.append((x, y, z))
        return len(verts) - 1
    tris = []
    # walls
    for s, wl in enumerate(walls):
        kb, kt = s, s + 1
        for axis, line, a, b, sign in wl:
            if axis == 'x':
                bot = [(line, j) for j in [a] + between(xs[kb][line], a, b) + [b]]
                top = [(line, j) for j in [a] + between(xs[kt][line], a, b) + [b]]
                normal = np.array([sign, 0, 0])
            else:
                bot = [(i, line) for i in [a] + between(ys[kb][line], a, b) + [b]]
                top = [(i, line) for i in [a] + between(ys[kt][line], a, b) + [b]]
                normal = np.array([0, sign, 0])
            B = [V(i, j, kb) for i, j in bot]
            T = [V(i, j, kt) for i, j in top]
            # zipper
            p, q = 0, 0
            loc = []
            while p < len(B) - 1 or q < len(T) - 1:
                if q < len(T) - 1 and (p == len(B) - 1 or (top[q + 1][0] + top[q + 1][1]) <= (bot[p + 1][0] + bot[p + 1][1])):
                    loc.append((B[p], T[q], T[q + 1])); q += 1
                else:
                    loc.append((B[p], T[q], B[p + 1])); p += 1
            # orient: test first triangle normal
            t0 = loc[0]
            pa, pb, pc = (np.array(verts[t]) for t in t0)
            n = np.cross(pb - pa, pc - pa)
            flip = np.dot(n, normal) < 0
            for t in loc:
                tris.append((t[0], t[2], t[1]) if flip else t)
    # caps
    for k, cl in enumerate(caps):
        z = levels[k]
        for (i0, i1, j0, j1), up in cl:
            ring = []
            ring += [(i, j0) for i in [i0] + between(ys[k].get(j0, []), i0, i1)]
            ring += [(i1, j) for j in [j0] + between(xs[k].get(i1, []), j0, j1)]
            ring += [(i, j1) for i in [i1] + between(ys[k].get(j1, []), i1, i0)]
            ring += [(i0, j) for j in [j1] + between(xs[k].get(i0, []), j1, j0)]
            ids = [V(i, j, k) for i, j in ring]   # CCW seen from +z
            if len(ids) == 4:
                a, b, c, d = ids
                if up:
                    tris += [(a, b, c), (a, c, d)]
                else:
                    tris += [(a, c, b), (a, d, c)]
            else:
                cid = Vf(x0 + (i0 + i1) / 2 * h, y0 + (j0 + j1) / 2 * h, z)
                n = len(ids)
                for t in range(n):
                    a, b = ids[t], ids[(t + 1) % n]
                    tris.append((cid, a, b) if up else (cid, b, a))
    return np.array(verts, float), np.array(tris, np.int64)


# ---------------------------------------------------------------------------
def write_stl(path, verts, tris, name=b'MacroLink'):
    p = verts[tris]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.where(ln == 0, 1, ln)
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    arr = np.zeros(len(tris), dtype=dt)
    arr['n'] = n
    arr['v'] = p
    with open(path, 'wb') as f:
        f.write(name.ljust(80, b' ')[:80])
        f.write(struct.pack('<I', len(tris)))
        f.write(arr.tobytes())


def write_3mf(path, objects):
    """objects: list of (name, verts, tris). Each becomes a separate object/build item."""
    parts = ['<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             ' <metadata name="Title">MacroLink V1.1</metadata>\n'
             ' <metadata name="Designer">Eng.Turki07</metadata>\n <resources>\n']
    for oid, (name, v, t) in enumerate(objects, start=1):
        parts.append(f'  <object id="{oid}" name="{name}" type="model">\n   <mesh>\n    <vertices>\n')
        parts.append(''.join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>\n' for a, b, c in v))
        parts.append('    </vertices>\n    <triangles>\n')
        parts.append(''.join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in t))
        parts.append('    </triangles>\n   </mesh>\n  </object>\n')
    parts.append(' </resources>\n <build>\n')
    for oid in range(1, len(objects) + 1):
        parts.append(f'  <item objectid="{oid}"/>\n')
    parts.append(' </build>\n</model>\n')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
          ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
          ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
          '</Types>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            ' <Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
            '</Relationships>\n')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct)
        z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', ''.join(parts))


def translate(verts, dx=0, dy=0, dz=0):
    return verts + np.array([dx, dy, dz])
