import sys, json, urllib.request, collections

URL = "http://10.43.88.38:8081/v1/chat/completions"
MODEL = "LiquidAI/LFM2.5-2.6B"
import time
RUN = int(time.time())
TURNS = ["Name one planet.", "Name another one.", "Name a third one."]

def post(msgs, token):
    h = {"Content-Type": "application/json"}
    if token:
        h["x-session-token"] = token
    body = json.dumps({"model": MODEL, "messages": msgs, "max_tokens": 512}).encode()
    r = urllib.request.urlopen(urllib.request.Request(URL, body, h), timeout=120)
    d = json.loads(r.read())
    return d["choices"][0]["message"].get("content") or "", r.headers.get("x-session-token")

def run(mode, n):
    same, total = 0, 0
    pods = collections.Counter()
    for s in range(n):
        msgs, tok, prev = [], None, None
        pre = "Run %d session %d seed %d. " % (RUN, s, s * 7919)
        for i, t in enumerate(TURNS):
            msgs.append({"role": "user", "content": pre + t})
            ans, new = post(msgs, tok if mode == "echo" else None)
            msgs.append({"role": "assistant", "content": ans})
            if mode == "echo":
                tok = new
            pods[new] += 1
            if i > 0:
                total += 1
                same += (new == prev)
            prev = new
    print(mode, "same_pod", same, "of", total)
    print("turns per pod", sorted(pods.values()))

if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]))
