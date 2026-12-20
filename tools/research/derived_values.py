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
import statistics
import sys
from pathlib import Path

import numpy as np
from scipy import stats


def project(stem):
    return json.loads(Path(glob.glob(f"library/*/{stem}.json")[0]).read_text(encoding="utf-8"))


OUT = []  # (project, path under expected, value, how)


def add(stem, path, value, how):
    OUT.append((stem, path, float(value), how))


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


def recorded(stem, path):
    """The recorded reference value at `path` under `expected`: (value, tolerance)."""
    node = project(stem)["expected"]
    parts = path.split(".")
    i = 0
    while i < len(parts):
        key = parts[i]
        while key not in node and i + 1 < len(parts):  # names that contain a full stop
            i += 1
            key += "." + parts[i]
        node = node[key]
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
