import re, subprocess
NS = "llm-kserve"
sel = ["-l", "app=isvc.lfm-predictor", "--field-selector=status.phase=Running"]
pods = subprocess.check_output(["kubectl", "-n", NS, "get", "pod"] + sel + ["-o", "name"], text=True).split()
code = "import urllib.request as u;print(u.urlopen('http://localhost:8080/metrics').read().decode())"
for p in sorted(pods):
    cmd = ["kubectl", "-n", NS, "exec", p, "-c", "kserve-container", "--", "python3", "-c", code]
    t = subprocess.check_output(cmd, text=True)
    q = re.search(r"^vllm:prefix_cache_queries_total\{[^}]*\} (\S+)", t, re.M).group(1)
    h = re.search(r"^vllm:prefix_cache_hits_total\{[^}]*\} (\S+)", t, re.M).group(1)
    print(p, q, h)
