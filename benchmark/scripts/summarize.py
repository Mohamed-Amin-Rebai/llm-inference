#!/usr/bin/env python3
"""Build results/runs.csv (one row per run) and results/configs.csv (mean of repetitions) from artifacts/."""
import csv, glob, json, os, shutil, statistics as st
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ART, RES = os.path.join(ROOT, "artifacts"), os.path.join(ROOT, "results")
KEEP = ["metadata.json", "profile_export_aiperf.json", "gpu.csv", "gpu_idle.csv"]
def m(j, k, s="avg"):
    v = j.get(k); return v.get(s) if isinstance(v, dict) else None
def gpu(path):
    u, mem, p = [], [], []
    try:
        for r in list(csv.reader(open(path)))[1:]:
            try:
                u.append(float(r[1].replace("%", ""))); mem.append(float(r[2].replace("MiB", ""))); p.append(float(r[3].replace("W", "")))
            except (ValueError, IndexError): pass
    except FileNotFoundError: pass
    return (round(st.mean(u), 1), round(st.mean(mem)), round(max(mem)), round(st.mean(p), 1)) if u else (None,) * 4
runs, units = [], None
for d in sorted(glob.glob(os.path.join(ART, "*-c*-r*"))):
    jf = os.path.join(d, "profile_export_aiperf.json")
    if not os.path.isfile(jf): continue
    j = json.load(open(jf))
    units = units or {k: j[k].get("unit") for k in ("time_to_first_token", "inter_token_latency", "request_latency", "output_token_throughput", "benchmark_duration")}
    mf = os.path.join(d, "metadata.json"); meta = json.load(open(mf)) if os.path.isfile(mf) else {}
    rid = os.path.basename(d); tag, rest = rid.rsplit("-c", 1); conc, rep = rest.split("-r")
    ug, ma, mx, pw = gpu(os.path.join(d, "gpu.csv")); ss = meta.get("serving_stack", {})
    runs.append(dict(tag=tag, stack=ss.get("stack"), replicas_loaded=ss.get("replicas_loaded_on_gpu"), concurrency=int(conc), rep=int(rep),
        ttft_avg=m(j, "time_to_first_token"), ttft_p50=m(j, "time_to_first_token", "p50"), ttft_p99=m(j, "time_to_first_token", "p99"),
        itl_avg=m(j, "inter_token_latency"), latency_avg=m(j, "request_latency"), latency_p99=m(j, "request_latency", "p99"),
        output_tps=m(j, "output_token_throughput"), req_per_s=m(j, "request_throughput"), tps_per_user=m(j, "output_token_throughput_per_user"),
        isl=m(j, "input_sequence_length"), osl=m(j, "output_sequence_length"), reasoning_tokens=m(j, "usage_reasoning_tokens"),
        error_rate_pct=m(j, "request_error_rate"), osl_mismatch=m(j, "osl_mismatch_count"), completed=m(j, "completed_request_count"),
        duration_s=m(j, "benchmark_duration"), gpu_util_avg_pct=ug, gpu_mem_avg_mib=ma, gpu_mem_max_mib=mx, gpu_power_avg_w=pw))
    out = os.path.join(RES, rid); os.makedirs(out, exist_ok=True)
    for f in KEEP:
        if os.path.isfile(os.path.join(d, f)): shutil.copy2(os.path.join(d, f), out)
def num(x): return isinstance(x, (int, float))
groups = {}
for r in runs: groups.setdefault((r["tag"], r["concurrency"]), []).append(r)
cfg = []
for (tag, c), rs in sorted(groups.items()):
    row = dict(tag=tag, concurrency=c, runs=len(rs), stack=rs[0]["stack"], replicas_loaded=rs[0]["replicas_loaded"])
    for k in rs[0]:
        if k in ("tag", "stack", "concurrency", "rep", "replicas_loaded"): continue
        v = [r[k] for r in rs if num(r[k])]; row[k] = round(st.mean(v), 2) if v else None
    t = [r["output_tps"] for r in rs if num(r["output_tps"])]
    row["output_tps_spread_pct"] = round((max(t) - min(t)) / st.mean(t) * 100, 2) if t else None
    cfg.append(row)
for name, rows in (("runs.csv", runs), ("configs.csv", cfg)):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("units:", units)
for r in cfg: print(f'{r["tag"]:28s} c{r["concurrency"]:<3d} runs={r["runs"]} ttft={r["ttft_avg"]} itl={r["itl_avg"]} tps={r["output_tps"]} rps={r["req_per_s"]} err={r["error_rate_pct"]} osl_mis={r["osl_mismatch"]} spread={r["output_tps_spread_pct"]}%')
