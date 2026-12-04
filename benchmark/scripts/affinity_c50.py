import json, sys, time, urllib.request
MODEL = "LiquidAI/LFM2.5-2.6B"

def req(url, text, tok):
    body = {"model": MODEL, "messages": [{"role": "user", "content": text}],
            "max_tokens": 128, "ignore_eos": True, "stream": True,
            "stream_options": {"include_usage": True}}
    h = {"Content-Type": "application/json"}
    if tok:
        h["x-session-token"] = tok
    t0 = time.time()
    ttft, ntok = None, 0
    r = urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), h), timeout=300)
    new = r.headers.get("x-session-token")
    for line in r:
        if not line.startswith(b"data: ") or line.startswith(b"data: [DONE]"):
            continue
        d = json.loads(line[6:])
        ch = d.get("choices") or []
        if ttft is None and ch:
            dl = ch[0].get("delta") or {}
            if dl.get("content") or dl.get("reasoning_content") or dl.get("reasoning"):
                ttft = time.time() - t0
        if d.get("usage"):
            ntok = d["usage"]["completion_tokens"]
    return new, ttft, ntok, time.time() - t0

import threading, concurrent.futures as cf
def pct(v, p):
    s = sorted(v)
    return s[min(len(s) - 1, int(p / 100 * len(s)))] if s else None

def session(url, mode, s, res, lock):
    tok = None
    for i, t in enumerate(s["turns"]):
        if i:
            time.sleep(t["delay"] / 1000)
        try:
            new, ttft, n, lat = req(url, t["text"], tok if mode == "echo" else None)
            if mode == "echo" and new:
                tok = new
            with lock:
                res.append((ttft, n, lat, True))
        except Exception as e:
            print("ERR", s["session_id"], i, str(e)[:80], file=sys.stderr)
            with lock:
                res.append((None, 0, 0, False))
            return

def main(url, mode, inp, out, conc):
    ss = [json.loads(l) for l in open(inp)]
    total = sum(len(s["turns"]) for s in ss)
    res, lock = [], threading.Lock()
    t0 = time.time()
    with cf.ThreadPoolExecutor(conc) as ex:
        list(ex.map(lambda s: session(url, mode, s, res, lock), ss))
    wall = time.time() - t0
    ok = [r for r in res if r[3]]
    tt = [r[0] * 1000 for r in ok if r[0] is not None]
    la = [r[2] * 1000 for r in ok]
    avg = lambda v: sum(v) / len(v) if v else None
    d = {"time_to_first_token": {"avg": avg(tt), "p99": pct(tt, 99)},
         "output_token_throughput": {"avg": sum(r[1] for r in ok) / wall},
         "request_latency": {"avg": avg(la), "p99": pct(la, 99)},
         "request_error_rate": {"avg": 100 * (total - len(ok)) / total}}
    json.dump(d, open(out + "/profile_export_aiperf.json", "w"))
    print(mode, "ok", len(ok), "of", total, "wall %.0fs" % wall, d)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
