"""Compose ParaView snapshot PNGs into report figures: one panel per row at full text width,
time in each panel title, one colour bar below.

Run with python3 from the thesis repo root, after ch6_paraview_snapshots.py:
  python3 scripts/ch6_compose_snapshots.py figures/<out>.pdf <name>[:<label>] [<name>[:<label>] ...]

  <name>   prefix used in ch6_paraview_snapshots.py (reads figures/paraview/<name>.json)
  <label>  optional text before the time in each panel title, e.g. "Restarted run, "

Examples:
  python3 scripts/ch6_compose_snapshots.py figures/sycl_snapshots.pdf g9
  python3 scripts/ch6_compose_snapshots.py figures/sycl_restart_snapshots.pdf "g9e:Continuous run, " "g9rs:Restarted run, "
Colour field, range and view window must be the same in all inputs (checked).
Colour map: matplotlib "coolwarm" = ParaView "Cool to Warm" (same diverging map).
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.family": "serif", "font.size": 9, "savefig.bbox": "tight",
                     "savefig.pad_inches": 0.02, "pdf.fonttype": 42})
WIDTH = 6.0


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out, items = sys.argv[1], sys.argv[2:]
    panels, keys = [], set()
    for it in items:
        name, _, label = it.partition(":")
        rec = json.load(open(f"figures/paraview/{name}.json"))
        keys.add((rec["field"], tuple(rec["range"]), rec["view"]))
        for q in rec["panels"]:
            panels.append((q["png"], label if rec["field"] == "none" else f"{label}$t = {q['t']:.2f}$ s"))
    if len(keys) != 1:
        sys.exit(f"colour field, range or view differ between the inputs: {keys}")
    field, rng, _ = keys.pop()
    img = plt.imread(panels[0][0])
    h_over_w = img.shape[0] / img.shape[1]
    fig, axs = plt.subplots(len(panels), 1, figsize=(WIDTH, WIDTH * h_over_w * len(panels) + 0.7),
                            squeeze=False, layout="constrained")
    for ax, (png, title) in zip(axs[:, 0], panels):
        ax.imshow(plt.imread(png))
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(title, fontsize=9, pad=3)
    if field != "none":       # the resolution figure has no colour bar
        sm = plt.cm.ScalarMappable(cmap="coolwarm", norm=plt.Normalize(*rng))
        cb = fig.colorbar(sm, ax=axs[:, 0].tolist(), orientation="horizontal", fraction=0.04, pad=0.02,
                          aspect=45)
        cb.set_label(r"Velocity magnitude $|\mathbf{v}|$ [m/s]" if field == "velocity" else "Pressure $p$ [Pa]")
    fig.savefig(out, dpi=300)
    print(f"written {out}: {len(panels)} panels, {field} {rng[0]:g} to {rng[1]:g}")


if __name__ == "__main__":
    main()
