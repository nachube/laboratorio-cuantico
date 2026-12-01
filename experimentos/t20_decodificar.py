"""T20: ¿la barrera entre chequeos mejora el error lógico cuando SÍ se usan los síndromes?

Datos: código de repetición d=3 de T19 (resultados/t19/rep_{plano,barrera}_r{R}_l{L}.json), 4096
shots por trabajo. Tres formas de leer el qubit lógico:
  mayoría   voto de mayoría de la lectura final de los datos (no usa los síndromes);
  q1 solo   lectura final de un único dato (q1), sin corregir;
  MWPM      emparejamiento de peso mínimo (PyMatching) sobre los detectores sin reset
            (m_t xor m_(t-2)) del circuito de qlab.repeticion. Los pesos salen de un modelo de
            ruido elegido por búsqueda en grilla sobre la MITAD de los shots (pares) y evaluado
            en la otra mitad (impares), por separado para cada trabajo.

Correr: .\\lab.ps1 -m experimentos.t20_decodificar
Salida: resultados/t20_decodificado.csv
"""
import csv
import json
from itertools import product
from pathlib import Path

import numpy as np
import pymatching

from qlab.repeticion import Ruido, circuito_stim, crudo_a_mediciones, detecciones

RES = Path(__file__).resolve().parent.parent / "resultados"
GRILLA = list(product((0.25, 1.0, 4.0), (0.02, 0.08, 0.2), (0.005, 0.03, 0.1), (0.0, 0.03, 0.1)))  # escala, pm, pidle, pT1


def ic(p, n):
    return 1.96 * np.sqrt(p * (1 - p) / n)


def decodificar(det, obs, r, l, params):
    escala, pm, pidle, pT1 = params
    ruido = Ruido(p1=0.001 * escala, p2=0.01 * escala, pm=pm, pr=0.0, pidle=pidle, pT1=pT1)
    dem = circuito_stim(3, r, l, ruido).detector_error_model(decompose_errors=True)
    pred = pymatching.Matching.from_detector_error_model(dem).decode_batch(det)
    return float((pred[:, 0] != obs).mean())


def main():
    filas = []
    for (r, l), tipo in product(((1, 1), (4, 1), (8, 1), (4, 0)), ("plano", "barrera")):
        raw = json.loads((RES / "t19" / f"rep_{tipo}_r{r}_l{l}.json").read_text())["raw_shots_last_char_is_b0"]
        m = crudo_a_mediciones(raw, 3, r)
        dat = m[:, 2 * r:]
        det, obs = detecciones(3, r, l, m)          # obs = el dato q1 difiere de lo preparado
        ent, pru = slice(0, None, 2), slice(1, None, 2)
        mejor = min(GRILLA, key=lambda g: decodificar(det[ent], obs[ent], r, l, g))
        e_mwpm = decodificar(det[pru], obs[pru], r, l, mejor)
        e_may = float(((dat[pru].sum(axis=1) >= 2) != bool(l)).mean())
        e_q1 = float(obs[pru].mean())
        n = int(obs[pru].size)
        fila = {"variante": tipo, "rondas": r, "logico": l, "n_prueba": n,
                "mayoria": round(e_may, 4), "q1_solo": round(e_q1, 4), "mwpm": round(e_mwpm, 4),
                "ic95_mwpm": round(float(ic(e_mwpm, n)), 4), "modelo_elegido": str(mejor)}
        filas.append(fila)
        print("  ".join(f"{k}={v}" for k, v in fila.items()))
    with open(RES / "t20_decodificado.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
