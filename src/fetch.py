"""Download monthly delinquency by credit segment from the Superintendencia Financiera de Colombia (about a minute, under 5 MB):

    python src/fetch.py

Source: datos.gov.co dataset rvii-eis8, "Distribución de cartera por producto" (format 341, every supervised lender, monthly
since 2015). The server aggregates over lenders, so only one row per month, segment and product comes down.
Writes data/raw/delinquency_by_product.csv and data/raw/fields.json.
"""
import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.datos.gov.co/resource/rvii-eis8.json"


def get(params):
    url = BASE + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


if __name__ == "__main__":
    f = {"date": "fecha_corte", "uc": "descrip_uc", "product": "desc_renglon", "balance": "_1_saldo_de_la_cartera_a", "current": "_2_vigente",
         "clients_30": "_16_n_mero_de_clientes_mora", "clients_a": "_17_calificaci_n_de_riesgo", "clients_b": "_19_calificaci_n_de_riesgo",
         "clients_c": "_21_calificaci_n_de_riesgo", "clients_d": "_23_calificaci_n_de_riesgo", "clients_e": "_25_calificaci_n_de_riesgo"}
    keys = list(get({"$limit": 1})[0].keys())
    sums = [k for k in f if k not in ("date", "uc", "product")]
    sel = ", ".join([f["date"], f["uc"], f["product"]] + [f"sum({f[k]}::number) as {k}" for k in sums])
    rows = get({"$select": sel, "$group": f"{f['date']}, {f['uc']}, {f['product']}", "$order": f["date"], "$limit": 200000})
    out = ROOT / "data" / "raw"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "delinquency_by_product.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        w.writerow(["date", "segment", "product"] + sums)
        for r in rows:
            w.writerow([r.get(f["date"], "")[:10], r.get(f["uc"]), r.get(f["product"])] + [r.get(k, "") for k in sums])
    (out / "fields.json").write_text(json.dumps({"fields": f, "all_keys": keys}, indent=1), encoding="utf-8")
    print("saved", len(rows), "rows |", rows[0][f["date"]][:10], "to", rows[-1][f["date"]][:10])
    print("segments:", sorted({r.get(f["uc"]) for r in rows}))
