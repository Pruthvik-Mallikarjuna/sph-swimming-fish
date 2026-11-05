# Fish body geometry and material regions, from 2d_fish_and_bones.h and 2d_flow_stream_around_fish.h.
# Head at x_c + L (bone block), tail tip at x_c; checked 686/686 particles vs SPHinXsim t=0 output.
# Muscle (id 0) blue, tissue (id 1) white, bone (id 2) red, as the ParaView MaterialID in the report.
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.linewidth": 0.8})
L, H, delta, lb, tb = 0.2, 0.03, 0.004, 0.03, 0.003
a = [1.22, 3.19, -15.73, 21.87, -10.55]
def y_poly(s, h):  # half-thickness, s = distance from the tip at x_c
    return h*sum(a[n]*(s/L)**(n+1) for n in range(5))
s = np.linspace(0, L, 4001)
yf = np.maximum(y_poly(s, H), 0.0)
inner = np.maximum(yf - delta, tb/2)       # muscle inner edge: outline minus 4 mm, not inside the bone strip
blue, red, edge = "#3B6FD4", "#C8102E", "black"
mm = 1e3
fig, ax = plt.subplots(figsize=(6.0, 1.55))
ax.fill_between(s*mm, -yf*mm, yf*mm, color="white", lw=0)                      # tissue
m = (s <= L-lb) & (inner < yf)
ax.fill_between(s*mm, inner*mm, yf*mm, where=m, color=blue, lw=0)             # muscle, upper
ax.fill_between(s*mm, -yf*mm, -inner*mm, where=m, color=blue, lw=0)           # muscle, lower
strip = np.minimum(yf, tb/2)
ax.fill_between(s*mm, -strip*mm, strip*mm, color=red, lw=0)                   # bone strip
e = s >= L-lb
ax.fill_between(s[e]*mm, -yf[e]*mm, yf[e]*mm, color=red, lw=0)                # bone end
ax.plot(s*mm, yf*mm, color=edge, lw=0.7); ax.plot(s*mm, -yf*mm, color=edge, lw=0.7)
ax.text(-2, 0, "tail", ha="right", va="center", fontsize=8)
ax.text(202, 0, "head", ha="left", va="center", fontsize=8)
ax.set_aspect("equal")
ax.set_xlim(-14, 216); ax.set_ylim(-17, 17)
ax.set_xlabel(r"$x - x_{\mathrm{c}}$ [mm]"); ax.set_ylabel(r"$y - y_{\mathrm{c}}$ [mm]")
ax.legend(handles=[Patch(fc=blue, label="muscle (id 0)"),
                   Patch(fc="white", ec=edge, lw=0.5, label="tissue (id 1)"),
                   Patch(fc=red, label="bone (id 2)")],
          loc="upper center", bbox_to_anchor=(0.5, 1.42), ncol=3, frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig("figures/fish_geometry.pdf", bbox_inches="tight")
print("max half-thickness %.5f m at s/L = %.3f" % (yf.max(), s[yf.argmax()]/L))
