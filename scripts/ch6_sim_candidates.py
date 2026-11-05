#!/usr/bin/env python3
"""Compare candidate runs for the selected SPHinXsim 1:2 run: energy, displacement and restart difference.
Prints the plain end displacement (not period-averaged) against the mean of the ten runs. The figure is a working check only.
"""
import argparse
import csv
import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.grid": True,
                     "grid.linestyle": ":", "grid.color": "0.6", "savefig.bbox": "tight"})


def read_csv(path, cols):
    if not os.path.isfile(path):
        return None
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None
    out = [np.array([float(r[c]) for r in rows]) for c in cols]
    order = np.argsort(out[0])
    return [a[order] for a in out]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.expanduser("~/thesis_runs"))
    ap.add_argument("--cands", nargs="+", default=["S2_r5", "S2_r7", "S2_r8", "S2_r10"])
    ap.add_argument("--out", default="figures/candidates")
    a = ap.parse_args()
    runs = os.path.expanduser(a.runs)
    os.makedirs(a.out, exist_ok=True)

    # plain end displacement of all ten runs (for the distance to the mean only)
    ends = {}
    for i in range(1, 11):
        rid = f"S2_r{i}"
        c = read_csv(os.path.join(runs, rid, "summary", "fish_centroid.csv"), ["t_s", "xc_m"])
        if c is None:
            sys.exit(f"missing centroid of {rid}")
        ends[rid] = (c[1][-1] - c[1][0]) * 1e3
    mean_end = np.mean(list(ends.values()))
    print(f"plain end displacement, mean over ten runs: {mean_end:.2f} mm")

    n = len(a.cands)
    fig, axs = plt.subplots(3, n, figsize=(2.6 * n, 6.0), sharex=True, sharey="row", squeeze=False)
    for j, rid in enumerate(a.cands):
        e1 = read_csv(os.path.join(runs, rid, "summary", "energy.csv"), ["t_s", "E_J_per_m"])
        e2 = read_csv(os.path.join(runs, rid + "_rs1000", "summary", "energy.csv"), ["t_s", "E_J_per_m"])
        c1 = read_csv(os.path.join(runs, rid, "summary", "fish_centroid.csv"), ["t_s", "xc_m", "yc_m"])
        c2 = read_csv(os.path.join(runs, rid + "_rs1000", "summary", "fish_centroid.csv"), ["t_s", "xc_m", "yc_m"])
        if e1 is None or e2 is None or c1 is None:
            sys.exit(f"missing summary files for {rid} or its restart")
        print(f"\n{rid}: plain end dx = {ends[rid]:.2f} mm (mean {mean_end:.2f}, distance "
              f"{abs(ends[rid] - mean_end):.2f} mm)")
        first_vis = None
        for t, e in zip(e2[0], e2[1]):
            k = int(np.argmin(np.abs(e1[0] - t)))
            if abs(e1[0][k] - t) > 1e-3:
                continue
            rel = abs(e - e1[1][k]) / e1[1][k]
            print(f"  t = {t:.3f} s  E_cont = {e1[1][k]:.9f}  E_rs = {e:.9f}  rel = {rel:.2e}")
            if first_vis is None and rel > 1e-2:
                first_vis = t
        print(f"  first output with rel > 1e-2: {first_vis}")

        ax = axs[0][j]
        ax.plot(e1[0], e1[1], color="#c8102e", marker="o", ms=2.5, label="continuous")
        ax.plot(e2[0], e2[1], color="black", ls="--", marker="s", ms=2.5, mfc="none", label="restart")
        ax.axvline(e2[0][0], color="0.4", ls=":", lw=0.8)
        ax.set_title(rid)
        x0, y0 = c1[1][0], c1[2][0]
        axs[1][j].plot(c1[0], (c1[1] - x0) * 1e3, color="#c8102e")
        axs[2][j].plot(c1[0], (c1[2] - y0) * 1e3, color="#c8102e")
        if c2 is not None:  # restart centroid relative to the same initial position
            axs[1][j].plot(c2[0], (c2[1] - x0) * 1e3, color="black", ls="--")
            axs[2][j].plot(c2[0], (c2[2] - y0) * 1e3, color="black", ls="--")
        else:
            print("  (no centroid file for the restart)")
    axs[0][0].set_ylabel("E [J/m]")
    axs[1][0].set_ylabel("dx [mm]")
    axs[2][0].set_ylabel("dy [mm]")
    axs[0][0].legend(loc="upper left")
    for ax in axs[2]:
        ax.set_xlabel("t [s]")
        ax.set_xlim(0, 1.7)
    out = os.path.join(a.out, "sim12_candidates.pdf")
    fig.savefig(out)
    print(f"\nwritten: {out}")


if __name__ == "__main__":
    main()
