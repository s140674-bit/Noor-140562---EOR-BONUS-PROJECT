/* EOR screening tool - calculation logic (browser version, used by index.html and GitHub Pages).
   Mirrors app.py calc() exactly; parity_check.py compares the two. Units: cP, mD, m3/day, MPa, reservoir m3. */
const EOR = (() => {
  // Declared inputs: Case C baseline (student ID ends in 2) + common data from the brief
  const BASE = {
    mu_o: 12.0, k: 100.0, q: 100.0, mu_inj: null, Ev: 0.60, f_sigma: 1.0,
    Vp: 100000.0, Soi: 0.70, Sor: 0.25, Bo: 1.20,
    mu_w: 1.0, krw_end: 0.30, kro_end: 0.80, sw_star: 0.50, krw_s: 0.10, kro_s: 0.30,
    dp_ref: 0.50, mu_ref: 1.0, k_ref: 100.0, q_ref: 100.0, dp_max: 4.0
  };
  const TRIALS = [1, 2, 4, 6, 8, 10]; // cP; 1 cP = water baseline
  const POSITIVE = ["mu_o", "k", "q", "f_sigma", "Vp", "Bo", "mu_w", "krw_end", "kro_end", "krw_s", "kro_s",
    "dp_ref", "mu_ref", "k_ref", "q_ref", "dp_max"];
  const le = (a, b) => a <= b + 1e-9 * Math.max(1, Math.abs(b)); // equality at a limit counts as feasible
  const isnum = v => typeof v === "number" && Number.isFinite(v);

  function validate(P) {
    const e = [];
    for (const n of POSITIVE.concat(P.mu_inj != null ? ["mu_inj"] : []))
      if (!isnum(P[n]) || P[n] <= 0) e.push(`${n} must be a finite number greater than 0 (got ${P[n]}).`);
    if (!isnum(P.Ev) || P.Ev < 0 || P.Ev > 1) e.push(`Ev must be between 0 and 1 (got ${P.Ev}).`);
    if (!(isnum(P.Soi) && isnum(P.Sor) && 0 <= P.Sor && P.Sor <= P.Soi && P.Soi <= 1 && P.Soi > 0))
      e.push("Saturations must satisfy 0 <= Sor <= Soi <= 1 and Soi > 0.");
    if (!isnum(P.sw_star) || !(P.sw_star > 0 && P.sw_star < 1)) e.push("sw_star must be between 0 and 1.");
    return e;
  }

  function calc(inputs) {
    const P = Object.assign({}, BASE, inputs);
    const err = validate(P);
    if (err.length) return { ok: false, errors: err };
    // Module 1: oil inventory (reservoir m3)
    const N0 = P.Vp * P.Soi, prod = P.Vp * P.Ev * (P.Soi - P.Sor);
    const rc = P.Vp * P.Ev * P.Sor, ru = P.Vp * (1 - P.Ev) * P.Soi, ED = (P.Soi - P.Sor) / P.Soi;
    const inventory = { N0, produced: prod, resid_contacted: rc, bypassed: ru, closure: N0 - prod - rc - ru,
      Np_st: prod / P.Bo, ED, E: P.Ev * ED, Ev: P.Ev };
    // Module 2: endpoint mobility ratio and local fractional flow
    const lam_w = mu => P.k * P.krw_end / mu;           // behind front, mD/cP
    const lam_o = P.k * P.kro_end / P.mu_o;             // ahead of front, mD/cP
    const M = mu => lam_w(mu) / lam_o;
    const fw = mu => (P.krw_s / mu) / (P.krw_s / mu + P.kro_s / P.mu_o); // same Sw*, no gravity/Pc
    const mu_min = P.krw_end * P.mu_o / P.kro_end;      // M = 1
    // Module 3: pressure (Darcy scaling), MPa
    const cq = P.dp_ref / P.mu_ref * P.k_ref / P.k / P.q_ref; // MPa per cP per (m3/day)
    const dp = (mu, q) => cq * (q === undefined ? P.q : q) * mu;
    const mu_max = P.dp_max / (cq * P.q);
    const nonempty = le(mu_min, mu_max);
    const rows = TRIALS.map(mu => {
      const okM = le(M(mu), 1), okP = le(dp(mu), P.dp_max);
      return { mu, M: M(mu), dp: dp(mu), margin: P.dp_max - dp(mu), okM, okP, feasible: okM && okP };
    });
    const first = rows.find(r => r.feasible);
    const lowest = first ? first.mu : null;
    const extra = (nonempty && lowest === null) ? (mu_min + mu_max) / 2 : null;
    const mu_sel = P.mu_inj != null ? P.mu_inj : (lowest !== null ? lowest : extra);
    const selected = mu_sel == null ? null : { mu: mu_sel, auto: P.mu_inj == null, M: M(mu_sel), fw: fw(mu_sel),
      dp: dp(mu_sel), margin: P.dp_max - dp(mu_sel), okM: le(M(mu_sel), 1), okP: le(dp(mu_sel), P.dp_max) };
    const qmax = P.dp_max / (cq * mu_min); // largest rate at which any mu can satisfy both limits (mu = mu_min)
    const xmax = 1.3 * Math.max(mu_min, Math.min(mu_max, 60), 10);
    const xs = Array.from({ length: 100 }, (_, i) => xmax * (i + 1) / 100);
    return { ok: true, inventory,
      mobility: { lam_o, mu_min, M_water: M(P.mu_w), fw_water: fw(P.mu_w), lam_w_water: lam_w(P.mu_w) },
      pressure: { cq, mu_max, nonempty, rows, lowest, extra,
        extra_check: extra === null ? null : { M: M(extra), dp: dp(extra) }, qmax,
        at_qmax: { M: M(mu_min), dp: dp(mu_min, qmax), margin: P.dp_max - dp(mu_min, qmax) } },
      selected, capillary: { ratio: P.f_sigma },
      curve: { mu: xs, M: xs.map(M), dp: xs.map(x => dp(x)) }, limits: { dp_max: P.dp_max } };
  }
  return { BASE, TRIALS, calc };
})();
if (typeof module !== "undefined") module.exports = EOR;
