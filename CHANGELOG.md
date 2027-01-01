# Changelog: corrections to the original CPLEX script

The first CPLEX script contained the issues below. All are fixed in the model behind the reported results.

1. **Collection allocation.** Collected volume was allocated per destination pair; it is now split with one aggregate-sum constraint per (collection centre, period): 222 constraints instead of 238. The per-pair version dispatched 1.85× the collected volume.
2. **Double-counted processing.** The K→L and K→J processing was counted twice in Z1; it is now charged once, on the outbound arcs.
3. **Stale objective coefficients.** The objective is cleared before each `set_linear` when the payoff table is built, so earlier coefficients cannot leak into later solves.
4. **AUGMECON2 implementation.** The first version used a +1e6 slack penalty, a non-lexicographic payoff table and no bypass. It was replaced by a proper AUGMECON2 class (lexicographic payoff, slack with δ·r1/r2 scaling, bypass, duplicate removal).
5. **Shortage in the demand equation.** The shortage variable was missing from the demand equality; it is restored with cost and emission penalties of 500.
6. **Solver status and gaps.** CPLEX status 102 (optimal within tolerance) is accepted, and the MIP gaps are set to 0.
7. **Parameter typo.** The transport emission coefficient of the recycling → supplier arc (TE_ls) was entered as 0.9 instead of 0.09 in an earlier script; the final script uses 0.15 (the reported eight-solution results depend on this value).
8. **Objective scaling (open item).** The open-source reproduction uses the unscaled objective `Z1 - δ·(r1/r2)·s2`. With the scaled form used in the CPLEX script, three designs differ by at most 0.07% in Z1; a CPLEX re-run with the unscaled objective is planned.
