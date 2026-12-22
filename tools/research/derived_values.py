"""Reference values that are not printed in a source and are not computed by another script of the repository:
their recomputation from the data of the source, without the program (NumPy and SciPy only).

Each entry names a library project, the recorded reference value (its path under `expected`) and the value
computed here from the data of the project file or of the source, by a closed form, by plain arithmetic or by a
NumPy Monte Carlo run. `--check` compares every entry with the recorded value and its tolerance and fails outside.
`docs/research/target-origins.md` (`tools/research/target_origins.py`) cites this script as the origin check of
these values.

    python3 tools/research/derived_values.py [--check]
"""
import glob
import json
import math
import re
import statistics
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import integrate, stats


def project(stem):
    return json.loads(Path(glob.glob(f"library/*/{stem}.json")[0]).read_text(encoding="utf-8"))


OUT = []  # (project, path under expected, value, how)


def add(stem, path, value, how):
    OUT.append((stem, path, float(value), how))


def standard_deviation(d):
    """Standard deviation of an input distribution of a project file."""
    return {"normal": lambda: d["sd"], "rectangular": lambda: d["half_width"] / math.sqrt(3),
            "triangular": lambda: d["half_width"] / math.sqrt(6), "constant": lambda: 0.0}[d["type"]]()


def model_uncertainties(stem):
    """u(y) of an explicit model of a project file: first-order law of propagation with central differences, and
    Kragten's spreadsheet method, √Σ(f(x + u_i e_i) − f(x))² (QUAM:2012 E.2). The expression is evaluated by Python."""
    p = project(stem)
    expr = p["model"]["output"]["expression"]
    ins = {i["name"]: i["distribution"] for i in p["model"]["inputs"]}
    x = {k: d.get("mean", d.get("value")) for k, d in ins.items()}
    f = lambda v: eval(expr, {"__builtins__": {}}, v)  # arithmetic expressions of the repository's own files
    sd = {k: standard_deviation(d) for k, d in ins.items()}
    step = {k: 1e-6 * abs(x[k]) for k in ins}
    first = math.sqrt(sum(((f({**x, k: x[k] + step[k]}) - f({**x, k: x[k] - step[k]})) / (2 * step[k]) * sd[k]) ** 2
                          for k in ins if sd[k] > 0))
    kragten = math.sqrt(sum((f({**x, k: x[k] + sd[k]}) - f(x)) ** 2 for k in ins))
    return first, kragten


# Nordtest TR 569, Table 1: mean, standard deviation and limits of the sixty zinc values (the report prints the
# chart, not the numbers). Limits: mean ± 2 s and mean ± 3 s (Chapter 2). Out of control (Chapter 9): a value outside
# the action limits, or a value between a warning and an action limit when one of the two values before it lies
# outside the same warning limit.
p = project("tr569-table1-zinc")
zn = p["control_chart"]["values"]
m, s = statistics.mean(zn), statistics.stdev(zn)
lw, uw, la, ua = m - 2 * s, m + 2 * s, m - 3 * s, m + 3 * s
side = [(-1 if v < lw else 1 if v > uw else 0) for v in zn]
out = sum(1 for i, v in enumerate(zn)
          if v < la or v > ua or (side[i] and any(side[j] == side[i] for j in range(max(0, i - 2), i))))
how = "TR 569 Table 1 data: mean, s, mean ± 2 s, mean ± 3 s, counts"
for k, v in (("mean", m), ("sd", s), ("center", m), ("lower_warning", lw), ("upper_warning", uw), ("lower_action", la),
             ("upper_action", ua), ("outside_warning", sum(1 for x in side if x)), ("out_of_control", out)):
    add("tr569-table1-zinc", f"control_chart.{k}", v, how)

# Nordtest TR 569, Example 12: within-run and between-run standard deviations of the eight runs (one-way analysis of
# variance) and s_Rw = √(s_r² + s_between²); footnote 24 prints 0.0272, ten times too small (research log F53).
runs = np.array(project("tr569-ex12-pooling-sr-srw")["control_chart"]["runs"])
n = runs.shape[1]
ms_w = runs.var(axis=1, ddof=1).mean()
ms_b = n * runs.mean(axis=1).var(ddof=1)
add("tr569-ex12-pooling-sr-srw", "control_chart.precision.s_rw", math.sqrt(ms_w + (ms_b - ms_w) / n),
    "TR 569 Example 12 data: one-way analysis of variance, √(s_r² + s_between²)")

# Nordtest TR 537 §6.1, one CRM: u(C_ref) = U/(k·C_ref) and u(bias) = √(b² + (s_bias/√n)² + u(C_ref)²); the handbook
# prints 2.17 % and 4.1 %.
r = project("nordtest-6.1-one-crm")["topdown"]["bias"][0]["references"][0]
u_ref = 100 * r["expanded"] / r["k"] / r["reference"]
b = 100 * (r["mean"] - r["reference"]) / r["reference"]
add("nordtest-6.1-one-crm", "topdown.bias.u(bias).mean_u_reference", u_ref, "TR 537 §6.1: U/(k·C_ref)")
add("nordtest-6.1-one-crm", "topdown.components.u(bias)", math.sqrt(b * b + r["sd_percent"] ** 2 / r["n"] + u_ref ** 2),
    "TR 537 §6.1: √(b² + (s_bias/√n)² + u(C_ref)²)")

# MUPR Example B6: χ² of the fifteen recoveries about their weighted mean (Eq. 16); Eq. (B6.7) of the guide uses the
# unweighted mean and prints 8.80.
t = project("mupr-b6-sediment-22-pt")["topdown"]["recovery"]["tests"]
rec = np.array([x["mean"] / x["reference"] for x in t])
u_rec = rec * np.sqrt(np.array([(x["sd"] / x["mean"]) ** 2 + (x["u_reference"] / x["reference"]) ** 2 for x in t]))
w = 1 / u_rec ** 2
add("mupr-b6-sediment-22-pt", "topdown.recovery.chi_squared", float(np.sum(w * (rec - np.sum(w * rec) / np.sum(w)) ** 2)),
    "MUPR B6 data: Σ(R_i − R̿_w)²/u²(R_i) with the weighted mean of Eq. (16)")

# NIST TN 1900 E3: first-order law of propagation for µ_M = µ_C (ρ_B − ρ_M)/(ρ_B − ρ_C) · t_M/t_C with the analytic
# partial derivatives (TN 1900 gives 1.11 mPa s, the Monte Carlo value).
q = {i["name"]: (i["distribution"]["mean"], i["distribution"]["sd"])
     for i in project("nist-tn1900-e3-falling-ball-viscometer")["model"]["inputs"]}
mu = q["mu_C"][0] * (q["rho_B"][0] - q["rho_M"][0]) / (q["rho_B"][0] - q["rho_C"][0]) * q["t_M"][0] / q["t_C"][0]
dB, dC = q["rho_B"][0] - q["rho_M"][0], q["rho_B"][0] - q["rho_C"][0]
c = {"mu_C": mu / q["mu_C"][0], "t_M": mu / q["t_M"][0], "t_C": -mu / q["t_C"][0], "rho_M": -mu / dB, "rho_C": mu / dC,
     "rho_B": mu * (1 / dB - 1 / dC)}
add("nist-tn1900-e3-falling-ball-viscometer", "gum.standard_uncertainty",
    math.sqrt(sum((c[k] * q[k][1]) ** 2 for k in c)), "first-order law of propagation, analytic derivatives")

# NIST TN 1900 E8: M_r(CO2) = A_r(C) + 2 A_r(O), two rectangular distributions; the sum is trapezoidal with the
# half-widths a = h1 + h2 and b = |h1 − h2|, and its symmetric (and shortest) 95 % interval is the centre
# ± (a − √(0.05 (a² − b²))).
ins = {i["name"]: i["distribution"] for i in project("nist-tn1900-e8-molecular-weight-co2")["model"]["inputs"]}
h1 = (ins["A_C"]["upper"] - ins["A_C"]["lower"]) / 2
h2 = ins["A_O"]["upper"] - ins["A_O"]["lower"]
centre = (ins["A_C"]["upper"] + ins["A_C"]["lower"]) / 2 + ins["A_O"]["upper"] + ins["A_O"]["lower"]
half = (h1 + h2) - math.sqrt(0.05 * ((h1 + h2) ** 2 - (h1 - h2) ** 2))
add("nist-tn1900-e8-molecular-weight-co2", "mcm.interval_low", centre - half, "trapezoidal distribution, closed form")
add("nist-tn1900-e8-molecular-weight-co2", "mcm.interval_high", centre + half, "trapezoidal distribution, closed form")

# JCGM 101:2008 9.2.4: u(y) = √(1 + 1 + 1 + 100) (Table 4 prints 10.1).
hw = [i["distribution"]["half_width"] for i in project("jcgm101-9.2.4-additive-dominant-rectangular")["model"]["inputs"]]
add("jcgm101-9.2.4-additive-dominant-rectangular", "gum.standard_uncertainty", math.sqrt(sum(h * h / 3 for h in hw)),
    "√Σ(a_i²/3) of the four rectangular inputs (√103)")

# JCGM 101:2008 9.4 with correlated inputs, δY = X1² + X2², (X1, X2) bivariate normal with the means (x1, 0), the
# standard uncertainties u = 0.005 and the correlation coefficient r = 0.9: E(δY) = x1² + 2u² and
# V(δY) = 4x1²u² + 4u⁴(1 + r²) (moments of a bivariate normal distribution), in units of 10⁻⁶.
U94, R94 = 0.005, 0.9
for x1 in (0.0, 0.010, 0.050):
    stem = f"jcgm101-9.4-comparison-loss-x{round(1000 * x1):03d}-correlated-higher-order"
    add(stem, "gum.estimate", 1e6 * (x1 ** 2 + 2 * U94 ** 2), "closed form E(δY) = x1² + 2u²")
    add(stem, "gum.standard_uncertainty", 1e6 * math.sqrt(4 * x1 ** 2 * U94 ** 2 + 4 * U94 ** 4 * (1 + R94 ** 2)),
        "closed form V(δY) = 4x1²u² + 4u⁴(1 + r²)")

# UKAS M3003 K.5: ΔI_X = I_X − W_S by the model of K.5.1, in mg (M3003 reports 0.10 mg; research log F56).
ins = {i["name"]: i["distribution"] for i in project("m3003-k5-weighing-machine-200g")["model"]["inputs"]}
add("m3003-k5-weighing-machine-200g", "gum.estimate", ins["I_X"]["value"] - ins["W_S"]["mean"],
    "I_X − W_S from the data of K.5")

# EA-4/02 S13, 90 mm ring gauge: d_X − 90 mm = d_S + mean of the five observed differences + δl_P, in µm; the
# other corrections have the estimate zero (the budget of S13 uses a rounded mean and obtains 0.25 µm).
ins = {i["name"]: i["distribution"] for i in project("ea402-s13-ring-gauge-90mm")["model"]["inputs"]}
add("ea402-s13-ring-gauge-90mm", "gum.estimate",
    ins["d_S"]["mean"] + statistics.mean(ins["dl"]["observations"]) + ins["dl_P"]["mean"],
    "sum of the estimates of S13: standard, mean of the observations, coaxiality correction")

# JCGM 106:2012 7.4: measurement capability index C_m = (T_U − T_L)/(4u), Formula (12).
cf = project("jcgm106-7.4-motor-oil-viscosity")["conformity"]
add("jcgm106-7.4-motor-oil-viscosity", "conformity.capability_index", (cf["upper"] - cf["lower"]) / (4 * cf["u"]),
    "JCGM 106 Formula (12)")

# IUPAC 2024, Example 5C: 2.5 % and 97.5 % quantiles of the beta distribution.
d = project("iupac2024-5c-benzoic-acid-purity-beta")["model"]["inputs"][0]["distribution"]
for k, pr in (("interval_low", 0.025), ("interval_high", 0.975)):
    add("iupac2024-5c-benzoic-acid-purity-beta", f"mcm.{k}", stats.beta.ppf(pr, d["alpha"], d["beta"]),
        "quantile of the beta distribution (SciPy)")

# IUPAC 2024, Example 4H: 2.5 % and 97.5 % percentiles of γ = w·m/V by Monte Carlo, 10⁷ draws (NumPy): m normal,
# w beta with the stated mean and standard deviation, V symmetric triangular.
ins = {i["name"]: i["distribution"] for i in project("iupac2024-4h-cadmium-standard-beta-mcm")["model"]["inputs"]}
rng = np.random.default_rng(20241)
N = 10_000_000
mw, sw = ins["w_Cd"]["mean"], ins["w_Cd"]["sd"]
kappa = mw * (1 - mw) / sw ** 2 - 1
g = (rng.beta(mw * kappa, (1 - mw) * kappa, N) * rng.normal(ins["m_Cd"]["mean"], ins["m_Cd"]["sd"], N)
     / rng.triangular(ins["V"]["value"] - ins["V"]["half_width"], ins["V"]["value"], ins["V"]["value"] + ins["V"]["half_width"], N))
lo, hi = np.percentile(g, [2.5, 97.5])
add("iupac2024-4h-cadmium-standard-beta-mcm", "mcm.interval_low", lo, "Monte Carlo, 10⁷ draws (NumPy, seed 20241)")
add("iupac2024-4h-cadmium-standard-beta-mcm", "mcm.interval_high", hi, "Monte Carlo, 10⁷ draws (NumPy, seed 20241)")

# JCGM 101:2008 9.2.4: the standard deviation of the output distribution is the same √103 (Table 4 prints 10.1 for
# the Monte Carlo method too; the recorded tolerance covers the Monte Carlo dispersion).
add("jcgm101-9.2.4-additive-dominant-rectangular", "mcm.standard_uncertainty", math.sqrt(sum(h * h / 3 for h in hw)),
    "standard deviation of the sum of the four rectangular inputs (√103)")

# EMUE E3.4: u(w) = w·√(Σ relative variances) for the product model of the project file, U = 2u. The example prints
# u′² = 0.002 526, u′ ≈ 5 % and the result (27.8 ± 2.8) mg/kg.
p = project("emue-e3.4-soil-lead-iso21748")
ins = {i["name"]: i["distribution"] for i in p["model"]["inputs"]}
assert p["model"]["output"]["expression"] == "w_obs*(1 + d_bias)*(1 + e_I)*(1 + 0.004*dT)*(1 + 0.0009*dt)*(g0/984.74)"
rel2 = (ins["d_bias"]["sd"] ** 2 + ins["e_I"]["sd"] ** 2 + (0.004 * ins["dT"]["half_width"]) ** 2 / 3
        + (0.0009 * ins["dt"]["half_width"]) ** 2 / 3 + (ins["g0"]["sd"] / ins["g0"]["mean"]) ** 2)
u34 = ins["w_obs"]["value"] * math.sqrt(rel2)
add("emue-e3.4-soil-lead-iso21748", "gum.standard_uncertainty", u34, "w·√(Σ relative variances), Eq. (E3.4.18)")
add("emue-e3.4-soil-lead-iso21748", "gum.expanded_uncertainty", 2 * u34, "2u")

# Decision limits and conformance probabilities of the normal, t and lognormal distributions (SciPy). The guides
# print the limits rounded: EMUE E6.5 sets 11 µg/mL; Eurachem/CITAC 2021 B1 16.2 % to 17.8 %, B2 204.1 ng/g,
# B3 3.6 ng/g (lognormal) and 3.2 ng/g (normal). They do not print the conformance probabilities.
z95 = stats.norm.ppf(0.95)
c = project("emue-e6.5-ephedrine-wada-decision-limit")["conformity"]
add("emue-e6.5-ephedrine-wada-decision-limit", "conformity.acceptance_upper", c["upper"] + z95 * c["u"], "T + z₀.₉₅·u")
c = project("eurachem-compliance-b1-nickel-steel")["conformity"]
x = c["results"][0]["value"]
add("eurachem-compliance-b1-nickel-steel", "conformity.acceptance_lower", c["lower"] + z95 * c["u"], "T_L + z₀.₉₅·u")
add("eurachem-compliance-b1-nickel-steel", "conformity.acceptance_upper", c["upper"] - z95 * c["u"], "T_U − z₀.₉₅·u")
add("eurachem-compliance-b1-nickel-steel", "conformity.results.batch.conformance_probability",
    stats.norm.cdf((c["upper"] - x) / c["u"]) - stats.norm.cdf((c["lower"] - x) / c["u"]), "Φ((T_U − x)/u) − Φ((T_L − x)/u)")
c = project("eurachem-compliance-b2-upper-limit-t")["conformity"]
x = c["results"][0]["value"]
add("eurachem-compliance-b2-upper-limit-t", "conformity.acceptance_upper", c["upper"] + stats.t.ppf(0.95, c["dof"]) * c["u"],
    "T_U + t₀.₉₅(ν)·u")
add("eurachem-compliance-b2-upper-limit-t", "conformity.results.batch.conformance_probability",
    stats.t.cdf((c["upper"] - x) / c["u"], c["dof"]), "distribution function of t with ν degrees of freedom at (T_U − x)/u")
for stem in ("eurachem-compliance-b3-banned-substance-lognormal-exact", "eurachem-compliance-b3-banned-substance-lognormal",
             "eurachem-compliance-b3-banned-substance-normal"):
    c = project(stem)["conformity"]
    x, lim = c["results"][0]["value"], c["upper"]
    if c["distribution"] == "normal":
        add(stem, "conformity.acceptance_upper", lim + z95 * c["u"], "T_U + z₀.₉₅·u")
        add(stem, "conformity.results.sample.conformance_probability", stats.norm.cdf((lim - x) / c["u"]), "Φ((T_U − x)/u)")
    else:
        sl = math.sqrt(math.log(1 + c["u_relative"] ** 2)) if c.get("exact_sdlog") else c["u_relative"]
        how = "σ_ln = √ln(1 + u_rel²)" if c.get("exact_sdlog") else "σ_ln = u_rel"
        add(stem, "conformity.acceptance_upper", lim * math.exp(z95 * sl), f"T_U·exp(z₀.₉₅·σ_ln), {how}")
        add(stem, "conformity.results.sample.conformance_probability", stats.norm.cdf(math.log(lim / x) / sl),
            f"Φ(ln(T_U/x)/σ_ln), {how}")

# JCGM GUM-5:2026, Example 10: lognormal process distribution of ρ and a normal measuring-system distribution with
# the standard deviation u_rel·ρ (conditional on the true value). Conforming fraction Φ((ln T_U − µ)/σ); global
# consumer's risk ∫_{ρ > T_U} g(ρ) P(ρ̂ ≤ A_U | ρ) dρ and producer's risk ∫_{ρ ≤ T_U} g(ρ) P(ρ̂ > A_U | ρ) dρ
# (JCGM 106:2012 9.5), by adaptive quadrature. The guide prints 95 % conforming; its risks are those of another
# reading of the measuring-system distribution (research log F80).
for stem in ("gum5-e10-tspm-global-risks-acceptance-0.17", "gum5-e10-tspm-global-risks-acceptance-0.22",
             "gum5-e10-tspm-global-risks-shared-risk"):
    c = project(stem)["conformity"]
    pr, tu, au, ur = c["process"], c["upper"], c["acceptance_upper"], c["u_relative"]
    assert pr["distribution"] == "lognormal"
    g = lambda r, pr=pr: stats.lognorm.pdf(r, pr["sdlog"], scale=math.exp(pr["meanlog"]))
    acc = lambda r, au=au, ur=ur: stats.norm.cdf((au - r) / (ur * r))
    add(stem, "conformity.conforming", stats.norm.cdf((math.log(tu) - pr["meanlog"]) / pr["sdlog"]), "Φ((ln T_U − µ)/σ)")
    add(stem, "conformity.consumer_risk",
        integrate.quad(lambda r: g(r) * acc(r), tu, np.inf, epsabs=1e-13, epsrel=1e-12)[0], "quadrature (SciPy), JCGM 106 9.5")
    add(stem, "conformity.producer_risk",
        integrate.quad(lambda r: g(r) * (1 - acc(r)), 0, tu, epsabs=1e-13, epsrel=1e-12,
                       points=[au / (1 + 3 * ur), min(au, tu) * 0.999])[0], "quadrature (SciPy), JCGM 106 9.5")

# JCGM GUM-5:2026, 10.7.2: conformance probability for a measured value ρ̂, posterior ∝ g(ρ)·φ((ρ̂ − ρ)/(u_rel·ρ̂));
# the guide prints "about 11 %" for ρ̂ = 0.225 mg/m³.
p = project("gum5-e10-tspm-specific-risks")
c = p["conformity"]
pr, tu, ur = c["process"], c["upper"], c["u_relative"]
g = lambda r: stats.lognorm.pdf(r, pr["sdlog"], scale=math.exp(pr["meanlog"]))
for res in c["results"]:
    rh = res["value"]
    post = lambda r, rh=rh: g(r) * stats.norm.pdf(rh, r, ur * rh)
    lo, hi = rh * (1 - 12 * ur), rh * (1 + 12 * ur)
    add("gum5-e10-tspm-specific-risks", f"conformity.results.{res['name']}.conformance_probability",
        integrate.quad(post, lo, tu, epsabs=0, epsrel=1e-12)[0] / integrate.quad(post, lo, hi, epsabs=0, epsrel=1e-12, points=[tu])[0],
        "ratio of two quadratures of the posterior density (SciPy)")

# JCGM GUM-5:2026, Example 9, ordinary least squares: the slope is a linear combination Σ c_k Y_k of the six mean
# responses (the coefficients of the model of the project file); Welch–Satterthwaite formula with the degrees of
# freedom of the responses. 9.5.1.4 prints ν_eff = 2.7.
p = project("gum5-e9-torque-slope-ols")
coef = {m.group(2): float(m.group(1)) for m in re.finditer(r"([0-9.eE+-]+)\*(Y\d)", p["model"]["output"]["expression"])}
ins = {i["name"]: i for i in p["model"]["inputs"]}
assert set(coef) == set(ins)
terms = {k: (coef[k] * ins[k]["distribution"]["sd"]) ** 2 for k in coef}
add("gum5-e9-torque-slope-ols", "gum.effective_dof", sum(terms.values()) ** 2 / sum(terms[k] ** 2 / ins[k]["dof"] for k in coef),
    "Welch–Satterthwaite formula for β = Σ c_k Y_k")
# Table 9.3 prints the 95 % intervals of the slope, not U; U is half the width of the interval.
add("gum5-e9-torque-slope-ols", "gum.expanded_uncertainty", (1.0158 - 1.0055) / 2, "half the width of the printed interval [1.0055, 1.0158]")
add("gum5-e9-torque-slope-wls", "gum.expanded_uncertainty", (1.0101 - 1.0069) / 2, "half the width of the printed interval [1.0069, 1.0101]")

# GUM-5 Example 2, 2.4.1.2: the text prints u = 0.002 ng and the variance u² = 4.1 × 10⁻⁶ ng².
add("gum5-e2-benzo-a-pyrene", "gum.standard_uncertainty", math.sqrt(4.1e-6), "square root of the printed variance 4.1 × 10⁻⁶ ng²")

# ILAC P14, 5.5: the reported expanded uncertainty is not smaller than the CMC. The CMC of the project is an
# illustrative number, not one of a source; U = 58 mg is the printed value of EA-4/02 S2.
add("ilac-p14-cmc-floor-weight-10kg", "gum.reported_expanded_uncertainty",
    max(58.0, project("ilac-p14-cmc-floor-weight-10kg")["reporting"]["cmc"]["expanded"]), "the larger of U = 58 mg and the CMC of the project")

# IUPAC 2024, Example 4I: c(NaCl) from the mass balance at the endpoint with [Ag⁺] = √(K_sp2/[CrO₄²⁻]) and
# [Cl⁻] = K_sp1/[Ag⁺], in mmol/L (the example prints the relative difference from the conventional estimate, 0.24 %).
ins = {i["name"]: i["distribution"] for i in project("iupac2024-3a-argentometric-titration-ksp")["multivariate"]["inputs"]}
v, ve = ins["V_NaCl"]["value"], ins["V_Ag"]["value"]
ag = math.sqrt(ins["Ksp2"]["value"] / (ins["c_K"]["value"] * v / (v + ve)))
add("iupac2024-3a-argentometric-titration-ksp", "multivariate.gum.estimate.c_NaCl",
    (ins["c_Ag"]["value"] * ve - 1000 * (ag - ins["Ksp1"]["value"] / ag) * (v + ve)) / v, "mass balance at the endpoint, closed form")

# IUPAC 2024, Example 4A: H = γ(Ca)·M(CaCO₃)/M(Ca) + γ(Mg)·M(CaCO₃)/M(Mg); the example prints u(H) ≈ 3 mg/L.
ins = {i["name"]: i["distribution"] for i in project("iupac2024-4a-water-hardness")["model"]["inputs"]}
add("iupac2024-4a-water-hardness", "gum.estimate",
    ins["g_Ca"]["mean"] * ins["M_CaCO3"]["value"] / ins["M_Ca"]["value"] + ins["g_Mg"]["mean"] * ins["M_CaCO3"]["value"] / ins["M_Mg"]["value"],
    "the measurement model with the printed inputs")

# IUPAC 2024, Example 4B: correlation coefficients of the three isotopic abundances x28 = 1/S, x29 = R29/S,
# x30 = R30/S, S = 1 + R29 + R30, by the law of propagation with the analytic Jacobian (the example prints the
# abundances and their standard uncertainties).
ins = {i["name"]: i["distribution"] for i in project("iupac2024-4b-silicon-isotopic-abundances")["multivariate"]["inputs"]}
r29, r30 = ins["R29"]["mean"], ins["R30"]["mean"]
ssum = 1 + r29 + r30
jac = np.array([[-1, -1], [ssum - r29, -r29], [-r30, ssum - r30]]) / ssum ** 2
cov = jac @ np.diag([ins["R29"]["sd"] ** 2, ins["R30"]["sd"] ** 2]) @ jac.T
sd = np.sqrt(np.diag(cov))
add("iupac2024-4b-silicon-isotopic-abundances", "multivariate.gum.correlations.0", cov[0, 1] / (sd[0] * sd[1]),
    "law of propagation, analytic Jacobian")
add("iupac2024-4b-silicon-isotopic-abundances", "multivariate.gum.correlations.1", cov[0, 2] / (sd[0] * sd[2]),
    "law of propagation, analytic Jacobian")

# MUPR Example B1: mean recovery 0.389/0.4; Example B6: mean of the fifteen recoveries (the guide prints fewer digits).
t = project("mupr-b1-nitrate")["topdown"]["recovery"]["tests"][0]
add("mupr-b1-nitrate", "topdown.recovery.mean_percent", 100 * t["mean"] / t["reference"], "100·(mean found)/(spiked value)")
# The test statistic of Eq. (B1.3): the guide prints 0.982, computed with R̄ rounded to 0.972; with R̄ = 0.9725 and
# u(R̄) = R̄·√((s/(√n·mean))² + (u(C)/C)²) it is 0.963.
recovery = t["mean"] / t["reference"]
u_recovery = recovery * math.hypot(t["sd"] / (math.sqrt(t["n"]) * t["mean"]), t["expanded"] / t["k"] / t["reference"])
add("mupr-b1-nitrate", "topdown.recovery.statistic", abs(1 - recovery) / u_recovery,
    "|1 − R̄|/u(R̄) with R̄ = 0.389/0.4; the guide prints 0.982, with R̄ rounded to 0.972")
add("mupr-b6-sediment-22-pt", "topdown.recovery.mean_percent", 100 * float(rec.mean()), "mean of the fifteen recoveries of Table B6.3")

# Nordtest TR 537 §8.2, Example B: root mean square of the three biases of Table 6 (the handbook prints 3.76) and
# U = 2 u_c with u_c = √(u(Rw)² + RMS_bias² + u(C_ref)²) (the handbook prints 9.7 → 10 %).
p = project("nordtest-8-bod-pt")
b = p["topdown"]["bias"][0]["references"]
rms = math.sqrt(statistics.mean((100 * (r["mean"] - r["reference"]) / r["reference"]) ** 2 for r in b))
u_ref = statistics.mean(r["sd_reproducibility_percent"] / math.sqrt(r["labs"]) for r in b)
v = p["topdown"]["precision"][0]["data"]["values"]
u_rw = 100 * statistics.stdev(v) / statistics.mean(v)
add("nordtest-8-bod-pt", "topdown.bias.u(bias).rms", rms, "TR 537 §8.2: √(Σ bias_i²/n) of Table 6")
add("nordtest-8-bod-pt", "topdown.levels.0.relative_expanded_percent", 2 * math.sqrt(u_rw ** 2 + rms ** 2 + u_ref ** 2),
    "TR 537 §8.2: 2√(u(Rw)² + RMS_bias² + u(C_ref)²) from the data")

# Nordtest TR 569, Example 8: F = s₁²/s₂² of the two periods (the example prints 1.037). Example 12: s_r and s_between
# of the one-way analysis of variance (footnote 24 prints them ten times too small, research log F53).
r = project("tr569-ex8-copper-r-review")["control_chart"]["review"]
add("tr569-ex8-copper-r-review", "control_chart.review.f", r["previous"]["sd"] ** 2 / r["current"]["sd"] ** 2, "0.0975²/0.0957²")
add("tr569-ex12-pooling-sr-srw", "control_chart.precision.s_r", math.sqrt(ms_w), "one-way analysis of variance: √MS_within")
add("tr569-ex12-pooling-sr-srw", "control_chart.precision.s_between", math.sqrt((ms_b - ms_w) / n),
    "one-way analysis of variance: √((MS_between − MS_within)/n)")

# NIST TN 1900 E13: α = (L₁ − L₀)/(L₀ (T₁ − T₀)) in 10⁻⁶ K⁻¹ (TN 1900 prints 1.73 × 10⁻⁵ K⁻¹).
for stem in ("nist-tn1900-e13-thermal-expansion-gaussian-95", "nist-tn1900-e13-thermal-expansion-gaussian-99"):
    q = {i["name"]: i["distribution"]["mean"] for i in project(stem)["model"]["inputs"]}
    add(stem, "gum.estimate", 1e6 * (q["L_1"] - q["L_0"]) / (q["L_0"] * (q["T_1"] - q["T_0"])), "the measurement model with the printed inputs")

# EURAMET cg-18 v4.0, H1.4 to H3.4: slope of the error function through zero, a₁ = Σ p_j I_j E_j / Σ p_j I_j² with
# p_j = 1/u²(E_j) (C2.2-16, C2.2-18a); the guide prints four digits, in three examples without the sign. H3.4/A:
# U(W) at zero load, 2·α_W with α_W² = d₀²/12 + d²/12 + s² (7.4.1-6); the guide prints α_W² = 62.133 kg².
for key in ("h1-a", "h1-b", "h2-a", "h3-a", "h3-b"):
    ef = project(f"cg18-{key}-weighing-result")["error_function"]
    pts = ef["points"]
    w = [1 / (q["u_reference"] ** 2 + q["u_indication"] ** 2) for q in pts]
    add(f"cg18-{key}-weighing-result", "error_function.coefficients.0",
        sum(wj * q["indication"] * q["error"] for wj, q in zip(w, pts)) / sum(wj * q["indication"] ** 2 for wj, q in zip(w, pts)),
        "weighted least squares through zero, C2.2-16 and C2.2-18a")
iv = project("cg18-h3-a-weighing-result")["error_function"]["in_use"]["intervals"][0]
u0 = 2 * math.sqrt(iv["d"] ** 2 / 6 + statistics.variance(iv["repeatability"]))
add("cg18-h3-a-weighing-result", "error_function.in_use.expanded_at_lower.0", u0, "2√(d₀²/12 + d²/12 + s²), 7.4.1-6")
add("cg18-h3-a-weighing-result", "error_function.in_use.global_at_lower.0", u0, "2√(d₀²/12 + d²/12 + s²), 7.4.1-6")

# MUPR Example B6: standard deviation of the fifteen recoveries (the guide prints the mean, 0.9174, and u(R̿)).
add("mupr-b6-sediment-22-pt", "topdown.recovery.sd_percent", 100 * float(rec.std(ddof=1)), "standard deviation of the fifteen recoveries of Table B6.3")

# Eurachem/CITAC sampling guide (2019), Example A4, 4 g test samples: mean of the forty values (the guide prints 341).
dup = project("ufs-a4-vitamin-a-porridge-4g")["sampling"]["duplicates"]
add("ufs-a4-vitamin-a-porridge-4g", "sampling.mean", statistics.mean(v for row in dup for v in row), "mean of the forty values of Table A4.3")

# QUAM:2012 A1 and A3: u_c by the law of propagation and by Kragten's spreadsheet method. A1 prints 0.9 mg/L; A3
# prints u(y)² = 3.34 × 10⁻⁸ in the spreadsheet and u_c = 0.00018 mol/L.
for stem in ("quam-a1-cadmium-standard", "quam-a3-hcl-titration"):
    first, kragten = model_uncertainties(stem)
    add(stem, "gum.standard_uncertainty", first, "law of propagation, central differences")
    add(stem, "gum.kragten_uncertainty", kragten, "Kragten's spreadsheet method, QUAM:2012 E.2")

# JCGM GUM-5:2026, Example 5: the model is a sum of products of independent normal quantities, E = Σ_A A·G_A with
# G_A = Σ c_k F_k. Exact mean Σ µ_A µ_G and exact variance Σ (µ_A² σ_G² + µ_G² σ_A² + σ_A² σ_G²): the reference of
# the Monte Carlo results (the guide evaluates the law of propagation only and prints 4282.04 kt and 835.16 kt).
for stem in ("gum5-e5-ghg-inventory-agriculture", "gum5-e5-ghg-inventory-agriculture-shared-activity"):
    p = project(stem)
    ins = {i["name"]: i["distribution"] for i in p["model"]["inputs"]}
    assert all(d["type"] == "normal" for d in ins.values())
    terms = re.findall(r"([0-9/]+)\*(A\d)\*(F\d)", p["model"]["output"]["expression"])
    assert len(terms) == 6 and len({f for _, _, f in terms}) == 6
    groups = {}
    for c, a, f in terms:
        groups.setdefault(a, []).append((float(Fraction(c)), f))
    mean = var = 0.0
    for a, fs in groups.items():
        mg, vg = sum(c * ins[f]["mean"] for c, f in fs), sum((c * ins[f]["sd"]) ** 2 for c, f in fs)
        ma, va = ins[a]["mean"], ins[a]["sd"] ** 2
        mean += ma * mg
        var += ma * ma * vg + mg * mg * va + va * vg
    add(stem, "mcm.estimate", mean, "exact expectation of the sum of products of independent quantities")
    add(stem, "mcm.standard_uncertainty", math.sqrt(var), "exact standard deviation of the sum of products of independent quantities")

# JCGM GUM-5:2026, Example 12, Table 12.3: the limits of the highest posterior density intervals are printed for τ/µ
# (0.0000, 0.0008) and σ/µ (0.0013, 0.0020); the recorded limits of τ and σ are these times the mean of the fifty
# values.
items = project("gum5-e12-between-bottle-homogeneity-bayes")["proficiency"]["homogeneity"]["items"]
mu12 = statistics.mean(v for row in items for v in row)
for k, rel in (("tau_hpd_upper", 0.0008), ("sigma_hpd_lower", 0.0013), ("sigma_hpd_upper", 0.0020)):
    add("gum5-e12-between-bottle-homogeneity-bayes", f"proficiency.homogeneity.{k}", rel * mu12,
        "printed limit of Table 12.3 (relative to µ) × mean of the data")

# IUPAC 2024, Example 4I: standard deviation of c(NaCl) = c(Ag)·(V_Ag + δV_Ag + δV_E)/(V_NaCl + δV_NaCl) by NumPy
# Monte Carlo, 10⁷ draws (the example prints u = 0.026 mmol/L), and u(c(NaCl)) of the mass balance with the
# solubility products (Example 3A of the library) by the law of propagation with central differences.
ins = {i["name"]: i["distribution"] for i in project("iupac2024-4i-argentometric-titration")["model"]["inputs"]}
rng = np.random.default_rng(20242)


def draw(d):
    if d["type"] == "constant":
        return d["value"]
    if d["type"] == "normal":
        return rng.normal(d["mean"], d["sd"], N)
    assert d["type"] == "triangular"
    return rng.triangular(d["value"] - d["half_width"], d["value"], d["value"] + d["half_width"], N)


q = {k: draw(d) for k, d in ins.items()}
add("iupac2024-4i-argentometric-titration", "mcm.standard_uncertainty",
    float((q["c_Ag"] * (q["V_Ag"] + q["dV_Ag"] + q["dV_E"]) / (q["V_NaCl"] + q["dV_NaCl"])).std(ddof=1)),
    "Monte Carlo, 10⁷ draws (NumPy, seed 20242)")
ins = {i["name"]: i["distribution"] for i in project("iupac2024-3a-argentometric-titration-ksp")["multivariate"]["inputs"]}


def c_nacl(x):
    vn, vt = x["V_NaCl"] + x["dV_NaCl"], x["V_Ag"] + x["dV_Ag"] + x["dV_E"]
    silver = math.sqrt(x["Ksp2"] / (x["c_K"] * vn / (vn + vt)))
    return (x["c_Ag"] * vt - 1000 * (silver - x["Ksp1"] / silver) * (vn + vt)) / vn


x0 = {k: d.get("mean", d.get("value")) for k, d in ins.items()}
u2 = 0.0
for k, d in ins.items():
    if standard_deviation(d) > 0:
        u2 += ((c_nacl({**x0, k: x0[k] + 1e-6}) - c_nacl({**x0, k: x0[k] - 1e-6})) / 2e-6 * standard_deviation(d)) ** 2
add("iupac2024-3a-argentometric-titration-ksp", "multivariate.gum.standard_uncertainty.c_NaCl", math.sqrt(u2),
    "law of propagation, central differences of the closed form")

# EURAMET cg-18 v4.0, H4.4 with s_m = 0: the guide prints the variance of a₁, 5.109 × 10⁻⁸ (mg/g)², and
# u(a₁) = 0.000 23 mg/g; the recorded value is the square root of the printed variance.
add("cg18-h4-400g-error-function", "error_function.u_coefficients.0", math.sqrt(5.109e-8), "√ of the printed variance of a₁")


def recorded(stem, path):
    """The recorded reference value at `path` under `expected` (a number names the element of a list):
    (value, tolerance)."""
    node = project(stem)["expected"]
    parts = path.split(".")
    i = 0
    while i < len(parts):
        key = parts[i]
        while isinstance(node, dict) and key not in node and i + 1 < len(parts):  # names that contain a full stop
            i += 1
            key += "." + parts[i]
        node = node[int(key)] if isinstance(node, list) else node[key]
        i += 1
    if isinstance(node, dict):
        return float(node["value"]), float(node["tolerance"])
    return float(node), 0.0


if __name__ == "__main__":
    bad = 0
    for stem, path, value, how in OUT:
        line = f"{stem}  {path} = {value:.10g}  ({how})"
        if "--check" in sys.argv:
            ref, tol = recorded(stem, path)
            ok = abs(value - ref) <= tol
            bad += not ok
            line += f"  recorded {ref:.10g} ± {tol:.3g}: {'ok' if ok else 'OUTSIDE'}"
        print(line)
    print(f"{len(OUT)} values" + (f", {bad} outside the tolerance" if "--check" in sys.argv else ""))
    sys.exit(1 if bad else 0)
