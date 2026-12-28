#!/usr/bin/env python3
"""Exact min gadget design {K1,K3,H7,H8*} on a cubic base avoiding C4/C8/C16, CP-SAT.
Interval encoding as in census64.py."""
import sys, time, itertools
from ortools.sat.python import cp_model
from census64 import OPTIONS, NO, decode_g6, simple_cycles

def min_design(adj, cap=None, workers=1, time_limit=600.0):
    m = len(adj)
    slot = {}
    for i in range(m):
        assert len(adj[i]) == 3
        for j, nb in enumerate(adj[i]):
            slot[(i, nb)] = j
    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x{v}_{o}") for o in range(NO)] for v in range(m)]
    for v in range(m):
        model.AddExactlyOne(x[v])
    total = sum(OPTIONS[o][1] * x[v][o] for v in range(m) for o in range(NO))
    if cap is not None:
        model.Add(total <= cap)
    cycles = simple_cycles(adj)
    for ci, c in enumerate(cycles):
        L = len(c)
        unused = []
        for i, v in enumerate(c):
            prev, nxt = c[(i-1) % L], c[(i+1) % L]
            used = {slot[(v, prev)], slot[(v, nxt)]}
            unused.append((set(range(3)) - used).pop())
        size_expr = sum(OPTIONS[o][1] * x[v][o] for v in c for o in range(NO))
        lo_expr = sum(OPTIONS[o][3](unused[i], OPTIONS[o][2]) * x[v][o]
                      for i, v in enumerate(c) for o in range(NO))
        for T in (4, 8, 16):
            need_lo = T - L + 1
            if need_lo <= 0:
                continue
            if T - 1 < L:
                model.Add(lo_expr >= need_lo)
            else:
                b = model.NewBoolVar(f"b{ci}_{T}")
                model.Add(size_expr <= T - 1).OnlyEnforceIf(b)
                model.Add(lo_expr >= need_lo).OnlyEnforceIf(b.Not())
    model.Minimize(total)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = workers
    solver.parameters.max_time_in_seconds = time_limit
    t0 = time.time()
    status = solver.Solve(model)
    dt = time.time() - t0
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        asg = [next(o for o in range(NO) if solver.Value(x[v][o])) for v in range(m)]
        return {"status": "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE",
                "n": int(solver.ObjectiveValue()), "asg": asg,
                "cycles": len(cycles), "time_s": dt,
                "bound": solver.BestObjectiveBound()}
    return {"status": "INFEASIBLE" if status == cp_model.INFEASIBLE else "UNKNOWN",
            "n": None, "asg": None, "cycles": len(cycles), "time_s": dt}

if __name__ == "__main__":
    pet = [[] for _ in range(10)]
    es = []
    for i in range(5):
        es += [(i, (i+1) % 5), (i, i+5), (5+i, 5+(i+2) % 5)]
    for a, b in es:
        pet[a].append(b); pet[b].append(a)
    print("petersen", min_design(pet))
    hea = [[] for _ in range(14)]
    es = [(i, (i+1) % 14) for i in range(14)] + [(i, (i+5) % 14) for i in range(0, 14, 2)]
    for a, b in es:
        hea[a].append(b); hea[b].append(a)
    r = min_design(hea)
    print("heawood", r, [OPTIONS[o][0] for o in r["asg"]] if r["asg"] else "")
