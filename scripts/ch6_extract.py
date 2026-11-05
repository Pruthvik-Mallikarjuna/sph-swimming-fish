"""Extract the Chapter 6 quantities from one or more SYCL fish run folders.

Usage (from the thesis repo root):  python3 scripts/ch6_extract.py ~/thesis_runs/R1_g1 [more run folders]

For each run folder it writes <run>/summary/:
  energy.csv          t [s], E [J/m]   (WaterBody_TotalMechanicalEnergy.dat; gravity is zero, so this is
                                        the kinetic energy of the water per unit depth; every 100 steps)
  counts.csv          t [s], water particles, fish particles      (NumberOfPoints of each VTP, every 0.01 s)
  fish_centroid.csv   t [s], x_c [m], y_c [m]  (mean of the fish particle positions; equal particle
                                                volumes on the lattice, so this is the area centroid)
  restart_files.csv   step, t, particles per body, max |v| of the water   (from restart/Restart_*.xml)
  summary.json        wall-clock lines, last step/time, first/last counts, centroid displacement
Only the standard library and numpy are used. Values are copied, never rounded.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

def read_energy(path):
    rows = []
    for line in path.read_text().splitlines():
        tok = line.split()
        if len(tok) >= 2:
            try:
                rows.append((float(tok[0]), float(tok[1])))
            except ValueError:
                pass  # header
    return rows


def vtp_header(path, want_positions):
    """Return (time, number_of_points, positions or None) of a SPHinXsys ASCII VTP file."""
    t, n, pos = None, None, None
    with path.open() as f:
        lines = iter(f)
        for line in lines:
            if 'Name="TimeValue"' in line:
                t = float(next(lines).strip())
            elif "NumberOfPoints=" in line:
                n = int(re.search(r'NumberOfPoints="(\d+)"', line).group(1))
                if not want_positions:
                    break
            elif want_positions and 'Name="Position"' in line:
                vals = np.array(next(lines).split(), dtype=float)
                pos = vals.reshape(-1, 3)[:, :2]
                break
    return t, n, pos


def read_restart_xml(path):
    """Particle number per body and max |Velocity| of the water from a restart XML file."""
    out = {"file": path.name}
    m = re.search(r"Restart_(\d+)\.xml", path.name)
    out["step"] = int(m.group(1)) if m else None
    body = None
    with path.open() as f:
        for line in f:
            if "restart_time=" in line:
                out["t"] = float(re.search(r'restart_time="([^"]+)"', line).group(1))
            mb = re.search(r'<body name="([^"]+)" particle_number="(\d+)"', line)
            if mb:
                body = mb.group(1)
                out[f"n_{body}"] = int(mb.group(2))
            if body == "WaterBody" and line.lstrip().startswith("<Velocity>"):
                txt = line.split("<Velocity>")[1].split("</Velocity>")[0]
                v = np.array([[float(c) for c in item.split(",")] for item in txt.split(";")])
                speed = np.sqrt((v ** 2).sum(axis=1))
                out["max_speed_water"] = float(speed.max())
    return out


def parse_console(path):
    s = path.read_text(errors="replace")
    res = {}
    m = re.search(r"Total wall time:\s*(\S+) seconds", s)
    res["total_wall_time_s"] = float(m.group(1)) if m else None
    m = re.search(r"Acoustic step time:\s*(\S+) seconds", s)
    res["acoustic_step_time_s"] = float(m.group(1)) if m else None
    steps = re.findall(r"N=(\d+)\s+Time=(\S+)\s+Dt=(\S+)\s+Dt/dt=(\d+)\s+dt/dt_s=(\d+)", s)
    if steps:
        arr = np.array(steps, dtype=float)
        res["last_N"] = int(arr[-1, 0])
        res["last_time_printed"] = arr[-1, 1]
        res["Dt_min_max"] = [arr[:, 2].min(), arr[:, 2].max()]
        res["Dt_over_dt_min_max"] = [int(arr[:, 3].min()), int(arr[:, 3].max())]
        res["dt_over_dts_min_max"] = [int(arr[:, 4].min()), int(arr[:, 4].max())]
    res["restart_read_line"] = bool(re.search(r"restart", s, re.I))
    return res


def write_csv(path, header, rows):
    with path.open("w") as f:
        f.write(",".join(header) + "\n")
        for r in rows:
            f.write(",".join(repr(x) if isinstance(x, float) else str(x) for x in r) + "\n")


def extract(run):
    run = Path(run).expanduser()
    meta = run / "meta.txt"
    if meta.exists() and "water VTP pruned" in meta.read_text() and (run / "summary/summary.json").exists():
        print(f"{run.name}: already extracted before the water VTP files were pruned; kept as is")
        return
    out = run / "summary"
    out.mkdir(exist_ok=True)
    summ = {"run": run.name}
    summ.update(parse_console(run / "console.txt"))

    e = read_energy(run / "output" / "WaterBody_TotalMechanicalEnergy.dat")
    write_csv(out / "energy.csv", ["t_s", "E_J_per_m"], e)
    summ["energy_rows"] = len(e)

    water, skipped = {}, []
    for p in sorted((run / "output").glob("WaterBody_*.vtp")):
        if "_ite_" in p.name:          # particle relaxation output before the run (SPHinXsim)
            continue
        t, n, _ = vtp_header(p, False)
        if t is None:
            skipped.append(p.name)
            continue
        water[round(t, 9)] = n
    fish, cent = {}, []
    for p in sorted((run / "output").glob("FishBody_*.vtp")):
        if "_ite_" in p.name:
            continue
        t, n, pos = vtp_header(p, True)
        if t is None or pos is None:
            skipped.append(p.name)
            continue
        fish[round(t, 9)] = n
        cent.append((t, float(pos[:, 0].mean()), float(pos[:, 1].mean())))
    cent.sort()
    times = sorted(set(water) | set(fish))
    write_csv(out / "counts.csv", ["t_s", "n_water", "n_fish"],
              [(t, water.get(t, ""), fish.get(t, "")) for t in times])
    write_csv(out / "fish_centroid.csv", ["t_s", "xc_m", "yc_m"], cent)

    if times:
        wt = [t for t in times if t in water]
        nw = [water[t] for t in wt]
        summ["t_first_last"] = [wt[0], wt[-1]]
        summ["n_water_first_last"] = [nw[0], nw[-1]]
        summ["n_water_max_increase_between_outputs"] = int(max(np.diff(nw), default=0))
        summ["n_fish_first_last"] = [fish[min(fish)], fish[max(fish)]]
    if cent:
        summ["centroid_first"] = cent[0][1:]
        summ["centroid_last"] = cent[-1][1:]
        summ["centroid_dx_dy_m"] = [cent[-1][1] - cent[0][1], cent[-1][2] - cent[0][2]]

    if skipped:
        summ["vtp_without_time"] = skipped
        print(f"{run.name}: WARNING {len(skipped)} VTP files without TimeValue skipped, e.g. {skipped[:3]}")

    rs = [read_restart_xml(p) for p in sorted((run / "restart").glob("Restart_*.xml"))]
    if rs:
        keys = sorted({k for r in rs for k in r})
        write_csv(out / "restart_files.csv", keys, [[r.get(k, "") for k in keys] for r in rs])
    summ["restart_files"] = rs

    meta = run / "meta.txt"
    if meta.exists():
        for line in meta.read_text().splitlines():
            if ":" in line and not line.startswith("---"):
                k, v = line.split(":", 1)
                if k in ("mode", "restart_step", "restart_source", "binary_sha256", "process_wall_s",
                         "max_threads_sampled", "on_gpu_any_sample", "exit_code", "ac_online",
                         "power_profile", "sphinxsys_head"):
                    summ["meta_" + k] = v.strip()
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(f"{run.name}: wall {summ.get('total_wall_time_s')} s, last N {summ.get('last_N')}, "
          f"water {summ.get('n_water_first_last')}, fish {summ.get('n_fish_first_last')}, "
          f"centroid dx {summ.get('centroid_dx_dy_m', ['-'])[0]}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for r in sys.argv[1:]:
        extract(r)
