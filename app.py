"""EOR screening tool - PNGE5212 bonus project (Case C: student ID ends in 2).
Standard library only (Python 3.8+).
  python app.py            start the website at http://localhost:8000
  python app.py --test     run the four required tool checks
  python app.py --studies  save the required studies to saved_outputs/
All equations live in calc() below. Defaults live in BASE. Units: cP, mD, m3/day, MPa, reservoir m3.
"""
import csv, json, os, sys, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- Declared inputs: Case C baseline + common data (brief, p.3) ----
BASE = {
    "mu_o": 12.0, "k": 100.0, "q": 100.0, "mu_inj": None,  # mu_inj None = auto (lowest feasible)
    "Ev": 0.60, "f_sigma": 1.0,
    "Vp": 100000.0, "Soi": 0.70, "Sor": 0.25, "Bo": 1.20,
    "mu_w": 1.0, "krw_end": 0.30, "kro_end": 0.80,
    "sw_star": 0.50, "krw_s": 0.10, "kro_s": 0.30,
    "dp_ref": 0.50, "mu_ref": 1.0, "k_ref": 100.0, "q_ref": 100.0, "dp_max": 4.0,
}
TRIALS = [1, 2, 4, 6, 8, 10]  # cP; 1 cP = water baseline
POSITIVE = ["mu_o", "k", "q", "f_sigma", "Vp", "Bo", "mu_w", "krw_end", "kro_end", "krw_s", "kro_s",
            "dp_ref", "mu_ref", "k_ref", "q_ref", "dp_max"]


def le(a, b):  # a <= b with a tiny tolerance so equality at a limit counts as feasible
    return a <= b + 1e-9 * max(1.0, abs(b))


def isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")


def validate(P):
    e = []
    for n in POSITIVE + (["mu_inj"] if P.get("mu_inj") is not None else []):
        if not isnum(P.get(n)) or P[n] <= 0:
            e.append(f"{n} must be a finite number greater than 0 (got {P.get(n)!r}).")
    if not isnum(P.get("Ev")) or not 0 <= P["Ev"] <= 1:
        e.append(f"Ev must be between 0 and 1 (got {P.get('Ev')!r}).")
    if not (isnum(P.get("Soi")) and isnum(P.get("Sor")) and 0 <= P["Sor"] <= P["Soi"] <= 1 and P["Soi"] > 0):
        e.append("Saturations must satisfy 0 <= Sor <= Soi <= 1 and Soi > 0.")
    if not isnum(P.get("sw_star")) or not 0 < P["sw_star"] < 1:
        e.append("sw_star must be between 0 and 1.")
    return e


def calc(inputs):
    P = dict(BASE); P.update(inputs)
    err = validate(P)
    if err:
        return {"ok": False, "errors": err}
    g = P.__getitem__
    # Module 1: oil inventory (reservoir m3)
    N0 = g("Vp") * g("Soi")
    prod = g("Vp") * g("Ev") * (g("Soi") - g("Sor"))
    rc = g("Vp") * g("Ev") * g("Sor")
    ru = g("Vp") * (1 - g("Ev")) * g("Soi")
    ED = (g("Soi") - g("Sor")) / g("Soi")
    inv = {"N0": N0, "produced": prod, "resid_contacted": rc, "bypassed": ru, "closure": N0 - prod - rc - ru,
           "Np_st": prod / g("Bo"), "ED": ED, "E": g("Ev") * ED, "Ev": g("Ev")}
    # Module 2: endpoint mobility ratio and local fractional flow
    lam_w = lambda mu: g("k") * g("krw_end") / mu          # behind front, mD/cP
    lam_o = g("k") * g("kro_end") / g("mu_o")               # ahead of front, mD/cP
    M = lambda mu: lam_w(mu) / lam_o
    fw = lambda mu: (g("krw_s") / mu) / (g("krw_s") / mu + g("kro_s") / g("mu_o"))  # same Sw*, no gravity/Pc
    mu_min = g("krw_end") * g("mu_o") / g("kro_end")        # M = 1
    # Module 3: pressure (Darcy scaling), MPa
    cq = g("dp_ref") / g("mu_ref") * g("k_ref") / g("k") / g("q_ref")   # MPa per cP per (m3/day)
    dp = lambda mu, q=None: cq * (g("q") if q is None else q) * mu
    mu_max = g("dp_max") / (cq * g("q"))
    nonempty = le(mu_min, mu_max)
    rows = []
    for mu in TRIALS:
        okM, okP = le(M(mu), 1.0), le(dp(mu), g("dp_max"))
        rows.append({"mu": mu, "M": M(mu), "dp": dp(mu), "margin": g("dp_max") - dp(mu), "okM": okM, "okP": okP, "feasible": okM and okP})
    lowest = next((r["mu"] for r in rows if r["feasible"]), None)
    extra = None
    if nonempty and lowest is None:
        extra = (mu_min + mu_max) / 2
    mu_sel = g("mu_inj") if P["mu_inj"] is not None else (lowest if lowest is not None else extra)
    sel = None
    if mu_sel is not None:
        sel = {"mu": mu_sel, "auto": P["mu_inj"] is None, "M": M(mu_sel), "fw": fw(mu_sel), "dp": dp(mu_sel),
               "margin": g("dp_max") - dp(mu_sel), "okM": le(M(mu_sel), 1.0), "okP": le(dp(mu_sel), g("dp_max"))}
    qmax = g("dp_max") / (cq * mu_min)   # largest rate at which any mu can satisfy both limits (mu = mu_min)
    xmax = 1.3 * max(mu_min, min(mu_max, 60.0), 10.0)
    xs = [xmax * i / 100 for i in range(1, 101)]
    return {"ok": True, "inventory": inv,
            "mobility": {"lam_o": lam_o, "mu_min": mu_min, "M_water": M(g("mu_w")), "fw_water": fw(g("mu_w")), "lam_w_water": lam_w(g("mu_w"))},
            "pressure": {"cq": cq, "mu_max": mu_max, "nonempty": nonempty, "rows": rows, "lowest": lowest, "extra": extra,
                         "extra_check": None if extra is None else {"M": M(extra), "dp": dp(extra)},
                         "qmax": qmax, "at_qmax": {"M": M(mu_min), "dp": dp(mu_min, qmax), "margin": g("dp_max") - dp(mu_min, qmax)}},
            "selected": sel, "capillary": {"ratio": g("f_sigma")},
            "curve": {"mu": xs, "M": [M(x) for x in xs], "dp": [dp(x) for x in xs]}, "limits": {"dp_max": g("dp_max")}}


# ---- Required tool checks: python app.py --test ----
def run_tests():
    ok = True
    def chk(name, cond):
        nonlocal ok; ok &= bool(cond); print(("PASS  " if cond else "FAIL  ") + name)
    ref = calc({"mu_o": 12, "k": 100, "q": 100})["pressure"]["cq"] * 100 * 1.0
    chk(f"Reference pressure: expected 0.50 MPa, calculated {ref:.4f}", abs(ref - 0.5) < 1e-12)
    r = calc({"Ev": 1.0})["inventory"]
    chk(f"Ev = 1: closure = {r['closure']:.3g}, bypassed = {r['bypassed']:.3g}, E = ED ({r['E']:.4f} vs {r['ED']:.4f})",
        abs(r["closure"]) < 1e-6 and r["bypassed"] == 0 and abs(r["E"] - r["ED"]) < 1e-12)
    a, b = calc({"mu_inj": 4}), calc({"mu_inj": 8})
    chk("Double mu_inj: M halves and dp doubles",
        abs(b["selected"]["M"] - a["selected"]["M"] / 2) < 1e-12 and abs(b["selected"]["dp"] - 2 * a["selected"]["dp"]) < 1e-12)
    chk("Invalid input k = 0 is rejected", calc({"k": 0})["ok"] is False)
    chk("Invalid input Ev = 1.2 is rejected", calc({"Ev": 1.2})["ok"] is False)
    q = calc({"k": 50})["pressure"]
    chk(f"Rate ceiling reproduces limits (M={q['at_qmax']['M']:.6f}, margin={q['at_qmax']['margin']:.2e})",
        abs(q["at_qmax"]["M"] - 1) < 1e-9 and abs(q["at_qmax"]["margin"]) < 1e-9)
    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    return ok


# ---- Required studies: python app.py --studies ----
def run_studies():
    studies = {"Baseline": {}, "Oil viscosity +50%": {"mu_o": BASE["mu_o"] * 1.5},
               "Permeability -50%": {"k": BASE["k"] * 0.5}, "IFT multiplier 0.10": {"f_sigma": 0.10}}
    out, rows = {}, []
    for name, ch in studies.items():
        r = calc(ch); out[name] = {"changed_inputs": ch, "results": r}
        p, s = r["pressure"], r["selected"] or {}
        rows.append([name, json.dumps(ch), r["mobility"]["mu_min"], p["mu_max"], p["nonempty"], p["lowest"], p["extra"],
                     s.get("mu"), s.get("M"), s.get("fw"), s.get("dp"), s.get("margin"), p["qmax"], r["capillary"]["ratio"]])
    os.makedirs(os.path.join(HERE, "saved_outputs"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "saved_outputs", "studies.json"), "w"), indent=2)
    with open(os.path.join(HERE, "saved_outputs", "studies_summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["study", "changed_inputs", "mu_min_cP", "mu_max_cP", "interval_nonempty", "lowest_feasible_trial_cP",
                    "extra_cP", "selected_cP", "M", "fw_local", "dp_MPa", "margin_MPa", "qmax_m3_per_day", "pc_ratio"])
        w.writerows(rows)
    print("Saved saved_outputs/studies.json and studies_summary.csv")


# ---- Web server ----
class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        elif self.path == "/calc.js":
            self._send(200, open(os.path.join(HERE, "calc.js"), "rb").read(), "application/javascript; charset=utf-8")
        elif self.path == "/api/defaults":
            self._send(200, json.dumps({"base": BASE, "trials": TRIALS}).encode(), "application/json")
        else:
            self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/calc":
            return self._send(404, b"Not found", "text/plain")
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            res = calc(data)
        except Exception as ex:
            res = {"ok": False, "errors": [f"Could not read inputs: {ex}"]}
        self._send(200, json.dumps(res).encode(), "application/json")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    if "--test" in sys.argv:
        sys.exit(0 if run_tests() else 1)
    if "--studies" in sys.argv:
        run_studies(); sys.exit(0)
    port = 8000
    while True:
        try:
            srv = HTTPServer(("127.0.0.1", port), H); break
        except OSError:
            port += 1
    print(f"EOR tool running at http://localhost:{port}  (Ctrl+C to stop)")
    try:
        webbrowser.open(f"http://localhost:{port}")
    except Exception:
        pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
