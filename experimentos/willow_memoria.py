"""T09 paso 3: ¿de dónde sale la "meseta" de correlación a muchas rondas en Willow?

willow_correlaciones.py mostró que el mismo estabilizador queda correlacionado consigo mismo
aun a 15 rondas (un modelo Pauli predice cero). Tres explicaciones posibles, con predicciones
distintas, que este script separa:

  A) DERIVA LENTA: la tasa de error de un qubit cambia a lo largo de las horas de medición.
     → la tasa media por tanda de 1000 shots consecutivos varía más que lo esperable por azar.
  B) EPISODIOS RAROS: en unos pocos shots un estabilizador "enloquece" muchas rondas
     (p. ej. fuga que no se limpia, impacto de alta energía).
     → cola pesada en el conteo de detecciones por shot; sacando esos shots la meseta baja.
  C) FLUCTUACIÓN RÁPIDA shot a shot (p. ej. defectos TLS que entran y salen de resonancia).
     → ni A ni B explican la meseta.

Además mide la autocorrelación a lags largos (hasta 200) para ver si la meseta es plana.

Uso:  .\\lab.ps1 -u -m experimentos.willow_memoria [--distancia 7]
Salida: resultados/willow_memoria_d<d>.csv
"""
import argparse
import csv

import numpy as np
import stim

from experimentos.willow_correlaciones import indices_por_estabilizador
from qlab.willow import cargar, listar

LAGS_LARGOS = [2, 5, 10, 20, 50, 100, 200]
TANDA = 1000     # shots consecutivos por tanda
UMBRAL_SIGMA = 6  # un shot es "episodio" si su conteo supera media + 6 desvíos


def analizar(circ: stim.Circuit, det: np.ndarray) -> dict:
    xs, idx = indices_por_estabilizador(circ)
    S, T = idx.shape
    N = det.shape[0] - det.shape[0] % TANDA
    conteo = np.zeros((N, S), dtype=np.float64)          # detecciones por shot y estabilizador
    media = det[:N][:, idx].mean(axis=0, dtype=np.float64).astype(np.float32)
    auto = {lag: np.zeros(S) for lag in LAGS_LARGOS}
    for ini in range(0, N, TANDA):
        d = det[ini:ini + TANDA][:, idx].astype(np.float32)
        conteo[ini:ini + TANDA] = d.sum(axis=2)
        d -= media
        for lag in LAGS_LARGOS:
            auto[lag] += (d[:, :, :T - lag] * d[:, :, lag:]).mean(axis=(0, 2)) * TANDA / N
    p = conteo.mean(axis=0) / T                           # tasa de detección por estabilizador
    pq = p * (1 - p)

    # Varianza latente total entre shots: Var(conteo/T) menos la parte de azar dentro del shot.
    # Se obtiene directo de la autocorrelación a lag largo (meseta): B·p(1-p).
    meseta = np.mean([auto[l] for l in (50, 100)], axis=0)            # covarianza, por estab.

    # A) deriva lenta: exceso de varianza entre tandas respecto de shots independientes
    tasa = conteo / T
    v_shot = tasa.var(axis=0, ddof=1)
    v_tanda = tasa.reshape(-1, TANDA, S).mean(axis=1).var(axis=0, ddof=1)
    deriva = v_tanda - v_shot / TANDA                                  # covarianza, por estab.

    # B) episodios raros: shots con conteo > media + 6σ (σ robusta por MAD)
    med = np.median(conteo, axis=0)
    sigma = 1.4826 * np.median(np.abs(conteo - med), axis=0)
    episodio = conteo > med + UMBRAL_SIGMA * sigma
    v_sin = np.array([tasa[~episodio[:, s], s].var(ddof=1) for s in range(S)])
    explicado_episodios = v_shot - v_sin                               # covarianza, por estab.

    return {
        "p_deteccion": p.mean(),
        **{f"corr_lag{l}": (auto[l] / pq).mean() for l in LAGS_LARGOS},
        "meseta_corr": (meseta / pq).mean(),
        "frac_meseta_deriva_lenta": deriva.mean() / meseta.mean(),
        "frac_shots_episodio": episodio.mean(),
        "frac_meseta_episodios": explicado_episodios.mean() / meseta.mean(),
        "conteo_medio": conteo.mean(), "conteo_max": conteo.max(),
        "exceso_tasa_en_episodio": (conteo[episodio].mean() / T) if episodio.any() else float("nan"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--distancia", type=int, default=7)
    ap.add_argument("--rondas", type=int, default=250)
    a = ap.parse_args()
    filas = []
    for inst in [i for i in listar() if i.distancia == a.distancia and i.rondas == a.rondas]:
        circ, det, _ = cargar(inst)
        ruidoso = stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim")
        sim, _ = ruidoso.compile_detector_sampler(seed=2026).sample(inst.shots, separate_observables=True)
        for origen, d in (("willow", det), ("si1000", sim)):
            r = analizar(circ, d)
            filas.append({"parche": inst.parche, "base": inst.base, "origen": origen, **r})
            print(f"\n{inst.parche} {inst.base} [{origen}]")
            for k, v in r.items():
                print(f"   {k:28s} {v:+.4g}")
    with open(f"resultados/willow_memoria_d{a.distancia}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
