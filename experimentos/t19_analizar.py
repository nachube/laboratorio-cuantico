"""T19: análisis de experimentos/t19_correr.py (ver ahí qué prueba cada circuito).

S = P(qubit=1 | sin X final) + P(qubit=1 | con X final) − 1.  Ideal: 0 (lecturas reales lo dejan
apenas negativo). Se informa S con ±1,96 errores estándar y la diferencia contra el control.

Correr: .\\lab.ps1 -m experimentos.t19_analizar
Salida: resultados/t19_resumen.csv
"""
import csv
import json
from pathlib import Path

import numpy as np

RES = Path(__file__).resolve().parent.parent / "resultados" / "t19"
# nombre → (columna del qubit probado, resultado ideal de (q4, q5) o None si no aplica)
CASOS = {"ancla_ctrl": (3, None), "ancla_cz": (3, (1, 1)), "s0": (3, (1, 1)),
         "cz4": (3, (1, 0)), "cz5": (3, (0, 1)), "q1": (2, (1, 0))}


def cargar(nombre):
    f = RES / f"{nombre}.json"
    if not f.exists():
        return None
    raw = json.loads(f.read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(5)[::-1]] for s in raw], dtype=bool)


def main():
    filas, S = [], {}
    for caso, (col, ideal) in CASOS.items():
        a, b = cargar(f"{caso}_sinx"), cargar(f"{caso}_x")
        if a is None or b is None:
            continue
        pa, pb = a[:, col].mean(), b[:, col].mean()
        sig = float(np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b)))
        S[caso] = (pa + pb - 1, sig)
        fila = {"caso": caso, "p1_sin_x": round(float(pa), 4), "p1_con_x": round(float(pb), 4),
                "S": round(float(pa + pb - 1), 4), "S_ic95": round(1.96 * sig, 4)}
        if ideal:  # fallas de las ancillas respecto de su resultado ideal, en el trabajo sin X
            fila["falla_q4"] = round(float((a[:, 0] != bool(ideal[0])).mean()), 4)
            fila["falla_q5"] = round(float((a[:, 1] != bool(ideal[1])).mean()), 4)
        filas.append(fila)
    if "ancla_ctrl" in S:
        s0, g0 = S["ancla_ctrl"]
        for f in filas:
            s, g = S[f["caso"]]
            f["S_menos_control"] = round(float(s - s0), 4)
            f["dif_ic95"] = round(1.96 * float(np.hypot(g, g0)), 4)
    for f in filas:
        print("  ".join(f"{k}={v}" for k, v in f.items()))
    for n in ("y90_cz", "y90_ctrl"):
        m = cargar(n)
        if m is not None:
            p = m[:, 3].mean()
            print(f"{n}: P(q2=1) = {p:.4f} ± {1.96 * np.sqrt(p * (1 - p) / len(m)):.4f}")
            filas.append({"caso": n, "p1_con_x": round(float(p), 4)})
    if filas:
        claves = list(dict.fromkeys(k for f in filas for k in f))
        with open(RES.parent / "t19_resumen.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=claves)
            w.writeheader()
            w.writerows(filas)


if __name__ == "__main__":
    main()
