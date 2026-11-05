#!/usr/bin/env python3
"""Ch6 figures for the SPHinXsim runs and the mean +- std comparison with SYCL.
Forward displacement is x_c(t) - x_c(0). Beat-averaged speed is (x(t + T/2) - x(t - T/2)) / T, with T = 0.25 s (4 Hz in fish.json).
"""
import argparse
import csv
import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_BEAT = 0.25  # s, 1 / 4 Hz
DT_GRID = 0.01  # s, same as the VTP output interval

GROUPS = {
    "GPU": {"ids": [f"R1_g{i}" for i in range(1, 11)], "colour": "black", "label": "SYCL, GPU"},
    "CPU": {"ids": [f"R2_c{i}" for i in range(1, 11)], "colour": "0.55", "label": "SYCL, CPU"},
    "S12": {"ids": [f"S2_r{i}" for i in range(1, 11)], "colour": "#c8102e", "label": "SPHinXsim, 1:2"},
    "S11": {"ids": [f"S1_r{i}" for i in range(1, 11)], "colour": "#1f4fbf", "label": "SPHinXsim, 1:1"},
}
REPORT_TIMES = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.69]

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "axes.labelsize": 9,
    "legend.fontsize": 8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.grid": True,
    "grid.linestyle": ":",
    "grid.linewidth": 0.6,
    "lines.linewidth": 1.2, "axes.linewidth": 0.8, "grid.color": "0.6",
    "legend.frameon": True, "legend.framealpha": 1.0, "legend.edgecolor": "0.8",
    "savefig.pad_inches": 0.02,
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
})
WIDTH = 6.0
LABEL_E = "Mechanical energy $E$ [J/m]"
LABEL_DX = r"$x_\mathrm{c}-x_\mathrm{c}(0)$ [mm]"
LABEL_DY = r"$y_\mathrm{c}-y_\mathrm{c}(0)$ [mm]"
SELECTED = {"S12": "S2_r8", "S11": "S1_r6", "GPU": "R1_g9", "CPU": "R2_c7"}
LABEL_T = "Time $t$ [s]"


def read_csv(path, cols):
    if not os.path.isfile(path):
        sys.exit(f"missing file: {path}")
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit(f"empty file: {path}")
    out = []
    for c in cols:
        if c not in rows[0]:
            sys.exit(f"column {c} not in {path} (has {list(rows[0])})")
        out.append(np.array([float(r[c]) for r in rows]))
    order = np.argsort(out[0])
    return [a[order] for a in out]


def displacement(runs, rid):
    t, xc = read_csv(os.path.join(runs, rid, "summary", "fish_centroid.csv"), ["t_s", "xc_m"])
    return t, (xc - xc[0]) * 1000.0  # mm


def energy(runs, rid):
    return read_csv(os.path.join(runs, rid, "summary", "energy.csv"), ["t_s", "E_J_per_m"])


def group_on_grid(runs, ids):
    curves = [displacement(runs, rid) for rid in ids]
    t_end = min(t[-1] for t, _ in curves)
    grid = np.arange(0.0, t_end + 1e-9, DT_GRID)
    data = np.array([np.interp(grid, t, d) for t, d in curves])
    return grid, data, curves


def beat_speed(grid, data):
    """(x(t+T/2) - x(t-T/2)) / T in mm/s on the inner part of the grid."""
    half = int(round(0.5 * T_BEAT / DT_GRID))
    if 2 * half >= len(grid):
        sys.exit("run too short for the beat window")
    tc = grid[half:len(grid) - half]
    u = (data[:, 2 * half:] - data[:, :len(grid) - 2 * half]) / T_BEAT
    return tc, u


def value_at(grid, arr, t):
    return float(np.interp(t, grid, arr))


def save(fig, out):
    fig.savefig(out, metadata={"CreationDate": None})  # no time stamp, so unchanged figures stay byte-identical
    plt.close(fig)
    print(f"written: {out}")


def fig_restart_energy_11(runs, rid, out):
    t1, e1 = energy(runs, rid)
    t2, e2 = energy(runs, rid + "_rs1000")
    fig, ax = plt.subplots(figsize=(WIDTH, 2.6))
    ax.plot(t1, e1, color=GROUPS["S11"]["colour"], marker="o", ms=3, label="1:1, continuous run")
    ax.plot(t2, e2, color="black", marker="s", ms=3, ls="--", mfc="none", label="1:1, restart from step 1000")
    ax.axvline(t2[0], color="0.4", ls=":", lw=1.0)
    ax.set_ylim(0, 1.08 * max(e1.max(), e2.max()))
    ax.set_xlim(0, 1.7)
    ax.set_xlabel(LABEL_T)
    ax.set_ylabel(LABEL_E)
    ax.legend(loc="upper left")
    save(fig, out)


def fig_restart_energy(runs, out):
    t1, e1 = energy(runs, "S2_r8")
    t2, e2 = energy(runs, "S2_r8_rs1000")
    fig, ax = plt.subplots(figsize=(WIDTH, 2.6))
    ax.plot(t1, e1, color=GROUPS["S12"]["colour"], marker="o", ms=3, label="1:2, continuous run")
    ax.plot(t2, e2, color="black", marker="s", ms=3, ls="--", mfc="none", label="1:2, restart from step 1000")
    ax.axvline(t2[0], color="0.4", ls=":", lw=1.0)
    ax.set_ylim(0, 1.08 * max(e1.max(), e2.max()))
    ax.set_xlim(0, 1.7)
    ax.set_xlabel(LABEL_T)
    ax.set_ylabel(LABEL_E)
    ax.legend(loc="upper left")
    save(fig, out)
    print(f"  S2_r8: {len(t1)} energy values, last t = {t1[-1]:.6f} s; restart: {len(t2)} values, "
          f"first t = {t2[0]:.6f} s, last t = {t2[-1]:.6f} s")


def fig_centroid(runs, rid, out):
    t, xc, yc = read_csv(os.path.join(runs, rid, "summary", "fish_centroid.csv"), ["t_s", "xc_m", "yc_m"])
    fig, axs = plt.subplots(2, 1, figsize=(WIDTH, 4.0), sharex=True)
    axs[0].plot(t, (xc - xc[0]) * 1e3, color=GROUPS["S12"]["colour"], label="1:2")
    axs[1].plot(t, (yc - yc[0]) * 1e3, color=GROUPS["S12"]["colour"])
    axs[0].set_ylabel(LABEL_DX)
    axs[1].set_ylabel(LABEL_DY)
    axs[0].legend(loc="upper left")
    axs[1].set_xlabel(LABEL_T)
    axs[1].set_xlim(0, 1.7)
    save(fig, out)


def fig_spread(key, grid, data, out, runs):
    g = GROUPS[key]
    sel = SELECTED[key]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.6))
    for rid in g["ids"]:
        t, d = displacement(runs, rid)
        if rid == sel:
            ax.plot(t, d, color=g["colour"], lw=1.6, zorder=3, label=f"{g['label'].split(', ')[1]}, selected run")
        else:
            ax.plot(t, d, color="0.55", lw=0.7, zorder=2)
    ax.plot([], [], color="0.55", lw=0.7, label=f"{g['label'].split(', ')[1]}, other {len(g['ids']) - 1} runs")
    ax.axhline(0.0, color="0.3", lw=0.6)
    ax.set_xlim(0, 1.7)
    ax.set_xlabel(LABEL_T)
    ax.set_ylabel(LABEL_DX)
    ax.legend(loc="upper left")
    save(fig, out)


def fig_energy_all(runs, key, out, ytop=None):
    """Energy of all ten continuous runs: selected run coloured, the other nine grey."""
    g = GROUPS[key]
    sel = SELECTED[key]
    short = g["label"].split(", ")[1]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.6))
    emax = 0.0
    for rid in g["ids"]:
        t, e = energy(runs, rid)
        emax = max(emax, e.max())
        if rid == sel:
            ax.plot(t, e, color=g["colour"], lw=1.6, marker="o", ms=3, zorder=3, label=f"{short}, selected run")
        else:
            ax.plot(t, e, color="0.55", lw=0.7, zorder=2)
    ax.plot([], [], color="0.55", lw=0.7, label=f"{short}, other {len(g['ids']) - 1} runs")
    ax.set_ylim(0, ytop or 1.08 * emax)
    ax.set_xlim(0, 1.7)
    ax.set_xlabel(LABEL_T)
    ax.set_ylabel(LABEL_E)
    ax.legend(loc="upper left")
    save(fig, out)


def energy_top(runs, keys):
    return 1.08 * max(energy(runs, r)[1].max() for k in keys for r in GROUPS[k]["ids"])


def fig_energy_sycl(runs, out, ytop=None):
    """SYCL energy of all ten continuous runs per device: selected run coloured, the other nine grey."""
    fig, axs = plt.subplots(2, 1, figsize=(WIDTH, 4.4), sharex=True)
    emax = 0.0
    for ax, key, col, name in ((axs[0], "GPU", "#1f4fbf", "GPU"), (axs[1], "CPU", "#c8102e", "CPU")):
        ids = GROUPS[key]["ids"]
        for rid in ids:
            t, e = energy(runs, rid)
            emax = max(emax, e.max())
            if rid == SELECTED[key]:
                ax.plot(t, e, color=col, lw=1.6, marker="o", ms=3, zorder=3, label=f"{name}, selected run")
            else:
                ax.plot(t, e, color="0.55", lw=0.7, zorder=2)
        ax.plot([], [], color="0.55", lw=0.7, label=f"{name}, other {len(ids) - 1} runs")
        ax.legend(loc="upper left")
    for ax in axs:
        ax.set_ylim(0, ytop or 1.08 * emax)
    fig.supylabel(LABEL_E, fontsize=9)
    axs[1].set_xlabel(LABEL_T)
    axs[1].set_xlim(0, 1.7)
    save(fig, out)


def fig_mean_std(stats, out, style, ylabel, keys_top, keys_bottom):
    panels = [keys_top] + ([keys_bottom] if keys_bottom else [])
    fig, axes = plt.subplots(len(panels), 1, figsize=(WIDTH, 2.6 * len(panels)), sharex=True,
                             squeeze=False)
    for ax, keys in zip(axes[:, 0], panels):
        for k in keys:
            grid, m, s = stats[k]
            c = GROUPS[k]["colour"]
            ax.plot(grid, m, color=c, linewidth=1.3, label=GROUPS[k]["label"])
            if style == "band":
                ax.fill_between(grid, m - s, m + s, color=c, alpha=0.18, linewidth=0)
            else:
                ax.plot(grid, m + s, color=c, linewidth=0.8, linestyle="--")
                ax.plot(grid, m - s, color=c, linewidth=0.8, linestyle="--")
        ax.axhline(0.0, color="grey", linewidth=0.6)
        ax.set_ylabel(ylabel)
        ax.legend(loc="upper left")
    axes[-1, 0].set_xlabel(LABEL_T)
    save(fig, out)


def print_table(title, stats, unit, times):
    print(f"\n{title} (mean and std over ten runs, {unit})")
    print("t [s]  " + "  ".join(f"{GROUPS[k]['label']:>22s}" for k in stats))
    for t in times:
        cells = []
        for k in stats:
            grid, m, s = stats[k]
            if grid[0] - 1e-9 <= t <= grid[-1] + 1e-9:
                cells.append(f"{value_at(grid, m, t):9.3f} +- {value_at(grid, s, t):7.3f}   ")
            else:
                cells.append(f"{'-':>22s}")
        print(f"{t:5.2f}  " + "  ".join(cells))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--runs", default=os.path.expanduser("~/thesis_runs"))
    p.add_argument("--out", default="figures")
    p.add_argument("--one-panel", action="store_true",
                   help="put 1:1 on the same axes as the others (default: own panel below)")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    O = lambda name: os.path.join(a.out, name)

    disp, beat = {}, {}
    for k, g in GROUPS.items():
        grid, data, curves = group_on_grid(a.runs, g["ids"])
        ends = [c[0][-1] for c in curves]
        print(f"{k}: {len(g['ids'])} runs, common grid 0 to {grid[-1]:.2f} s "
              f"(last output per run {min(ends):.6f} to {max(ends):.6f} s)")
        disp[k] = (grid, data.mean(axis=0), data.std(axis=0, ddof=1), data)
        tc, u = beat_speed(grid, data)
        beat[k] = (tc, u.mean(axis=0), u.std(axis=0, ddof=1))

    fig_restart_energy(a.runs, O("sim12_restart_energy.pdf"))
    fig_spread("S12", None, None, O("sim12_spread.pdf"), a.runs)
    fig_centroid(a.runs, "S2_r8", O("sim12_centroid.pdf"))
    fig_spread("S11", None, None, O("sim11_spread.pdf"), a.runs)
    fig_energy_all(a.runs, "S11", O("sim11_energy.pdf"))
    ytop = energy_top(a.runs, ["GPU", "CPU", "S12"])  # same energy axis in both figures
    fig_energy_all(a.runs, "S12", O("sim12_energy.pdf"), ytop)
    fig_energy_sycl(a.runs, O("sycl_energy_all.pdf"), ytop)
    fig_restart_energy_11(a.runs, "S1_r6", O("sim11_restart_energy.pdf"))

    stats = {k: v[:3] for k, v in disp.items()}
    top = ["GPU", "CPU", "S12"] + (["S11"] if a.one_panel else [])
    bottom = None if a.one_panel else ["S11"]
    fig_mean_std(stats, O("mean_std_band.pdf"), "band", LABEL_DX, top, bottom)
    fig_mean_std(beat, O("beat_speed.pdf"), "band", "Forward speed [mm/s]", top, bottom)

    print_table("Forward displacement", stats, "mm", REPORT_TIMES)
    print_table("Beat-averaged forward speed", beat, "mm/s",
                [t for t in [0.125, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5] ])
    print("\nPeak of the mean beat-averaged speed (largest value of the mean curve):")
    for k, (tc, m, s) in beat.items():
        i = int(np.argmax(m))
        print(f"  {GROUPS[k]['label']:>16s}: {m[i]:.3f} mm/s at t = {tc[i]:.2f} s (std there {s[i]:.3f}); "
              f"last value {m[-1]:.3f} mm/s at t = {tc[-1]:.2f} s")
    print("\nstd uses ddof = 1 (sample standard deviation over ten runs).")


if __name__ == "__main__":
    main()
