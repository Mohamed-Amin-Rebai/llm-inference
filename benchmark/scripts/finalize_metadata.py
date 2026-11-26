#!/usr/bin/env python3
"""Complete <run_dir>/metadata.json from the aiperf result JSON and nvidia-smi."""
import json, os, re, subprocess, sys
d = sys.argv[1]
mf, jf = os.path.join(d, "metadata.json"), os.path.join(d, "profile_export_aiperf.json")
m, j = json.load(open(mf)), json.load(open(jf))
w, h = m.setdefault("workload", {}), m.setdefault("hardware", {})
w["aiperf_version"] = j.get("aiperf_version") or w.get("aiperf_version")
w["run_start"], w["run_end"] = j.get("start_time"), j.get("end_time")
if m.get("backfilled") and j.get("start_time"):
    m["date_utc"] = j["start_time"]
try: out = subprocess.check_output(["nvidia-smi"], text=True, stderr=subprocess.DEVNULL)
except Exception: out = ""
def g(p):
    x = re.search(p, out); return x.group(1) if x else None
if "driver" in h: h["driver_kmd"] = h.pop("driver")
h["nvidia_smi_version"] = g(r"NVIDIA-SMI\s+(\S+)")
h["cuda_umd"] = g(r"CUDA UMD Version:\s+(\S+)")
h["queried_at"] = "backfill time" if m.get("backfilled") else "run time"
json.dump(m, open(mf, "w"), indent=2)
