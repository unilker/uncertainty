"""Benchmark of KAPSAM against Sandia's Suncal (PyPI `suncal`, version printed below) on every library project
that Suncal can express (research log D74, extended in D93).

1. Measurement models with one output (`model`). Correlated inputs are passed to Suncal as correlation
   coefficients, intermediate quantities are substituted into the output expression, log10 is written as
   ln(·)/ln(10). Compared: the estimate and the first-order GUM standard uncertainty (Suncal's GUM is first
   order) and, where Suncal can sample every input as the program does, the Monte Carlo standard deviation, the
   Monte Carlo mean and the endpoints of the probabilistically symmetric coverage interval with 10⁶ draws, and
   the run time of both programs. t and type_a inputs enter the GUM comparison with their standard uncertainty only (the Monte Carlo
   conventions for t inputs differ: research log F31); beta inputs likewise (Suncal's beta has no location);
   correlated inputs are sampled only when they are all normal (both programs then sample a multivariate normal).
2. Models with several outputs (`multivariate`, JCGM 102): every output estimate and standard uncertainty, every
   correlation coefficient between outputs, and the Monte Carlo standard deviations.
3. Calibration with uncertainties in both variables (`calibration`, ISO 6143): straight lines with Suncal's York
   fit, quadratic, power and exponential functions with Suncal's orthogonal distance regression (its objective,
   Σ(δx/u_x)² + (δy/u_y)², is the generalised least-squares criterion of ISO 6143). Compared: the parameters,
   their standard uncertainties and the uncertainty of every sample result. Projects with covariances between
   calibration points are outside both Suncal methods.
4. Conformity assessment (`conformity`, JCGM 106): the conformance probability of every result with a normal or
   scaled-t measurement distribution (Suncal `specific_risk`), and the global consumer and producer risks for a
   normal or gamma process and a measurement uncertainty that does not depend on the value (Suncal `PFA`,
   `PFR`).

Run with a Python that has suncal:
    PYTHONHASHSEED=0 python3 tools/research/benchmarks/suncal_compare.py [path to the kapsam binary] > S4.md
(Suncal draws from the global NumPy generator, seeded below; the hash seed fixes the order of its internal sets.)
"""
import glob
import json
import math
import re
import statistics
import platform
import subprocess
import sys
import time

import numpy as np
from scipy import stats

import suncal
from suncal import curvefit, risk

np.random.seed(1)  # Suncal draws from the global NumPy generator

BIN = sys.argv[1] if len(sys.argv) > 1 else "target/release/kapsam"
FUNCS = {"sqrt", "exp", "log", "sin", "cos", "tan", "atan", "asin", "acos", "atan2", "Abs", "pi"}
SAMPLED = {"normal", "rectangular", "triangular", "arcsine", "constant", "curvilinear_trapezoid"}
GUM_ONLY = {"t", "type_a", "type_a_pooled", "beta"}
N_SUNCAL = 1_000_000


def run(f):
    return json.loads(subprocess.run([BIN, "run", f, "--format", "json"], capture_output=True, text=True, check=True).stdout)


def centre_half(d):
    if d.get("half_width") is not None:
        return d.get("value", 0.0), d["half_width"]
    return 0.5 * (d["lower"] + d["upper"]), 0.5 * (d["upper"] - d["lower"])


def beta_sd(d):
    if d.get("sd") is not None:
        return d["mean"], d["sd"]
    a, b = d["alpha"], d["beta"]
    lo, hi = d.get("lower", 0.0), d.get("upper", 1.0)
    w = hi - lo
    return lo + w * a / (a + b), w * math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1)))


def translate(expr, names):
    """The program's expression syntax in Suncal's (SymPy) syntax, inputs renamed v0, v1, …"""
    e = expr.replace("^", "**")
    e = re.sub(r"\blog10\(", "(1/log(10))*log(", e)
    e = re.sub(r"\bln\(", "log(", e)
    e = re.sub(r"\babs\(", "Abs(", e)
    for name in sorted(names, key=len, reverse=True):
        e = re.sub(rf"(?<![\w.]){re.escape(name)}(?![\w])", names[name], e)
    words = re.findall(r"[A-Za-z_]\w*", e)
    if any(w not in FUNCS and not re.fullmatch(r"v\d+|e\d*", w) for w in words):
        return None
    return e


def substitute(expr, intermediates):
    """Writes the intermediate quantities into an expression (they may refer to earlier ones)."""
    for _ in range(len(intermediates) + 1):
        changed = False
        for q in sorted(intermediates, key=lambda q: len(q["name"]), reverse=True):
            new = re.sub(rf"(?<![\w.]){re.escape(q['name'])}(?![\w])", f"({q['expression']})", expr)
            changed |= new != expr
            expr = new
        if not changed:
            return expr
    return None


def build(m, exprs):
    """A Suncal model for the inputs of `m` and the output expressions `exprs` (name → expression). Returns
    (model, sampled, features) or a reason the project is skipped."""
    if any(k in m for k in ("ensembles", "implicit", "indications")):
        return "ensembles or implicit model"
    names = {i["name"]: f"v{k}" for k, i in enumerate(m["inputs"])}
    funcs = []
    for out, e in exprs.items():
        e = substitute(e, m.get("intermediates", []))
        e = e and translate(e, names)
        if e is None:
            return "expression"
        funcs.append(f"{re.sub(r'[^A-Za-z0-9]', '_', 'f_' + out)} = {e}")
    types = {i["distribution"]["type"] for i in m["inputs"]}
    if not types <= SAMPLED | GUM_ONLY:
        return "distribution " + ", ".join(sorted(types - SAMPLED - GUM_ONLY))
    model = suncal.Model(*funcs)
    sampled = types <= SAMPLED
    for i in m["inputs"]:
        d, s, t = i["distribution"], names[i["name"]], i["distribution"]["type"]
        if s not in model.variables.names:  # input that does not enter the outputs
            continue
        if t == "constant":
            model.var(s).measure(d["value"])
        elif t == "normal":
            sd = d["sd"] if d.get("sd") is not None else d["expanded"] / d["k"]
            model.var(s).measure(d["mean"]).typeb(dist="normal", std=sd)
        elif t in ("rectangular", "triangular", "arcsine"):
            c, a = centre_half(d)
            model.var(s).measure(c).typeb(dist={"rectangular": "uniform"}.get(t, t), a=a)
        elif t == "curvilinear_trapezoid":
            c, a = centre_half(d)
            model.var(s).measure(c).typeb(dist="curvtrap", a=a, d=d["d"])
        elif t == "t":
            sc = d["scale"] if d.get("scale") is not None else d["expanded"] / d["k"]
            model.var(s).measure(d["mean"]).typeb(dist="normal", std=sc)
        elif t == "type_a_pooled":
            model.var(s).measure(d["mean"]).typeb(dist="normal", std=d["pooled_sd"] / math.sqrt(d["n"]))
        elif t == "type_a":
            v = d["observations"]
            model.var(s).measure(statistics.mean(v)).typeb(dist="normal", std=statistics.stdev(v) / math.sqrt(len(v)))
        elif t == "beta":
            mean, sd = beta_sd(d)
            model.var(s).measure(mean).typeb(dist="normal", std=sd)
    features = []
    if m.get("intermediates"):
        features.append("intermediates")
    corr = [c for c in m.get("correlations", []) if names[c["a"]] in model.variables.names and names[c["b"]] in model.variables.names]
    if corr:
        features.append("correlations")
        for c in corr:
            model.variables.correlate(names[c["a"]], names[c["b"]], c["r"])
            kinds = {t for i in m["inputs"] if i["name"] in (c["a"], c["b"]) for t in [i["distribution"]["type"]]}
            sampled &= kinds <= {"normal"}
    return model, sampled, features


def z_score(rel, kurt, n1):
    """Relative difference of two sample standard deviations divided by its standard error
    √((κ + 2)/(4N₁) + (κ + 2)/(4N₂)), κ the excess kurtosis of the output."""
    return rel / math.sqrt((kurt + 2) / (4 * n1) + (kurt + 2) / (4 * N_SUNCAL))


def models(skipped):
    rows = []
    for f in sorted(glob.glob("library/*/*.json")):
        p = json.load(open(f, encoding="utf-8"))
        m = p.get("model")
        if not m:
            continue
        b = build(m, {m["output"]["name"]: m["output"]["expression"]})
        if isinstance(b, str):
            skipped.append((p["metadata"]["id"], b))
            continue
        model, sampled, features = b
        try:
            t0 = time.perf_counter()
            g = model.calculate_gum()
            us = float(list(g.uncertainty.values())[0])
            ys = float(list(g.expected.values())[0])
            ms = model.monte_carlo(samples=N_SUNCAL) if sampled else None
            t_suncal = time.perf_counter() - t0
        except Exception as ex:  # noqa: BLE001
            skipped.append((p["metadata"]["id"], f"Suncal: {ex}"))
            continue
        t0 = time.perf_counter()
        out = run(f)
        t_kapsam = time.perf_counter() - t0
        gum = out.get("gum") or {}
        uo = gum.get("first_order_uncertainty", gum.get("standard_uncertainty"))
        yo = gum.get("estimate")
        if yo is None or uo is None:
            skipped.append((p["metadata"]["id"], "Monte Carlo only"))
            continue
        r = {"id": p["metadata"]["id"], "features": features, "y": yo, "dy": (yo - ys) / us if us else 0.0, "dy_abs": abs(yo - ys), "u": uo,
             "du": uo / us - 1 if us else 0.0}
        mo = out.get("mcm")
        if ms is not None and mo is not None:
            r["mc"] = mo["standard_uncertainty"] / float(list(ms.uncertainty.values())[0]) - 1
            r["z"] = z_score(r["mc"], mo.get("excess_kurtosis") or 0.0, mo["trials"])
            xs = np.sort(np.asarray(list(ms.samples.values())[0], dtype=float).ravel())
            r["interval"] = interval_comparison(xs, mo)
            if mo["trials"] == N_SUNCAL:
                r["time"] = (t_kapsam, t_suncal)
        rows.append(r)
    return rows


def interval_comparison(xs, mo):
    """The Monte Carlo mean and the endpoints of the probabilistically symmetric coverage interval of the two
    programs: (difference / u, z) for each, z the difference divided by its sampling standard error. The standard
    error of a quantile is taken from the order statistics of Suncal's sample (half the distance between the
    order statistics √(p(1 − p)N) places either side), scaled to the program's number of trials."""
    n2, n1, u = len(xs), mo["trials"], mo["standard_uncertainty"]
    p = mo["coverage_probability"]
    out = {"p": p}
    d = mo["estimate"] - xs.mean()
    out["mean"] = (d / u, d / (xs.std(ddof=1) * math.sqrt(1 / n1 + 1 / n2)))
    for name, q, mine in (("low", (1 - p) / 2, mo["symmetric_interval"][0]), ("high", (1 + p) / 2, mo["symmetric_interval"][1])):
        k, w = q * n2, math.sqrt(q * (1 - q) * n2)
        lo, hi = xs[max(0, int(k - w))], xs[min(n2 - 1, int(k + w))]
        se2 = (hi - lo) / 2
        se = math.sqrt(se2 * se2 * (1 + n2 / n1))
        d = mine - np.quantile(xs, q)
        out[name] = (d / u, d / se if se > 0 else 0.0)
    return out


def multivariate(skipped):
    rows = []
    for f in sorted(glob.glob("library/*/*.json")):
        p = json.load(open(f, encoding="utf-8"))
        m = p.get("multivariate")
        if not m:
            continue
        b = build(m, {o["name"]: o["expression"] for o in m["outputs"]})
        if isinstance(b, str):
            skipped.append((p["metadata"]["id"], b))
            continue
        model, sampled, features = b
        try:
            g = model.calculate_gum()
            fn = list(g.uncertainty.keys())
            us = np.array([float(g.uncertainty[k]) for k in fn])
            ys = np.array([float(g.expected[k]) for k in fn])
            cs = g.correlation()
            rs = np.array([[float(cs[a][b]) for b in fn] for a in fn])
            ms = model.monte_carlo(samples=N_SUNCAL) if sampled else None
        except Exception as ex:  # noqa: BLE001
            skipped.append((p["metadata"]["id"], f"Suncal: {ex}"))
            continue
        out = run(f)["multivariate"]
        go = out["gum"]
        uo, yo, ro = np.array(go["standard_uncertainties"]), np.array(go["estimate"]), np.array(go["correlation"])
        r = {"id": p["metadata"]["id"], "features": features, "n": len(fn),
             "dy": float(np.max(np.abs((yo - ys) / np.where(us > 0, us, 1)))),
             "du": float(np.max(np.abs(np.where(us > 0, uo / np.where(us > 0, us, 1) - 1, 0)))),
             "dr": float(np.max(np.abs(ro - rs)))}
        mo = out.get("mcm")
        if ms is not None and mo is not None:
            umc = np.array([float(ms.uncertainty[k]) for k in fn])
            rel = np.array(mo["standard_uncertainties"]) / umc - 1
            k = int(np.argmax(np.abs(rel)))
            r["mc"] = float(rel[k])
            r["z"] = z_score(r["mc"], 0.0, mo["trials"])
        rows.append(r)
    return rows


def calibration(skipped):
    rows = []
    for f in sorted(glob.glob("library/*/*.json")):
        p = json.load(open(f, encoding="utf-8"))
        c = p.get("calibration")
        if not c:
            continue
        if c.get("covariances"):
            skipped.append((p["metadata"]["id"], "covariances between calibration points"))
            continue
        # The analysis function gives x (content) from y (response): fit x against y.
        y = np.array([q["y"] for q in c["points"]])
        uy = np.array([q["u_y"] for q in c["points"]])
        x = np.array([q["x"] for q in c["points"]])
        ux = np.array([q["u_x"] for q in c["points"]])
        out = run(f)["calibration"]
        b0 = np.array(out["params"])
        fun = c.get("function", "linear")
        if fun == "linear":
            (slope, icept), cov = curvefit.linefitYork(y, x, sigx=uy, sigy=ux)
            bs, cs = np.array([icept, slope]), np.asarray(cov)[::-1, ::-1]
            method = "York"
        else:
            f_ = {"quadratic": lambda t, a, b, q: a + b * t + q * t * t,
                  "cubic": lambda t, a, b, q, s: a + b * t + q * t * t + s * t ** 3,
                  "power": lambda t, a, b, q: a + b * np.power(t, 1 + q),
                  "exponential": lambda t, a, b, q: a + b * np.exp(q * t)}[fun]
            bs, cs = curvefit.odrfit(f_, y, x, uy, ux, p0=b0)
            bs, cs = np.asarray(bs), np.asarray(cs)
            method = "ODR"
        ub0, ubs = np.sqrt(np.diag(out["covariance"])), np.sqrt(np.diag(cs))

        def predict(b, cov, yy, u_yy):
            if fun in ("linear", "quadratic", "cubic"):
                deg = {"linear": 1, "quadratic": 2, "cubic": 3}[fun]
                g = np.array([yy ** j for j in range(deg + 1)])
                d = sum(j * b[j] * yy ** (j - 1) for j in range(1, deg + 1))
            elif fun == "power":
                pw = yy ** (1 + b[2])
                g = np.array([1.0, pw, b[1] * pw * math.log(yy)])
                d = b[1] * (1 + b[2]) * yy ** b[2]
            else:
                ex = math.exp(b[2] * yy)
                g = np.array([1.0, ex, b[1] * yy * ex])
                d = b[1] * b[2] * ex
            return math.sqrt(g @ cov @ g + (d * u_yy) ** 2)

        # Suncal's York and ODR covariances are the Gauss–Newton approximation (JᵀJ)⁻¹ over the parameters and
        # the adjusted responses; KAPSAM propagates the input uncertainties through the minimum with the full
        # Hessian (ISO 6143 A.2, A.6, A.7), which adds terms proportional to the residuals. The Gauss–Newton
        # covariance at KAPSAM's own solution separates this difference of definition from the fit itself.
        yh = np.array([a["y"] for a in out["adjusted"]])
        m, n = len(b0), len(yh)

        def f_g(t, b):
            if fun in ("linear", "quadratic", "cubic"):
                return sum(b[j] * t ** j for j in range(len(b)))
            return b[0] + b[1] * (np.power(t, 1 + b[2]) if fun == "power" else np.exp(b[2] * t))

        def residuals(th):
            b, yy = th[:m], th[m:]
            return np.concatenate([(f_g(yy, b) - x) / ux, (yy - y) / uy])

        th = np.concatenate([b0, yh])
        jac = np.zeros((2 * n, m + n))
        for j in range(m + n):
            h = 1e-7 * max(1.0, abs(th[j]))
            tp, tm = th.copy(), th.copy()
            tp[j] += h
            tm[j] -= h
            jac[:, j] = (residuals(tp) - residuals(tm)) / (2 * h)
        ugn = np.sqrt(np.diag(np.linalg.inv(jac.T @ jac)[:m, :m]))
        du_s = [predict(bs, cs, s["y"], s["u_y"]) for s in c.get("samples", [])]
        uo_s = [s["u"] for s in out["samples"]]
        rows.append({"id": p["metadata"]["id"], "function": fun, "method": method,
                     "db": float(np.max(np.abs((b0 - bs) / ubs))),
                     "du": float(np.max(np.abs(ub0 / ubs - 1))), "dgn": float(np.max(np.abs(ugn / ubs - 1))),
                     "gamma": out["gamma"],
                     "ds": max((abs(a / b - 1) for a, b in zip(uo_s, du_s)), default=None), "ns": len(du_s)})
    return rows


def conformity(skipped):
    rows = []
    for f in sorted(glob.glob("library/*/*.json")):
        p = json.load(open(f, encoding="utf-8"))
        c = p.get("conformity")
        if p.get("multicomponent_conformity"):
            skipped.append((p["metadata"]["id"], "multicomponent conformity (no counterpart in Suncal)"))
        if not c:
            continue
        before, nskip = len(rows), len(skipped)
        conformity_one(p, f, c, rows, skipped)
        if len(rows) == before and len(skipped) == nskip:
            skipped.append((p["metadata"]["id"], "decision rule without a conformance probability or global risk "
                                                  "to compare (acceptance limit only)"))
    return rows


def conformity_one(p, f, c, rows, skipped):
    if True:
        out = run(f)["conformity"]
        lo = out["tolerance"]["lower"]
        hi = out["tolerance"]["upper"]
        lo_, hi_ = (-np.inf if lo is None else lo), (np.inf if hi is None else hi)
        pid = p["metadata"]["id"]
        if c.get("distribution") == "lognormal" or out.get("posterior"):
            skipped.append((pid, "specific risks: lognormal measurement or posterior with a process prior"))
        else:
            for res in out["results"]:
                if res.get("conformance_probability") is None or not res.get("u"):
                    continue
                dist = (stats.t(res["dof"], loc=res["value"], scale=res["u"]) if res.get("dof")
                        else stats.norm(res["value"], res["u"]))
                ps = 1 - risk.specific_risk(dist, lo_, hi_).total
                rows.append({"id": pid, "what": f"p_c, {res['name']}", "ours": res["conformance_probability"], "suncal": ps})
        gl, proc = out.get("global"), c.get("process")
        if gl and proc:
            if c.get("u") is None:
                skipped.append((pid, "global risks: uncertainty relative to the value"))
                return
            if proc["distribution"] == "normal":
                dp = stats.norm(proc["mean"], proc["sd"])
            elif proc["distribution"] == "gamma":
                shape, scale = (proc["mean"] / proc["sd"]) ** 2, proc["sd"] ** 2 / proc["mean"]
                dp = stats.gamma(shape, scale=scale)
            else:
                skipped.append((pid, f"global risks: {proc['distribution']} process"))
                return
            acc = out["acceptance"]
            gbl = 0.0 if acc["lower"] is None else acc["lower"] - lo_
            gbu = 0.0 if acc["upper"] is None else hi_ - acc["upper"]
            dt = stats.norm(0, c["u"])
            rows.append({"id": pid, "what": "consumer risk", "ours": gl["consumer_risk"], "suncal": risk.PFA(dp, dt, lo_, hi_, gbl, gbu)})
            rows.append({"id": pid, "what": "producer risk", "ours": gl["producer_risk"], "suncal": risk.PFR(dp, dt, lo_, hi_, gbl, gbu)})
    return rows


def main():
    skipped = []
    mrows = models(skipped)
    vrows = multivariate(skipped)
    crows = calibration(skipped)
    krows = conformity(skipped)
    ids = [r["id"] for r in mrows] + [r["id"] for r in vrows] + [r["id"] for r in crows] + sorted({r["id"] for r in krows})
    both = sorted({r["id"] for r in mrows} & {r["id"] for r in krows})
    print(f"Suncal {suncal.__version__}; {len(ids)} comparisons of {len(set(ids))} projects ({len(mrows)} measurement models, "
          f"{len(vrows)} multivariate models, {len(crows)} calibrations, {len({r['id'] for r in krows})} conformity "
          f"assessments; {len(both)} projects are compared both as a model and as a conformity assessment: "
          f"{', '.join(both)}).\n")

    print("## 1. Measurement models\n")
    print("| Project | features | estimate | Δy/u | u (first order) | u/u_Suncal − 1 | MCM s.d./Suncal MC − 1 | z |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for r in mrows:
        mc = "—" if r.get("mc") is None else f"{r['mc']:+.2e}"
        z = "—" if r.get("z") is None else f"{r['z']:+.1f}"
        dy = "— (u = 0)" if r["u"] == 0 and r["dy_abs"] else f"{r['dy']:+.1e}"
        print(f"| {r['id']} | {', '.join(r['features']) or '—'} | {r['y']:.6g} | {dy} | {r['u']:.4g} | "
              f"{r['du']:+.1e} | {mc} | {z} |")
    du = [abs(r["du"]) for r in mrows]
    zs = [abs(r["z"]) for r in mrows if r.get("z") is not None]
    mcs = [abs(r["mc"]) for r in mrows if r.get("mc") is not None]
    print(f"\nmax |u/u_Suncal − 1| = {max(du):.1e}; max |Δy|/u = {max(abs(r['dy']) for r in mrows):.1e}; "
          f"with correlations or intermediates: {sum(1 for r in mrows if r['features'])}; "
          f"MC compared: {len(mcs)}, max |Δs.d.|/s.d. = {max(mcs):.1e}, max |z| = {max(zs):.2f}")

    irows = [r for r in mrows if r.get("interval")]
    print("\n### Monte Carlo estimates and coverage intervals\n")
    print("The Monte Carlo mean and the endpoints of the probabilistically symmetric coverage interval (the project's")
    print("coverage probability p; Suncal's from the quantiles of its 10⁶ draws), as the difference divided by the")
    print("Monte Carlo standard uncertainty and as z, the difference divided by its sampling standard error (for a")
    print("quantile from the order statistics of Suncal's sample).\n")
    print("| Project | p | Δmean/u | z | Δlow/u | z | Δhigh/u | z |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in irows:
        i = r["interval"]
        cells = " | ".join(f"{i[k][0]:+.1e} | {i[k][1]:+.1f}" for k in ("mean", "low", "high"))
        print(f"| {r['id']} | {i['p']:.4g} | {cells} |")
    allz = [abs(r["interval"][k][1]) for r in irows for k in ("mean", "low", "high")]
    worst = {k: max(abs(r["interval"][k][0]) for r in irows) for k in ("mean", "low", "high")}
    pmax = 1 - (2 * stats.norm.cdf(max(allz)) - 1) ** len(allz)
    beyond = sum(1 for z in allz if z > 1.96)
    print(f"\n{len(irows)} projects, {len(allz)} comparisons; largest |Δ|/u: mean {worst['mean']:.1e}, lower endpoint "
          f"{worst['low']:.1e}, upper endpoint {worst['high']:.1e}; max |z| = {max(allz):.2f} (probability of a larger "
          f"maximum among {len(allz)} independent standard normal values: {pmax:.2f}); |z| > 1.96 in {beyond} "
          f"({100 * beyond / len(allz):.1f} %; 5 % expected).")

    trows = [r for r in mrows if r.get("time")]
    tk, ts = [r["time"][0] for r in trows], [r["time"][1] for r in trows]
    print("\n### Run time\n")
    print(f"For the {len(trows)} projects above that the program runs with 10⁶ trials, on {platform.processor() or platform.machine()} "
          f"with {__import__('os').cpu_count()} logical processors (indicative; the times depend on the machine).")
    print("KAPSAM: one call of the command line (start of the process, reading the project, law of propagation, 10⁶")
    print("Monte Carlo trials, comparison with the reference values, JSON output). Suncal: law of propagation and 10⁶")
    print("Monte Carlo draws inside a running Python process, without the import of the package and the construction")
    print("of the model.\n")
    print("| Program | median / s | shortest / s | longest / s |")
    print("|---|---:|---:|---:|")
    print(f"| KAPSAM | {statistics.median(tk):.2f} | {min(tk):.2f} | {max(tk):.2f} |")
    print(f"| Suncal {suncal.__version__} | {statistics.median(ts):.2f} | {min(ts):.2f} | {max(ts):.2f} |")

    print("\n## 2. Models with several outputs (JCGM 102)\n")
    print("| Project | outputs | max Δy/u | max |u/u_Suncal − 1| | max |Δr| | MCM s.d./Suncal MC − 1 (largest) | z |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for r in vrows:
        mc = "—" if r.get("mc") is None else f"{r['mc']:+.2e}"
        z = "—" if r.get("z") is None else f"{r['z']:+.1f}"
        print(f"| {r['id']} | {r['n']} | {r['dy']:.1e} | {r['du']:.1e} | {r['dr']:.1e} | {mc} | {z} |")
    if vrows:
        print(f"\nmax |u/u_Suncal − 1| = {max(r['du'] for r in vrows):.1e}; max |Δr| = {max(r['dr'] for r in vrows):.1e}")
        zs += [abs(r["z"]) for r in vrows if r.get("z") is not None]

    print("\n## 3. Calibration with uncertainties in both variables (ISO 6143)\n")
    print("| Project | function | Suncal method | Γ | max |Δb|/u(b) | max |u(b)/u_Suncal(b) − 1| | Gauss–Newton u(b) at KAPSAM's fit: max |u/u_Suncal − 1| | samples | max |u(x)/u_Suncal(x) − 1| |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for r in crows:
        ds = "—" if r["ds"] is None else f"{r['ds']:.1e}"
        print(f"| {r['id']} | {r['function']} | {r['method']} | {r['gamma']:.2f} | {r['db']:.1e} | {r['du']:.1e} | "
              f"{r['dgn']:.1e} | {r['ns']} | {ds} |")
    if crows:
        print("\nΓ is the largest weighted deviation of a calibration point (ISO 6143 goodness of fit). Suncal's York "
              "and ODR covariances are the Gauss–Newton approximation; KAPSAM propagates the input uncertainties "
              "through the minimum with the full Hessian (ISO 6143 A.2, A.6, A.7), which adds terms that grow with "
              "the residuals. Computed at KAPSAM's own solution, the Gauss–Newton standard uncertainties agree with "
              "Suncal's (column 7), so the remaining difference is the definition of the covariance, not the fit.")

    print("\n## 4. Conformity assessment (JCGM 106)\n")
    print("| Project | quantity | KAPSAM | Suncal | relative difference |")
    print("|---|---|---:|---:|---:|")
    for r in krows:
        rel = abs(r["ours"] / r["suncal"] - 1) if r["suncal"] else abs(r["ours"])
        r["rel"] = rel
        print(f"| {r['id']} | {r['what']} | {r['ours']:.6g} | {r['suncal']:.6g} | {rel:.1e} |")
    if krows:
        print(f"\nmax relative difference = {max(r['rel'] for r in krows):.1e} ({len(krows)} values)")

    if zs:
        phi = 0.5 * math.erfc(max(zs) / math.sqrt(2))
        print(f"\nMonte Carlo, all sections: {len(zs)} comparisons, max |z| = {max(zs):.2f}; "
              f"P(max |z| ≥ {max(zs):.2f} among {len(zs)} independent N(0, 1)) = {1 - (1 - 2 * phi) ** len(zs):.2f}. "
              "Several comparisons are variants of the same model, so they are not all independent; the probability "
              "is a guide, not a test.")

    print("\n## Not compared\n")
    print("| Project | reason |")
    print("|---|---|")
    merged = {}
    for pid, why in skipped:
        merged.setdefault(pid, [])
        if why not in merged[pid]:
            merged[pid].append(why)
    for pid, whys in merged.items():
        print(f"| {pid} | {'; '.join(whys)} |")


if __name__ == "__main__":
    main()
