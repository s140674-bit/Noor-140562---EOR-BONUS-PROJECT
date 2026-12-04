"""Checks that calc.js (website) and app.py calc() (Python) give identical results. Needs Node.js (optional, free)."""
import json, subprocess, sys, app
cases = [{}, {"mu_o": 18}, {"k": 50}, {"f_sigma": 0.1}, {"mu_inj": 4}, {"mu_inj": 8, "q": 150}, {"Ev": 1.0}, {"Ev": 0},
         {"mu_o": 40, "k": 30, "q": 300}, {"k": 0}, {"Ev": 1.2}, {"Sor": 0.9}, {"mu_o": 17, "k": 90}]
js = "const E=require('./calc.js');console.log(JSON.stringify(%s.map(c=>E.calc(c))))" % json.dumps(cases)
out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
def same(a, b):
    if isinstance(a, dict): return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and abs(a - b) <= 1e-9 * max(1, abs(a))
    return a == b
bad = 0
for c, j in zip(cases, out):
    p = json.loads(json.dumps(app.calc(c)))
    if not p.get("ok") and not j.get("ok"):
        ok = len(p["errors"]) == len(j["errors"])
    else:
        ok = same(p, j)
    bad += not ok; print("PASS " if ok else "FAIL ", c)
print("PARITY OK" if not bad else "PARITY FAILED"); sys.exit(bad > 0)
