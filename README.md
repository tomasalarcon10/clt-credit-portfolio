# When Do 5,000 Microloans Add Up to a Normal? The CLT in Retail Credit Risk

**Each microloan either pays or defaults. Under independence, how does a portfolio of 5,000 of them become normal, and what happens when a downturn makes borrowers default together?** This project answers that with real delinquency data and three tools:
- the exact binomial distribution;
- the normal approximation from the Central Limit Theorem (CLT);
- the one-factor (Vasicek) model, the one behind Basel's capital formula.

The data are Colombia's monthly delinquency by credit segment from the Superintendencia Financiera (SFC). Two Spanish Excel workbooks in `excel/` rebuild the sum of independent loans, the correlated case and a simulation with native formulas (DISTR.BINOM.N, INV.BINOM, DISTR.NORM.N, INV.NORM.ESTAND).

All numbers come from `outputs/metrics.json`.

![How far the CLT is off](outputs/charts/understatement_surface_3d.png)

## Answer

**Data.** The share of clients more than 30 days past due, every month from April 2018 to October 2026, summed over every supervised lender (SFC format 341). Small microcredit (up to 25 minimum wages) had 2.1 million clients at the last count.
- From 2018 to March 2023, 9.66% of its clients were late on average. That is the default probability p of one loan.
- In the 2023-2025 household-credit deterioration it averaged 12.7%, with a peak of 14.4% in July 2024.
- Personal loans, credit cards and the larger microcredits rose in the same months. That co-movement is the correlation.

1. **With independent loans the CLT works, and fast.**
   - The number of defaults among n loans is binomial, with mean np and standard deviation √(np(1−p)).
   - The largest gap between the exact cumulative distribution and the normal (with continuity correction) falls like 1/√n: 5.3 points at n = 10, 1.84 at 100, 0.58 at 1,000 and 0.26 at 5,000. That is the rate the Berry-Esseen theorem guarantees.
   - The skew falls from 0.86 at n = 10 to 0.04 at 5,000.
   - For 5,000 loans: an expected 483 defaults with a standard deviation of 20.9. The normal puts the 1-in-1,000 bad outcome at 547 defaults; the exact binomial says 549.
2. **Correlation breaks it.** Fitting Vasicek's model to the 2018-2026 monthly rates gives an asset correlation of ρ = 0.64%. Between two loans that is a default correlation of only 0.22%, but 5,000 loans form 12.5 million pairs. As a result:
   - the standard deviation is 71.8 defaults instead of 20.9, 3.4 times as much;
   - the 5,000 loans carry the risk of 423 independent ones, and no number of loans gets past about 460 (1/ρ_D);
   - the default rate's standard deviation stops falling at 1.37 points (chart below), where independence would take it to zero;
   - the largest gap to the CLT normal grows with n instead of shrinking: 28 points at 5,000 loans.

   More loans only sharpen the picture of a distribution that is not the normal.
3. **The 1-in-1,000 bad outcome:**
   - independent loans: 549 defaults (11.0%);
   - correlated, ρ fitted to the data: 736 (14.7%);
   - correlated, Basel's retail correlation for this PD (3.4%): 1152 (23.0%).
4. **The 2023-2025 deterioration.**
   - Under independence, 12.7% of 5,000 loans (636 defaults) is a 7.3-sigma event, with a probability of about one in a trillion.
   - With the fitted correlation it is a 1 in 42 outcome; with Basel's, 1 in 6.
   - A 1-in-100 recession in the fitted model pushes the default probability to 13.2%, close to what Colombia lived through (18.8% with Basel's ρ).
5. **Simulation agrees.** 100,000 simulated portfolios (seed 82):
   - independent: standard deviation 20.8, 99.9% quantile 548;
   - correlated: standard deviation 72.3, 99.9% quantile 744, and 2.4% of portfolios at or above the 2023-25 count.

   These match the exact integrals above.

![Delinquency history](outputs/charts/delinquency_history.png)

![CLT convergence](outputs/charts/clt_convergence.png)

![Gap to the normal](outputs/charts/gap_vs_n.png)

![Diversification floor](outputs/charts/sd_vs_n.png)

![The 5,000-loan portfolio](outputs/charts/portfolio_5000.png)

## Method

- **Independent loans.** S = X₁ + … + Xₙ with Xᵢ ~ Bernoulli(p) is Binomial(n, p). The CLT approximation is N(np, np(1−p)), with continuity correction P(S ≤ k) ≈ Φ((k + 0.5 − np)/σ).
- **Correlated loans (one factor).** Loan i defaults when √ρ·Z + √(1−ρ)·εᵢ < Φ⁻¹(p), with Z the economy and εᵢ the borrower's own luck. Given Z, defaults are independent with probability p(Z) = Φ((Φ⁻¹(p) − √ρ Z)/√(1−ρ)).
  - The portfolio distribution is the mixture ∫ Binomial(n, p(z)) φ(z) dz, integrated exactly on an 801-point grid.
  - Its variance is np(1−p)[1 + (n−1)ρ_D], with ρ_D the default correlation.
  - As n grows, the default rate tends to Vasicek's distribution, not a normal.
- **Calibration.**
  - p is the 2018-2023 average.
  - ρ comes from the method of moments: Φ⁻¹(monthly rate) has variance ρ/(1−ρ).
  - Basel's retail ("other retail") correlation is shown as a second, regulatory value.
- **Data note.** In February-March 2018 about a million small-microcredit clients disappeared from the client counts, and the late share jumped from 6% to 10%. The balance-based past-due share did not move, so this is a reporting change, not defaults. The analysis starts in April 2018.

## Excel workbooks (Spanish, `excel/`)

- **`82_Teoria_TLC_Riesgo_Credito.xlsx`**, the theory:
  - Bernoulli and binomial, the mean and variance of a sum, the CLT with continuity correction and the np ≥ 10 rule, the law of large numbers, variance with covariances, the effective n and Vasicek, all with a live example;
  - a convergence table (the error of the normal by n) and a correlation table (standard deviation, effective n and floor);
  - the exam traps: the CLT for the sum vs the mean, continuity correction, "at least", variance vs standard deviation, assumed independence, INV.BINOM;
  - a phrase translator and the Spanish functions.
- **`82_Esqueleto_Cartera_5000.xlsx`**, the worked model:
  - the SFC data for five segments, with p and ρ calibrated by formulas (INV.NORM.ESTAND, VAR.S);
  - the 5,000-loan portfolio as an exact binomial vs the normal, k by k, with the 99.9% quantile found by MATCH and INV.BINOM;
  - the correlated case with Vasicek quantiles and the 1-in-100 recession;
  - 500 simulated scenarios with INV.BINOM on fixed random numbers, which Python reproduces draw by draw;
  - six exam-style exercises with answers.

## App

`outputs/clt_credit.html` lets you pick a segment, or set the number of loans (10 to 20,000), the default probability and the correlation. It recomputes in the browser:
- the exact independent and correlated distributions against the CLT normal;
- the quantiles, the effective n and the gap to the normal.

## Checks

- **`tests/test_clt.py` (pytest, 6 tests):**
  - the binomial and normal match scipy;
  - the CLT gap shrinks as n grows;
  - the correlated mixture reduces to the binomial at ρ = 0, has the variance formula's variance and approaches Vasicek's closed form;
  - the moment fit recovers known parameters;
  - the recalculated Excel workbook matches Python, including every simulated draw;
  - the README's numbers match `metrics.json`.
- **`tests/parity_test.js` (Node and Playwright).** The JavaScript twin (`app/clt.js`) reproduces the Python distributions on 6 cases (relative gap 2e-10, the same quantiles). The page shows the same 99.9% numbers.

## Limitations

- **Late is not lost.** "More than 30 days late" is a delinquency flag, not a write-off. Some late clients cure, so this is the event the model counts, not the loss.
- **Monthly ρ understates.** The monthly rate is a stock that changes slowly, so ρ fitted to it likely understates the annual correlation. That is why Basel's value is shown next to it.
- **One factor.** Region, sector or lender would add correlation within groups.

## Development process and use of AI

I chose the question, the segment and the periods, and decided what the workbooks should drill for the course's exams. I built the project with Claude (Anthropic) as a coding assistant. It helped write the data query, the exact and simulated models, the browser twin, the workbooks, the charts and this README. I ran the data download on my own computer. Every number here is produced by the code and checked by the tests.

## Run

```bash
pip install -r requirements.txt
python src/fetch.py       # data/raw/ from datos.gov.co (under 5 MB)
python src/run.py         # outputs/metrics.json and the app
python src/excel.py       # excel/*.xlsx
python src/charts.py
pytest -q
```

## Sources

- Superintendencia Financiera de Colombia, "Distribución de cartera por producto" (format 341), datos.gov.co dataset rvii-eis8.
- Vasicek, O. (2002). The distribution of loan portfolio value. *Risk*, 15(12), 160-162.
- Basel Committee on Banking Supervision (2005). *An Explanatory Note on the Basel II IRB Risk Weight Functions*.
- Berry, A. C. (1941); Esseen, C.-G. (1942); Shevtsova, I. (2011), on the Berry-Esseen constant.
