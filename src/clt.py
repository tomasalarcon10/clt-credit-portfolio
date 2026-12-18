"""Sums of Bernoulli defaults: exact binomial, the normal (CLT) approximation, and the one-factor Vasicek model when defaults are correlated."""
from __future__ import annotations

import math

import numpy as np
from scipy import special, stats

GRID = 801                     # points for integrating over the common factor
ZMAX = 8.0


def binom_pmf(n, p):
    k = np.arange(n + 1)
    lp = special.gammaln(n + 1) - special.gammaln(k + 1) - special.gammaln(n - k + 1) + k * math.log(p) + (n - k) * math.log1p(-p)
    return np.exp(lp)


def normal_cdf_cc(k, n, p):
    """Normal approximation to P(S <= k) with continuity correction."""
    mu, sd = n * p, math.sqrt(n * p * (1 - p))
    return stats.norm.cdf((np.asarray(k) + 0.5 - mu) / sd)


def ks_binom_vs_normal(n, p):
    """Largest gap between the exact binomial cdf and its normal approximation (with continuity correction)."""
    cdf = np.cumsum(binom_pmf(n, p))
    return float(np.max(np.abs(cdf - normal_cdf_cc(np.arange(n + 1), n, p))))


def berry_esseen(n, p, c=0.4748):
    """Berry-Esseen bound on the sup gap between the standardized sum's cdf and Φ (Shevtsova's constant)."""
    rho3 = p * (1 - p) * (p ** 2 + (1 - p) ** 2)
    return c * rho3 / ((p * (1 - p)) ** 1.5 * math.sqrt(n))


def cond_pd(p, rho, z):
    """Default probability given the common factor z (z < 0 is a bad economy)."""
    return stats.norm.cdf((stats.norm.ppf(p) - math.sqrt(rho) * np.asarray(z)) / math.sqrt(1 - rho))


def factor_grid():
    z = np.linspace(-ZMAX, ZMAX, GRID)
    w = stats.norm.pdf(z) * (z[1] - z[0])
    return z, w / w.sum()


def mixture_pmf(n, p, rho):
    """Exact distribution of defaults among n loans in the one-factor model: ∫ Binomial(n, p(z)) φ(z) dz."""
    if rho <= 0:
        return binom_pmf(n, p)
    z, w = factor_grid()
    pz = np.clip(cond_pd(p, rho, z), 1e-300, 1 - 1e-16)
    k = np.arange(n + 1)
    base = special.gammaln(n + 1) - special.gammaln(k + 1) - special.gammaln(n - k + 1)
    out = np.zeros(n + 1)
    for pi, wi in zip(pz, w):
        out += wi * np.exp(base + k * np.log(pi) + (n - k) * np.log1p(-pi))
    return out / out.sum()


def default_corr(p, rho):
    """Correlation between two loans' default indicators implied by asset correlation rho."""
    pj = stats.multivariate_normal(mean=[0, 0], cov=[[1, rho], [rho, 1]]).cdf([stats.norm.ppf(p)] * 2)
    return float((pj - p * p) / (p * (1 - p)))


def vasicek_quantile(p, rho, q):
    """q-quantile of the portfolio default rate as n → ∞ (Basel's formula)."""
    return float(stats.norm.cdf((stats.norm.ppf(p) + math.sqrt(rho) * stats.norm.ppf(q)) / math.sqrt(1 - rho)))


def quantile_from_pmf(pmf, q):
    return int(np.searchsorted(np.cumsum(pmf), q - 1e-12))


def fit_vasicek(rates):
    """Moments of Φ⁻¹(default rate) over time give p and rho: Φ⁻¹(DR) ~ N(Φ⁻¹(p)/√(1−ρ), ρ/(1−ρ))."""
    x = stats.norm.ppf(np.asarray(rates, float))
    m, v = x.mean(), x.var(ddof=1)
    rho = v / (1 + v)
    p = float(stats.norm.cdf(m * math.sqrt(1 - rho)))
    return p, float(rho)


def basel_retail_rho(p):
    """Basel II 'other retail' asset correlation: 3% for high PDs up to 16% for low PDs."""
    w = (1 - math.exp(-35 * p)) / (1 - math.exp(-35))
    return 0.03 * w + 0.16 * (1 - w)
