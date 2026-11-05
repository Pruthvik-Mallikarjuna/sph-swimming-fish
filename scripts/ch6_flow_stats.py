#!/usr/bin/env python3
"""Flow statistics of single snapshots, for the text of the flow-visualisation section (6.6).

For each wanted time, the nearest WaterBody/FishBody VTP pair of the run is read (relaxation files
*_ite_* are skipped) and the following is printed for the fluid particles:
  median speed, share faster than 0.05 m/s, distance of those faster particles to the nearest fish
  particle (median, 99th percentile, number farther than 0.1 m), largest speed, largest speed within
  0.05 m of the edges of the water (x = -0.05, 0.8 and y = 0, 0.4 m).

Run from the thesis repo root:
  python3 scripts/ch6_flow_stats.py <run_dir> <t1> [<t2> ...]
e.g.
  python3 scripts/ch6_flow_stats.py ~/thesis_runs/R1_g9 0.25 0.75 1.69
  python3 scripts/ch6_flow_stats.py ~/thesis_runs/pv/S2_r5 0.25 0.75 1.69
"""
import glob
import os
import re
import sys

import numpy as np

EDGES = (-0.05, 0.8, 0.0, 0.4)   # water box [m], fish.json and the SYCL case header
FAST = 0.05                       # m/s
EDGE_BAND = 0.05                  # m


def vtp_time(path):
    with open(path) as f:
        head = f.read(4096)
    m = re.search(r'TimeValue[^>]*>\s*([-+0-9.eE]+)', head)
    return float(m.group(1)) if m else None


def find_files(run, body):
    fs = [f for f in glob.glob(os.path.join(run, "**", f"{body}_*.vtp"), recursive=True)
          if "_ite_" not in os.path.basename(f)]
    if not fs:
        sys.exit(f"no {body} VTP files under {run}")
    return fs


def read_arrays(path, names):
    txt = open(path).read()
    out = {}
    for n in names:
        m = re.search(r'<DataArray[^>]*Name="%s"[^>]*>(.*?)</DataArray>' % n, txt, re.S)
        if not m:
            sys.exit(f"array {n} not in {path}")
        hdr = re.search(r'<DataArray[^>]*Name="%s"[^>]*>' % n, txt).group(0)
        nc = re.search(r'NumberOfComponents="(\d+)"', hdr)
        a = np.array(m.group(1).split(), dtype=float)
        out[n] = a.reshape(-1, int(nc.group(1))) if nc else a
    if "Points" in names or True:
        m = re.search(r'<Points>.*?<DataArray[^>]*>(.*?)</DataArray>', txt, re.S)
        out["_pos"] = np.array(m.group(1).split(), dtype=float).reshape(-1, 3)[:, :2]
    return out


def nearest_dist(a, b):
    try:
        from scipy.spatial import cKDTree
        return cKDTree(b).query(a)[0]
    except ImportError:
        d = np.empty(len(a))
        for i in range(0, len(a), 2000):
            c = a[i:i + 2000]
            d[i:i + 2000] = np.sqrt(((c[:, None, :] - b[None, :, :]) ** 2).sum(-1)).min(1)
        return d


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    run, times = os.path.expanduser(sys.argv[1]), [float(t) for t in sys.argv[2:]]
    water = [(vtp_time(f), f) for f in find_files(run, "WaterBody")]
    fish = [(vtp_time(f), f) for f in find_files(run, "FishBody")]
    water = [w for w in water if w[0] is not None]
    fish = {round(t, 6): f for t, f in fish if t is not None}
    for tw in times:
        t, wf = min(water, key=lambda w: abs(w[0] - tw))
        ff = fish.get(round(t, 6)) or min(fish.items(), key=lambda kv: abs(kv[0] - t))[1]
        w = read_arrays(wf, ["Velocity"])
        fpos = read_arrays(ff, [])["_pos"]
        v = w["Velocity"][:, :2]
        s = np.sqrt((v ** 2).sum(1))
        p = w["_pos"]
        fast = s > FAST
        d = nearest_dist(p[fast], fpos) if fast.any() else np.array([])
        x0, x1, y0, y1 = EDGES
        near_edge = ((p[:, 0] < x0 + EDGE_BAND) | (p[:, 0] > x1 - EDGE_BAND) |
                     (p[:, 1] < y0 + EDGE_BAND) | (p[:, 1] > y1 - EDGE_BAND))
        print(f"\n{os.path.basename(run.rstrip('/'))}: wanted {tw} s -> t = {t:.6f} s "
              f"({os.path.basename(wf)}, {len(s)} fluid particles, {len(fpos)} fish particles)")
        print(f"  median speed {np.median(s):.4f} m/s; faster than {FAST} m/s: {fast.sum()} "
              f"({100 * fast.mean():.2f} %)")
        if len(d):
            print(f"  distance of these to the nearest fish particle: median {1e3 * np.median(d):.1f} mm, "
                  f"99th pct {1e3 * np.percentile(d, 99):.1f} mm, farther than 0.1 m: {(d > 0.1).sum()}")
        print(f"  largest speed {s.max():.4f} m/s; largest within {EDGE_BAND} m of the water edges "
              f"{s[near_edge].max():.4f} m/s")


if __name__ == "__main__":
    main()
