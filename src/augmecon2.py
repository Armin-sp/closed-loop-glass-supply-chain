"""AUGMECON2 for bi-objective mixed-integer linear programs (Mavrotas and Florios, 2013).

A generic, model-independent implementation. It solves

    min  (Z1, Z2) = (c1.x, c2.x)   s.t.  lo <= A x <= hi,  lb <= x <= ub,  some x integer

exactly, with HiGHS (scipy.optimize.milp, MIP gap 0), by

1. building a lexicographic payoff table (ideal and nadir point),
2. turning Z2 into an augmented epsilon-constraint  Z2 + s2 = eps,  0 <= s2 <= r2,
3. minimising  Z1 - delta * (r1 / r2) * s2  on a grid of q epsilon values, and
4. skipping grid points that are already covered (the "bypass": floor(s2 / step)).

The objective is deliberately left unnormalised (Z1 is not divided by its range r1): dividing
shrank the cost coefficients and let a commercial solver stop slightly short of the optimum.

Only this generic engine is published. The full supply-chain model that uses it (data and constraint builder)
is not part of the public repository.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix, hstack, vstack


@dataclass
class BiObjectiveMILP:
    c1: np.ndarray
    c2: np.ndarray
    A: csr_matrix
    lo: np.ndarray
    hi: np.ndarray
    integrality: np.ndarray            # 1 = integer, 0 = continuous
    lb: np.ndarray
    ub: np.ndarray
    n_solves: int = field(default=0, init=False)

    def solve(self, cost, extra_rows=(), slack=None):
        """Minimise `cost` over the model plus optional extra rows.

        extra_rows: iterable of (coefficient vector over the model variables, lo, hi, slack coefficient).
        slack:      None, or (lb, ub, cost) of one extra continuous column that only the extra rows use.
        Returns a dict with x, z1, z2 and the slack value, or None if infeasible.
        """
        n = len(self.c1)
        A, lo, hi = self.A, list(self.lo), list(self.hi)
        cost = np.asarray(cost, dtype=float)
        lb, ub, integ = list(self.lb), list(self.ub), list(self.integrality)
        has_slack = slack is not None
        if has_slack:
            A = hstack([A, csr_matrix((A.shape[0], 1))]).tocsr()
            lb.append(slack[0]); ub.append(slack[1]); integ.append(0)
            cost = np.append(cost, slack[2])
        if extra_rows:
            coef = np.vstack([np.asarray(r[0], dtype=float) for r in extra_rows])
            if has_slack:
                coef = np.hstack([coef, np.array([[r[3]] for r in extra_rows], dtype=float)])
            A = vstack([A, csr_matrix(coef)]).tocsr()
            lo += [r[1] for r in extra_rows]
            hi += [r[2] for r in extra_rows]
        self.n_solves += 1
        res = milp(c=cost, constraints=LinearConstraint(A, np.array(lo), np.array(hi)),
                   integrality=np.array(integ), bounds=Bounds(np.array(lb), np.array(ub)),
                   options={"mip_rel_gap": 0.0, "presolve": True})
        if res.status != 0 or res.x is None:
            return None
        x = res.x[:n]
        return {"x": x, "z1": float(self.c1 @ x), "z2": float(self.c2 @ x),
                "slack": float(res.x[n]) if has_slack else None}


def payoff_table(model: BiObjectiveMILP, lex_tol: float = 1e-5):
    """Lexicographic payoff table: (Z1 ideal, Z1 nadir, Z2 ideal, Z2 nadir)."""
    a = model.solve(model.c1); z1_ideal = a["z1"]
    b = model.solve(model.c2, extra_rows=[(model.c1, -np.inf, z1_ideal + lex_tol, 0.0)]); z2_nadir = b["z2"]
    c = model.solve(model.c2); z2_ideal = c["z2"]
    d = model.solve(model.c1, extra_rows=[(model.c2, -np.inf, z2_ideal + lex_tol, 0.0)]); z1_nadir = d["z1"]
    return z1_ideal, z1_nadir, z2_ideal, z2_nadir


def dedupe(solutions, tol: float = 1e-3):
    unique = []
    for s in solutions:
        if not any(abs(s["z1"] - u["z1"]) < tol and abs(s["z2"] - u["z2"]) < tol for u in unique):
            unique.append(s)
    return unique


def augmecon2(model: BiObjectiveMILP, q: int = 10, delta: float = 1e-3, bypass: bool = True,
              lex_tol: float = 1e-5):
    """Return (solutions sorted by increasing Z2, payoff table)."""
    z1s, z1n, z2s, z2n = payoff_table(model, lex_tol)
    r1, r2 = z1n - z1s, z2n - z2s
    if r2 <= 0 or r1 <= 0:                    # objectives do not conflict: one solution is enough
        return [model.solve(model.c1)], (z1s, z1n, z2s, z2n)
    step = r2 / (q - 1)
    found, i = [], 0
    while i < q:
        eps = z2n + 1e-3 - i * step
        r = None
        for tol in (0.0, 1e-3, 1e-2, 1e-1, 1.0):          # retry tolerances (first grid point can be borderline)
            row = (model.c2, eps + tol, eps + tol, 1.0)      # Z2 + s2 = eps
            r = model.solve(model.c1, extra_rows=[row], slack=(0.0, r2 + tol, -delta * r1 / r2))
            if r is not None:
                break
        if r is None:
            i += 1
            continue
        r["eps"] = eps
        found.append(r)
        i += (int(math.floor((r["slack"] + 1e-6) / step)) if bypass else 0) + 1
    return sorted(dedupe(found), key=lambda s: s["z2"]), (z1s, z1n, z2s, z2n)


def non_dominated(solutions, tol: float = 1e-6):
    """Keep only solutions that no other solution dominates."""
    keep = []
    for a in solutions:
        dominated = any(b is not a and b["z1"] <= a["z1"] + tol and b["z2"] <= a["z2"] + tol and
                        (b["z1"] < a["z1"] - tol or b["z2"] < a["z2"] - tol) for b in solutions)
        if not dominated:
            keep.append(a)
    return keep


def supported_solutions(solutions):
    """Indices (into `solutions`) of the supported solutions: the vertices of the lower convex hull.

    Only these can be found by minimising a weighted sum w1*Z1 + w2*Z2. The other Pareto points
    are 'non-supported' and need an epsilon-constraint method.
    """
    pts = sorted(((s["z1"], s["z2"], i) for i, s in enumerate(solutions)))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    hull = []
    for p in pts:
        while len(hull) >= 2 and cross(hull[-2], hull[-1], p) <= 0:
            hull.pop()
        hull.append(p)
    return [p[2] for p in hull]
