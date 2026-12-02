#!/usr/bin/env bash
# Create or update Secret backend-secret from backend/.env. Run from repo root.
set -euo pipefail
python3 - <<'PY' | kubectl apply -f -
import json, base64
keep = ["DATABASE_URL", "CLERK_JWKS_URL", "CLERK_ISSUER"]
d = {}
for l in open("backend/.env"):
    l = l.strip()
    if "=" in l and not l.startswith("#"):
        k, v = l.split("=", 1)
        if k in keep:
            d[k] = v.strip().strip('"').strip("'")
assert set(d) == set(keep), "missing keys: %s" % (set(keep) - set(d))
assert not d["CLERK_ISSUER"].endswith("/"), "CLERK_ISSUER trailing slash"
enc = {k: base64.b64encode(v.encode()).decode() for k, v in d.items()}
print(json.dumps({"apiVersion": "v1", "kind": "Secret",
  "metadata": {"name": "backend-secret", "namespace": "app"}, "data": enc}))
PY
