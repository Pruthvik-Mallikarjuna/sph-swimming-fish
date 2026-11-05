# Computational domain of the fish case, two panels: SYCL and SPHinXsim. Run from the repo root.
# Water x in [-0.05, 0.8] m, y in [0, 0.4] m; tail tip at (0.24, 0.2).
# SPHinXsim buffers are 4 dp = 0.01 m deep, inside the water.
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.linewidth": 0.8, "hatch.linewidth": 0.5})
L, H, xc, yc = 0.2, 0.03, 0.24, 0.2
a = [1.22, 3.19, -15.73, 21.87, -10.55]
s = np.linspace(0, L, 400); yf = H*sum(a[n]*(s/L)**(n+1) for n in range(5))
blue, red = "#3B6FD4", "#C8102E"
kw = dict(fontsize=8, ha="center")
line = dict(arrowstyle="-", lw=0.5)


def draw_fish(ax):
    xs = xc + s
    ax.fill_between(xs, yc - yf, yc + yf, color="white", lw=0)
    ax.fill_between(xs, yc - yf, yc + yf, where=(s <= L - 0.03), color=blue, lw=0, alpha=0.9)
    ax.fill_between(xs, yc - np.maximum(yf - 0.004, 0.0015), yc + np.maximum(yf - 0.004, 0.0015),
                    where=(s <= L - 0.03), color="white", lw=0)
    ax.fill_between(xs, yc - np.minimum(yf, 0.0015), yc + np.minimum(yf, 0.0015), color=red, lw=0)
    e = s >= L - 0.03
    ax.fill_between(xs[e], yc - yf[e], yc + yf[e], color=red, lw=0)
    ax.plot(xs, yc + yf, "k", lw=0.5); ax.plot(xs, yc - yf, "k", lw=0.5)
    ax.text(0.34, 0.245, "fish", **kw)


def finish(ax, label):
    ax.set_aspect("equal"); ax.set_xlim(-0.08, 0.84); ax.set_ylim(-0.12, 0.52)
    ax.set_xticks([-0.05, 0.24, 0.44, 0.8]); ax.set_yticks([0, 0.2, 0.4])
    ax.set_ylabel("$y$ [m]")
    ax.text(-0.075, 0.49, label, fontsize=9, ha="left", va="center")


fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6.0, 5.6), sharex=True)

ax1.add_patch(Rectangle((-0.05, 0), 0.85, 0.4, fc="#EAF1F8", ec="black", lw=0.8, ls=(0, (4, 2))))
ax1.add_patch(Rectangle((-0.05, 0), 0.05, 0.4, fc="none", ec="0.35", lw=0.6, hatch="////"))
ax1.add_patch(Rectangle((-0.05, 0), 0.01, 0.4, fc="0.55", ec="0.35", lw=0.6))
ax1.add_patch(Rectangle((0.80, -0.1), 0.01, 0.6, fc="0.8", ec="0.35", lw=0.6))
draw_fish(ax1)
ax1.annotate("inflow buffer\n(velocity held at $U_\\infty = 0$)", xy=(-0.025, 0.33), xytext=(0.13, 0.33),
             arrowprops=line, fontsize=8, va="center")
ax1.annotate("emitter", xy=(-0.045, 0.06), xytext=(0.06, 0.06), arrowprops=line, fontsize=8, va="center")
ax1.annotate("disposer", xy=(0.805, 0.45), xytext=(0.66, 0.45), arrowprops=line, fontsize=8, va="center")
ax1.text(0.375, 0.415, "open free-stream edges (dashed)", **kw)
finish(ax1, "(a)")

ax2.add_patch(Rectangle((-0.05, 0), 0.85, 0.4, fc="#EAF1F8", ec="black", lw=0.8, ls=(0, (4, 2))))
for (x0, y0, w, h) in [(-0.05, 0.0, 0.01, 0.4), (0.79, 0.0, 0.01, 0.4),
                       (-0.04, 0.0, 0.83, 0.01), (-0.04, 0.39, 0.83, 0.01)]:
    ax2.add_patch(Rectangle((x0, y0), w, h, fc="0.55", ec="0.35", lw=0.6))
draw_fish(ax2)
ax2.annotate("left buffer", xy=(-0.045, 0.30), xytext=(0.06, 0.30), arrowprops=line, fontsize=8, va="center")
ax2.annotate("right buffer", xy=(0.795, 0.30), xytext=(0.60, 0.30), arrowprops=line, fontsize=8, va="center")
ax2.annotate("top buffer", xy=(0.55, 0.395), xytext=(0.55, 0.46), arrowprops=line, **kw)
ax2.annotate("bottom buffer", xy=(0.55, 0.005), xytext=(0.55, -0.07), arrowprops=line, **kw)
ax2.text(0.22, 0.46, "bidirectional buffers, $p = 0$", **kw)
finish(ax2, "(b)")
ax2.set_xlabel("$x$ [m]")

fig.tight_layout(); fig.savefig("figures/domain.pdf", bbox_inches="tight")
