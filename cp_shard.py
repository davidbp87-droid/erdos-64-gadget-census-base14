import sys
from census64 import decode_g6
from census64_cp import min_design
cap = int(sys.argv[1])
for line in sys.stdin:
    g6 = line.strip()
    if not g6:
        continue
    adj = decode_g6(g6)
    r = min_design(adj, cap=cap, workers=1, time_limit=600.0)
    print(g6, r["status"], r["n"], round(r["time_s"], 2),
          "".join(str(o) for o in r["asg"]) if r["asg"] else "-", flush=True)
