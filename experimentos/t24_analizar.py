"""T24: análisis de experimentos/t24_correr.py (d5 con las CZ de cada dato separadas).

Por trabajo: lectura de las ancillas en la ronda 1 (ideal 0), detección media por ancilla
(m_t xor m_(t-2)), error por mayoría y con MWPM (como T20/T23: modelo elegido en los shots pares,
evaluado en los impares).

Correr: .\\lab.ps1 -m experimentos.t24_analizar
Salida: resultados/t24_resumen.csv
"""
import csv
import json
from pathlib import Path

import numpy as np

from experimentos.t20_decodificar import GRILLA
from experimentos.t23_analizar import decodificar, ic
from experimentos.t24_correr import VARIANTES
from qlab.repeticion import crudo_a_mediciones, detecciones

RES = Path(__file__).resolve().parent.parent / "resultados"


def main():
    filas = []
    for r in (1, 4, 8):
        for v in VARIANTES:
            f = RES / "t24" / f"rep5_{v}_r{r}_l1.json"
            if not f.exists():
                continue
            m = crudo_a_mediciones(json.loads(f.read_text())["raw_shots_last_char_is_b0"], 5, r)
            anc, dat = m[:, :4 * r].reshape(-1, r, 4), m[:, 4 * r:]
            ext = np.concatenate([np.zeros((len(m), 2, 4), bool), anc], axis=1)
            det_anc = (ext[:, 2:] ^ ext[:, :-2]).mean(axis=(0, 1))
            det, obs = detecciones(5, r, 1, m)
            ent, pru = slice(0, None, 2), slice(1, None, 2)
            mejor = min(GRILLA, key=lambda g: decodificar(det[ent], obs[ent], r, 1, g))
            e_mwpm = decodificar(det[pru], obs[pru], r, 1, mejor)
            e_may = float(((dat[pru].sum(axis=1) >= 3) != True).mean())
            fila = {"variante": v, "rondas": r, "mayoria": round(e_may, 4), "mwpm": round(e_mwpm, 4),
                    "ic95_mwpm": round(ic(e_mwpm, int(obs[pru].size)), 4),
                    "anc_ronda1_q4_q5_q6_q12": " ".join(f"{x:.3f}" for x in anc[:, 0].mean(axis=0)),
                    "deteccion_q4_q5_q6_q12": " ".join(f"{x:.3f}" for x in det_anc),
                    "datos_leidos_1": " ".join(f"{x:.3f}" for x in dat.mean(axis=0))}
            filas.append(fila)
            print("  ".join(f"{k}={x}" for k, x in fila.items()))
    if filas:
        with open(RES / "t24_resumen.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=filas[0].keys())
            w.writeheader()
            w.writerows(filas)


if __name__ == "__main__":
    main()
