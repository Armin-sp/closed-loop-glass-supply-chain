"""Worked example: pick production sites to cover demand, minimising cost AND emissions.

    python examples/toy_site_selection.py

Ten candidate sites, each with a fixed cost, an emission level and a capacity; open a set whose total
capacity covers the demand. With integer data the exact Pareto front can be found by enumerating all
2^10 = 1024 subsets, so the example checks AUGMECON2 against that ground truth.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from augmecon2 import BiObjectiveMILP, augmecon2, non_dominated, supported_solutions  # noqa: E402

COST = np.array([40, 55, 30, 70, 25, 60, 45, 35, 80, 50], dtype=float)
EMIS = np.array([30, 15, 45, 10, 50, 20, 28, 40, 8, 22], dtype=float)
CAP = np.array([35, 40, 28, 55, 22, 45, 33, 30, 60, 38], dtype=float)
DEMAND = 120.0


def build() -> BiObjectiveMILP:
    n = len(COST)
    return BiObjectiveMILP(c1=COST, c2=EMIS, A=csr_matrix(CAP.reshape(1, -1)), lo=np.array([DEMAND]),
                           hi=np.array([np.inf]), integrality=np.ones(n), lb=np.zeros(n), ub=np.ones(n))


def brute_force_front():
    pts = {}
    for mask in itertools.product((0, 1), repeat=len(COST)):
        m = np.array(mask)
        if CAP @ m >= DEMAND:
            z = (float(COST @ m), float(EMIS @ m))
            pts[z] = mask
    allp = list(pts)
    return sorted(p for p in allp if not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in allp))


def main():
    model = build()
    exact = brute_force_front()
    emis_range = int(max(p[1] for p in exact) - min(p[1] for p in exact))

    sols, payoff = augmecon2(model, q=emis_range + 1)          # grid step of 1 emission unit: exact for integer data
    found = sorted((round(s["z1"]), round(s["z2"])) for s in sols)
    print(f"ideal/nadir  Z1: {payoff[0]:.0f} / {payoff[1]:.0f}   Z2: {payoff[2]:.0f} / {payoff[3]:.0f}")
    print(f"exhaustive enumeration: {len(exact)} Pareto points")
    print(f"AUGMECON2 (q={emis_range + 1}):      {len(found)} Pareto points, {model.n_solves} MILP solves")
    print("identical to enumeration:", found == [(int(a), int(b)) for a, b in exact])

    model2 = build()
    coarse, _ = augmecon2(model2, q=5)
    print(f"\ncoarse grid (q=5): {len(coarse)} points, all Pareto-optimal: "
          f"{all(((round(s['z1']), round(s['z2'])) in set(found)) for s in coarse)}")
    sup = supported_solutions(sols)
    print(f"supported (convex-hull) points: {len(sup)} of {len(sols)}")
    return found == [(int(a), int(b)) for a, b in exact]


if __name__ == "__main__":
    main()
