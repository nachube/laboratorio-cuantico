"""T09 paso 2: ¿hay errores "con memoria" en Willow que un modelo de ruido estándar no puede producir?

Idea (testigo de ruido no-Pauli / no-markoviano):
  En cualquier modelo de ruido de circuito tipo Pauli (SI1000 incluido), cada error dispara
  detectores vecinos en el tiempo: el MISMO estabilizador sólo queda correlacionado entre
  rondas consecutivas (lag 1). La covarianza entre detecciones separadas por 2 o más rondas
  es exactamente CERO. Si en los datos reales no lo es, hay algo con memoria:
    - fugas (leakage): un qubit fuera de {0,1} arruina sus estabilizadores vecinos durante
      varias rondas  → correlación LOCAL que DECAE con el lag;
    - derivas o ráfagas (p. ej. rayos cósmicos, calibración que se mueve): suben el error de
      todo el chip a la vez → correlación entre estabilizadores LEJANOS, sin decaer.
  Separamos ambas comparando tres familias de pares de estabilizadores:
    mismo  = el mismo estabilizador consigo mismo,
    vecino = comparten un qubit de datos,
    lejano = no comparten nada (fondo de derivas/ráfagas).

Control: el mismo análisis sobre muestras simuladas con el circuito SI1000 del dataset
(debe dar cero para lag >= 2: valida el estimador).

Uso:  .\\lab.ps1 -m experimentos.willow_correlaciones [--distancia 7] [--rondas 250]
Salida: resultados/willow_correlaciones_d<d>.csv y .png
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import stim

from qlab.willow import cargar, listar

LAGS = list(range(0, 16))
BORDE = 3            # rondas descartadas al principio y al final (detectores de frontera)
BLOQUES = 50         # tandas de shots para estimar el error estándar


def indices_por_estabilizador(circ: stim.Circuit) -> tuple[list, np.ndarray]:
    """Devuelve (lista de estabilizadores (x, y), matriz de índices de detector [estab × ronda])."""
    grupos = defaultdict(dict)
    for idx, coords in circ.get_detector_coordinates().items():
        x, y, t = coords[:3]  # el dataset agrega coordenadas extra
        grupos[(x, y)][int(t)] = idx
    # Los detectores de la ronda final se anotan sobre qubits de datos (un solo instante): fuera
    grupos = {xy: g for xy, g in grupos.items() if len(g) > 2 * BORDE + max(LAGS)}
    t_ini = max(min(g) for g in grupos.values()) + BORDE
    t_fin = min(max(g) for g in grupos.values()) - BORDE
    xs = sorted(grupos)
    return xs, np.array([[grupos[xy][t] for t in range(t_ini, t_fin + 1)] for xy in xs])


def mascaras(xs: list) -> dict:
    """Matrices booleanas [estab × estab] por familia, según distancia Manhattan entre
    qubits de medida: 0 = mismo, 2 = comparten un qubit de datos, >= 6 = nada en común."""
    c = np.array(xs)
    dist = np.abs(c[:, None, :] - c[None, :, :]).sum(axis=2)
    return {"mismo": dist == 0, "vecino": dist == 2, "lejano": dist >= 6}


def correlaciones(circ: stim.Circuit, det: np.ndarray) -> dict:
    """Coeficiente de correlación medio por familia y lag.

    Para cada lag, la covarianza entre todos los pares de estabilizadores sale de un producto
    de matrices (rápido). El error estándar se estima partiendo los shots en BLOQUES tandas.
    """
    xs, idx = indices_por_estabilizador(circ)
    fam = {k: m for k, m in mascaras(xs).items() if m.any()}
    media = det[:, idx].mean(axis=0, dtype=np.float64).astype(np.float32)  # tasa por detector
    var = float((media * (1 - media)).mean())
    S, T = idx.shape
    acum = {(k, lag): [] for k in fam for lag in LAGS if not (k == "mismo" and lag == 0)}
    for tanda in np.array_split(np.arange(det.shape[0]), BLOQUES):
        d = det[tanda][:, idx].astype(np.float32) - media          # [shots, estab, ronda]
        d = np.ascontiguousarray(d.transpose(1, 0, 2))             # [estab, shots, ronda]
        for lag in LAGS:
            n = T - lag
            a = d[:, :, :n].reshape(S, -1)
            b = d[:, :, lag:].reshape(S, -1)
            c = (a @ b.T) / a.shape[1]                              # cov[estab_i(t), estab_j(t+lag)]
            c = (c + c.T) / 2                                       # ambos sentidos del tiempo
            for k, m in fam.items():
                if (k, lag) in acum:
                    acum[(k, lag)].append(c[m].mean() / var)
    return {k: (float(np.mean(v)), float(np.std(v, ddof=1) / np.sqrt(len(v))))
            for k, v in acum.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--distancia", type=int, default=7)
    ap.add_argument("--rondas", type=int, default=250)
    a = ap.parse_args()

    filas, curvas = [], defaultdict(lambda: defaultdict(list))
    insts = [i for i in listar() if i.distancia == a.distancia and i.rondas == a.rondas]
    for inst in insts:
        circ, det, _ = cargar(inst)
        ruidoso = stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim")
        sim, _ = ruidoso.compile_detector_sampler(seed=2026).sample(
            inst.shots, separate_observables=True)
        for origen, d in (("willow", det), ("si1000", sim)):
            for (fam, lag), (m, se) in correlaciones(circ, d).items():
                filas.append([inst.parche, inst.base, origen, fam, lag, f"{m:.3e}", f"{se:.1e}"])
                curvas[(origen, fam)][lag].append((m, se))
        print(f"listo {inst.parche} {inst.base}")

    Path("resultados").mkdir(exist_ok=True)
    base = f"resultados/willow_correlaciones_d{a.distancia}"
    with open(base + ".csv", "w", newline="") as f:
        csv.writer(f).writerows([["parche", "base", "origen", "familia", "lag", "corr", "se"], *filas])

    # Promedio sobre instancias (parches y bases); el error combina los errores estándar
    fig, ejes = plt.subplots(1, 3, figsize=(14, 4.2), sharey=True)
    print(f"\nCorrelación media (d={a.distancia}, {a.rondas} rondas, {len(insts)} instancias):")
    for eje, fam in zip(ejes, ("mismo", "vecino", "lejano")):
        for origen, estilo in (("willow", "o-"), ("si1000", "s--")):
            lags = sorted(curvas[(origen, fam)])
            m = np.array([np.mean([v[0] for v in curvas[(origen, fam)][l]]) for l in lags])
            se = np.array([np.sqrt(np.sum([v[1] ** 2 for v in curvas[(origen, fam)][l]]))
                           / len(curvas[(origen, fam)][l]) for l in lags])
            sel = [i for i, l in enumerate(lags) if l >= 2]
            eje.errorbar(np.array(lags)[sel], m[sel], yerr=1.96 * se[sel], fmt=estilo, ms=4,
                         capsize=2, label="Willow (real)" if origen == "willow" else "SI1000 (simulado)")
            print(f"  {origen:7s} {fam:7s} " + " ".join(
                f"L{l}:{m[i]:+.1e}±{1.96 * se[i]:.0e}" for i, l in enumerate(lags) if l in (1, 2, 3, 5, 8, 12, 15)))
        eje.axhline(0, color="k", lw=0.8)
        eje.set_title({"mismo": "Mismo estabilizador", "vecino": "Estabilizadores vecinos",
                       "lejano": "Estabilizadores lejanos"}[fam])
        eje.set_xlabel("separación en rondas (lag)")
        eje.grid(alpha=0.3)
    ejes[0].set_ylabel("correlación entre detecciones")
    ejes[0].legend()
    fig.suptitle(f"Willow d={a.distancia}: correlaciones a 2+ rondas "
                 "(un modelo de ruido estándar predice cero)")
    fig.tight_layout()
    fig.savefig(base + ".png", dpi=130)
    print(f"Guardado {base}.png")


if __name__ == "__main__":
    main()
