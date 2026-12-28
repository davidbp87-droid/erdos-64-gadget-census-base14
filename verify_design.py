#!/usr/bin/env python3
"""Independent verifier: expand a gadget design to an explicit graph and count
cycles of length 4/8/16 by rooted DFS. Also exact-sumset cross-check vs interval
encoding on random assignments (negative controls)."""
import itertools, random, sys
from census64 import OPTIONS, NO, decode_g6, simple_cycles

# piece definitions: (size, edges, ports)
PIECES = {
    "K1": (1, [], [0, 0, 0]),
    "K3": (3, [(0, 1), (1, 2), (2, 0)], [0, 1, 2]),
    "H7": (7, [(0, 5), (0, 6), (1, 3), (1, 5), (2, 4), (2, 6), (3, 4), (3, 5), (4, 6)], [0, 1, 2]),
    "H8": (8, [(0, 4), (0, 7), (1, 6), (1, 7), (2, 3), (2, 5), (3, 5), (3, 7), (4, 5), (4, 6), (5, 6)], [0, 1, 2]),
}
# option index -> (piece name, special slot or None); special port: H7 port0, H8 port2
def option_piece(o):
    name = OPTIONS[o][0]
    if name in ("K1", "K3"):
        return name, None
    return name[:2], int(name[3:])

def expand(adj, asg):
    """Return (n, edges) of lifted graph. Slot j of base vertex v connects to
    neighbour adj[v][j]; port assignment: special port goes to special slot,
    remaining ports to remaining slots in increasing order."""
    m = len(adj)
    offset = []
    n = 0
    for v in range(m):
        offset.append(n)
        n += PIECES[option_piece(asg[v])[0]][0]
    edges = set()
    port_vertex = {}  # (v, slot) -> global vertex
    for v in range(m):
        pname, special = option_piece(asg[v])
        size, pedges, ports = PIECES[pname]
        for a, b in pedges:
            edges.add(tuple(sorted((offset[v] + a, offset[v] + b))))
        if pname == "K1":
            for slot in range(3):
                port_vertex[(v, slot)] = offset[v]
        elif pname == "K3":
            for slot in range(3):
                port_vertex[(v, slot)] = offset[v] + ports[slot]
        else:
            special_port = 0 if pname == "H7" else 2
            other_ports = [p for p in range(3) if p != special_port]
            other_slots = [s for s in range(3) if s != special]
            port_vertex[(v, special)] = offset[v] + ports[special_port]
            for s, p in zip(other_slots, other_ports):
                port_vertex[(v, s)] = offset[v] + ports[p]
    slot_of = {}
    for v in range(m):
        for j, nb in enumerate(adj[v]):
            slot_of[(v, nb)] = j
    for v in range(m):
        for nb in adj[v]:
            if v < nb:
                a = port_vertex[(v, slot_of[(v, nb)])]
                b = port_vertex[(nb, slot_of[(nb, v)])]
                edges.add(tuple(sorted((a, b))))
    return n, sorted(edges)

def count_cycles(n, edges, lengths=(4, 8, 16)):
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b); adj[b].append(a)
    counts = {L: 0 for L in lengths}
    maxlen = max(lengths)
    for s in range(n):
        path = [s]; inp = [False] * n; inp[s] = True
        def dfs(u):
            for v in adj[u]:
                if v == s and len(path) >= 3 and path[1] < u:
                    if len(path) in counts:
                        counts[len(path)] += 1
                elif v > s and not inp[v] and len(path) < maxlen:
                    inp[v] = True; path.append(v); dfs(v); path.pop(); inp[v] = False
        dfs(s)
    degs = [len(adj[i]) for i in range(n)]
    return counts, min(degs), max(degs), len(edges)

def exact_S(pname):
    size, pedges, ports = PIECES[pname]
    adj = [[] for _ in range(size)]
    for a, b in pedges:
        adj[a].append(b); adj[b].append(a)
    S = {}
    for a, b in itertools.combinations(range(3), 2):
        pa, pb = ports[a], ports[b]
        if pa == pb:
            S[(a, b)] = {0}; continue
        vals = set(); inp = [False] * size; inp[pa] = True
        def dfs(u, d):
            for v in adj[u]:
                if v == pb:
                    vals.add(d + 1)
                elif not inp[v]:
                    inp[v] = True; dfs(v, d + 1); inp[v] = False
        dfs(pa, 0)
        S[(a, b)] = vals
    return S

def interval_check_random(trials=300, seed=1):
    """For random base/assignment, exact sumset badness == interval badness per cycle."""
    rng = random.Random(seed)
    # S intervals sanity
    for pname in PIECES:
        for (a, b), vals in exact_S(pname).items():
            assert vals == set(range(min(vals), max(vals) + 1)), (pname, a, b, vals)
    print("S-intervals full: OK", {p: {k: sorted(v) for k, v in exact_S(p).items()} for p in PIECES})
    # random cubic base via pairing
    def rand_cubic(m):
        while True:
            stubs = [i for i in range(m) for _ in range(3)]
            rng.shuffle(stubs)
            es = set(); ok = True
            for i in range(0, len(stubs), 2):
                a, b = stubs[i], stubs[i+1]
                if a == b or tuple(sorted((a, b))) in es:
                    ok = False; break
                es.add(tuple(sorted((a, b))))
            if not ok:
                continue
            adj = [[] for _ in range(m)]
            for a, b in es:
                adj[a].append(b); adj[b].append(a)
            return adj
    bad_exact_total = bad_interval_total = 0
    for _ in range(trials):
        m = rng.choice([10, 12, 14])
        adj = rand_cubic(m)
        asg = [rng.randrange(NO) for _ in range(m)]
        slot = {}
        for i in range(m):
            for j, nb in enumerate(adj[i]):
                slot[(i, nb)] = j
        for c in simple_cycles(adj):
            L = len(c)
            # exact sumset
            sums = {0}
            sumsize = 0; sumlo = 0
            for i, v in enumerate(c):
                prev, nxt = c[(i-1) % L], c[(i+1) % L]
                used = {slot[(v, prev)], slot[(v, nxt)]}
                unused = (set(range(3)) - used).pop()
                o = asg[v]
                pname, special = option_piece(o)
                # ports at the two used slots
                if pname in ("K1", "K3"):
                    pa, pb = 0, 1
                    vals = exact_S(pname)[(0, 1)] if pname == "K3" else {0}
                else:
                    special_port = 0 if pname == "H7" else 2
                    other_ports = [p for p in range(3) if p != special_port]
                    other_slots = [s for s in range(3) if s != special]
                    slot2port = {special: special_port}
                    for s, p in zip(other_slots, other_ports):
                        slot2port[s] = p
                    pa = slot2port[slot[(v, prev)]]; pb = slot2port[slot[(v, nxt)]]
                    vals = exact_S(pname)[tuple(sorted((pa, pb)))]
                sums = {s + t for s in sums for t in vals}
                sumsize += OPTIONS[o][1]
                sumlo += OPTIONS[o][3](unused, OPTIONS[o][2])
            exact_bad = any(T - L in sums for T in (4, 8, 16))
            interval_bad = any(not (sumsize <= T - 1 or sumlo >= T - L + 1)
                               for T in (4, 8, 16) if T - L + 1 > 0)
            assert exact_bad == interval_bad, (c, asg, sums, sumsize, sumlo)
            bad_exact_total += exact_bad; bad_interval_total += interval_bad
    print(f"random cross-check {trials} assignments: bad cycles exact={bad_exact_total} interval={bad_interval_total} OK")

if __name__ == "__main__":
    interval_check_random()
    # Petersen witness from DFS asg=5566654122 (option indices)
    pet = [[] for _ in range(10)]
    es = []
    for i in range(5):
        es += [(i, (i+1) % 5), (i, i+5), (5+i, 5+(i+2) % 5)]
    for a, b in es:
        pet[a].append(b); pet[b].append(a)
    # NOTE: DFS asg refers to geng ordering of Petersen, not this ordering; use SAT witness instead:
    # SAT: ['H8@2','H8@0','H7@1','H8@1','K3','H7@0','H7@2','H8@2','H8@1','H8@1']
    name2idx = {OPTIONS[o][0]: o for o in range(NO)}
    asg = [name2idx[s] for s in ['H8@2','H8@0','H7@1','H8@1','K3','H7@0','H7@2','H8@2','H8@1','H8@1']]
    n, edges = expand(pet, asg)
    print("petersen witness n=", n, count_cycles(n, edges))
    # negative control: flip one orientation
    asg2 = asg[:]; asg2[0] = name2idx['H8@0']
    n2, e2 = expand(pet, asg2)
    print("tampered witness n=", n2, count_cycles(n2, e2))
    # Heawood 79 witness from SAT
    hea = [[] for _ in range(14)]
    es = [(i, (i+1) % 14) for i in range(14)] + [(i, (i+5) % 14) for i in range(0, 14, 2)]
    for a, b in es:
        hea[a].append(b); hea[b].append(a)
    asg = [name2idx[s] for s in ['K3','H7@1','H7@2','K3','H7@2','H7@0','K3','H8@1','K1','H8@0','K3','H7@1','H7@1','H8@2']]
    n, edges = expand(hea, asg)
    print("heawood witness n=", n, count_cycles(n, edges))
