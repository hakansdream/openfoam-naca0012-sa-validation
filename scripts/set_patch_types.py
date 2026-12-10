#!/usr/bin/env python3
"""
Fix patch types in constant/polyMesh/boundary after gmshToFoam:
    wall         -> wall
    frontAndBack -> empty
    farfield     -> patch
Works on the plain-text boundary file, so it does not depend on the
OpenFOAM version.

Usage:  python3 set_patch_types.py <case_dir>
"""
import os
import re
import sys

TYPES = {"wall": "wall", "frontAndBack": "empty", "farfield": "patch"}

case = sys.argv[1] if len(sys.argv) > 1 else "."
path = os.path.join(case, "constant", "polyMesh", "boundary")
txt = open(path).read()

found = []
for name, ptype in TYPES.items():
    pat = re.compile(r"(\n\s*" + re.escape(name) + r"\s*\n\s*\{)(.*?)(\n\s*\})", re.S)
    m = pat.search(txt)
    if not m:
        sys.exit("ERROR: patch '%s' not found in %s" % (name, path))
    body = m.group(2)
    body = re.sub(r"\n\s*(physicalType|inGroups)\s[^;]*;", "", body)
    body = re.sub(r"(\n\s*type\s+)\w+;", r"\g<1>%s;" % ptype, body)
    txt = txt[:m.start()] + m.group(1) + body + m.group(3) + txt[m.end():]
    found.append(name)

open(path, "w").write(txt)
print("patch types set:", ", ".join("%s=%s" % (n, TYPES[n]) for n in found))
