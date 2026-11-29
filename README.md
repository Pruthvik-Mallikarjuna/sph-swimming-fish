# SPH Swimming Fish

**[Read the project report (PDF)](https://github.com/Pruthvik-Mallikarjuna/sph-swimming-fish/releases/latest/download/SPH_Swimming_Fish_Report.pdf)**

<p align="center">
  <img src="figures/fish_closeup.jpg" width="640" alt="Velocity magnitude of the water around the swimming fish at t = 0.75 s, SYCL version (top) and SPHinXsim version (bottom)">
  <br>
  <sub>Velocity magnitude of the water around the fish at t = 0.75 s. Top: SYCL version (GPU). Bottom: SPHinXsim version.<br>
One selected run of each version, same colour scale. Detail of Figures 6.11 and 6.13 of the report.<br>
Faster flow forms at the tail, where the active strain is strongest.</sub>
</p>

Fluid–structure interaction of a fish swimming by active muscle strain in still water, simulated in 2D with smoothed particle hydrodynamics (SPH). Weakly compressible Riemann SPH for the water, total-Lagrangian SPH for the elastic fish (muscle, tissue and bone regions).

The same case exists in three versions:

- **CPU version** in [SPHinXsys](https://github.com/Xiangyu-Hu/SPHinXsys) (C++ library): [case folder](https://github.com/Xiangyu-Hu/SPHinXsys/tree/master/tests/2d_examples/test_2d_flow_stream_around_fish).
- **SYCL version** in [SPHinXsys](https://github.com/Xiangyu-Hu/SPHinXsys/tree/master/tests/tests_sycl/2d_examples/test_2d_flow_stream_around_fish_sycl): one executable that runs on a GPU or on the CPU device.
- **SPHinXsim version** ([SPHinXsim](https://github.com/Xiangyu-Hu/SPHinXsim) with [SPHinXsim-Projects](https://github.com/sphinxsys-team/SPHinXsim-Projects)): configured through JSON.

This repository holds the report on this work (*Fluid–Structure Interaction of a Swimming Fish: SPH Simulation in SPHinXsys and SPHinXsim*, Technical University of Munich, 2026, supervisor Xiangyu Hu), with its scripts and result tables.

## What was done

**CPU version (SPHinXsys)**
- Regression test and restart for the existing fish case, which was written by Yaru Ren and Xiangyu Hu ([#1059](https://github.com/Xiangyu-Hu/SPHinXsys/pull/1059)).

**SYCL version (SPHinXsys)**
- The fish case in SYCL, running on GPU and CPU device ([#1081](https://github.com/Xiangyu-Hu/SPHinXsys/pull/1081)).
- Restart of the SYCL version ([#1084](https://github.com/Xiangyu-Hu/SPHinXsys/pull/1084)), including the checkpointed variables and the initial average compression ([#1126](https://github.com/Xiangyu-Hu/SPHinXsys/pull/1126)).
- Numerical damping for the composite fish body ([#1128](https://github.com/Xiangyu-Hu/SPHinXsys/pull/1128)).

**SPHinXsim version**
- The fish case: composite material, active strain model and body regions ([#97](https://github.com/Xiangyu-Hu/SPHinXsim/pull/97), [#174](https://github.com/Xiangyu-Hu/SPHinXsim/pull/174)).
- Refactor of the fluid builder ([#152](https://github.com/Xiangyu-Hu/SPHinXsim/pull/152)) and restart of the fluid ([#176](https://github.com/Xiangyu-Hu/SPHinXsim/pull/176)).
- Open boundaries in the fish project ([SPHinXsim-Projects #3](https://github.com/sphinxsys-team/SPHinXsim-Projects/pull/3)) and damping ([#7](https://github.com/sphinxsys-team/SPHinXsim-Projects/pull/7)).
- Per-body resolution for fish and water ([#205](https://github.com/Xiangyu-Hu/SPHinXsim/pull/205)).

## Main findings

- The SYCL version gives the same results on GPU and CPU device within the run-to-run spread. The GPU run is about 6.6 times faster.
- Restart reproduces the continuous run exactly on one processor core, in both SPHinXsys and SPHinXsim. In parallel runs a restarted run behaves like one more repetition of the case.
- Run-to-run scatter is a property of the case, caused by the order of parallel summation. Means over several runs, not single runs, should be compared.
- The SPHinXsim version at 1:2 fish-to-water resolution behaves like the SYCL version within the spread. At 1:1 it is inconsistent and is reported as a small experiment only.

## Repository contents

| Path | Content |
|---|---|
| `main.tex`, `cover.tex`, `AERlatex.cls` | Report entry point, cover and document class |
| `source/` | Chapters, abstract, appendices, bibliography |
| `figures/` | Figures used in the report |
| `results/` | Result tables and logs generated from the runs |
| `scripts/` | Scripts for run extraction, tables, figures and snapshots |

The simulation code lives in the repositories linked above. Raw run data is not included.

## Build the report

```bash
latexmk -pdf main.tex
```

Requires a current TeX Live and `biber`.

## Versions used

SYCL version: SPHinXsys commit `1612330e4`. SPHinXsim version: SPHinXsim-Projects commit `3f08ed3b` (1:2) and `5d076723` (1:1).

## Licence

Report text and figures © 2026 Pruthvik Arasikere Mallikarjuna. `AERlatex.cls` is distributed under its own licence (LPPL).
