"""T23: análisis de experimentos/t23_correr.py (ver ahí qué prueba cada circuito).

A) Persistencia: mismas cantidades que T19 (S y fallas de q4, q5), al lado de las del 30-nov.
B) Barrera parcial / wait: falla de q4 y de q5 (no leen 1 con q2 en |1⟩) según qué va entre las dos CZ de q2.
C) Distancia 5 con y sin barrera: lectura de las ancillas en la ronda 1, detección media por ancilla
   (m_t xor m_(t-2)), error por mayoría y con MWPM (igual que T20: modelo elegido en los shots pares,
   evaluado en los impares).

Correr: .\\lab.ps1 -m experimentos.t23_analizar
Salida: resultados/t23_resumen.csv
"""
import csv
import json
from itertools import product
from pathlib import Path

import numpy as np
import pymatching

from experimentos.t20_decodificar import GRILLA
from qlab.repeticion import Ruido, circuito_stim, crudo_a_mediciones, detecciones

RES = Path(__file__).resolve().parent.parent / "resultados"
# caso de T23 → nombre del mismo circuito en T19 (30-nov)
PERSISTENCIA = {"ancla_ctrl": "ancla2_ctrl", "ancla_cz": "ancla2_cz", "propias": "propias", "propiasb": "propiasb"}
MEDIOS = {"propias_sinx": "nada", "medio_w1": "wait 20 ns en q2", "medio_w3": "wait 60 ns en q2",
          "medio_w10": "wait 200 ns en q2", "medio_b24": "barrier q2,q4", "medio_b25": "barrier q2,q5",
          "propiasb_sinx": "barrier q1..q5"}


def cargar(tarea, nombre, bits=5):
    f = RES / tarea / f"{nombre}.json"
    if not f.exists():
        return None
    raw = json.loads(f.read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(bits)[::-1]] for s in raw], dtype=bool)


def ic(p, n):
    return 1.96 * float(np.sqrt(p * (1 - p) / n))


def s_de(tarea, caso):
    """S de q2 (columna 3) y fallas de q4, q5 en el trabajo sin X. None si falta algún trabajo."""
    a, b = cargar(tarea, f"{caso}_sinx"), cargar(tarea, f"{caso}_x")
    if a is None or b is None:
        return None
    pa, pb = a[:, 3].mean(), b[:, 3].mean()
    sig = float(np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b)))
    return float(pa + pb - 1), 1.96 * sig, float((~a[:, 0]).mean()), float((~a[:, 1]).mean())


def decodificar(det, obs, r, l, params):
    escala, pm, pidle, pT1 = params
    ruido = Ruido(p1=0.001 * escala, p2=0.01 * escala, pm=pm, pr=0.0, pidle=pidle, pT1=pT1)
    dem = circuito_stim(5, r, l, ruido).detector_error_model(decompose_errors=True)
    return float((pymatching.Matching.from_detector_error_model(dem).decode_batch(det)[:, 0] != obs).mean())


def main():
    filas = []
    print("A) persistencia (T23 hoy | T19 30-nov)")
    for caso, viejo in PERSISTENCIA.items():
        for tarea, nombre in (("t23", caso), ("t19", viejo)):
            v = s_de(tarea, nombre)
            if v is None:
                continue
            fila = {"bloque": "A", "caso": caso, "sesion": tarea, "S": round(v[0], 4), "S_ic95": round(v[1], 4)}
            if caso != "ancla_ctrl":  # en el control no hay CZ: las ancillas no tienen por qué leer 1
                fila |= {"falla_q4": round(v[2], 4), "falla_q5": round(v[3], 4)}
            filas.append(fila)
            print("  ".join(f"{k}={x}" for k, x in fila.items()))
    print("B) qué va entre las dos CZ de q2")
    for nombre, que in MEDIOS.items():
        m = cargar("t23", nombre)
        if m is None:
            continue
        f4, f5 = float((~m[:, 0]).mean()), float((~m[:, 1]).mean())
        fila = {"bloque": "B", "caso": nombre, "entre_cz": que, "falla_q4": round(f4, 4), "falla_q5": round(f5, 4),
                "ic95_q4": round(ic(f4, len(m)), 4), "ic95_q5": round(ic(f5, len(m)), 4),
                "q2_lee_1": round(float(m[:, 3].mean()), 4)}
        filas.append(fila)
        print("  ".join(f"{k}={x}" for k, x in fila.items()))
    print("C) distancia 5")
    for (r, l), tipo in product(((1, 1), (4, 1), (8, 1), (4, 0)), ("plano", "barrera")):
        f = RES / "t23" / f"rep5_{tipo}_r{r}_l{l}.json"
        if not f.exists():
            continue
        m = crudo_a_mediciones(json.loads(f.read_text())["raw_shots_last_char_is_b0"], 5, r)
        anc, dat = m[:, :4 * r].reshape(-1, r, 4), m[:, 4 * r:]
        ext = np.concatenate([np.zeros((len(m), 2, 4), bool), anc], axis=1)
        det_anc = (ext[:, 2:] ^ ext[:, :-2]).mean(axis=(0, 1))       # detección media de cada ancilla
        det, obs = detecciones(5, r, l, m)
        ent, pru = slice(0, None, 2), slice(1, None, 2)
        mejor = min(GRILLA, key=lambda g: decodificar(det[ent], obs[ent], r, l, g))
        e_mwpm = decodificar(det[pru], obs[pru], r, l, mejor)
        e_may = float(((dat[pru].sum(axis=1) >= 3) != bool(l)).mean())
        n = int(obs[pru].size)
        fila = {"bloque": "C", "caso": f"rep5_{tipo}_r{r}_l{l}", "mayoria": round(e_may, 4), "mwpm": round(e_mwpm, 4),
                "ic95_mwpm": round(ic(e_mwpm, n), 4),
                "anc_ronda1_q4_q5_q6_q12": " ".join(f"{x:.3f}" for x in anc[:, 0].mean(axis=0)),
                "deteccion_q4_q5_q6_q12": " ".join(f"{x:.3f}" for x in det_anc),
                "datos_leidos_1": " ".join(f"{x:.3f}" for x in dat.mean(axis=0))}
        filas.append(fila)
        print("  ".join(f"{k}={x}" for k, x in fila.items()))
    if filas:
        claves = list(dict.fromkeys(k for f in filas for k in f))
        with open(RES / "t23_resumen.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=claves)
            w.writeheader()
            w.writerows(filas)


if __name__ == "__main__":
    main()
