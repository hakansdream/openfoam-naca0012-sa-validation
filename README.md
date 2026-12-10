# NACA 0012 validation — OpenFOAM v11, Spalart–Allmaras

Validation case **2DN00** from the NASA Turbulence Modeling Resource (TMR):
https://tmbwg.github.io/turbmodels/naca0012_val.html

## Case settings

| Item | Value |
|---|---|
| Airfoil | NACA 0012 (TMR sharp-TE version), chord c = 1 m |
| Reynolds number | Re = 6 × 10⁶ (U = 1 m/s, ν = 1.6667e-7 m²/s) |
| Flow | incompressible, steady (TMR: M = 0.15 ≈ incompressible) |
| Solver | `foamRun -solver incompressibleFluid` (SIMPLE) |
| Turbulence | Spalart–Allmaras, fully turbulent, ν̃∞ = 3ν |
| Main grid | NASA 449 × 129 C-grid (57,344 cells), farfield ≈ 500 c |
| Angles | 0°, 5°, 10°, 15° |
| Grid check | NASA 225 × 65 grid at 10° |
| Cores | 4 (MPI) |
| Max iterations | 6000 per run (stops earlier if residuals reach the targets) |

Angle of attack is set by rotating the inflow velocity. The mesh is the
same for every angle. Lift and drag directions rotate with the flow.

Reference data for later comparison: Ladson (NASA TM 4074, tripped, Re = 6M)
for Cl and Cd, Gregory & O'Reilly for Cp at 0°, 10°, 15°.

## Folder structure

```
config.sh            all settings (cores, grids, angles, iterations)
Allcheck             pre-run check, does NOT start the solver
Allmesh              download NASA grids + convert to OpenFOAM + checkMesh
Allrun               full run: check -> mesh -> smoke test -> sweep -> summary
Allclean             delete runs/ and results/ (--all: also mesh/ and grids/)
template/            0/, constant/, system/ with @placeholders@ for the angle
scripts/
  p2d_to_gmsh.py     NASA PLOT3D C-grid -> Gmsh file (merges the wake cut)
  set_patch_types.py wall / farfield / frontAndBack(empty)
  check_mesh_log.py  accepts only the expected checkMesh warnings
  summarize.py       Cl, Cd, Cm + convergence check -> results/summary.csv
```

Created while running:

```
grids/               downloaded NASA grid files
mesh/<grid>/         converted meshes (+ log.checkMesh)
runs/<grid>/aoa_<a>/ one OpenFOAM case per angle
results/summary.csv  final table
```

## How to run (on the Linux PC)

```bash
source /opt/openfoam11/etc/bashrc
cd naca0012_SA
chmod +x All*

./Allcheck          # 1. check the setup (safe, no solver)
./Allmesh           # 2. download + convert the grids (safe, no solver)

# 3. full run — survives an SSH disconnect:
nohup ./Allrun > Allrun.log 2>&1 &
tail -f Allrun.log  # watch progress (Ctrl+C stops watching, not the run)
```

`Allrun` is restartable: finished angles are skipped. If a run fails, the
sweep continues with the next angle, and the error is shown in `Allrun.log`.

## Safety checks built in

1. **Allcheck** — OpenFOAM version, `foamRun` and other commands, CPU cores,
   free disk and RAM, mesh status, SSH session warning.
2. **Mesh check** — `checkMesh` must show no real errors. High aspect ratio
   near the wall (y+ < 1 grids) is expected and accepted.
3. **Smoke test** — 5 iterations on the coarse grid, first serial, then on
   4 cores. If anything is wrong (BC names, schemes, function object, MPI,
   decomposition), the script stops **before** the long runs.
   If the `scotch` decomposition library is missing, it switches to `simple`
   automatically.

## Expected run time

About 10–20 min per angle on 4 cores (rough estimate), about 1–1.5 h in
total. Each run prints its real duration in `Allrun.log`.

## Convergence

A run is accepted when Cl and Cd change less than 0.1 % over the last 500
iterations (`dCl%`, `dCd%` columns in the summary). At 15° the flow is near
stall; if it does not settle, that is a known limit of steady RANS.

## Not included yet

Post-processing (plots against Ladson / Gregory data, Cp and Cf curves)
will be added after the runs.
