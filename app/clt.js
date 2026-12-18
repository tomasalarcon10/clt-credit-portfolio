// Browser twin of src/clt.py: binomial sums, the normal approximation and the one-factor (Vasicek) mixture.
const CLT = (() => {
  const SQRTPI = Math.sqrt(Math.PI);
  function erfc(x) {
    if (x < 0) return 2 - erfc(-x);
    if (x < 3) { let s = x, t = x, n = 0; while (Math.abs(t) > 1e-17 * Math.abs(s)) { n++; t *= -x * x / n; s += t / (2 * n + 1); } return 1 - 2 / SQRTPI * s; }
    let f = x, C = x, D = 0;
    for (let i = 1; i < 300; i++) { const a = i / 2; D = 1 / (x + a * D); C = x + a / C; const d = C * D; f *= d; if (Math.abs(d - 1) < 1e-16) break; }
    return Math.exp(-x * x) / SQRTPI / f;
  }
  const Phi = x => 0.5 * erfc(-x / Math.SQRT2);
  const phi = x => Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
  function PhiInv(p) {
    const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239],
      b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572],
      c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783],
      d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
    let q, r, x;
    if (p < 0.02425) { q = Math.sqrt(-2 * Math.log(p)); x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    else if (p > 1 - 0.02425) { q = Math.sqrt(-2 * Math.log(1 - p)); x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    else { q = p - 0.5; r = q * q; x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1); }
    for (let i = 0; i < 3; i++) { const e = Phi(x) - p; x -= e / phi(x); }
    return x;
  }
  function lgamma(x) {
    const cf = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    x -= 1; let s = cf[0]; for (let i = 1; i < 9; i++) s += cf[i] / (x + i);
    const t = x + 7.5; return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(s);
  }
  function logChoose(n) { const g = new Float64Array(n + 1), ln = lgamma(n + 1); for (let k = 0; k <= n; k++) g[k] = ln - lgamma(k + 1) - lgamma(n - k + 1); return g; }
  function binomPmf(n, p, lc) {
    lc = lc || logChoose(n); const out = new Float64Array(n + 1), a = Math.log(p), b = Math.log1p(-p);
    for (let k = 0; k <= n; k++) out[k] = Math.exp(lc[k] + k * a + (n - k) * b);
    return out;
  }
  const condPd = (p, rho, z) => Phi((PhiInv(p) - Math.sqrt(rho) * z) / Math.sqrt(1 - rho));
  function mixturePmf(n, p, rho, grid = 801, zmax = 8) {
    if (rho <= 0) return binomPmf(n, p);
    const lc = logChoose(n), out = new Float64Array(n + 1), h = 2 * zmax / (grid - 1), zs = [], ws = []; let W = 0;
    for (let i = 0; i < grid; i++) { const z = -zmax + i * h, w = phi(z) * h; zs.push(z); ws.push(w); W += w; }
    for (let i = 0; i < grid; i++) {
      const pz = Math.min(Math.max(condPd(p, rho, zs[i]), 1e-300), 1 - 1e-16), a = Math.log(pz), b = Math.log1p(-pz), w = ws[i] / W;
      for (let k = 0; k <= n; k++) out[k] += w * Math.exp(lc[k] + k * a + (n - k) * b);
    }
    let s = 0; for (const v of out) s += v; for (let k = 0; k <= n; k++) out[k] /= s;
    return out;
  }
  function quantile(pmf, q) { let c = 0; for (let k = 0; k < pmf.length; k++) { c += pmf[k]; if (c >= q - 1e-12) return k; } return pmf.length - 1; }
  function ksVsNormal(n, p) {
    const pmf = binomPmf(n, p), mu = n * p, sd = Math.sqrt(n * p * (1 - p)); let c = 0, g = 0;
    for (let k = 0; k <= n; k++) { c += pmf[k]; g = Math.max(g, Math.abs(c - Phi((k + 0.5 - mu) / sd))); }
    return g;
  }
  const vasicekQuantile = (p, rho, q) => Phi((PhiInv(p) + Math.sqrt(rho) * PhiInv(q)) / Math.sqrt(1 - rho));
  function moments(pmf) { let m = 0, v = 0; pmf.forEach((x, k) => m += k * x); pmf.forEach((x, k) => v += (k - m) ** 2 * x); return [m, v]; }
  return { Phi, PhiInv, binomPmf, mixturePmf, quantile, ksVsNormal, vasicekQuantile, condPd, moments };
})();
if (typeof module !== "undefined") module.exports = CLT;
