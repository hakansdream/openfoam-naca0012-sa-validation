#!/usr/bin/env python3
"""
Collect the final force coefficients of every run into one CSV table.

For each runs/<grid>/aoa_<alpha>/ it reports:
  Cl, Cd, Cm (last iteration), number of iterations,
  whether SIMPLE residualControl was reached,
  and the variation of Cl and Cd over the last 500 iterations
  (max-min, in % of the mean) as a convergence check (target < 0.1 %).

Usage:  python3 summarize.py runs results/summary.csv
"""
import csv
import glob
import os
import re
import sys

WINDOW = 500

root, out = sys.argv[1], sys.argv[2]


def read_coeffs(case):
    files = sorted(glob.glob(os.path.join(case, "postProcessing", "forceCoeffs", "*", "*.dat")))
    if not files:
        return None
    cols, rows = None, []
    for fn in files:                      # several time folders after a restart
        for line in open(fn):
            s = line.strip()
            if not s:
                continue
            if s.startswith("#"):
                toks = s.lstrip("#").split()
                if toks and toks[0] == "Time":
                    cols = toks
                continue
            rows.append([float(v) for v in s.split()])
    if cols is None or not rows:
        return None
    rows.sort(key=lambda r: r[0])
    data = {c: [r[k] for r in rows] for k, c in enumerate(cols) if k < len(rows[0])}
    return data


def pick(data, *names):
    for n in names:
        if n in data:
            return data[n]
    return None


def spread(v):
    w = v[-WINDOW:]
    m = sum(w) / len(w)
    return 100.0 * (max(w) - min(w)) / abs(m) if m != 0 else float("nan")


results = []
for case in sorted(glob.glob(os.path.join(root, "*", "aoa_*"))):
    grid = os.path.basename(os.path.dirname(case))
    alpha = float(os.path.basename(case).split("_", 1)[1])
    log = os.path.join(case, "log.foamRun")
    logtxt = open(log).read() if os.path.exists(log) else ""
    status = "finished" if re.search(r"^End\s*$", logtxt, re.M) else ("FAILED" if "FOAM FATAL" in logtxt else "incomplete")
    conv = re.search(r"converged in (\d+) iterations", logtxt)
    d = read_coeffs(case)
    row = {"grid": grid, "alpha_deg": alpha, "status": status,
           "residuals_converged": "yes" if conv else "no"}
    if d:
        cl, cd, cm = pick(d, "Cl"), pick(d, "Cd"), pick(d, "Cm", "CmPitch")
        row.update({
            "iterations": int(d["Time"][-1]),
            "Cl": "%.5f" % cl[-1] if cl else "",
            "Cd": "%.6f" % cd[-1] if cd else "",
            "Cm_c4": "%.5f" % cm[-1] if cm else "",
            "dCl_last500_pct": "%.3f" % spread(cl) if cl else "",
            "dCd_last500_pct": "%.3f" % spread(cd) if cd else "",
        })
    results.append(row)

results.sort(key=lambda r: (r["grid"], r["alpha_deg"]))
fields = ["grid", "alpha_deg", "Cl", "Cd", "Cm_c4", "iterations", "residuals_converged",
          "dCl_last500_pct", "dCd_last500_pct", "status"]
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in results:
        w.writerow({k: r.get(k, "") for k in fields})

# print a readable table
print("%-8s %6s %9s %10s %9s %6s %5s %8s %8s  %s" % ("grid", "alpha", "Cl", "Cd", "Cm_c/4", "iter", "res", "dCl%", "dCd%", "status"))
for r in results:
    print("%-8s %6.1f %9s %10s %9s %6s %5s %8s %8s  %s" % (
        r["grid"], r["alpha_deg"], r.get("Cl", ""), r.get("Cd", ""), r.get("Cm_c4", ""),
        r.get("iterations", ""), r["residuals_converged"],
        r.get("dCl_last500_pct", ""), r.get("dCd_last500_pct", ""), r["status"]))
print("\nConvergence target: dCl%% and dCd%% < 0.1 over the last %d iterations." % WINDOW)
print("written:", out)
