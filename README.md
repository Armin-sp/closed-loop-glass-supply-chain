# Closed-loop glass supply chain: bi-objective network design with AUGMECON2

> **Status:** the extended journal version of this work is **currently under review**. The conference version is cited below.

Exact bi-objective optimisation (cost vs CO₂) of a multi-period **closed-loop glass supply chain**: where to open suppliers,
producers, warehouses, distribution centres, retailers and the reverse-logistics facilities (collection, recycling,
remanufacturing, disposal, redistributor), and how material flows through them over four periods.
A mixed-integer linear program with **21 location binaries, 336 continuous variables and 222 constraints**, solved exactly
with the **AUGMECON2** ε-constraint method.

![Pareto frontier](results/pareto_frontier.png)

## Problem in short
- Forward chain with a **dual distribution channel** (producer → warehouse → retailer and producer → distribution centre → retailer).
- Reverse chain: customer returns → collection/inspection → recycling, remanufacturing or disposal (fixed split shares);
  recovered material goes back to suppliers or producers, directly or through a **redistributor**.
- Objectives: **Z1 total cost** and **Z2 total CO₂**. Shortage is allowed at a penalty but is never used at the optimum.
- Full mathematical formulation: [docs/model_formulation.md](docs/model_formulation.md).

## Method
AUGMECON2 (Mavrotas and Florios, 2013): lexicographic payoff table, augmented ε-constraint on Z2, 10 grid points, bypass of
redundant grid points, MIP gap 0. Because every Pareto point is solved to proven optimality, the front is exact on the grid
(the weighted-sum method could only find the supported points).

The results reported in the paper were computed with **IBM CPLEX** (Python API). To make the work reproducible without a commercial licence, the code in this
repository uses the open-source solver **HiGHS** (`scipy.optimize.milp`) as a cross-check; it reproduces all eight designs and their emission values exactly
(see [results/cplex_vs_highs.csv](results/cplex_vs_highs.csv)).

## Results: 8 Pareto-optimal designs (CPLEX, as reported in the paper)
Ideal point (643,878.04; 2,418,458.71), nadir point (863,733.04; 3,035,085.42). Solution 1 has the lowest emissions, solution 8 the lowest cost.

| Sol | Z1 cost (CPLEX, paper) | Z2 CO₂ (CPLEX, paper) | Supplier / producer / redistributor | Z1 cost (HiGHS cross-check) |
|---|---|---|---|---|
| 1 | 863,733.03 | 2,418,458.71 | S3 P2, no N | 863,733.04 |
| 2 | 856,037.62 | 2,452,170.62 | S3 P2 N1 | 855,427.62 |
| 3 | 811,435.15 | 2,550,759.57 | S2 P2, no N | 811,435.15 |
| 4 | 810,029.43 | 2,579,755.40 | S2 P2 N1 | 809,889.43 |
| 5 | 782,828.36 | 2,663,060.42 | S1 P2, no N | 782,828.36 |
| 6 | 722,626.64 | 2,824,189.62 | S3 P1 N1 | 722,606.64 |
| 7 | 678,903.34 | 2,951,777.40 | S2 P1 N1 | 678,903.34 |
| 8 | 643,878.04 | 3,035,085.42 | S1 P1, no N | 643,878.04 |

Every design also opens warehouse W1, distribution centre D2, retailers R1-R3, collection centre K2, recycling L1, remanufacturing J1 and disposal M1.
The HiGHS run gives the same Z2 for all eight designs and the same Z1 for five of them. For the three designs that open the redistributor (2, 4, 6) HiGHS finds a
Z1 lower by 610, 140 and 20 (at most 0.07%); this is attributed to the scaling of the AUGMECON2 objective in the CPLEX script, and a CPLEX re-run with the unscaled objective is planned.

### Findings
- **Trade-off:** the emission-optimal design costs **+34.1%** and emits **-20.3%** relative to the cost-optimal design.
- **Supported solutions** (reachable by a weighted sum) are 1, 3 and 8; the other five are only found by the ε-constraint method.
  The implied carbon-price thresholds are **0.346** (switch 8 ↔ 3) and **0.395** (switch 3 ↔ 1) cost units per unit of (scaled) CO₂.
- **Both forward channels are used:** the distribution centre D2 runs at capacity (2,200 per period, 8,800 units over four periods) and warehouse W1 carries 3,200 units (26.7% of demand).
- **Closed loop:** about 9,196 units of virgin glass are needed and 2,855 units are recovered (1,283 directly plus 1,572 through the redistributor when it is open).
  Choosing producer P2 instead of P1 removes about 372,000 (12.3%) of Z2.
- **Redistributor:** open in 4 of the 8 designs. With the base parameters it is a *cost-saving option with a small emission premium*
  (e.g. same supplier and producer, solutions 2 vs 1: about -7,700 cost and +33,700 emissions) and is needed for neither endpoint. Without it the front has 6 solutions with the same ideal and nadir points
  (HiGHS reproduction, [results/ablation_no_redistributor.csv](results/ablation_no_redistributor.csv)).
- **AUGMECON2 vs plain ε-constraint:** both return the same 8 non-dominated solutions (12.8 s and 11.8 s with CPLEX in the paper's run; about 6.5 s and 7.2 s with HiGHS on my machine).
  The advantage of AUGMECON2 here is the guaranteed exactness of the grid, not speed.
- **Why the allocation rule matters:** allocating the collected volume per destination pair dispatches 7,128 units from 3,853 collected (+85%) and recovers 5,645 instead of 2,855.
  The per-pair version also shifts the ideal point to (681,630; 2,796,506) (HiGHS reproduction). The model therefore uses one aggregate split constraint per collection centre and period ([results/allocation_comparison.csv](results/allocation_comparison.csv)).

### Extension: redistributor as a consolidation hub (preliminary, HiGHS reproduction only)
Scaling all arcs touching the redistributor, its fixed cost and its handling cost and emission by θ (its fixed emission by θ²), and the customer return rates by a multiplier:
at θ = 0.5 the front has 7 solutions that **all** open the redistributor, with minimum cost 636,502.68 and minimum emissions 2,394,741.11,
and all 6 designs without it become dominated ([results/hub_frontier_theta0.5.csv](results/hub_frontier_theta0.5.csv)).
Gain from having the redistributor (relative to closing it), minimum cost:

| return-rate multiplier | θ = 1 | θ = 0.75 | θ = 0.5 | θ = 0.25 |
|---|---|---|---|---|
| ×1 | 0.00% | -0.45% | -1.15% | -1.84% |
| ×1.5 | -0.09% | -1.00% | -1.90% | -2.80% |
| ×2 | -0.42% | -1.51% | -2.60% | -3.70% |

and minimum emissions:

| return-rate multiplier | θ = 1 | θ = 0.75 | θ = 0.5 | θ = 0.25 |
|---|---|---|---|---|
| ×1 | 0.00% | 0.00% | -0.98% | -2.20% |
| ×1.5 | 0.00% | -0.19% | -1.63% | -3.26% |
| ×2 | 0.00% | -0.53% | -2.17% | -4.03% |

The hub pays off more the cheaper it is to use and the more material is returned. This experiment has not yet been cross-checked with CPLEX.

## What is in this repository
| Path | Content |
|---|---|
| `src/augmecon2.py` | generic, model-independent AUGMECON2 engine for bi-objective MILPs (payoff table, ε-constraint loop, bypass, Pareto filter, supported solutions) |
| `examples/toy_site_selection.py` | a small bi-objective site-selection problem; the engine's front is checked against **exhaustive enumeration** of all 1,024 subsets |
| `tests/test_toy.py` | automated tests of the engine (`python -m pytest tests`) |
| `docs/model_formulation.md` | sets, variables, objectives and constraints of the supply-chain model |
| `results/` | Pareto solutions (HiGHS reproduction, with flows), CPLEX vs HiGHS comparison, allocation comparison, ablation, hub sensitivity, figure |
| `CHANGELOG.md` | corrections made to the original CPLEX script |

**Availability of the full model.** The supply-chain model itself (parameter data and constraint builder) is not published while the
paper is under review. The engine in `src/` is the same algorithm that produced the results above: run on the full model with HiGHS it returns the same eight designs and Z2 values as the paper's CPLEX run (Z1 identical for five, within 0.07% for the other three).

Run the example:
```bash
pip install -r requirements.txt
python examples/toy_site_selection.py
python tests/test_toy.py
```

## Reference
Saadatpour, A., Nematian, J., Shahbaz, S. *Bi-Objective Optimization of a Multi-Period Closed-Loop Glass Supply Chain Network: An Exact AUGMECON2 Approach* (conference paper). An extended journal version is currently under review..
Mavrotas, G. and Florios, K. (2013). An improved version of the augmented ε-constraint method (AUGMECON2) for finding the exact Pareto set in multi-objective integer programming problems. *Applied Mathematics and Computation*, 219(18), 9652-9669.

© the authors. The material is shared for viewing; please contact me before reusing it.
