#!/usr/bin/env python3
"""Exact SAT census: gadget designs {K1,K3,H7,H8*} on cubic bases, avoiding C4/C8/C16.
Interval encoding: crossing cycle over base cycle C (length L) has lengths exactly
[L+sum lo, sum size] (S-intervals are full). Avoid T in {4,8,16} iff
sum size <= T-1 OR sum lo >= T-L+1.
"""
import sys, time, itertools
from pysat.formula import IDPool
from pysat.pb import PBEnc, EncType
from pysat.solvers import Cadical195

# options: (name, size, lo_by_unused_slot_given_special) ; special slot s in 0..2 or None
# H7: lo=3 if unused==special else 2. H8*: lo=2 if unused==special else 3.
OPTIONS = []
OPTIONS.append(("K1", 1, None, lambda u, s: 0))
OPTIONS.append(("K3", 3, None, lambda u, s: 1))
for s in range(3):
    OPTIONS.append((f"H7@{s}", 7, s, lambda u, s=s: 3 if u == s else 2))
for s in range(3):
    OPTIONS.append((f"H8@{s}", 8, s, lambda u, s=s: 2 if u == s else 3))
NO = len(OPTIONS)  # 8

def decode_g6(line):
    line = line.strip()
    if not line:
        return None
    n = ord(line[0]) - 63
    adj = [[] for _ in range(n)]
    bits = []
    for ch in line[1:]:
        v = ord(ch) - 63
        for k in range(5, -1, -1):
            bits.append((v >> k) & 1)
    idx = 0
    for j in range(1, n):
        for i in range(j):
            if bits[idx]:
                adj[i].append(j); adj[j].append(i)
            idx += 1
    return adj

def simple_cycles(adj, maxlen=16):
    n = len(adj); cycles = []
    for s in range(n):
        path = [s]; inp = [False]*n; inp[s] = True
        def dfs(u):
            for v in adj[u]:
                if v == s and len(path) >= 3 and path[1] < u:
                    cycles.append(tuple(path))
                elif v > s and not inp[v] and len(path) < maxlen:
                    inp[v] = True; path.append(v); dfs(v); path.pop(); inp[v] = False
        dfs(s)
    return cycles

def solve_base(adj, cap, time_limit=None):
    """Return (sat_bool, assignment or None, stats dict)."""
    m = len(adj)
    slot = {}
    for i in range(m):
        assert len(adj[i]) == 3
        for j, nb in enumerate(adj[i]):
            slot[(i, nb)] = j
    pool = IDPool()
    x = [[pool.id(('x', v, o)) for o in range(NO)] for v in range(m)]
    cnf = []
    for v in range(m):
        cnf.append(x[v][:])
        for a, b in itertools.combinations(range(NO), 2):
            cnf.append([-x[v][a], -x[v][b]])
    # total size <= cap
    lits = [x[v][o] for v in range(m) for o in range(NO)]
    wts = [OPTIONS[o][1] for v in range(m) for o in range(NO)]
    enc = PBEnc.atmost(lits=lits, weights=wts, bound=cap, vpool=pool, encoding=EncType.seqcounter)
    cnf.extend(enc.clauses)
    cycles = simple_cycles(adj)
    ncon = 0
    for c in cycles:
        L = len(c)
        # per-vertex unused slot
        unused = []
        for i, v in enumerate(c):
            prev, nxt = c[(i-1) % L], c[(i+1) % L]
            used = {slot[(v, prev)], slot[(v, nxt)]}
            unused.append((set(range(3)) - used).pop())
        size_lits = [x[v][o] for v in c for o in range(NO)]
        size_wts = [OPTIONS[o][1] for v in c for o in range(NO)]
        lo_lits = size_lits
        lo_wts = [OPTIONS[o][3](unused[i], OPTIONS[o][2]) for i, v in enumerate(c) for o in range(NO)]
        for T in (4, 8, 16):
            need_lo = T - L + 1
            if need_lo <= 0:
                continue
            if T - 1 < L:  # sum size <= T-1 impossible (min size 1 each)
                enc = PBEnc.atleast(lits=lo_lits, weights=lo_wts, bound=need_lo,
                                    vpool=pool, encoding=EncType.seqcounter)
                cnf.extend(enc.clauses); ncon += 1
            else:
                b = pool.id(('b', c, T))
                enc1 = PBEnc.atmost(lits=size_lits, weights=size_wts, bound=T-1,
                                     vpool=pool, encoding=EncType.seqcounter)
                cnf.extend([[-b] + cl for cl in enc1.clauses])
                enc2 = PBEnc.atleast(lits=lo_lits, weights=lo_wts, bound=need_lo,
                                      vpool=pool, encoding=EncType.seqcounter)
                cnf.extend([[b] + cl for cl in enc2.clauses])
                ncon += 1
    t0 = time.time()
    with Cadical195(bootstrap_with=cnf) as solver:
        sat = solver.solve()
        model = solver.get_model() if sat else None
    dt = time.time() - t0
    asg = None
    if sat:
        pos = set(l for l in model if l > 0)
        asg = []
        for v in range(m):
            o = next(o for o in range(NO) if x[v][o] in pos)
            asg.append(o)
    return sat, asg, {"cycles": len(cycles), "constraints": ncon, "clauses": len(cnf), "solve_s": dt}

if __name__ == "__main__":
    # control: Petersen
    pet = [[] for _ in range(10)]
    es = []
    for i in range(5):
        es += [(i, (i+1) % 5), (i, i+5), (5+i, 5+(i+2) % 5)]
    for a, b in es:
        pet[a].append(b); pet[b].append(a)
    for cap in (71, 72):
        sat, asg, st = solve_base(pet, cap)
        print("petersen cap", cap, "SAT" if sat else "UNSAT", st,
              [OPTIONS[o][0] for o in asg] if asg else "")
    # Heawood
    hea = [[] for _ in range(14)]
    es = [(i, (i+1) % 14) for i in range(14)] + [(i, (i+5) % 14) for i in range(0, 14, 2)]
    for a, b in es:
        hea[a].append(b); hea[b].append(a)
    for cap in (71, 78, 79):
        sat, asg, st = solve_base(hea, cap)
        print("heawood cap", cap, "SAT" if sat else "UNSAT", st,
              [OPTIONS[o][0] for o in asg] if asg else "")
