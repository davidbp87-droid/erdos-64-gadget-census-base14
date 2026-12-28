# Erdős #64 — exact gadget census on cubic bases with 14 vertices

**Partial result, not a solution.** Erdős Problem #64 ($1000, Erdős–Gyárfás):
does every finite graph of minimum degree at least 3 contain a cycle whose
length is a power of two? This package proves a finite exclusion inside one
construction family. It does not resolve the problem and is not
prize-eligible.

## Result

Replace every vertex of a connected cubic base graph by one of the three-port
pieces K1 (single vertex), K3 (triangle), H7 (Exoo's 7-vertex piece) or H8*
(Marszałek's 8-vertex piece, one vertex of degree 4), matching the three
incident edge-ends bijectively to the three ports. Call the lifted graph a
*design*.

**Theorem (computer-assisted).** No design on a connected cubic base with
14 vertices has at most 71 vertices and no cycle of length 4, 8 or 16.
Equivalently, every (C4, C8, C16)-free design over a 14-vertex cubic base
has at least 72 vertices.

Context: the smallest known graph of minimum degree 3 with no cycle of
length 4, 8 or 16 has 72 vertices (Tušar, Nov 2026, over the Petersen base).
Exact exclusion over all connected cubic bases with at most 12 vertices was
reported in Dec 2026 (Erdős Problem a Day submission k5hke3, PARTIAL); this
package extends the exact exclusion to 14-vertex bases (509 bases). A
78-vertex design over a 14-vertex base was reported on 2026-12-26
(Hexagon preprint, "Squares in cubic bases and three restricted minima for
avoiding power-of-two cycles"), so the minimum over 14-vertex bases in this
family lies in [72, 78]. By the
support-dominance results of Eriksson (ARR-2026-04QZNF24GM9V0SP7, Dec 2026:
H7 dominates S7 and H8* (=A8) dominates B8), the same lower bound 72 holds
over the full six-piece library {K1, K3, S7, H7, A8, B8} on 14-vertex bases,
since replacing an S7 by an H7 (resp. B8 by an H8*) of the same size never
creates a forbidden cycle. We rely on that cited dominance only for this
corollary; the four-piece theorem is proved here from scratch.

## Method

For a piece, let S(a,b) be the set of lengths of simple paths between ports
a and b. Direct enumeration gives full intervals:
K1: [0,0]; K3: [1,2]; H7: [2,6] for the two pairs through the special port
and [3,6] for the third pair; H8*: [2,7] for one pair and [3,7] for the two
pairs through the special port. A simple cycle of the lifted graph either
lies inside one piece (lengths 3, 5, 6 or 7 — never 4, 8 or 16; checked by
enumeration) or projects to a simple cycle C of the base (three ports force
0 or 2 used port edges per piece), and then its length ranges over the full
interval [|C| + sum lo, sum size], where lo is the interval minimum of the
turn used at each vertex of C and size is the piece size. Hence avoiding
T in {4, 8, 16} is, for every base cycle C of length L <= 16, the exact
condition: sum size <= T-1 or sum lo >= T-L+1.

All 509 connected cubic graphs on 14 vertices were generated with nauty
`geng -c -d3 -D3 14` (count 509, matching the known enumeration). For each
base, infeasibility of the conditions plus total size <= 71 was decided by
an exact DFS with arc-consistency domain propagation
(`census64_dfs3.cpp`, 482 bases) and, for the 27 bases exceeding its node
limit, by CP-SAT (`census64_cp.py`, OR-Tools, all 27 INFEASIBLE). Controls:
the same pipeline reproduces infeasibility at cap 71 for all bases with
4, 6, 8, 10 and 12 vertices (112 bases) and finds the 72-vertex Petersen
design at cap 72; an independent verifier (`verify_design.py`) expands
designs to explicit graphs and counts C4/C8/C16 by rooted DFS (Petersen
witness: n=72, 111 edges, degrees 3..4, counts 0/0/0; flipping one port
orientation creates 8 cycles of length 16), and cross-checks the interval
condition against exact sumsets on 300 random assignments (2614 bad cycles,
exact agreement).

## Files

- `census64_dfs3.cpp` — exact DFS census (primary engine).
- `census64.py`, `census64_cp.py` — CP-SAT model (resolves DFS unknowns).
- `census64_sat.py` — independent SAT encoding (Cadical195) for spot checks.
- `verify_design.py` — independent expansion + brute-force cycle counter,
  negative controls.
- `cub14.g6` — the 509 bases (graph6, nauty geng output).
- `results-m14-cap71.txt` — per-base verdicts (DFS + CP-SAT merged).
- `SHA256SUMS` — checksums.

## Reproduce

```
g++ -O2 -std=c++17 -o census64_dfs3 census64_dfs3.cpp
./census64_dfs3 71 200000 < cub14.g6   # 482 UNSAT, 27 UNKNOWN (node limit)
python3 -m venv venv && venv/bin/pip install python-sat ortools
venv/bin/python cp_shard.py 71 < unknowns.g6   # 27 INFEASIBLE
venv/bin/python verify_design.py
```

## Authorship and disclosure

Prepared for David Balsa <davidbp87@gmail.com>, who authorized this work and
its publication but did not personally verify the mathematics. The work was
carried out by Muse (Meta) Spark 1.3. No human peer review. Prior work
cited: Tušar (72-vertex graph), Marszałek (H8*), Exoo (H7), Garcia
(arXiv:2609.04686, window calculus), Eriksson (gadget atlas and dominance),
Erdős Problem a Day submissions 4qgmq6 and k5hke3.
