# ---------------------------------------------------------------------------
# NACA 0012 validation (NASA TMR 2DN00), Spalart-Allmaras, OpenFOAM v11
# All scripts read their settings from this file.
# ---------------------------------------------------------------------------

NPROCS=4                      # CPU cores for each run

MAIN_GRID="449-129"           # NASA medium grid  -> full angle sweep
CHECK_GRID="225-65"           # NASA coarse grid  -> grid check at one angle

ANGLES="0 5 10 15"            # angles of attack [deg] on the main grid
CHECK_ANGLE="10"              # angle for the coarse-grid check

ENDTIME=6000                  # max SIMPLE iterations per run
SMOKE_ITERS=5                 # iterations for the quick setup test

FOAM_SOLVER="incompressibleFluid"

GRID_BASE_URL="https://tmbwg.github.io/turbmodels/NACA0012_grids"
GRID_ZIP_URL="https://www.nasa.gov/wp-content/uploads/2026/02/naca0012-grids.zip"
