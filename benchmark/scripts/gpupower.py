#!/usr/bin/env python3
"""Power and energy per token under load (util>50%) for all runs (old 4-column and new gpu.csv). Needs results/configs.csv."""
import csv, glob, os, statistics as st
R = os.path.dirname(os.path.abspath(__file__)) + "/.."
tps = {(r["tag"], int(r["concurrency"])): float(r["output_tps"]) for r in csv.DictReader(open(R + "/results/configs.csv"))}
f = lambda x, u="": float(x.replace(u, "").strip())
g = {}
for d in sorted(glob.glob(R + "/artifacts/*-c*-r*")):
    p = d + "/gpu.csv"
    if not os.path.isfile(p): continue
    for r in list(csv.reader(open(p)))[1:]:
        try:
            if f(r[1], "%") > 50:
                tag, rest = os.path.basename(d).rsplit("-c", 1)
                k = (tag, int(rest.split("-r")[0])); g.setdefault(k, ([], []))
                g[k][0].append(f(r[1], "%")); g[k][1].append(f(r[3], "W"))
        except (ValueError, IndexError): pass
print("group | util % | power W | tok/s | J/token")
for k, (u, p) in sorted(g.items()):
    t = tps.get(k); print("%s c%d | %.1f | %.1f | %s | %s" % (k[0], k[1], st.mean(u), st.mean(p), "%.1f" % t if t else "-", "%.3f" % (st.mean(p) / t) if t else "-"))
