# Wendland C2 kernel in 2D as implemented in SPHinXsys
# (src/shared/kernels/kernel_wendland_c2.cpp): W = 7/(4 pi h^2) (1-q/2)^4 (1+2q), q = r/h, support 2h
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.linewidth": 0.8})
q = np.linspace(0, 2.2, 400)
inside = q <= 2.0
Wh2 = np.where(inside, 7/(4*np.pi)*(1-q/2)**4*(1+2*q), 0.0)          # h^2 W
dWh3 = np.where(inside, 7/(4*np.pi)*0.625*(q-2)**3*q, 0.0)            # h^3 dW/dr
fig, ax = plt.subplots(figsize=(4.6, 3.0))
ax.plot(q, Wh2, color="#0065BD", lw=1.6, label=r"$h^2\,W$")
ax.plot(q, dWh3, color="#E37222", lw=1.6, ls="--", label=r"$h^3\,\partial W/\partial r$")
ax.axhline(0, color="0.6", lw=0.6); ax.axvline(2, color="0.6", lw=0.6, ls=":")
ax.set_xlabel(r"$q = r/h$ [-]"); ax.set_ylabel("normalised value [-]")
ax.set_xlim(0, 2.2); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig("figures/wendland_kernel.pdf")
print("max h^2W", Wh2.max(), "min h^3dW", dWh3.min())
