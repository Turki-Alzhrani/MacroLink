"""Independent mesh verifier: reads binary/ASCII STL, welds vertices, checks
edge manifoldness, orientation consistency, connected bodies, volume, bbox."""
import struct, sys
import numpy as np


def read_stl(path):
    data = open(path, 'rb').read()
    is_binary = False
    if len(data) >= 84:
        n = struct.unpack('<I', data[80:84])[0]
        if 84 + 50 * n == len(data):
            is_binary = True
    if is_binary:
        n = struct.unpack('<I', data[80:84])[0]
        dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        arr = np.frombuffer(data, dtype=dt, count=n, offset=84)
        return arr['v'].astype(np.float64), 'binary'
    tris = []
    cur = []
    for line in data.decode('ascii', 'ignore').splitlines():
        s = line.strip().split()
        if s and s[0] == 'vertex':
            cur.append([float(t) for t in s[1:4]])
            if len(cur) == 3:
                tris.append(cur)
                cur = []
    return np.array(tris, dtype=np.float64), 'ascii'


def check(tris, tol=1e-4):
    v = tris.reshape(-1, 3)
    key = np.round(v / tol).astype(np.int64)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    F = inv.reshape(-1, 3)
    verts = uniq * tol
    degenerate = int(np.sum((F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])))
    # directed edges
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    und = np.sort(e, axis=1)
    _, cnt = np.unique(und, axis=0, return_counts=True)
    nonmanifold = int(np.sum(cnt != 2))
    boundary = int(np.sum(cnt == 1))
    # orientation: each directed edge must appear once
    _, dcnt = np.unique(e, axis=0, return_counts=True)
    bad_orient = int(np.sum(dcnt != 1))
    # connected components via union-find on faces sharing vertices
    parent = np.arange(len(verts))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b, c in F:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[find(rc)] = ra
    roots = set(find(a) for a in np.unique(F))
    p = tris
    vol = np.sum(np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2]))) / 6.0
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    euler = len(np.unique(F)) - len(np.unique(und, axis=0)) + len(F)
    return dict(triangles=len(F), vertices=len(np.unique(F)), degenerate=degenerate,
                nonmanifold_edges=nonmanifold, open_edges=boundary,
                orientation_errors=bad_orient, bodies=len(roots),
                volume_mm3=round(float(vol), 2), euler=int(euler),
                bbox_min=np.round(lo, 3).tolist(), bbox_max=np.round(hi, 3).tolist(),
                size=np.round(hi - lo, 3).tolist(),
                watertight=(nonmanifold == 0 and bad_orient == 0 and degenerate == 0 and vol > 0))


if __name__ == '__main__':
    for f in sys.argv[1:]:
        t, kind = read_stl(f)
        r = check(t)
        print(f, kind)
        for k, val in r.items():
            print('   ', k, val)
