# EOR screening tool – Case C (student ID 140562)

Three ways to run it (all free, no installs of packages):

**A. Double-click (simplest).** Unzip, then open `index.html` in Chrome, Edge or Firefox. The calculations run in the browser from `calc.js`.

**B. Live on GitHub Pages.** Create a GitHub repository, upload everything in this folder (`index.html`, `calc.js`, `app.py`, `README.md`, `parity_check.py`, `saved_outputs/`). Then Settings → Pages → Source: "Deploy from a branch", Branch: `main`, folder `/ (root)` → Save. After about a minute the tool is at `https://<your-username>.github.io/<repo-name>/`. Make the repository public (or invite your instructor) and submit the link together with the ZIP. GitHub Pages cannot run Python, which is why the website uses `calc.js`.

**C. Python local server.** Install Python 3.8+, then run `python app.py` (or `python3 app.py`); a browser opens at http://localhost:8000.

## Use
- Left panel: change oil viscosity, permeability, rate, selected injectant viscosity (blank = lowest feasible), Ev and IFT multiplier fσ. Fixed inputs are under "Declared fixed inputs" and are also editable and checked. Results update automatically.
- Invalid values (k, q, viscosities, fσ ≤ 0; Ev outside 0–1; bad saturations) show a red message and no results.
- "Restore Case C baseline" resets everything.
- Click a node or labelled link on the concept map to open each topic: explanation, equations, assumptions, references, manual-work and code locations, live results. Plots are in "Pressure & feasible viscosity".

## Where the code is
- `calc.js` → `calc()` holds every equation used by the website (Module 1 inventory, 2 mobility/fw, 3 pressure/feasibility/rate ceiling, capillary ratio). `BASE` holds the declared inputs.
- `app.py` → `calc()` is the same logic in Python (used for the local server, the tests and the saved studies).
- `index.html` only displays results and draws plots; it contains no calculation logic.

## Checks and saved results
- `python app.py --test` runs: reference pressure, Ev = 1 closure, doubled-viscosity response, k = 0 and Ev = 1.2 rejection, rate-ceiling verification.
- `python parity_check.py` (needs Node.js, optional) confirms `calc.js` and `app.py` give identical results on 13 input sets, including invalid ones.
- `python app.py --studies` regenerates `saved_outputs/studies.json` and `studies_summary.csv` (baseline, μo +50%, k −50%, fσ = 0.10), each started from the original Case C.
- Your own scenario is not included: run it in the tool and save its inputs/results yourself.
