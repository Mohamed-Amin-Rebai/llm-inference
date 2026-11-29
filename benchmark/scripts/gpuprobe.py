#!/usr/bin/env python3
"""20 s probe: GPU copy bandwidth, bf16 matmul throughput, CUDA launch latency, CPU loop speed. Appends to results/probes.jsonl. Usage: gpuprobe.py <label>"""
import time, sys, json, os, datetime, subprocess, statistics as st, torch
label = sys.argv[1] if len(sys.argv) > 1 else "probe"
sync = torch.cuda.synchronize
x = torch.empty(2**29, dtype=torch.uint8, device="cuda"); y = torch.empty_like(x)
for _ in range(5): y.copy_(x)
bw = []
for _ in range(5):
    sync(); t = time.perf_counter()
    for _ in range(40): y.copy_(x)
    sync(); bw.append(2 * x.numel() * 40 / (time.perf_counter() - t) / 1e9)
a = torch.randn(8192, 8192, dtype=torch.bfloat16, device="cuda"); b = torch.randn_like(a)
for _ in range(3): a @ b
mm = []
for _ in range(5):
    sync(); t = time.perf_counter()
    for _ in range(20): a @ b
    sync(); mm.append(2 * 8192**3 * 20 / (time.perf_counter() - t) / 1e12)
z = torch.ones(1024, device="cuda"); lat = []
for _ in range(5):
    sync(); t = time.perf_counter()
    for _ in range(5000): z.add_(1)
    sync(); lat.append((time.perf_counter() - t) / 5000 * 1e6)
cpu = []
for _ in range(3):
    t = time.perf_counter(); s = 0
    for i in range(3_000_000): s += i
    cpu.append(time.perf_counter() - t)
smi = subprocess.run(["nvidia-smi", "--query-gpu=pstate,clocks.sm,clocks.mem,clocks.max.sm,clocks.max.mem,power.draw,temperature.gpu,memory.used", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
r = dict(label=label, time=datetime.datetime.now().isoformat(timespec="seconds"), wsl_uptime_s=float(open("/proc/uptime").read().split()[0]),
         copy_GBps=round(st.median(bw), 1), copy_min=round(min(bw), 1), matmul_TFLOPS=round(st.median(mm), 1), matmul_min=round(min(mm), 1),
         launch_us=round(st.median(lat), 2), cpu_loop_s=round(st.median(cpu), 3), smi=smi)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "probes.jsonl"), "a").write(json.dumps(r) + "\n")
print(json.dumps(r, indent=1))
