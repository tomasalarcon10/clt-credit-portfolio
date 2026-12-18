// app/clt.js against src/clt.py, then the built page in Chromium.
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, "..");
const C = require(path.join(root, "app/clt.js"));
const P = JSON.parse(fs.readFileSync(path.join(root, "outputs/parity.json"), "utf8"));
const M = JSON.parse(fs.readFileSync(path.join(root, "outputs/metrics.json"), "utf8"));
let rel = 0, qd = 0;
for (const c of P.cases) {
  const pm = C.mixturePmf(c.n, c.p, c.rho), [m, v] = C.moments(pm);
  rel = Math.max(rel, Math.abs(m - c.mean) / c.mean, Math.abs(v - c.var) / c.var, Math.abs(C.ksVsNormal(c.n, c.p) - c.ks) / c.ks);
  for (const [k, x] of Object.entries(c.pmf_at)) rel = Math.max(rel, Math.abs(pm[+k] - x) / x);
  if (c.vasicek !== null) rel = Math.max(rel, Math.abs(C.vasicekQuantile(c.p, c.rho, 0.999) - c.vasicek) / c.vasicek);
  for (const [q, k] of Object.entries(c.q)) qd += Math.abs(C.quantile(pm, +q) - k);
}
console.log(`clt parity: ${P.cases.length} cases, max relative gap ${rel.toExponential(1)}, ${qd} quantile differences`);
(async () => {
  const { chromium } = require("playwright");
  const b = await chromium.launch(process.env.BP ? { executablePath: process.env.BP } : {});
  const p = await b.newPage({ viewport: { width: 1450, height: 900 } });
  const errs = []; p.on("pageerror", e => errs.push(String(e)));
  if (process.env.PLOTLY_JS) await p.route(/cdnjs/, r => r.fulfill({ path: process.env.PLOTLY_JS, contentType: "text/javascript" }));
  await p.goto("file://" + path.join(root, "outputs/clt_credit.html"));
  await p.waitForTimeout(2500);
  const q = await p.evaluate(() => document.getElementById("k_q").textContent);
  const want = `${M.portfolio.scenarios.fitted["q0.999"]} vs ${M.portfolio["q0.999_normal"].toFixed(0)}`;
  if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT });
  console.log(`browser: 5,000 microloans 99.9% "${q}" (python "${want}"); ${errs.length} page errors`);
  await b.close();
  const ok = rel < 1e-9 && qd === 0 && q === want && errs.length === 0;
  console.log(ok ? "PASS" : "FAIL"); process.exit(ok ? 0 : 1);
})();
