#!/usr/bin/env python3
"""GPU state per run group (needs the extended gpu.csv). Usage: gpustate.py [tag-prefix]"""
import csv, glob, os, sys, collections, statistics as st
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "artifacts")
pref = sys.argv[1] if len(sys.argv) > 1 else ""
f = lambda x, u="": float(x.replace(u, "").strip())
groups = {}
for d in sorted(glob.glob(os.path.join(ART, pref + "*-c*-r*"))):
    gp = os.path.join(d, "gpu.csv")
    if not os.path.isfile(gp): continue
    rows = []
    for r in list(csv.reader(open(gp)))[1:]:
        try:
            if len(r) >= 9 and f(r[1], "%") > 50: rows.append(r)
        except ValueError: pass
    if not rows: continue
    tag, rest = os.path.basename(d).rsplit("-c", 1)
    g = groups.setdefault((tag, int(rest.split("-r")[0])), dict(sm=[], mem=[], pw=[], tp=[], vr=[], ps=collections.Counter(), th=collections.Counter(), idle=[]))
    g["sm"] += [f(r[4], "MHz") for r in rows]; g["mem"] += [f(r[5], "MHz") for r in rows]
    g["pw"] += [f(r[3], "W") for r in rows]; g["tp"] += [f(r[6]) for r in rows]; g["vr"] += [f(r[2], "MiB") for r in rows]
    g["ps"].update(r[7].strip() for r in rows); g["th"].update(r[8].strip() for r in rows)
    ip = os.path.join(d, "gpu_idle.csv")
    if os.path.isfile(ip):
        ir = list(csv.reader(open(ip)))
        if len(ir) > 1: g["idle"].append("%s/%s/%s" % (ir[1][0].strip(), ir[1][1].strip(), ir[1][5].strip()))
print("group | SM MHz | mem MHz | power W | temp C | VRAM MiB | pstate | throttle | pre-run (pstate/SM/VRAM)")
for (tag, c), g in sorted(groups.items()):
    print("%s c%d | %.0f | %.0f | %.1f | %.0f | %.0f | %s | %s | %s" % (tag, c, st.mean(g["sm"]), st.mean(g["mem"]), st.mean(g["pw"]), st.mean(g["tp"]), st.mean(g["vr"]),
          g["ps"].most_common(1)[0][0], g["th"].most_common(1)[0][0], ", ".join(g["idle"][:2])))
