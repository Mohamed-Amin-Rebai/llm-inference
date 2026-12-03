import json, random, sys
n, out, seed, k = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rng = random.Random(seed)
words = ("river stone engine garden market window copper signal harbor lantern forest bridge "
         "cotton valley anchor meadow thunder pencil marble orchard compass ribbon glacier "
         "velvet falcon quarry saddle timber whistle yellow zenith amber basalt candle").split()
prefixes = ["You are a helpful assistant. Background notes %d-%d: " % (seed, j)
            + " ".join(rng.choice(words) for _ in range(700))
            + ". Answer briefly. " for j in range(k)]
with open(out, "w") as f:
    for i in range(n):
        base = prefixes[rng.randrange(k)]
        turns, text = [], base
        for t in range(3):
            text += f"Question {t+1} about topic {rng.randint(1000, 9999)}? "
            turns.append({"text": text, "delay": 0 if t == 0 else 500})
        f.write(json.dumps({"session_id": f"s{seed}-{i}", "turns": turns}) + "\n")
