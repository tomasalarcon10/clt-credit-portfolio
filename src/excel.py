"""Build the two Excel workbooks (Spanish) from outputs/:
excel/82_Teoria_TLC_Riesgo_Credito.xlsx  - Bernoulli, binomial, suma de independientes, TLC, corrección por continuidad, correlación y Vasicek; trampas, traductor y funciones
excel/82_Esqueleto_Cartera_5000.xlsx     - datos de la Superfinanciera, calibración, suma de 5.000 créditos, correlación, simulación con INV.BINOM y ejercicios
Formulas are stored in Excel's internal (English) form; Excel in Spanish shows them as DISTR.BINOM.N, INV.BINOM, etc., with ';'.
"""
import datetime
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
XL = ROOT / "excel"
F = "Arial"
BLUE, BLACK, GREEN, WHITE = "0000FF", "000000", "008000", "FFFFFF"
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="1F2430")
SOFT = PatternFill("solid", fgColor="EEF4F6")
THIN = Border(bottom=Side(style="thin", color="D0D5DD"))
SRC = "Fuente: Superintendencia Financiera de Colombia, formato 341 (datos.gov.co rvii-eis8), 2018-2026."


def font(cell, color=BLACK, bold=False, size=10, italic=False):
    cell.font = Font(name=F, color=color, bold=bold, size=size, italic=italic)


def title(ws, text, sub=None):
    ws["A1"] = text
    font(ws["A1"], bold=True, size=14)
    if sub:
        ws["A2"] = sub
        font(ws["A2"], color="5B6475", italic=True)


def header(ws, row, labels, col=1):
    for j, t in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=t)
        c.fill = HEAD
        font(c, WHITE, bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="center")


def put(ws, ref, v, color=BLACK, fmt=None, bold=False, fill=None, wrap=False):
    c = ws[ref]
    c.value = v
    font(c, color, bold)
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if wrap:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return c


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def rows(ws, start, data, wrap=True, fmts=None):
    for i, r in enumerate(data):
        for j, v in enumerate(r):
            c = ws.cell(row=start + i, column=1 + j, value=v)
            font(c)
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
            c.border = THIN
            if fmts and fmts[j]:
                c.number_format = fmts[j]


GRAY = PatternFill("solid", fgColor="F1F2F4")
SIM = 500
SIM_SEED = 820


def teoria(m):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mapa"
    title(ws, "Proyecto 82 · TLC en riesgo de crédito: teoría masticada", "Probabilidad y Estadística (IIND2106) · Bloque 3: suma de variables aleatorias, Teorema del Límite Central")
    rows(ws, 4, [
        ["Hoja", "Qué hay"],
        ["Conceptos", "Bernoulli, binomial, suma de independientes (E y Var), TLC, corrección por continuidad, ley de los grandes números, covarianza, Vasicek. Ejemplo vivo."],
        ["Convergencia", "Cuándo la binomial ya parece normal: n·p ≥ 10, asimetría que se va a cero, error de la aproximación por n."],
        ["Correlacion", "Por qué una correlación pequeñísima destruye el TLC en carteras grandes: n efectivo y piso de la desviación."],
        ["Trampas", "TLC de la suma vs del promedio, corrección por continuidad, \"al menos\", varianza de la suma con covarianzas, independencia supuesta."],
        ["Traductor", "Frases del enunciado → distribución → fórmula en Excel."],
        ["Excel_ES", "DISTR.BINOM.N, INV.BINOM, DISTR.NORM.N, INV.NORM, DISTR.NORM.ESTAND.N, INV.NORM.ESTAND."],
        ["Cómo se evalúa", "Parciales en computador (opción múltiple e insertar valor) con Excel en español, Wolfram, GeoGebra y hoja de fórmulas. Redondea solo al final."],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    widths(ws, [18, 110])

    ws = wb.create_sheet("Conceptos")
    title(ws, "Conceptos con ejemplo vivo", "Celdas azules = datos (microcrédito pequeño, 2018-2023). " + SRC)
    for i, (lab, v, f) in enumerate((("p = probabilidad de mora de un cliente", round(m["p"], 4), "0.00%"), ("n = créditos en la cartera", 5000, "#,##0"),
                                     ("k = moras a evaluar", 550, "0"), ("ρ_D = correlación entre moras", round(m["default_corr"], 5), "0.000%"))):
        put(ws, f"A{4 + i}", lab)
        put(ws, f"B{4 + i}", v, BLUE, f, fill=YELLOW)
    header(ws, 9, ["Concepto", "Qué es", "Fórmula", "En Excel (español)", "Resultado"])
    data = [
        ["Bernoulli", "Un crédito: 1 si cae en mora, 0 si paga.", "E[X] = p ; Var(X) = p(1−p)", "Escribe: =p*(1-p)", "=B4*(1-B4)"],
        ["Suma de independientes", "S = X₁ + … + Xₙ es binomial.", "E[S] = np ; Var(S) = np(1−p)", "Escribe: =n*p ; =n*p*(1-p)", "=B5*B4"],
        ["Desviación de la suma", "Crece como √n.", "σ_S = √(np(1−p))", "Escribe: =RAIZ(n*p*(1-p))", "=SQRT(B5*B4*(1-B4))"],
        ["Promedio (tasa de mora)", "S/n. Su desviación cae como 1/√n (ley de los grandes números).", "σ_S/n = √(p(1−p)/n)", "Escribe: =RAIZ(p*(1-p)/n)", "=SQRT(B4*(1-B4)/B5)"],
        ["Binomial exacta", "P(S ≤ k) sin aproximar.", "Σ C(n,i) pⁱ(1−p)ⁿ⁻ⁱ", "Escribe: =DISTR.BINOM.N(k;n;p;VERDADERO)", "=_xlfn.BINOM.DIST(B6,B5,B4,TRUE)"],
        ["TLC con corrección", "Para n grande, S ≈ Normal(np, np(1−p)). Se suma 0,5 porque S es discreta.", "P(S ≤ k) ≈ Φ((k + 0,5 − np)/σ_S)", "Escribe: =DISTR.NORM.N(k+0,5;n*p;RAIZ(n*p*(1-p));VERDADERO)", "=_xlfn.NORM.DIST(B6+0.5,B5*B4,SQRT(B5*B4*(1-B4)),TRUE)"],
        ["Error de la aproximación", "Diferencia entre la exacta y el TLC.", "|binomial − normal|", "Escribe: =ABS(exacta-normal)", "=ABS(E14-E15)"],
        ["Regla práctica", "El TLC sirve si np ≥ 10 y n(1−p) ≥ 10 (algunos textos piden 5).", "np ≥ 10", "Escribe: =Y(n*p>=10;n*(1-p)>=10)", "=AND(B5*B4>=10,B5*(1-B4)>=10)"],
        ["Asimetría de la binomial", "Va a 0 como 1/√n: por eso la campana aparece.", "(1−2p)/√(np(1−p))", "Escribe: =(1-2*p)/RAIZ(n*p*(1-p))", "=(1-2*B4)/SQRT(B5*B4*(1-B4))"],
        ["Varianza con correlación", "Si las moras están correlacionadas: Var(ΣX) = ΣVar + 2ΣCov.", "np(1−p)[1 + (n−1)ρ_D]", "Escribe: =n*p*(1-p)*(1+(n-1)*ρD)", "=B5*B4*(1-B4)*(1+(B5-1)*B7)"],
        ["n efectivo", "Cuántos créditos independientes equivalen a la cartera.", "n / [1 + (n−1)ρ_D]", "Escribe: =n/(1+(n-1)*ρD)", "=B5/(1+(B5-1)*B7)"],
        ["Piso de la desviación", "Con correlación la tasa de mora NO se vuelve constante al subir n.", "√(ρ_D p(1−p))", "Escribe: =RAIZ(ρD*p*(1-p))", "=SQRT(B7*B4*(1-B4))"],
    ]
    for i, r in enumerate(data):
        rr = 10 + i
        for j, v in enumerate(r):
            c = ws.cell(row=rr, column=1 + j, value=v)
            font(c, bold=(j == 0))
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = THIN
        ws.cell(row=rr, column=5).number_format = "0.0000"
    ws["E11"].number_format = "0.00"
    widths(ws, [26, 50, 34, 50, 14])

    ws = wb.create_sheet("Convergencia")
    title(ws, "¿Desde qué n la suma de créditos ya es normal?", "Cambia p; cada fila es una cartera de n créditos independientes")
    put(ws, "A4", "p")
    put(ws, "B4", round(m["p"], 4), BLUE, "0.00%", fill=YELLOW)
    header(ws, 6, ["n", "E[S] = np", "σ_S", "Asimetría", "¿np ≥ 10?", "k = np + 2σ (entero)", "P(S ≤ k) binomial", "P(S ≤ k) normal con corrección", "Error", "σ de la tasa (puntos)"])
    for i, n in enumerate([5, 10, 30, 100, 300, 1000, 3000, 5000, 20000]):
        r = 7 + i
        put(ws, f"A{r}", n, BLUE, "#,##0")
        put(ws, f"B{r}", f"=A{r}*$B$4", fmt="0.00")
        put(ws, f"C{r}", f"=SQRT(A{r}*$B$4*(1-$B$4))", fmt="0.00")
        put(ws, f"D{r}", f"=(1-2*$B$4)/C{r}", fmt="0.000")
        put(ws, f"E{r}", f"=IF(AND(B{r}>=10,A{r}-B{r}>=10),\"Sí\",\"No\")")
        put(ws, f"F{r}", f"=INT(B{r}+2*C{r})")
        put(ws, f"G{r}", f"=_xlfn.BINOM.DIST(F{r},A{r},$B$4,TRUE)", fmt="0.0000")
        put(ws, f"H{r}", f"=_xlfn.NORM.DIST(F{r}+0.5,B{r},C{r},TRUE)", fmt="0.0000")
        put(ws, f"I{r}", f"=ABS(G{r}-H{r})", fmt="0.0000")
        put(ws, f"J{r}", f"=C{r}/A{r}*100", fmt="0.00")
    put(ws, "A17", "Lectura: el error cae aproximadamente a la mitad cada vez que n se multiplica por 4 (como 1/√n). Con n = 5.000 la normal es casi exacta… si los créditos son independientes.", wrap=True)
    ws.merge_cells("A17:J17")
    ws.row_dimensions[17].height = 30
    widths(ws, [10, 12, 10, 11, 10, 16, 16, 22, 10, 16])

    ws = wb.create_sheet("Correlacion")
    title(ws, "Lo que la correlación le hace al TLC", "Con independencia la varianza de la tasa cae como 1/n; con correlación, se estanca")
    put(ws, "A4", "p")
    put(ws, "B4", round(m["p"], 4), BLUE, "0.00%")
    put(ws, "A5", "ρ_D (correlación entre moras)")
    put(ws, "B5", round(m["default_corr"], 5), BLUE, "0.000%", fill=YELLOW)
    header(ws, 7, ["n", "σ_S independientes", "σ_S correlacionados", "Veces más", "n efectivo", "σ tasa indep. (puntos)", "σ tasa correl. (puntos)"])
    for i, n in enumerate([10, 100, 300, 1000, 3000, 5000, 20000, 100000]):
        r = 8 + i
        put(ws, f"A{r}", n, BLUE, "#,##0")
        put(ws, f"B{r}", f"=SQRT(A{r}*$B$4*(1-$B$4))", fmt="0.0")
        put(ws, f"C{r}", f"=SQRT(A{r}*$B$4*(1-$B$4)*(1+(A{r}-1)*$B$5))", fmt="0.0")
        put(ws, f"D{r}", f"=C{r}/B{r}", fmt="0.00")
        put(ws, f"E{r}", f"=A{r}/(1+(A{r}-1)*$B$5)", fmt="#,##0")
        put(ws, f"F{r}", f"=B{r}/A{r}*100", fmt="0.000")
        put(ws, f"G{r}", f"=C{r}/A{r}*100", fmt="0.000")
    put(ws, "A17", "Piso: √(ρ_D·p(1−p)) en puntos")
    put(ws, "B17", "=SQRT($B$5*$B$4*(1-$B$4))*100", fmt="0.000")
    put(ws, "A18", "Tope del n efectivo: 1/ρ_D")
    put(ws, "B18", "=1/$B$5", fmt="#,##0")
    put(ws, "A20", "Lectura: aunque la correlación entre dos moras sea de 0,2%, hay n(n−1)/2 pares que la comparten. Con 5.000 créditos son 12,5 millones de pares.", wrap=True)
    ws.merge_cells("A20:G20")
    ws.row_dimensions[20].height = 30
    widths(ws, [30, 18, 18, 11, 12, 20, 20])

    ws = wb.create_sheet("Trampas")
    title(ws, "Trampas de enunciado y cómo no caer", "Las que más aparecen con suma de variables y TLC")
    header(ws, 4, ["Trampa", "Cómo aparece", "Cómo detectarla", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["TLC de la suma vs del promedio", "\"el total de moras\" vs \"la tasa de mora\".", "Suma: σ√n. Promedio: σ/√n. No mezclar.", "σ de la tasa, p = 10%, n = 400", "=SQRT(0.1*0.9/400)"],
        ["Corrección por continuidad", "P(S ≤ 50) con normal.", "Usa 50,5. Para P(S < 50) usa 49,5; para P(S ≥ 50) usa 49,5.", "P(S ≥ 50), n = 400, p = 10%", "=1-_xlfn.NORM.DIST(49.5,40,SQRT(36),TRUE)"],
        ["\"Al menos\" en la binomial", "\"al menos 50 moras\".", "1 − P(S ≤ 49). No 1 − P(S ≤ 50).", "Exacta", "=1-_xlfn.BINOM.DIST(49,400,0.1,TRUE)"],
        ["Varianza vs desviación", "DISTR.NORM.N pide desviación.", "σ = RAIZ(np(1−p)), no np(1−p).", "n = 400, p = 10%", "=SQRT(400*0.1*0.9)"],
        ["Suponer independencia", "\"5.000 clientes de la misma región\".", "Si hay un factor común (economía), la varianza tiene covarianzas: el TLC clásico no aplica.", "Veces más σ con ρ_D = 0,2%, n = 5.000", "=SQRT(1+4999*0.002)"],
        ["Regla np ≥ 10", "p muy pequeño (0,5%) con n = 500.", "np = 2,5: la binomial es muy asimétrica; usa la exacta o Poisson.", "np", "=500*0.005"],
        ["INV.BINOM no es el cuantil normal", "\"¿cuántas moras con 99% de confianza?\"", "INV.BINOM(n; p; 0,99) da el menor k con P(S ≤ k) ≥ 99%.", "n = 400, p = 10%", "=_xlfn.BINOM.INV(400,0.1,0.99)"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [26, 30, 56, 30, 14])

    ws = wb.create_sheet("Traductor")
    title(ws, "Traductor de palabras", "Del enunciado a la fórmula")
    header(ws, 4, ["Frase en el enunciado", "Qué es", "En Excel (español)"])
    rows(ws, 5, [
        ["\"cada cliente paga o no paga\"", "Bernoulli(p)", "media p ; varianza p(1−p)"],
        ["\"número de clientes en mora entre n\"", "Binomial(n, p) si son independientes", "DISTR.BINOM.N(k;n;p;...)"],
        ["\"aproximadamente\", \"n grande\", \"use el TLC\"", "Normal(np, np(1−p)) con corrección por continuidad", "DISTR.NORM.N(k+0,5;n*p;RAIZ(n*p*(1-p));VERDADERO)"],
        ["\"proporción de clientes en mora\"", "Normal(p, p(1−p)/n)", "DISTR.NORM.N(x;p;RAIZ(p*(1-p)/n);VERDADERO)"],
        ["\"con 99% de confianza, como máximo…\"", "Cuantil 0,99", "INV.BINOM(n;p;0,99) o INV.NORM(0,99;np;σ)"],
        ["\"los créditos dependen de la economía\"", "Correlación: modelo de un factor (Vasicek)", "DISTR.NORM.ESTAND.N((INV.NORM.ESTAND(p)+RAIZ(ρ)*INV.NORM.ESTAND(q))/RAIZ(1-ρ);VERDADERO)"],
        ["\"en una recesión de 1 en 100 años\"", "Factor común en su percentil 1%", "z = INV.NORM.ESTAND(0,01)"],
    ])
    widths(ws, [46, 44, 66])

    ws = wb.create_sheet("Excel_ES")
    title(ws, "Funciones de Excel en español para este tema", "Separador ';' · VERDADERO = acumulada")
    header(ws, 4, ["Función (español)", "Sintaxis", "Qué devuelve", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["DISTR.BINOM.N", "DISTR.BINOM.N(k; n; p; acumulado)", "Binomial puntual o acumulada", "DISTR.BINOM.N(45;400;0,1;VERDADERO)", "=_xlfn.BINOM.DIST(45,400,0.1,TRUE)"],
        ["INV.BINOM", "INV.BINOM(n; p; α)", "Menor k con P(S ≤ k) ≥ α", "INV.BINOM(400;0,1;0,99)", "=_xlfn.BINOM.INV(400,0.1,0.99)"],
        ["DISTR.NORM.N", "DISTR.NORM.N(x; μ; σ; acumulado)", "Normal con media y DESVIACIÓN", "DISTR.NORM.N(45,5;40;6;VERDADERO)", "=_xlfn.NORM.DIST(45.5,40,6,TRUE)"],
        ["INV.NORM", "INV.NORM(α; μ; σ)", "Cuantil normal", "INV.NORM(0,99;40;6)", "=_xlfn.NORM.INV(0.99,40,6)"],
        ["DISTR.NORM.ESTAND.N", "DISTR.NORM.ESTAND.N(z; acumulado)", "Φ(z)", "DISTR.NORM.ESTAND.N(1,96;VERDADERO)", "=_xlfn.NORM.S.DIST(1.96,TRUE)"],
        ["INV.NORM.ESTAND", "INV.NORM.ESTAND(α)", "z con Φ(z) = α", "INV.NORM.ESTAND(0,999)", "=_xlfn.NORM.S.INV(0.999)"],
        ["COMBINAT", "COMBINAT(n; k)", "C(n, k)", "COMBINAT(10;2)", "=COMBIN(10,2)"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [22, 36, 36, 38, 14])
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    return wb


def esqueleto(m, d):
    import numpy as np
    wb = Workbook()
    ws = wb.active
    ws.title = "Leeme"
    title(ws, "Proyecto 82 · Esqueleto: una cartera de 5.000 microcréditos, independientes y correlacionados", "Fórmulas nativas; cambia los datos y todo se recalcula.")
    rows(ws, 4, [
        ["Convención", "Significado"],
        ["Texto azul", "Dato (Superfinanciera o supuesto)"],
        ["Texto negro", "Fórmula"],
        ["Texto verde", "Viene de otra hoja"],
        ["Fondo amarillo", "Celda para experimentar"],
        ["Hojas", "Datos → Calibracion → Suma_independientes → Correlacion → Simulacion → Ejercicios"],
        ["Fuente", SRC + " Tasa = clientes con más de 30 días de mora / clientes totales (calificaciones A a E)."],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    font(ws["B5"], BLUE)
    font(ws["B7"], GREEN)
    ws["B8"].fill = YELLOW
    widths(ws, [18, 110])

    ws = wb.create_sheet("Datos")
    title(ws, "Morosidad mensual por segmento (% de clientes con más de 30 días)", SRC)
    keys = ["micro_small", "micro_large", "personal", "cards", "payroll"]
    names = ["Microcrédito ≤ 25 SMMLV", "Microcrédito 25-120 SMMLV", "Libre inversión", "Tarjetas de crédito", "Libranza"]
    header(ws, 4, ["Mes"] + names)
    h = d["history"]
    dates = h["micro_small"]["dates"]
    for i, dt in enumerate(dates):
        r = 5 + i
        put(ws, f"A{r}", dt, BLUE)
        for j, k in enumerate(keys):
            put(ws, f"{get_column_letter(2 + j)}{r}", h[k]["rate"][i], BLUE, "0.00%")
    last = 4 + len(dates)
    widths(ws, [10, 20, 22, 14, 16, 10])
    ws.freeze_panes = "B5"

    ws = wb.create_sheet("Calibracion")
    title(ws, "De la historia a p y ρ (microcrédito ≤ 25 SMMLV)", "p = promedio de la época tranquila; ρ con el método de momentos de Vasicek: Φ⁻¹(tasa) ~ Normal")
    calm_hi = 4 + sum(1 for x in dates if x <= m["calm"][1][:7])
    stress_lo = 5 + sum(1 for x in dates if x < m["stress"][0][:7])
    stress_hi = 4 + sum(1 for x in dates if x <= m["stress"][1][:7])
    put(ws, "A4", f"p tranquilo ({dates[0]} a {dates[calm_hi - 5]})")
    put(ws, "B4", f"=AVERAGE(Datos!B5:B{calm_hi})", GREEN, "0.00%")
    put(ws, "A5", f"Tasa en el deterioro ({dates[stress_lo - 5]} a {dates[stress_hi - 5]})")
    put(ws, "B5", f"=AVERAGE(Datos!B{stress_lo}:B{stress_hi})", GREEN, "0.00%")
    put(ws, "A6", "Pico")
    put(ws, "B6", f"=MAX(Datos!B5:B{last})", GREEN, "0.00%")
    header(ws, 8, ["Mes", "Tasa", "Φ⁻¹(tasa) = INV.NORM.ESTAND"])
    for i in range(len(dates)):
        r = 9 + i
        put(ws, f"A{r}", f"=Datos!A{5 + i}", GREEN)
        put(ws, f"B{r}", f"=Datos!B{5 + i}", GREEN, "0.00%")
        put(ws, f"C{r}", f"=_xlfn.NORM.S.INV(B{r})", fmt="0.0000")
    lr = 8 + len(dates)
    put(ws, "E8", "Momentos de Φ⁻¹(tasa)", bold=True)
    put(ws, "E9", "Media")
    put(ws, "F9", f"=AVERAGE(C9:C{lr})", fmt="0.0000")
    put(ws, "E10", "Varianza (VAR.S)")
    put(ws, "F10", f"=_xlfn.VAR.S(C9:C{lr})", fmt="0.000000")
    put(ws, "E11", "ρ = var / (1 + var)", bold=True)
    put(ws, "F11", "=F10/(1+F10)", fmt="0.00%", bold=True, fill=SOFT)
    put(ws, "E12", "p implícito = Φ(media·√(1−ρ))")
    put(ws, "F12", "=_xlfn.NORM.S.DIST(F9*SQRT(1-F11),TRUE)", fmt="0.00%")
    put(ws, "E13", "ρ de Basilea para minoristas ('otros')")
    put(ws, "F13", "=0.03*(1-EXP(-35*B4))/(1-EXP(-35))+0.16*(1-(1-EXP(-35*B4))/(1-EXP(-35)))", fmt="0.00%")
    put(ws, "E15", "Lectura: la tasa se movió poco mes a mes, así que ρ medido es bajo (menos de 1%). Basilea supone algo más del triple.", wrap=True)
    ws.merge_cells("E15:H15")
    ws.row_dimensions[15].height = 44
    widths(ws, [44, 10, 24, 3, 34, 12, 10, 10])

    ws = wb.create_sheet("Suma_independientes")
    title(ws, "5.000 microcréditos independientes: binomial exacta vs TLC", "S = número de créditos en mora")
    put(ws, "A4", "n")
    put(ws, "B4", 5000, BLUE, "#,##0", fill=YELLOW)
    put(ws, "A5", "p")
    put(ws, "B5", "=Calibracion!B4", GREEN, "0.00%")
    put(ws, "A6", "E[S] = np")
    put(ws, "B6", "=B4*B5", fmt="0.00")
    put(ws, "A7", "σ_S = √(np(1−p))")
    put(ws, "B7", "=SQRT(B4*B5*(1-B5))", fmt="0.00")
    header(ws, 9, ["k", "P(S = k) binomial", "P(S = k) normal (corrección)", "P(S ≤ k) binomial", "P(S ≤ k) normal", "Diferencia", "¿≥ 99,9%?"])
    lo, hi = 400, 620
    for i, k in enumerate(range(lo, hi + 1)):
        r = 10 + i
        put(ws, f"A{r}", k, BLUE)
        put(ws, f"B{r}", f"=_xlfn.BINOM.DIST(A{r},$B$4,$B$5,FALSE)", fmt="0.000000")
        put(ws, f"C{r}", f"=_xlfn.NORM.DIST(A{r}+0.5,$B$6,$B$7,TRUE)-_xlfn.NORM.DIST(A{r}-0.5,$B$6,$B$7,TRUE)", fmt="0.000000")
        put(ws, f"D{r}", f"=_xlfn.BINOM.DIST(A{r},$B$4,$B$5,TRUE)", fmt="0.000000")
        put(ws, f"E{r}", f"=_xlfn.NORM.DIST(A{r}+0.5,$B$6,$B$7,TRUE)", fmt="0.000000")
        put(ws, f"F{r}", f"=D{r}-E{r}", fmt="0.000000")
        put(ws, f"G{r}", f"=IF(D{r}>=0.999,1,0)")
    L = 10 + hi - lo
    put(ws, "I9", "Resumen", bold=True)
    summ = [("Mayor diferencia entre cdfs", f"=MAX(ABS(MAX(F10:F{L})),ABS(MIN(F10:F{L})))", "0.0000"),
            ("99,9%: k exacto (primer 1)", f"=INDEX(A10:A{L},MATCH(1,G10:G{L},0))", "0"),
            ("99,9%: INV.BINOM", "=_xlfn.BINOM.INV(B4,B5,0.999)", "0"),
            ("99,9%: normal np + z·σ", "=B6+_xlfn.NORM.S.INV(0.999)*B7", "0.0"),
            ("Moras del deterioro (tasa × n)", "=ROUND(Calibracion!B5*B4,0)", "0"),
            ("z del deterioro si fueran independientes", "=(J14-B6)/B7", "0.00"),
            ("P(S ≥ moras del deterioro) independientes", "=1-_xlfn.BINOM.DIST(J14-1,B4,B5,TRUE)", "0.00E+00")]
    for i, (lab, f, fm) in enumerate(summ):
        put(ws, f"I{10 + i}", lab)
        put(ws, f"J{10 + i}", f, fmt=fm, bold=True)
    widths(ws, [8, 16, 22, 16, 14, 12, 10, 3, 40, 14])
    ws.freeze_panes = "A10"

    ws = wb.create_sheet("Correlacion")
    title(ws, "La misma cartera cuando las moras dependen de la economía", "Modelo de un factor (Vasicek): cada cliente cae si su 'salud' √ρ·Z + √(1−ρ)·ε queda bajo Φ⁻¹(p)")
    put(ws, "A4", "n")
    put(ws, "B4", "=Suma_independientes!B4", GREEN, "#,##0")
    put(ws, "A5", "p")
    put(ws, "B5", "=Calibracion!B4", GREEN, "0.00%")
    put(ws, "A6", "ρ (correlación de activos)")
    put(ws, "B6", "=Calibracion!F11", GREEN, "0.00%", fill=YELLOW)
    put(ws, "A7", "ρ_D (correlación entre moras; normal bivariada, calculada en Python)")
    put(ws, "B7", m["default_corr"], BLUE, "0.000%")
    rowsC = [("σ_S independientes", "=SQRT(B4*B5*(1-B5))", "0.0"),
             ("σ_S correlacionados = √(np(1−p)[1+(n−1)ρ_D])", "=SQRT(B4*B5*(1-B5)*(1+(B4-1)*B7))", "0.0"),
             ("Veces más riesgo", "=B10/B9", "0.00"),
             ("n efectivo", "=B4/(1+(B4-1)*B7)", "#,##0")]
    for i, (lab, f, fm) in enumerate(rowsC):
        put(ws, f"A{9 + i}", lab)
        put(ws, f"B{9 + i}", f, fmt=fm, bold=i in (1, 3))
    header(ws, 14, ["Confianza", "z", "Tasa de Vasicek (n → ∞)", "Moras = tasa × n", "Normal del TLC (independientes)", "Veces más"])
    for i, q in enumerate([0.95, 0.99, 0.999]):
        r = 15 + i
        put(ws, f"A{r}", q, BLUE, "0.0%")
        put(ws, f"B{r}", f"=_xlfn.NORM.S.INV(A{r})", fmt="0.000")
        put(ws, f"C{r}", f"=_xlfn.NORM.S.DIST((_xlfn.NORM.S.INV($B$5)+SQRT($B$6)*B{r})/SQRT(1-$B$6),TRUE)", fmt="0.00%")
        put(ws, f"D{r}", f"=C{r}*$B$4", fmt="0.0")
        put(ws, f"E{r}", f"=$B$4*$B$5+B{r}*$B$9", fmt="0.0")
        put(ws, f"F{r}", f"=D{r}/E{r}", fmt="0.00")
    put(ws, "A19", "Recesión de 1 en 100 (Z en su percentil 1%)", bold=True)
    put(ws, "B19", "=_xlfn.NORM.S.INV(0.01)", fmt="0.000")
    put(ws, "A20", "p condicional = Φ((Φ⁻¹(p) − √ρ·Z)/√(1−ρ))")
    put(ws, "B20", "=_xlfn.NORM.S.DIST((_xlfn.NORM.S.INV(B5)-SQRT(B6)*B19)/SQRT(1-B6),TRUE)", fmt="0.00%", bold=True)
    put(ws, "A21", "Tasa observada en el deterioro 2023-25")
    put(ws, "B21", "=Calibracion!B5", GREEN, "0.00%")
    put(ws, "A22", "Z que explica el deterioro")
    put(ws, "B22", "=(_xlfn.NORM.S.INV(B5)-_xlfn.NORM.S.INV(B21)*SQRT(1-B6))/SQRT(B6)", fmt="0.00")
    put(ws, "A23", "Probabilidad de un Z así o peor (n → ∞)")
    put(ws, "B23", "=_xlfn.NORM.S.DIST(B22,TRUE)", fmt="0.00%")
    widths(ws, [58, 14, 20, 16, 26, 10])

    ws = wb.create_sheet("Simulacion")
    title(ws, f"{SIM} escenarios simulados con INV.BINOM (números aleatorios fijos)", "u₁ → economía Z, u₂ → moras correlacionadas, u₃ → moras independientes. Para nuevos escenarios reemplaza u por ALEATORIO()")
    rng = np.random.default_rng(SIM_SEED)
    U = rng.uniform(1e-6, 1 - 1e-6, (SIM, 3))
    put(ws, "A4", "n")
    put(ws, "B4", "=Suma_independientes!B4", GREEN, "#,##0")
    put(ws, "A5", "p")
    put(ws, "B5", "=Calibracion!B4", GREEN, "0.00%")
    put(ws, "A6", "ρ")
    put(ws, "B6", "=Correlacion!B6", GREEN, "0.00%")
    header(ws, 8, ["Escenario", "u₁", "u₂", "u₃", "Z = INV.NORM.ESTAND(u₁)", "p(Z)", "Moras correlacionadas = INV.BINOM(n; p(Z); u₂)", "Moras independientes = INV.BINOM(n; p; u₃)"])
    for i in range(SIM):
        r = 9 + i
        put(ws, f"A{r}", i + 1)
        for j in range(3):
            put(ws, f"{'BCD'[j]}{r}", float(U[i, j]), BLUE, "0.0000")
        put(ws, f"E{r}", f"=_xlfn.NORM.S.INV(B{r})", fmt="0.000")
        put(ws, f"F{r}", f"=_xlfn.NORM.S.DIST((_xlfn.NORM.S.INV($B$5)-SQRT($B$6)*E{r})/SQRT(1-$B$6),TRUE)", fmt="0.00%")
        put(ws, f"G{r}", f"=_xlfn.BINOM.INV($B$4,F{r},C{r})")
        put(ws, f"H{r}", f"=_xlfn.BINOM.INV($B$4,$B$5,D{r})")
    L = 8 + SIM
    header(ws, 3, ["Resumen", "Correlacionadas", "Independientes", "Teoría"], col=10)
    lab = ["Media", "Desviación (DESVEST.M)", "Percentil 99", "Máximo", "Escenarios ≥ moras del deterioro"]
    for i, l_ in enumerate(lab):
        r = 4 + i
        put(ws, f"J{r}", l_, bold=True)
        for col, src in (("K", "G"), ("L", "H")):
            rng_ = f"{src}9:{src}{L}"
            f = [f"=AVERAGE({rng_})", f"=_xlfn.STDEV.S({rng_})", f"=_xlfn.PERCENTILE.INC({rng_},0.99)", f"=MAX({rng_})",
                 f"=COUNTIF({rng_},\">=\"&Suma_independientes!J14)"][i]
            put(ws, f"{col}{r}", f, fmt="0.0")
    put(ws, "M4", "=B4*B5", fmt="0.0")
    put(ws, "M5", "=Correlacion!B10", GREEN, "0.0")
    put(ws, "M6", "=Correlacion!D16", GREEN, "0.0")
    widths(ws, [10, 9, 9, 9, 14, 10, 24, 24, 3, 32, 16, 14, 10])
    ws.freeze_panes = "A9"
    (ROOT / "outputs" / "excel_sim.json").write_text(json.dumps({"u": U.tolist(), "first_row": 9}))
    return wb


def ejercicios(wb, m):
    ws = wb.create_sheet("Ejercicios")
    title(ws, "Ejercicios tipo parcial (con respuesta)", "Intenta primero sin mirar; los datos en azul vienen del enunciado.")
    ex = [
        ("1. TLC con corrección", "Una fintech tiene 2.000 microcréditos independientes, cada uno con probabilidad de mora de 9%. Usando el TLC con corrección por continuidad, ¿cuál es la probabilidad de que haya más de 200 créditos en mora? 4 decimales.",
         [("n", 2000), ("p", 0.09), ("k", 200)], "=ROUND(1-_xlfn.NORM.DIST(B{2}+0.5,B{0}*B{1},SQRT(B{0}*B{1}*(1-B{1})),TRUE),4)", "Trampa: \"más de 200\" = P(S ≥ 201) ≈ 1 − Φ((200,5 − 180)/σ)."),
        ("2. Exacta", "Con los datos del punto 1, la misma probabilidad con la binomial exacta. 4 decimales.",
         [("n", 2000), ("p", 0.09), ("k", 200)], "=ROUND(1-_xlfn.BINOM.DIST(B{2},B{0},B{1},TRUE),4)", "Trampa: 1 − DISTR.BINOM.N(200; …; VERDADERO), no 199."),
        ("3. Tasa de mora", "Si p = 10% y la cartera tiene 900 créditos independientes, ¿cuál es la desviación estándar de la TASA de mora, en puntos porcentuales? 2 decimales.",
         [("n", 900), ("p", 0.1)], "=ROUND(SQRT(B{1}*(1-B{1})/B{0})*100,2)", "Trampa: tasa = S/n, desviación √(p(1−p)/n), no √(np(1−p))."),
        ("4. Cuántos créditos", "¿Cuántos créditos independientes (mínimo) se necesitan para que la desviación de la tasa de mora sea a lo sumo 0,5 puntos con p = 10%? (entero)",
         [("p", 0.1), ("σ objetivo", 0.005)], "=ROUNDUP(B{0}*(1-B{0})/B{1}^2,0)", "Trampa: despeja n = p(1−p)/σ²; redondea hacia arriba."),
        ("5. Correlación", "En una cartera de 5.000 créditos con p = 10% y correlación entre moras de 0,2%, ¿cuántas veces más grande es la desviación del número de moras que si fueran independientes? 2 decimales.",
         [("n", 5000), ("ρ_D", 0.002)], "=ROUND(SQRT(1+(B{0}-1)*B{1}),2)", "Trampa: una correlación \"casi cero\" multiplica la desviación por más de 3."),
        ("6. Vasicek", "Con p = 10% y ρ = 5%, ¿cuál es la tasa de mora de la cartera en una recesión de 1 en 100 (Z en su percentil 1%)? 4 decimales.",
         [("p", 0.1), ("ρ", 0.05), ("Percentil de Z", 0.01)], "=ROUND(_xlfn.NORM.S.DIST((_xlfn.NORM.S.INV(B{0})-SQRT(B{1})*_xlfn.NORM.S.INV(B{2}))/SQRT(1-B{1}),TRUE),4)", "Trampa: el signo. Z en el percentil 1% es negativo y −√ρ·Z sube la mora."),
    ]
    header(ws, 4, ["Ejercicio", "Dato", "Valor"])
    r = 5
    for name, text, data, formula, trap in ex:
        put(ws, f"A{r}", name, bold=True, fill=SOFT)
        ws.merge_cells(f"A{r}:F{r}")
        r += 1
        put(ws, f"A{r}", text, wrap=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 58
        r += 1
        cells = []
        for lab, v in data:
            put(ws, f"A{r}", lab)
            put(ws, f"B{r}", v, BLUE, "0.00%" if isinstance(v, float) and v < 1 else "#,##0")
            cells.append(r)
            r += 1
        put(ws, f"A{r}", "Respuesta", bold=True)
        put(ws, f"B{r}", formula.format(*cells), fmt="0.####", bold=True, fill=YELLOW)
        r += 1
        put(ws, f"A{r}", trap, wrap=True)
        font(ws[f"A{r}"], color="B3412E", italic=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 30
        r += 2
    widths(ws, [48, 16, 14, 14, 14, 14])


def main():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    d = json.loads((ROOT / "outputs" / "chart_data.json").read_text())
    XL.mkdir(exist_ok=True)
    teoria(m).save(XL / "82_Teoria_TLC_Riesgo_Credito.xlsx")
    wb = esqueleto(m, d)
    ejercicios(wb, m)
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    wb.save(XL / "82_Esqueleto_Cartera_5000.xlsx")


if __name__ == "__main__":
    main()
