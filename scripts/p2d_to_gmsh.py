#!/usr/bin/env python3
"""
Convert a NASA TMR 2D PLOT3D grid (formatted, single block, C-grid)
into a Gmsh 2.2 ASCII mesh that gmshToFoam can read.

- Pure Python (no numpy needed). Reads .p2dfmt or .p2dfmt.gz.
- Merges the coincident points of the C-grid wake cut (1-to-1 connection),
  so the wake cut becomes internal faces, not a boundary.
- Extrudes the 2D grid one cell in z (thickness = --span, default 1.0).
- Physical groups (become OpenFOAM patches):
    wall          airfoil surface
    farfield      outer C boundary + downstream outflow boundaries
    frontAndBack  the two z-planes (set to 'empty' afterwards)

Usage:
    python3 p2d_to_gmsh.py n0012_449-129.p2dfmt.gz mesh.msh [--span 1.0]
"""
import argparse
import gzip
import math
import sys


def read_tokens(path):
    with open(path, "rb") as f:
        magic = f.read(2)
    opener = gzip.open if magic == b"\x1f\x8b" else open
    with opener(path, "rt") as f:
        return f.read().split()


def read_p2d(path):
    tok = read_tokens(path)
    vals = [float(t.replace("D", "E").replace("d", "e")) for t in tok]
    # Two possible layouts: with or without the leading 'nbl' line.
    for off in (1, 0):
        if len(vals) < off + 2:
            continue
        ni, nj = int(vals[off]), int(vals[off + 1])
        if ni > 1 and nj > 1 and len(vals) == off + 2 + 2 * ni * nj:
            if off == 1 and int(vals[0]) != 1:
                sys.exit("ERROR: only single-block grids are supported (nbl=%d)" % int(vals[0]))
            data = vals[off + 2:]
            n = ni * nj
            x, y = data[:n], data[n:2 * n]   # Fortran order: i fastest
            return ni, nj, x, y
    sys.exit("ERROR: could not understand PLOT3D layout of %s (%d numbers)" % (path, len(vals)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("grid")
    ap.add_argument("out")
    ap.add_argument("--span", type=float, default=1.0)
    ap.add_argument("--tol", type=float, default=1e-9,
                    help="merge tolerance for wake-cut points (chord units)")
    a = ap.parse_args()

    ni, nj, X, Y = read_p2d(a.grid)
    idx = lambda i, j: j * ni + i

    # ---- wake-cut merge on the j=0 row: point i pairs with point ni-1-i
    rep = list(range(ni * nj))           # representative node of each 2D node
    merged = set()
    for i in range(ni // 2 + 1):
        k = ni - 1 - i
        if k <= i:
            break
        p, q = idx(i, 0), idx(k, 0)
        if math.hypot(X[p] - X[q], Y[p] - Y[q]) < a.tol:
            rep[q] = p
            merged.add(i)
            merged.add(k)
        else:
            break                        # wake cut ends at the trailing edge
    n_wake = len(merged) // 2
    if n_wake == 0:
        sys.exit("ERROR: no coincident wake-cut points found; is this a C-grid?")

    # ---- compact 2D node numbering after merge
    new_id = {}
    nodes2d = []
    for n in range(ni * nj):
        r = rep[n]
        if r not in new_id:
            new_id[r] = len(nodes2d)
            nodes2d.append((X[r], Y[r]))
    node = lambda i, j: new_id[rep[idx(i, j)]]
    N2 = len(nodes2d)                     # z=0 layer: 1..N2, z=span layer: N2+1..2*N2 (gmsh 1-based)

    # ---- cells (hexes) with positive orientation
    hexes = []
    n_flipped = 0
    for j in range(nj - 1):
        for i in range(ni - 1):
            q = [node(i, j), node(i + 1, j), node(i + 1, j + 1), node(i, j + 1)]
            area2 = 0.0
            for m in range(4):
                x1, y1 = nodes2d[q[m]]
                x2, y2 = nodes2d[q[(m + 1) % 4]]
                area2 += x1 * y2 - x2 * y1
            if area2 < 0:
                q = [q[0], q[3], q[2], q[1]]
                n_flipped += 1
            elif area2 == 0:
                sys.exit("ERROR: zero-area cell at i=%d j=%d" % (i, j))
            hexes.append([v + 1 for v in q] + [v + 1 + N2 for v in q])

    # ---- boundary quads
    def quad(e0, e1):                     # side face from 2D edge (e0,e1), 1-based ids
        return [e0 + 1, e1 + 1, e1 + 1 + N2, e0 + 1 + N2]

    wall, farfield = [], []
    for i in range(ni - 1):               # j = 0 row: wall unless both ends on the wake cut
        if i in merged and (i + 1) in merged:
            continue
        wall.append(quad(node(i, 0), node(i + 1, 0)))
    for i in range(ni - 1):               # outer boundary
        farfield.append(quad(node(i, nj - 1), node(i + 1, nj - 1)))
    for j in range(nj - 1):               # downstream outflow (i = 0 and i = ni-1)
        farfield.append(quad(node(0, j), node(0, j + 1)))
        farfield.append(quad(node(ni - 1, j), node(ni - 1, j + 1)))
    frontback = []
    for h in hexes:
        frontback.append(h[0:4])
        frontback.append(h[4:8])

    # ---- write gmsh 2.2 ASCII
    PH = {"wall": 1, "farfield": 2, "frontAndBack": 3, "fluid": 4}
    with open(a.out, "w") as f:
        f.write("$MeshFormat\n2.2 0 8\n$EndMeshFormat\n")
        f.write("$PhysicalNames\n4\n")
        f.write('2 1 "wall"\n2 2 "farfield"\n2 3 "frontAndBack"\n3 4 "fluid"\n')
        f.write("$EndPhysicalNames\n")
        f.write("$Nodes\n%d\n" % (2 * N2))
        for k, (x, y) in enumerate(nodes2d):
            f.write("%d %.16g %.16g 0\n" % (k + 1, x, y))
        for k, (x, y) in enumerate(nodes2d):
            f.write("%d %.16g %.16g %.16g\n" % (k + 1 + N2, x, y, a.span))
        f.write("$EndNodes\n")
        nel = len(wall) + len(farfield) + len(frontback) + len(hexes)
        f.write("$Elements\n%d\n" % nel)
        e = 0
        for name, faces in (("wall", wall), ("farfield", farfield), ("frontAndBack", frontback)):
            for q in faces:
                e += 1
                f.write("%d 3 2 %d %d %s\n" % (e, PH[name], PH[name], " ".join(map(str, q))))
        for h in hexes:
            e += 1
            f.write("%d 5 2 4 4 %s\n" % (e, " ".join(map(str, h))))
        f.write("$EndElements\n")

    print("grid            : %s  (%d x %d)" % (a.grid, ni, nj))
    print("wake-cut points : %d merged pairs (incl. trailing edge)" % n_wake)
    print("airfoil faces   : %d" % len(wall))
    print("cells           : %d (orientation flipped: %d)" % (len(hexes), n_flipped))
    print("nodes (3D)      : %d" % (2 * N2))
    print("written         : %s" % a.out)


if __name__ == "__main__":
    main()
