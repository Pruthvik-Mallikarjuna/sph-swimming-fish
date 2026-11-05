"""Where do the deleted fluid particles of a SYCL run come from?

Usage (run folder must still have its WaterBody_*.vtp files, e.g. R1_g9):
  python3 scripts/ch6_deleted_particles.py ~/thesis_runs/R1_g9

For every fluid particle that exists in the first VTP file but not in the last one (matched by
OriginalID), it prints the initial position, the last time it was seen and its position then.
Also prints the time of the first and last deletion. Writes <run>/summary/deleted_particles.csv.
"""
import re
import sys
from pathlib import Path

import numpy as np


def read_vtp(path):
    t, pos, ids = None, None, None
    with open(path) as f:
        lines = iter(f)
        for line in lines:
            if 'Name="TimeValue"' in line:
                t = float(next(lines))
            elif 'Name="Position"' in line:
                pos = np.array(next(lines).split(), dtype=float).reshape(-1, 3)[:, :2]
            elif 'Name="OriginalID"' in line:
                ids = np.array(next(lines).split(), dtype=float).astype(np.int64)
    return t, pos, ids


def main(run):
    run = Path(run).expanduser()
    files = sorted([f for f in (run / "output").glob("WaterBody_*.vtp") if "_ite_" not in f.name],
                   key=lambda p: int(re.search(r"_(\d+)\.vtp", p.name).group(1)))
    if len(files) < 2:
        sys.exit("need the WaterBody_*.vtp files of this run")
    t0, p0, id0 = read_vtp(files[0])
    start = {i: p for i, p in zip(id0, p0)}
    alive = set(id0.tolist())
    last_seen = {i: (t0, p) for i, p in zip(id0, p0)}
    deleted = []
    for f in files[1:]:
        t, p, ids = read_vtp(f)
        now = set(ids.tolist())
        for i in alive - now:
            deleted.append((i, t))
        alive &= now
        for i, q in zip(ids, p):
            if i in alive:
                last_seen[i] = (t, q)
    rows = []
    for i, t_gone in deleted:
        ts, q = last_seen[i]
        rows.append((i, start[i][0], start[i][1], ts, q[0], q[1], t_gone))
    rows.sort(key=lambda r: r[6])
    (run / "summary").mkdir(exist_ok=True)
    out = run / "summary" / "deleted_particles.csv"
    with open(out, "w") as f:
        f.write("OriginalID,x0_m,y0_m,t_last_seen_s,x_last_m,y_last_m,t_missing_s\n")
        for r in rows:
            f.write(",".join(str(v) for v in r) + "\n")
    print(f"{run.name}: {len(files)} VTP files, {len(id0)} fluid particles at t = {t0}")
    print(f"deleted: {len(rows)}")
    print(f"{'ID':>7} {'x0 [m]':>9} {'y0 [m]':>9} {'last seen [s]':>14} {'x [m]':>9} {'y [m]':>9}")
    for r in rows:
        print(f"{r[0]:>7} {r[1]:9.4f} {r[2]:9.4f} {r[3]:14.4f} {r[4]:9.4f} {r[5]:9.4f}")
    if rows:
        x0 = np.array([r[1] for r in rows])
        print(f"initial x of deleted particles: {x0.min():.4f} to {x0.max():.4f} m "
              f"(right end of the water at x = 0.8 m; fish head tip at x = 0.44 m)")
        xl = np.array([r[4] for r in rows]); yl = np.array([r[5] for r in rows])
        d = {"left (x<0.05)": xl < 0.05, "right (x>0.75)": xl > 0.75,
             "bottom (y<0.05)": yl < 0.05, "top (y>0.35)": yl > 0.35}
        print("last seen near: " + ", ".join(f"{k} {int(v.sum())}" for k, v in d.items())
              + f"; elsewhere {int((~np.any(list(d.values()), axis=0)).sum())}")
        print(f"first deletion seen between outputs at t = {rows[0][3]:.3f} and {rows[0][6]:.3f} s")
    print(f"written: {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
