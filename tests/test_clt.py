import json
import math
import sys
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import clt as C  # noqa: E402


def test_binomial_and_normal_match_scipy():
    pmf = C.binom_pmf(500, 0.09)
    assert np.allclose(pmf, stats.binom.pmf(np.arange(501), 500, 0.09), rtol=1e-10, atol=1e-300)
    assert abs(C.normal_cdf_cc(50, 500, 0.09) - stats.norm.cdf(50.5, 45, math.sqrt(500 * 0.09 * 0.91))) < 1e-15


def test_clt_gap_shrinks_like_one_over_root_n_and_respects_berry_esseen():
    gaps = [C.ks_binom_vs_normal(n, 0.1) for n in (100, 400, 1600, 6400)]
    assert all(a > b for a, b in zip(gaps, gaps[1:]))
    assert 1.6 < gaps[0] / gaps[2] < 6   # 16x more loans, about 4x smaller gap
    for n in (10, 100, 1000):
        assert C.ks_binom_vs_normal(n, 0.1) <= C.berry_esseen(n, 0.1) + 0.5 / math.sqrt(n * 0.09)  # continuity-corrected gap within the bound's order


def test_mixture_reduces_to_binomial_and_has_the_right_variance():
    assert np.allclose(C.mixture_pmf(300, 0.1, 0.0), C.binom_pmf(300, 0.1))
    n, p, rho = 2000, 0.1, 0.05
    pm = C.mixture_pmf(n, p, rho)
    k = np.arange(n + 1)
    mean = (k * pm).sum(); var = ((k - mean) ** 2 * pm).sum()
    rd = C.default_corr(p, rho)
    assert abs(mean - n * p) < 1e-6 and abs(var / (n * p * (1 - p) * (1 + (n - 1) * rd)) - 1) < 1e-4
    # large n: the default rate's quantile approaches Vasicek's closed form
    assert abs(C.quantile_from_pmf(C.mixture_pmf(20000, p, rho), 0.999) / 20000 - C.vasicek_quantile(p, rho, 0.999)) < 0.01


def test_vasicek_fit_recovers_parameters():
    rng = np.random.default_rng(0)
    z = rng.standard_normal(20000)
    rates = C.cond_pd(0.08, 0.04, z)
    p, rho = C.fit_vasicek(rates)
    assert abs(p - 0.08) < 0.002 and abs(rho - 0.04) < 0.002
    assert abs(C.basel_retail_rho(0.0) - 0.16) < 1e-12 and C.basel_retail_rho(0.5) < 0.031


def test_excel_matches_python():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    wb = load_workbook(ROOT / "excel" / "82_Esqueleto_Cartera_5000.xlsx", data_only=True)
    c = wb["Calibracion"]
    assert abs(c["B4"].value - m["p"]) < 1e-6 and abs(c["F11"].value - m["rho"]) < 1e-6 and abs(c["F13"].value - m["basel_rho"]) < 1e-6
    s = wb["Suma_independientes"]
    assert s["J11"].value == s["J12"].value == m["portfolio"]["q0.999_independent"] and s["J14"].value == m["portfolio"]["stress_defaults"]
    k = wb["Correlacion"]
    assert abs(k["D17"].value - m["portfolio"]["scenarios"]["fitted"]["q0.999_vasicek_inf"]) < 0.01
    assert abs(k["B20"].value - m["portfolio"]["scenarios"]["fitted"]["pd_1_in_100"]) < 1e-6
    e = json.loads((ROOT / "outputs" / "excel_sim.json").read_text())
    u = np.array(e["u"])
    sim = wb["Simulacion"]
    z = stats.norm.ppf(u[:, 0])
    pz = C.cond_pd(m["p"], m["rho"], z)
    for i in range(0, len(u), 37):
        r = e["first_row"] + i
        assert sim[f"G{r}"].value == stats.binom.ppf(u[i, 1], m["n"], pz[i])
        assert sim[f"H{r}"].value == stats.binom.ppf(u[i, 2], m["n"], m["p"])


def test_readme_numbers_match_metrics():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    readme = (ROOT / "README.md").read_text()
    P, F, B = m["portfolio"], m["portfolio"]["scenarios"]["fitted"], m["portfolio"]["scenarios"]["basel"]
    c5 = next(c for c in m["correlated"] if c["n"] == 5000)
    i5 = next(c for c in m["convergence"] if c["n"] == 5000)
    for x in (f"{m['p'] * 100:.2f}%", f"{m['rho'] * 100:.2f}%", f"{P['sd_independent']:.1f}", f"{F['sd']:.1f}", f"{P['q0.999_normal']:.0f}", str(F["q0.999"]),
              str(B["q0.999"]), f"{c5['effective_n']:.0f}", f"{i5['ks'] * 100:.2f}", f"{c5['gap_vs_normal'] * 100:.0f}", f"{P['z_stress_independent']:.1f}",
              f"1 in {1 / F['p_stress']:.0f}", f"{m['basel_rho'] * 100:.1f}%", f"{F['pd_1_in_100'] * 100:.1f}%"):
        assert x in readme, x
