#!/usr/bin/env python3
"""
Read a checkMesh log and decide if the mesh is usable.

Airfoil boundary-layer grids (y+ < 1) always have very high aspect-ratio
cells, and checkMesh flags them with '***'. That is expected, so these
flags are accepted:  high aspect ratio, high skewness.
Any other '***' error (zero/negative volumes or areas, open cells,
wrong face orientation, non-orthogonality > 90 deg, ...) means FAIL.

Usage:  python3 check_mesh_log.py mesh/449-129/log.checkMesh
Exit code 0 = usable, 1 = not usable.
"""
import re
import sys

ALLOWED = ("aspect ratio", "skewness", "highly skew")

log = open(sys.argv[1]).read()

errors = []
for line in log.splitlines():
    if line.strip().startswith("***"):
        if not any(a in line.lower() for a in ALLOWED):
            errors.append(line.strip())

two_d = re.search(r"Mesh has 2 geometric \(non-empty/wedge\) directions", log)
if not two_d:
    errors.append("mesh is not 2D (expected 2 geometric directions)")
if "End" not in log:
    errors.append("checkMesh did not finish")

warnings = [l.strip() for l in log.splitlines()
            if l.strip().startswith("***") and any(a in l.lower() for a in ALLOWED)]

if errors:
    print("MESH FAIL:")
    for e in errors:
        print("   " + e)
    sys.exit(1)

print("MESH READY" + (" (accepted warnings: %d)" % len(warnings) if warnings else ""))
for w in warnings:
    print("   accepted: " + w)
