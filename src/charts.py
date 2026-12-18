"""Charts for the CLT credit project: outputs/charts/*.png and *.html."""
import json
import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clt as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "charts"
INK, MUTED, GRID = "#1F2430", "#5B6475", "#E3E7EE"
TEAL, ORANGE, RED, LIGHT = "#00798C", "#D9822B", "#B3412E", "#7FB8C2"


def style(fig, title, subtitle=None, h=500, w=1000):
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{MUTED}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(title=dict(text=t, x=0.01, xanchor="left", y=0.96), font=dict(family="Calibri, Carlito, Arial", size=14, color=INK),
                      paper_bgcolor="white", plot_bgcolor="white", height=h, width=w, margin=dict(l=70, r=30, t=100, b=60))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    return fig


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.write_html(OUT / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(OUT / f"{name}.png", scale=2)


from plotly.subplots import make_subplots  # noqa: E402
from scipy import stats  # noqa: E402

SEGCOL = {"micro_small": RED, "micro_large": ORANGE, "personal": TEAL, "cards": LIGHT, "payroll": MUTED}


def history(m, d):
    fig = go.Figure()
    for k, c in SEGCOL.items():
        h = d["history"][k]
        fig.add_trace(go.Scatter(x=h["dates"], y=np.array(h["rate"]) * 100, mode="lines", name=m["segments"][k]["name"], line=dict(color=c, width=2.6 if k == "micro_small" else 1.8)))
    fig.add_vrect(x0=m["stress"][0][:7], x1=m["stress"][1][:7], fillcolor=RED, opacity=0.07, line_width=0, annotation_text="2023-2025 deterioration", annotation_position="top left")
    fig.update_yaxes(title="Clients more than 30 days late (%)", rangemode="tozero"); fig.update_layout(legend=dict(orientation="h", y=-0.15))
    mi = m["segments"]["micro_small"]
    style(fig, f"Small microcredit: {mi['calm_mean'] * 100:.1f}% of clients late before 2023, {mi['stress_mean'] * 100:.1f}% on average in the deterioration",
          "Monthly share of clients more than 30 days past due, all lenders supervised by the Superintendencia Financiera de Colombia. Every segment rose at the same time", h=540)
    save(fig, "delinquency_history")


def convergence(m):
    p = m["p"]
    ns = [10, 100, 1000, 5000]
    fig = make_subplots(rows=1, cols=4, subplot_titles=[f"n = {n:,}" for n in ns], horizontal_spacing=0.05)
    for i, n in enumerate(ns):
        pmf = C.binom_pmf(n, p)
        mu, sd = n * p, np.sqrt(n * p * (1 - p))
        lo, hi = max(0, int(mu - 5 * sd)), int(mu + 5 * sd) + 2
        k = np.arange(lo, hi)
        fig.add_trace(go.Bar(x=k / n * 100, y=pmf[lo:hi] * n / 100, marker_color=LIGHT, showlegend=i == 0, name="Exact binomial"), 1, i + 1)
        x = np.linspace(lo, hi, 300)
        fig.add_trace(go.Scatter(x=x / n * 100, y=stats.norm.pdf(x, mu, sd) * n / 100, mode="lines", line=dict(color=INK, width=2), showlegend=i == 0, name="Normal (CLT)"), 1, i + 1)
        c = next(c for c in m["convergence"] if c["n"] == n)
        fig.add_annotation(text=f"cdf gap {c['ks'] * 100:.2f}%<br>skew {c['skew']:.2f}", xref=f"x{i + 1 if i else ''} domain", yref=f"y{i + 1 if i else ''} domain", x=0.98, y=0.98, showarrow=False, align="right", font=dict(size=13, color=MUTED))
        fig.update_xaxes(title="Default rate (%)", row=1, col=i + 1)
    fig.update_yaxes(showticklabels=False); fig.update_layout(bargap=0.05, legend=dict(orientation="h", y=-0.25))
    style(fig, "Independent loans: the sum of payers and defaulters turns into a bell curve", f"Exact distribution of the default rate with p = {p * 100:.2f}% (small microcredit, 2018-2023) against the normal the CLT predicts", h=480, w=1400)
    save(fig, "clt_convergence")


def gap_vs_n(m):
    ns = [c["n"] for c in m["convergence"]]
    fig = go.Figure([go.Scatter(x=ns, y=[c["ks"] * 100 for c in m["convergence"]], mode="lines+markers", line=dict(color=TEAL, width=2.5), name="Independent: gap to the normal"),
                     go.Scatter(x=ns, y=[c["berry_esseen"] * 100 for c in m["convergence"]], mode="lines", line=dict(color=TEAL, dash="dot"), name="Berry-Esseen bound for independent loans"),
                     go.Scatter(x=ns, y=[c["gap_vs_normal"] * 100 for c in m["correlated"]], mode="lines+markers", line=dict(color=ORANGE, width=2.5), name=f"Correlated (ρ = {m['rho'] * 100:.2f}%)")])
    fig.update_xaxes(type="log", title="Loans in the portfolio"); fig.update_yaxes(type="log", title="Largest gap between cdfs (percentage points)")
    fig.update_layout(legend=dict(x=0.02, y=0.05))
    c5 = next(c for c in m["correlated"] if c["n"] == 5000); i5 = next(c for c in m["convergence"] if c["n"] == 5000)
    style(fig, f"With 5,000 loans the normal is off by {i5['ks'] * 100:.2f} points if loans are independent, and by {c5['gap_vs_normal'] * 100:.0f} if they are correlated",
          "Independent gaps shrink like 1/√n, as Berry-Esseen promises. Correlated gaps grow: more loans only sharpen the picture of a distribution that is not normal")
    save(fig, "gap_vs_n")


def sd_vs_n(m):
    ns = [c["n"] for c in m["convergence"]]
    fig = go.Figure([go.Scatter(x=ns, y=[c["sd_rate"] * 100 for c in m["convergence"]], mode="lines+markers", line=dict(color=TEAL, width=2.5), name="Independent: σ/√n"),
                     go.Scatter(x=ns, y=[c["sd_rate"] * 100 for c in m["correlated"]], mode="lines+markers", line=dict(color=ORANGE, width=2.5), name="Correlated")])
    fig.add_hline(y=m["sd_rate_floor"] * 100, line=dict(color=ORANGE, dash="dash"))
    fig.add_annotation(x=0.3, y=np.log10(m["sd_rate_floor"] * 100), yshift=-14, text=f"Floor √(ρ_D p(1−p)) = {m['sd_rate_floor'] * 100:.2f} points", showarrow=False, font=dict(color=ORANGE, size=14), xanchor="left")
    fig.update_xaxes(type="log", title="Loans in the portfolio"); fig.update_yaxes(type="log", title="Std. dev. of the default rate (points)")
    fig.update_layout(legend=dict(x=0.6, y=0.95))
    c5 = next(c for c in m["correlated"] if c["n"] == 5000)
    style(fig, f"Diversification stops working: 5,000 correlated loans carry the risk of {c5['effective_n']:.0f} independent ones",
          f"The default correlation implied by ρ = {m['rho'] * 100:.2f}% is only {m['default_corr'] * 100:.2f}%, but n − 1 = 4,999 pairs share it: Var = np(1−p)[1 + (n−1)ρ_D]")
    save(fig, "sd_vs_n")


def portfolio(m, d):
    P = m["portfolio"]; F = P["scenarios"]["fitted"]; n = m["n"]
    si, sc = np.array(d["sims"]["ind"]), np.array(d["sims"]["corr"])
    ki, kc = np.arange(len(si)), np.arange(len(sc))
    fig = go.Figure([go.Bar(x=ki, y=si / si.sum(), marker_color=LIGHT, name="Independent (100,000 simulations)"),
                     go.Bar(x=kc, y=sc / sc.sum(), marker_color=ORANGE, opacity=0.7, name="Correlated (100,000 simulations)")])
    x = np.arange(300, 1000)
    fig.add_trace(go.Scatter(x=x, y=stats.norm.pdf(x, P["expected"], P["sd_independent"]), mode="lines", line=dict(color=INK, width=2), name="Normal from the CLT"))
    for v, txt, col in ((P["q0.999_normal"], f"CLT 99.9%: {P['q0.999_normal']:.0f}", INK), (F["q0.999"], f"Correlated 99.9%: {F['q0.999']}", ORANGE), (P["stress_defaults"], f"2023-25 average: {P['stress_defaults']}", RED)):
        fig.add_vline(x=v, line=dict(color=col, dash="dash", width=1.5), annotation_text=txt, annotation_position="top right", annotation_font_color=col)
    fig.update_xaxes(title=f"Defaults among {n:,} small microloans", range=[350, 900]); fig.update_yaxes(title="Probability")
    fig.update_layout(barmode="overlay", bargap=0, legend=dict(x=0.6, y=0.75))
    style(fig, f"Under independence the 2023-25 default rate is a {P['z_stress_independent']:.1f}-sigma event; with correlation, a 1-in-{1 / F['p_stress']:.0f} one",
          f"p = {m['p'] * 100:.2f}%, ρ = {m['rho'] * 100:.2f}% fitted to 2018-2026. The CLT puts 99.9% of outcomes below {P['q0.999_normal']:.0f} defaults; the correlated model, below {F['q0.999']}", h=560, w=1100)
    save(fig, "portfolio_5000")


def surface3d(m):
    s = m["surface"]
    fig = go.Figure(go.Surface(x=np.log10(s["n"]), y=np.array(s["rho"]) * 100, z=s["ratio_q999_to_normal"], colorscale=[[0, "#BFE0E5"], [0.5, ORANGE], [1, RED]],
                               colorbar=dict(title="×", len=0.6)))
    fig.update_layout(scene=dict(xaxis=dict(title="Loans", tickvals=np.log10(s["n"]), ticktext=[f"{n:,}" for n in s["n"]]), yaxis_title="Asset correlation ρ (%)",
                                 zaxis_title="True / CLT 99.9% quantile", camera=dict(eye=dict(x=1.6, y=-1.6, z=0.8))))
    style(fig, "How much the CLT understates the 1-in-1,000 default count",
          "Exact 99.9% quantile with correlation divided by the normal one with independence. At ρ = 0 it falls to 1 as n grows; with any ρ it grows with n", h=640, w=1000)
    save(fig, "understatement_surface_3d")


if __name__ == "__main__":
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    d = json.loads((ROOT / "outputs" / "chart_data.json").read_text())
    history(m, d); convergence(m); gap_vs_n(m); sd_vs_n(m); portfolio(m, d); surface3d(m)
    print("charts done")
