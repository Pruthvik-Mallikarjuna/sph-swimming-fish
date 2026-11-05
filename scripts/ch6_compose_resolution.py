#!/usr/bin/env python3
"""Compose the t = 0 resolution figure from ParaView PNGs with DIFFERENT view windows
(ch6_compose_snapshots.py requires one common view, so it refuses this case).

Layout: first panel (whole fish) at full width, the remaining panels side by side below it.
No colour bar (the snapshots use --field=none). The label of each panel is printed as its title.

Run from the thesis repo root:
  python3 scripts/ch6_compose_resolution.py figures/res_1to2.pdf \
      "res12full:SYCL, whole fish" "res12tail:SYCL, close-up of the tail" \
      "res12simtail:SPHinXsim, close-up of the tail"
  python3 scripts/ch6_compose_resolution.py figures/res_1to1.pdf \
      "res11full:Whole fish" "res11tail:Close-up of the tail"

<name> is the prefix given to ch6_paraview_snapshots.py; the PNG is read from figures/paraview/<name>.json.
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.family": "serif", "font.size": 9, "savefig.bbox": "tight",
                     "savefig.pad_inches": 0.02, "pdf.fonttype": 42})
WIDTH = 6.0
GAP = 0.25  # in, vertical space for each title


def png_of(name):
    with open(f"figures/paraview/{name}.json") as f:
        rec = json.load(f)
    return rec["panels"][0]["png"]


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out, specs = sys.argv[1], sys.argv[2:]
    items = []
    for sp in specs:
        name, _, label = sp.partition(":")
        items.append((png_of(name), label))
    imgs = [plt.imread(p) for p, _ in items]
    top, rest = imgs[0], imgs[1:]
    h_top = WIDTH * top.shape[0] / top.shape[1]
    w_small = WIDTH / max(len(rest), 1) - (0.1 if len(rest) > 1 else 0.0)
    h_small = max((w_small * im.shape[0] / im.shape[1] for im in rest), default=0.0)
    H = h_top + GAP + (h_small + GAP if rest else 0.0)
    fig = plt.figure(figsize=(WIDTH, H))
    ax = fig.add_axes([0, (H - GAP - h_top) / H, 1, h_top / H])
    ax.imshow(top)
    ax.set_title(items[0][1], fontsize=9, pad=3)
    ax.axis("off")
    for k, im in enumerate(rest):
        x0 = k * (w_small + (0.2 if len(rest) > 1 else 0.0))
        ax = fig.add_axes([x0 / WIDTH, 0, w_small / WIDTH, h_small / H])
        ax.imshow(im)
        ax.set_title(items[k + 1][1], fontsize=9, pad=3)
        ax.axis("off")
    fig.savefig(out, dpi=300)
    print(f"written {out}: {len(items)} panels: " + ", ".join(p for p, _ in items))


if __name__ == "__main__":
    main()
