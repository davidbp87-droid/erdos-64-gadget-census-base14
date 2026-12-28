#!/usr/bin/env python3
"""Exact SAT census {K1,K3,H7,H8*} on cubic base, avoid C4/C8/C16, size<=cap.
Threshold-var encoding + CardEnc seqcounter + Cadical195."""
import sys, time, itertools
from pysat.formula import IDPool
from pysat.card import CardEnc, EncType
from pysat.solvers import Cadical195
from census64 import OPTIONS, NO, decode_g6, simple_cycles

SZ = [OPTIONS[o][1] for o in range(NO)]
def lo_of(o, u):
    return OPTIONS[o][3](u, OPTIONS[o][2])

def solve_base_sat(adj, cap):
    m = len(adj)
    slot = {}
    for i in range(m):
        for j, nb in enumerate(adj[i]):
            slot[(i, nb)] = j
    pool = IDPool()
    x = [[pool.id(('x', v, o)) for o in range(NO)] for v in range(m)]
    cnf = []
    for v in range(m):
        cnf.append(x[v][:])
        for a, b in itertools.combinations(range(NO), 2):
            cnf.append([-x[v][a], -x[v][b]])
    # a[v][k] for k=2..8: size_v >= k  (implied by x)
    a = {}
    for v in range(m):
        for k in range(2, 9):
            av = pool.id(('a', v, k)); a[(v, k)] = av
            for o in range(NO):
                if SZ[o] >= k:
                    cnf.append([-x[v][o], av])
    # total size = m + sum a <= cap
    enc = CardEnc.atmost(lits=[a[(v, k)] for v in range(m) for k in range(2, 9)],
                         bound=cap - m, vpool=pool, encoding=EncType.seqcounter)
    cnf.extend(enc.clauses)
    # d[v][u][t] t=1..3: lo_v(unused=u) >= t  (implies option condition)
    d = {}
    for v in range(m):
        for u in range(3):
            for t in range(1, 4):
                dv = pool.id(('d', v, u, t)); d[(v, u, t)] = dv
                good = [x[v][o] for o in range(NO) if lo_of(o, u) >= t]
                cnf.append([-dv] + good)
    cycles = simple_cycles(adj)
    for ci, c in enumerate(cycles):
        L = len(c)
        unused = []
        for i, v in enumerate(c):
            prev, nxt = c[(i-1) % L], c[(i+1) % L]
            used = {slot[(v, prev)], slot[(v, nxt)]}
            unused.append((set(range(3)) - used).pop())
        size_lits = [a[(v, k)] for v in c for k in range(2, 9)]  # sum = sumsize - L
        lo_lits = [d[(c[i], unused[i], t)] for i in range(L) for t in range(1, 4)]
        for T in (4, 8, 16):
            need_lo = T - L + 1
            if need_lo <= 0:
                continue
            if need_lo > 3 * L:  # lo branch impossible: force small
                enc = CardEnc.atmost(lits=size_lits, bound=(T - 1) - L, vpool=pool,
                                     encoding=EncType.seqcounter)
                cnf.extend(enc.clauses)
            elif T - 1 < L:
                enc = CardEnc.atleast(lits=lo_lits, bound=need_lo, vpool=pool,
                                      encoding=EncType.seqcounter)
                cnf.extend(enc.clauses)
            else:
                b = pool.id(('b', ci, T))
                enc1 = CardEnc.atmost(lits=size_lits, bound=(T - 1) - L, vpool=pool,
                                      encoding=EncType.seqcounter)
                cnf.extend([[-b] + cl for cl in enc1.clauses])
                enc2 = CardEnc.atleast(lits=lo_lits, bound=need_lo, vpool=pool,
                                       encoding=EncType.seqcounter)
                cnf.extend([[b] + cl for cl in enc2.clauses])
    t0 = time.time()
    with Cadical195(bootstrap_with=cnf) as solver:
        sat = solver.solve()
        model = solver.get_model() if sat else None
    dt = time.time() - t0
    asg = None
    if sat:
        pos = set(l for l in model if l > 0)
        asg = [next(o for o in range(NO) if x[v][o] in pos) for v in range(m)]
    return sat, asg, {"cycles": len(cycles), "clauses": len(cnf), "vars": pool.top, "solve_s": round(dt, 3)}

if __name__ == "__main__":
    tests = [("petersen", None, 71), ("petersen", None, 72),
             ("base58m12", "K?`@E`gFCKEO", 71)]
    pet = [[] for _ in range(10)]
    es = []
    for i in range(5):
        es += [(i, (i+1) % 5), (i, i+5), (5+i, 5+(i+2) % 5)]
    for a_, b_ in es:
        pet[a_].append(b_); pet[b_].append(a_)
    hea = [[] for _ in range(14)]
    es = [(i, (i+1) % 14) for i in range(14)] + [(i, (i+5) % 14) for i in range(0, 14, 2)]
    for a_, b_ in es:
        hea[a_].append(b_); hea[b_].append(a_)
    for name, adj, cap in [("petersen", pet, 71), ("petersen", pet, 72),
                           ("heawood", hea, 78), ("heawood", hea, 79),
                           ("base58m12", decode_g6("K?`@E`gFCKEO"), 71)]:
        sat, asg, st = solve_base_sat(adj, cap)
        print(name, cap, "SAT" if sat else "UNSAT", st,
              [OPTIONS[o][0] for o in asg] if asg else "")
