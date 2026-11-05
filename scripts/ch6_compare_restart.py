"""Compare two restart XML files of the SYCL fish case particle by particle (matched by OriginalID).

Usage:  python3 scripts/ch6_compare_restart.py A.xml B.xml [--out result.txt]

Typical use (R3b, same step written by two runs):
  continuous run 1 vs continuous run 2   -> are single-thread runs identical?
  continuous run 1 vs restarted run      -> how far does the restarted run move away?
For each body: particle numbers, OriginalIDs present in only one file, and for each saved variable
the largest absolute difference and the largest absolute value in A (so the relative size is visible).
"Byte-identical" is also reported (exact equality of the whole files).
"""
import filecmp
import re
import sys
from pathlib import Path

import numpy as np


def load(path):
    bodies, body = {}, None
    with open(path) as f:
        for line in f:
            mb = re.search(r'<body name="([^"]+)" particle_number="(\d+)"', line)
            if mb:
                body = mb.group(1)
                bodies[body] = {"n": int(mb.group(2)), "vars": {}}
                continue
            mv = re.match(r"\s*<(\w+)>(.*)</\1>\s*$", line)
            if body and mv:
                name, txt = mv.group(1), mv.group(2)
                try:
                    items = [[float(c) for c in it.split(",")] for it in txt.split(";")]
                    bodies[body]["vars"][name] = np.array(items)
                except ValueError:          # empty or non-numeric entry (e.g. ParticleGroups)
                    pass
    return bodies


def compare(a_path, b_path):
    lines = [f"A: {a_path}", f"B: {b_path}",
             f"byte-identical: {filecmp.cmp(a_path, b_path, shallow=False)}"]
    A, B = load(a_path), load(b_path)
    for body in A:
        if body not in B:
            lines.append(f"[{body}] missing in B")
            continue
        a, b = A[body], B[body]
        lines.append(f"[{body}] particles A {a['n']}  B {b['n']}")
        ida = a["vars"]["OriginalID"][:, 0].astype(np.int64)
        idb = b["vars"]["OriginalID"][:, 0].astype(np.int64)
        common, ia, ib = np.intersect1d(ida, idb, return_indices=True)
        lines.append(f"  OriginalIDs only in A: {len(ida) - len(common)}, only in B: {len(idb) - len(common)}, "
                     f"duplicated IDs A/B: {len(ida) - len(np.unique(ida))}/{len(idb) - len(np.unique(idb))}")
        lines.append(f"  {'variable':<36}{'max|A-B|':>14}{'max|A|':>14}{'ratio':>12}")
        for name, va in a["vars"].items():
            if name == "OriginalID" or name not in b["vars"]:
                continue
            vb = b["vars"][name]
            d = np.abs(va[ia] - vb[ib]).max() if len(common) else float("nan")
            ref = np.abs(va[ia]).max() if len(common) else float("nan")
            ratio = d / ref if ref > 0 else float("nan")
            lines.append(f"  {name:<36}{d:>14.6e}{ref:>14.6e}{ratio:>12.3e}")
    return "\n".join(lines)


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    text = compare(args[0], args[1])
    print(text)
    if "--out" in args:
        Path(args[args.index("--out") + 1]).write_text(text + "\n")
