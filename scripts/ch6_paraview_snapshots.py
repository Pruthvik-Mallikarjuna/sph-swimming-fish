"""pvpython script: pressure field and fish snapshots of one SYCL run, same settings for all.

Usage, from the repo root:
  pvpython scripts/ch6_paraview_snapshots.py <run_dir> <name> <t1> <t2> ... [options]

  <t...>     wanted times in s; the nearest written snapshot is used
  --prange=P fixed colour range -P..+P [Pa], written with "=" since pvpython rewrites arguments that
             start with a minus sign; default +-max|p| over the chosen snapshots. Use the SAME range for all figures.
  --view=    full (default), band (y from 0.05 to 0.35 m), fish or tail
  --rfish=R  fish disc radius [m], half the fish spacing (default 0.000625 for 1.25 mm; 0.00125 for 1:1 with 2.5 mm)
  --field=none      water in one light colour, no colour bar
  --field=velocity  colour by velocity magnitude, with --vmax=V as the top of the scale [m/s] (bottom 0)
"""
import glob
import json
import os
import re
import sys

from paraview.simple import (ColorBy, CreateRenderView, Delete, GetColorTransferFunction, Hide,
                             Render, SaveScreenshot, Show, XMLPolyDataReader)

# view windows [m]; "full" is the water domain (-0.05..0.80 x 0..0.40) with a small margin
WINDOWS = {"full": (-0.055, 0.805, -0.005, 0.405), "band": (-0.055, 0.805, 0.05, 0.35),
           "fish": (0.19, 0.51, 0.14, 0.26), "tail": (0.24, 0.32, 0.18, 0.22)}
FISH_RGB = [0.25, 0.25, 0.25]
WATER_RGB = [0.62, 0.78, 0.95]  # for --field=none
R_WATER, R_FISH = 0.00125, 0.000625  # half particle spacing of water (2.5 mm) and fish (1.25 mm)
MAT_RGB = [0.231, 0.435, 0.831, 1.0, 1.0, 1.0, 0.784, 0.063, 0.180]  # muscle, tissue, bone


def snapshots(run_dir):
    out = {}
    for f in glob.glob(os.path.join(run_dir, "output", "WaterBody_*.vtp")):
        m = re.search(r"WaterBody_(\d+)\.vtp$", f)
        if not m:          # e.g. WaterBody_ite_*.vtp (particle relaxation, SPHinXsim)
            continue
        key = m.group(1)
        fish = os.path.join(run_dir, "output", f"FishBody_{key}.vtp")
        if os.path.exists(fish):
            out[int(key) / 1e6] = (f, fish)
    return out


def main():
    args = sys.argv[1:]
    prange, win, field, vmax, r_fish = None, "full", "pressure", None, R_FISH
    rest = []
    for a in args:
        if a.startswith("--prange="):
            pv = abs(float(a.split("=", 1)[1]))
            prange = (-pv, pv)
        elif a.startswith("--field="):
            field = a.split("=", 1)[1]
        elif a.startswith("--vmax="):
            vmax = float(a.split("=", 1)[1])
        elif a.startswith("--rfish="):
            r_fish = float(a.split("=", 1)[1])
        elif a.startswith("--view="):
            win = a.split("=", 1)[1]
        else:
            rest.append(a)
    args = rest
    X0, X1, Y0, Y1 = WINDOWS[win]
    # Keep the view below laptop screen size: ParaView clamps larger views, which changed the crop between runs.
    # The saved image is an exact 2x magnification of this view.
    RES = [1600, int(round(1600 * (Y1 - Y0) / (X1 - X0)))]
    OUT = [2 * RES[0], 2 * RES[1]]
    run_dir, name, wanted = os.path.expanduser(args[0]), args[1], [float(t) for t in args[2:]]
    snaps = snapshots(run_dir)
    if not snaps:
        sys.exit("no WaterBody/FishBody VTP pairs in " + run_dir)
    chosen = [(t, min(snaps, key=lambda s: abs(s - t))) for t in wanted]

    if prange is None and field != "pressure":
        prange = (-1.0, 1.0)   # unused
    if prange is None:  # symmetric range over the chosen snapshots
        pmax = 0.0
        for _, ts in chosen:
            r = XMLPolyDataReader(FileName=[snaps[ts][0]])
            r.UpdatePipeline()
            lo, hi = r.PointData["Pressure"].GetRange()
            pmax = max(pmax, abs(lo), abs(hi))
            Delete(r)
        prange = (-pmax, pmax)

    os.makedirs("figures/paraview", exist_ok=True)
    view = CreateRenderView()
    view.ViewSize = RES
    view.OrientationAxesVisibility = 0
    try:
        view.UseColorPaletteForBackground = 0
    except AttributeError:
        pass
    view.Background = [1.0, 1.0, 1.0]
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2

    def set_camera():
        # Show() resets the camera to the whole data set, so the crop is set again after every Show()
        view.CameraParallelProjection = 1
        view.CameraPosition = [cx, cy, 1.0]
        view.CameraFocalPoint = [cx, cy, 0.0]
        view.CameraViewUp = [0.0, 1.0, 0.0]
        view.CameraParallelScale = (Y1 - Y0) / 2

    plut = GetColorTransferFunction("Pressure")
    plut.ApplyPreset("Cool to Warm", True)
    plut.AutomaticRescaleRangeMode = "Never"
    plut.RescaleTransferFunction(prange[0], prange[1])
    vlut = GetColorTransferFunction("Velocity")
    vlut.ApplyPreset("Cool to Warm", True)
    vlut.AutomaticRescaleRangeMode = "Never"
    vlut.VectorMode = "Magnitude"
    if field == "velocity" and vmax is None:
        sys.exit("--field=velocity needs --vmax=V")
    mlut = GetColorTransferFunction("MaterialID")
    mlut.InterpretValuesAsCategories = 1
    mlut.Annotations = ["0", "muscle", "1", "tissue", "2", "bone"]
    mlut.IndexedColors = MAT_RGB

    record = {"run": run_dir, "field": field, "velocity_max_m_s": vmax, "pressure_range_Pa": list(prange),
              "range": [0.0, vmax] if field == "velocity" else list(prange), "r_fish_m": r_fish,
              "view": win, "window_m": [X0, X1, Y0, Y1],
              "panels": []}
    for t_want, ts in chosen:
        wf, ff = snaps[ts]
        water, fish = XMLPolyDataReader(FileName=[wf]), XMLPolyDataReader(FileName=[ff])
        wd, fd = Show(water, view), Show(fish, view)
        for d, rad in ((wd, R_WATER), (fd, r_fish)):
            d.SetRepresentationType("Point Gaussian")
            d.GaussianRadius = rad
            d.ShaderPreset = "Plain circle"
        if field == "none":       # resolution figure: water in one light colour
            wd.ColorArrayName = ["POINTS", ""]
            wd.AmbientColor = WATER_RGB
            wd.DiffuseColor = WATER_RGB
        elif field == "velocity":
            ColorBy(wd, ("POINTS", "Velocity", "Magnitude"))
            wd.LookupTable = vlut
        else:
            ColorBy(wd, ("POINTS", "Pressure"))
            wd.LookupTable = plut
        fd.ColorArrayName = ["POINTS", ""]   # solid colour (ColorBy(fd, None) fails in ParaView 5.11)
        fd.AmbientColor = FISH_RGB
        fd.DiffuseColor = FISH_RGB
        # ColorBy() may rescale a colour map to the data range; force the fixed ranges again
        plut.RescaleTransferFunction(prange[0], prange[1])
        if field == "velocity":
            vlut.RescaleTransferFunction(0.0, vmax)
        if field != "none":
            wd.SetScalarBarVisibility(view, False)
        view.ViewSize = RES
        Render(view)   # the first render resets the camera to the data; the window is set after it
        set_camera()
        Render(view)
        png = f"figures/paraview/{name}_{field}_t{ts:.3f}.png"
        SaveScreenshot(png, view, ImageResolution=OUT, TransparentBackground=0)
        record["panels"].append({"t_wanted": t_want, "t": ts, "water": wf, "fish": ff, "png": png})
        print(f"{name}: wanted {t_want} s -> snapshot t = {ts:.6f} s -> {png}")
        Hide(water, view)
        Hide(fish, view)
        Delete(water)
        Delete(fish)
    with open(f"figures/paraview/{name}.json", "w") as f:
        json.dump(record, f, indent=1)
    print("colour field and range used:", field, record["range"])


if __name__ == "__main__":
    main()
