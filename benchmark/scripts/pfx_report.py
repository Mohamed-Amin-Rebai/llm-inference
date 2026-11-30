import json, sys
o = sys.argv[1]
def rd(f):
    return {l.split()[0]: [float(x) for x in l.split()[1:]] for l in open(f)}
a, b = rd(o + "/snap0.txt"), rd(o + "/snap1.txt")
tq = th = 0
for p in sorted(a):
    q = b[p][0] - a[p][0]
    h = b[p][1] - a[p][1]
    tq += q
    th += h
    print(p, "tokens queried", int(q), "hit", int(h), "rate %.1f%%" % (100 * h / q if q else 0))
print("total hit rate %.1f%%" % (100 * th / tq if tq else 0))
d = json.load(open(o + "/profile_export_aiperf.json"))
def g(k, s):
    return (d.get(k) or {}).get(s)
print("ttft avg", g("time_to_first_token", "avg"), "p99", g("time_to_first_token", "p99"))
print("tok/s", g("output_token_throughput", "avg"), "req lat avg", g("request_latency", "avg"))
print("err%", g("request_error_rate", "avg"))
