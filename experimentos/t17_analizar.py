"""T17: análisis de experimentos/t17_correr.py (ver ahí los circuitos).

A) Cadena original (dato central q2) vs. control (dato central q8), mismas ancillas q4 y q5.
B) Prueba de fuga de q2 con espera antes del X final: S = P(q2=1|sin X) + P(q2=1|con X) − 1.

Correr: .\\lab.ps1 -m experimentos.t17_analizar
Salida: resultados/t17_cadenas.csv, t17_fuga.csv
"""
import csv
import json
from pathlib import Path

import numpy as np

RES = Path(__file__).resolve().parent.parent / "resultados" / "t17"


def cargar(nombre, n_bits):
    f = RES / f"{nombre}.json"
    if not f.exists():
        return None
    raw = json.loads(f.read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(n_bits)[::-1]] for s in raw], dtype=bool)


def wilson(k, n):
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return p, max(c - h, 0.0), min(c + h, 1.0)


def guardar(nombre, filas):
    if filas:
        with open(RES.parent / nombre, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=filas[0].keys())
            w.writeheader()
            w.writerows(filas)


def main():
    # ---------- A) cadenas ----------
    filas = []
    print("A) Código de repetición d=3: original (q1,q2,q3) vs. control (q1,q8,q3)")
    for r, l in ((1, 1), (4, 1), (8, 1), (4, 0)):
        for c in ("orig", "ctrl"):
            m = cargar(f"rep_{c}_r{r}_l{l}", 2 * r + 3)
            if m is None:
                continue
            anc, dat = m[:, :2 * r].reshape(-1, r, 2), m[:, 2 * r:]
            err = (dat.sum(axis=1) >= 2) != bool(l)
            p, lo, hi = wilson(int(err.sum()), err.size)
            # detecciones por ronda: m_t ⊕ m_{t-2} (sin reset), promedio sobre rondas y ancillas
            ext = np.concatenate([np.zeros((anc.shape[0], 2, 2), bool), anc], axis=1)
            det = (ext[:, 2:] ^ ext[:, :-2]).mean(axis=0)
            fila = {"cadena": c, "rondas": r, "logico": l, "error_mayoria": round(p, 4), "ci_lo": round(lo, 4),
                    "ci_hi": round(hi, 4), "q4_ronda1": round(float(anc[:, 0, 0].mean()), 4),
                    "q5_ronda1": round(float(anc[:, 0, 1].mean()), 4),
                    "deteccion_media": round(float(det.mean()), 4),
                    "datos_leidos_1": " ".join(f"{v:.3f}" for v in dat.mean(axis=0))}
            filas.append(fila)
            print(f"  r={r} |{l}⟩ {c}: error {p:.3f} [{lo:.3f}, {hi:.3f}]  q4/q5 ronda 1: {fila['q4_ronda1']:.3f}/"
                  f"{fila['q5_ronda1']:.3f}  detección media {fila['deteccion_media']:.3f}  datos: {fila['datos_leidos_1']}")
    guardar("t17_cadenas.csv", filas)

    # ---------- B) fuga ----------
    filas = []
    print("\nB) Prueba de fuga de q2 (ideal: sin X → 1, con X → 0; S ≈ 0 sin fuga)")
    for familia, esperas in (("fuga_cz", (0, 50, 250)), ("fuga_ctrl", (0, 250))):
        for w in esperas:
            a, b = cargar(f"{familia}_w{w}_sinx", 5), cargar(f"{familia}_w{w}_x", 5)
            if a is None or b is None:
                continue
            pa, pb = a[:, 3].mean(), b[:, 3].mean()
            sig = np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b))
            fila = {"familia": familia, "espera_us": w * 0.02, "q2_1_sin_x": round(float(pa), 4),
                    "q2_1_con_x": round(float(pb), 4), "S": round(float(pa + pb - 1), 4), "S_sigma": round(float(sig), 4)}
            if familia == "fuga_cz":  # fallas de las ancillas (ideal 1,1) según lo leído en q2 tras el X
                f4, f5, q2 = ~b[:, 0], ~b[:, 1], b[:, 3]
                fila.update({"ambas_fallan_q2_0": round(float((f4 & f5)[~q2].mean()), 4),
                             "ambas_fallan_q2_1": round(float((f4 & f5)[q2].mean()), 4)})
            filas.append(fila)
            print("  " + "  ".join(f"{k}={v}" for k, v in fila.items()))
    guardar("t17_fuga.csv", filas)


if __name__ == "__main__":
    main()
