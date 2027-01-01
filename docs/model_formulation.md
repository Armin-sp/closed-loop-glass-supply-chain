# Model formulation

Deterministic bi-objective mixed-integer linear program (MILP) for a multi-period closed-loop glass supply chain.
Parameter values (costs, emissions, capacities, demand) are not published here; the structure below is complete.

## Sets
| Symbol | Meaning | Candidates |
|---|---|---|
| S, P | suppliers, producers | 3, 2 |
| W, D | warehouses, distribution centres | 2, 2 |
| R | retailers | 3 |
| C | customers (demand and return points, not candidates) | 3 |
| K | collection / inspection centres | 2 |
| L, J, M | recycling, remanufacturing, disposal | 2, 2, 1 |
| N | redistributors (consolidation hubs for recovered material) | 2 |
| T | periods | 4 |

F = S ∪ P ∪ W ∪ D ∪ R ∪ K ∪ L ∪ J ∪ M ∪ N is the set of 21 candidate facilities.

## Decision variables
- $y_f \in \{0,1\}$ : facility $f \in F$ is opened (time-independent).
- $x^a_{odt} \ge 0$ : flow from $o$ to $d$ in period $t$ on arc family $a$, where
  $a \in \{SP, PW, PD, WR, DR, RC, CK, KL, KJ, KM, JP, JN, LS, LN, NS, NP\}$.
- $I_{pt} \ge 0$ : inventory of producer $p$ at the end of period $t$ ($I_{p0}=0$).
- $u_{ct} \ge 0$ : unmet demand (shortage) of customer $c$ in period $t$.

Forward flow: S → P → W → R and S → P → D → R (dual channel), then R → C.
Reverse flow: C → K, then K → L (share α), K → J (share β), K → M (share γ).
Recycled material goes L → S directly or L → N; remanufactured material goes J → P directly or J → N;
the redistributor N ships on to S or P.

## Objectives
$$Z_1 = T\sum_{f}F_f y_f + \sum_{a}\sum_{(o,d)}\sum_t (h^a_{od}+\tau^a_{od})\,x^a_{odt} + \sum_{p,t}\iota_p I_{pt} + \Pi_C\sum_{c,t}u_{ct}$$
$$Z_2 = T\sum_{f}E_f y_f + \sum_{a}\sum_{(o,d)}\sum_t (e^a_{od}+\epsilon^a_{od})\,x^a_{odt} + \Pi_E\sum_{c,t}u_{ct}$$

$Z_1$ is total cost (fixed, processing, transport, inventory, shortage penalty) and $Z_2$ is total CO₂
(fixed, processing, transport, shortage penalty; coefficients scaled ×100). $h,\tau$ are unit processing and transport
cost, $e,\epsilon$ the matching emission coefficients. Fixed cost and emission are charged ×T because the location
variables do not depend on the period. $\Pi_C=\Pi_E=500$: shortage is allowed but never optimal (it is zero at every Pareto point).

Charging convention: processing is charged on the outbound arc of a facility, except collection (charged on C→K) and
disposal (charged on K→M). Recycling and remanufacturing are charged when material leaves L and J, not on K→L or K→J.

## Constraints (for every period $t$)
1. Demand: $\sum_r x^{RC}_{rct} + u_{ct} = d_{ct}$ for each $c$.
2. Flow balance at retailers, distribution centres and warehouses (inflow = outflow).
3. Producer balance: $I_{p,t-1}+\sum_s x^{SP}_{spt}+\sum_j x^{JP}_{jpt}+\sum_n x^{NP}_{npt}=\sum_w x^{PW}_{pwt}+\sum_d x^{PD}_{pdt}+I_{pt}$.
4. Supplier balance: recovered inflow cannot exceed what the supplier ships on, $\sum_n x^{NS}_{nst}+\sum_l x^{LS}_{lst}\le\sum_p x^{SP}_{spt}$.
5. Recycling yield: $\eta^L_l\sum_k x^{KL}_{klt}=\sum_n x^{LN}_{lnt}+\sum_s x^{LS}_{lst}$; remanufacturing yield: $\eta^J_j\sum_k x^{KJ}_{kjt}=\sum_p x^{JP}_{jpt}+\sum_n x^{JN}_{jnt}$.
6. Redistributor balance: $\sum_l x^{LN}_{lnt}+\sum_j x^{JN}_{jnt}=\sum_s x^{NS}_{nst}+\sum_p x^{NP}_{npt}$.
7. Returns: $\sum_k x^{CK}_{ckt}=\rho_c\,d_{ct}$.
8. Aggregate split of collected volume (one equation per collection centre and period, not per destination pair):
   $\sum_l x^{KL}_{klt}=\alpha_k\sum_c x^{CK}_{ckt}$, $\sum_j x^{KJ}_{kjt}=\beta_k\sum_c x^{CK}_{ckt}$, $\sum_m x^{KM}_{kmt}=\gamma_k\sum_c x^{CK}_{ckt}$, with $\alpha_k+\beta_k+\gamma_k=1$.
9. Safety stock: $I_{pt}\ge ss_{pt}\,y_p$.
10. Capacity: outbound flow $\le cap_f\,y_f$ for $f\in S,P,W,D,R$; inbound flow $\le cap_f\,y_f$ for $f\in K,L,J,M,N$.
11. Number of facilities: $\sum_{f\in g}y_f\le \bar{M}_g$ for each facility type $g$.

The resulting model has 21 binary and 336 continuous variables and 222 constraints.

## Solution method
AUGMECON2 (Mavrotas and Florios, 2013), see `src/augmecon2.py`: lexicographic payoff table; $Z_2$ moved into the constraint
$Z_2+s_2=\varepsilon$ with $0\le s_2\le r_2$; objective $\min Z_1-\delta\,(r_1/r_2)\,s_2$ with $\delta=10^{-3}$;
$q=10$ grid points; bypass $\lfloor s_2/\text{step}\rfloor$; MIP gap 0; duplicate solutions removed at tolerance $10^{-3}$.
