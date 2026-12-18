"""How 5,000 binary microloans add up to a normal, and what correlation does to it. Calibrated to Colombia's monthly delinquency by segment.

    python src/run.py   # needs data/raw/delinquency_by_product.csv from src/fetch.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import clt as C

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
N = 5000
SEED = 82
SIMS = 100_000
SEGMENTS = {"micro_small": ("MICRO MENOR TOTAL", "Microcredit up to 25 minimum wages"),
            "micro_large": ("MICRO MAYOR TOTAL", "Microcredit 25-120 minimum wages"),
            "personal": ("LIBRE INVERSIÓN", "Personal loans"),
            "cards": ("TARJETA DE CRÉDITO TOTAL", "Credit cards"),
            "payroll": ("LIBRANZA TOTAL", "Payroll loans"),
            }
START = "2018-04-30"   # Feb-Mar 2018: about a million microcredit clients left the client counts (reporting break)
CALM = (START, "2023-03-31")
STRESS = ("2023-04-30", "2025-03-31")     # the 2023-2025 household-credit deterioration
N_GRID = [1, 3, 10, 30, 100, 300, 1000, 3000, 5000, 20000]
RHO_GRID = [0.0, 0.01, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15]
N3D = [50, 100, 250, 500, 1000, 2500, 5000, 10000]


def load():
    d = pd.read_csv(ROOT / "data" / "raw" / "delinquency_by_product.csv", parse_dates=["date"])
    out = {}
    for k, (prod, _) in SEGMENTS.items():
        x = d[d["product"] == prod].groupby("date").sum(numeric_only=True)
        clients = x[["clients_a", "clients_b", "clients_c", "clients_d", "clients_e"]].sum(axis=1)
        out[k] = pd.DataFrame({"rate": x["clients_30"] / clients, "clients": clients, "past_due_share": 1 - x["current"] / x["balance"],
                               "balance": x["balance"]})
        out[k] = out[k][out[k].index >= pd.Timestamp(START)]
    return out


def window(s, lo, hi):
    return s[(s.index >= pd.Timestamp(lo)) & (s.index <= pd.Timestamp(hi))]


def main():
    seg = load()
    m = {"n": N, "segments": {}, "calm": CALM, "stress": STRESS}
    for k, df in seg.items():
        r = df["rate"].dropna()
        r = r[r.index >= pd.Timestamp(START)]
        p_fit, rho_fit = C.fit_vasicek(r)
        m["segments"][k] = {"name": SEGMENTS[k][1], "months": len(r), "first": str(r.index.min().date()), "last": str(r.index.max().date()),
                            "mean_rate": float(r.mean()), "calm_mean": float(window(r, *CALM).mean()), "stress_mean": float(window(r, *STRESS).mean()),
                            "peak": float(r.max()), "peak_date": str(r.idxmax().date()), "low": float(r.min()), "last_rate": float(r.iloc[-1]),
                            "vasicek_p": p_fit, "vasicek_rho": rho_fit, "clients_last": int(df["clients"].iloc[-1]),
                            "avg_balance_last": float(df["balance"].iloc[-1] / df["clients"].iloc[-1])}
    mic = m["segments"]["micro_small"]
    p, rho = mic["calm_mean"], mic["vasicek_rho"]
    m["p"], m["rho"] = p, rho
    m["basel_rho"] = C.basel_retail_rho(p)
    m["default_corr"] = C.default_corr(p, rho)
    # 1. independent loans: the CLT at work
    conv = []
    for n in N_GRID:
        mu, sd = n * p, math.sqrt(n * p * (1 - p))
        pmf = C.binom_pmf(n, p)
        q999 = C.quantile_from_pmf(pmf, 0.999)
        conv.append({"n": n, "mean": mu, "sd": sd, "sd_rate": sd / n, "skew": (1 - 2 * p) / sd, "ks": C.ks_binom_vs_normal(n, p),
                     "berry_esseen": C.berry_esseen(n, p), "np_rule": n * p >= 10 and n * (1 - p) >= 10,
                     "q999_exact": q999, "q999_normal": mu + stats.norm.ppf(0.999) * sd})
    m["convergence"] = conv
    # 2. correlated loans: the variance stops shrinking
    corr = []
    for n in N_GRID:
        pmf = C.mixture_pmf(n, p, rho)
        k = np.arange(n + 1)
        mean = float((k * pmf).sum()); var = float(((k - mean) ** 2 * pmf).sum())
        ind_sd = math.sqrt(n * p * (1 - p))
        # gap between the correlated distribution and the normal a CLT user would assume
        cdf = np.cumsum(pmf)
        gap = float(np.max(np.abs(cdf - C.normal_cdf_cc(k, n, p))))
        corr.append({"n": n, "sd": math.sqrt(var), "sd_rate": math.sqrt(var) / n, "sd_formula": math.sqrt(n * p * (1 - p) * (1 + (n - 1) * m["default_corr"])),
                     "variance_ratio": var / ind_sd ** 2, "effective_n": n / (var / ind_sd ** 2), "gap_vs_normal": gap,
                     "q999": C.quantile_from_pmf(pmf, 0.999)})
    m["correlated"] = corr
    m["sd_rate_floor"] = math.sqrt(m["default_corr"] * p * (1 - p))
    # 3. the 5,000-loan portfolio, with the correlation measured in the data and with Basel's retail correlation
    pi = C.binom_pmf(N, p)
    stress_rate = mic["stress_mean"]
    s_obs = int(round(stress_rate * N))
    port = {"expected": N * p, "sd_independent": math.sqrt(N * p * (1 - p)), "stress_rate": stress_rate, "stress_defaults": s_obs,
            "p_stress_independent": float(pi[s_obs:].sum()), "z_stress_independent": (s_obs - N * p) / math.sqrt(N * p * (1 - p))}
    for q in (0.95, 0.99, 0.999):
        port[f"q{q}_independent"] = C.quantile_from_pmf(pi, q)
        port[f"q{q}_normal"] = float(N * p + stats.norm.ppf(q) * port["sd_independent"])
    scen = {}
    for name, r_ in (("fitted", rho), ("basel", m["basel_rho"])):
        pc_ = C.mixture_pmf(N, p, r_)
        k = np.arange(N + 1)
        d = {"rho": r_, "default_corr": C.default_corr(p, r_), "sd": float(math.sqrt(((k - N * p) ** 2 * pc_).sum())),
             "p_stress": float(pc_[s_obs:].sum()), "pd_1_in_100": float(C.cond_pd(p, r_, stats.norm.ppf(0.01))),
             "z_of_stress": float((stats.norm.ppf(p) - stats.norm.ppf(stress_rate) * math.sqrt(1 - r_)) / math.sqrt(r_))}
        for q in (0.95, 0.99, 0.999):
            d[f"q{q}"] = C.quantile_from_pmf(pc_, q)
            d[f"q{q}_vasicek_inf"] = C.vasicek_quantile(p, r_, q) * N
        scen[name] = d
        if name == "fitted":
            pc = pc_
    port["scenarios"] = scen
    m["portfolio"] = port
    # 4. Monte Carlo (two ways to the same answer as the exact mixture)
    rng = np.random.default_rng(SEED)
    z = rng.standard_normal(SIMS)
    s_corr = rng.binomial(N, C.cond_pd(p, rho, z))
    s_ind = rng.binomial(N, p, SIMS)
    m["monte_carlo"] = {"sims": SIMS, "seed": SEED, "ind_mean": float(s_ind.mean()), "ind_sd": float(s_ind.std(ddof=1)), "corr_mean": float(s_corr.mean()),
                        "corr_sd": float(s_corr.std(ddof=1)), "ind_q999": float(np.quantile(s_ind, 0.999)), "corr_q999": float(np.quantile(s_corr, 0.999)),
                        "corr_share_above_stress": float((s_corr >= s_obs).mean()), "ind_share_above_stress": float((s_ind >= s_obs).mean())}
    # 5. surface: how far the CLT-normal 99.9% quantile is from the truth, by n and rho
    surf = [[0.0] * len(N3D) for _ in RHO_GRID]
    for i, r_ in enumerate(RHO_GRID):
        for j, n in enumerate(N3D):
            pm = C.mixture_pmf(n, p, r_)
            surf[i][j] = C.quantile_from_pmf(pm, 0.999) / (n * p + stats.norm.ppf(0.999) * math.sqrt(n * p * (1 - p)))
    m["surface"] = {"rho": RHO_GRID, "n": N3D, "ratio_q999_to_normal": surf}
    OUT.mkdir(exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(m, indent=1, ensure_ascii=False))
    hist = {k: {"dates": [d.strftime("%Y-%m") for d in df.index], "rate": df["rate"].round(6).tolist()} for k, df in seg.items()}
    chart = {"history": hist, "sims": {"ind": np.bincount(s_ind, minlength=N + 1)[:1200].tolist(), "corr": np.bincount(s_corr, minlength=N + 1)[:2500].tolist()},
             "pmf_ind": pi[:1200].tolist(), "pmf_corr": pc[:2500].tolist()}
    (OUT / "chart_data.json").write_text(json.dumps(chart))
    app = {"p": p, "rho": rho, "n": N, "segments": {k: {"name": v["name"], "p": v["calm_mean"], "rho": v["vasicek_rho"], "stress": v["stress_mean"]} for k, v in m["segments"].items()}}
    (OUT / "app_data.json").write_text(json.dumps(app))
    parity = {"cases": []}
    for n, pp, rr in ((5000, p, rho), (500, p, rho), (100, 0.2, 0.05), (2000, 0.03, 0.12), (5000, p, 0.0), (30, 0.1, 0.0)):
        pm = C.mixture_pmf(n, pp, rr)
        kk = np.arange(n + 1)
        mean = float((kk * pm).sum())
        parity["cases"].append({"n": n, "p": pp, "rho": rr, "mean": mean, "var": float(((kk - mean) ** 2 * pm).sum()),
                                "q": {str(q): C.quantile_from_pmf(pm, q) for q in (0.5, 0.95, 0.99, 0.999)},
                                "pmf_at": {str(int(x)): float(pm[int(x)]) for x in (round(n * pp), round(n * pp * 1.5))},
                                "ks": C.ks_binom_vs_normal(n, pp), "vasicek": C.vasicek_quantile(pp, rr, 0.999) if rr > 0 else None})
    (OUT / "parity.json").write_text(json.dumps(parity))
    build_app(app)
    return m


def build_app(app):
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "app" / "clt.js").read_text(encoding="utf-8")
    html = html.replace("/*CLT_JS*/", js).replace("/*APP_DATA*/", "const DATA = " + json.dumps(app) + ";")
    (OUT / "clt_credit.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    m = main()
    for k, v in m["segments"].items():
        print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})
    print("p", m["p"], "rho", m["rho"], "basel", m["basel_rho"], "dcorr", m["default_corr"], "floor", m["sd_rate_floor"])
    for c in m["convergence"]: print({a: (round(b, 4) if isinstance(b, float) else b) for a, b in c.items()})
    for c in m["correlated"]: print({a: (round(b, 4) if isinstance(b, float) else b) for a, b in c.items()})
    print(json.dumps(m["portfolio"], indent=0)); print(m["monte_carlo"])
    print(np.round(m["surface"]["ratio_q999_to_normal"], 2))
