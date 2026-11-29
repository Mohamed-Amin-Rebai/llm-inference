import json, random, sys
n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
random.seed(7)
words = ("river stone engine garden market window copper signal harbor lantern forest bridge "
         "cotton valley anchor meadow thunder pencil marble orchard compass ribbon glacier "
         "velvet falcon quarry saddle timber whistle yellow zenith amber basalt candle").split()
prefix = "You are a helpful assistant. Background notes: " + " ".join(random.choice(words) for _ in range(700)) + ". Answer the question briefly. Question: "
with open(sys.argv[2], "w") as f:
    for i in range(n):
        f.write(json.dumps({"text": prefix + f"What is fact number {i} about topic {random.randint(1000, 9999)}?"}) + "\n")
