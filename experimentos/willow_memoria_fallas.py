"""T09 paso 5b: ¿los shots con más "memoria" fallan más? (prueba sin modelo físico)

Para cada shot se calculan dos números:
  N = cantidad total de detecciones (cuánto ruido hubo);
  C = cantidad de pares de detecciones del MISMO estabilizador separadas por 2 a LAG_MAX
      rondas (cuánta "repetición con memoria" hubo).
Los shots se agrupan en deciles de N, y dentro de cada decil se parten por la mediana de C.
Si a igual cantidad de ruido (mismo decil de N) los shots con C alto fallan más, la memoria
temporal causa fallas lógicas. El mismo cálculo sobre shots simulados con el modelo Pauli sin
memoria ajustado al chip (paso 5a) da la línea de base: ahí C alto ocurre sólo por azar.

Uso:  .\\lab.ps1 -u -m experimentos.willow_memoria_fallas [--rondas 110]
Salida: resultados/willow_memoria_fallas.csv
"""
import argparse
import csv

import numpy as np
import pymatching
import stim

from experimentos.willow_ajuste_pauli import ajustar_dem, aristas_referencia
from experimentos.willow_correlaciones import indices_por_estabilizador
from qlab.willow import cargar, listar

LAG_MAX = 20
DECILES = 10


def pares_con_memoria(det: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """C por shot: pares (t, t+lag) con lag 2..LAG_MAX, sumados sobre estabilizadores."""
    c = np.zeros(det.shape[0], dtype=np.int64)
    for ini in range(0, det.shape[0], 5000):
        d = det[ini:ini + 5000][:, idx].astype(np.int16)            # [shots, estab, ronda]
        T = d.shape[2]
        for lag in range(2, LAG_MAX + 1):
            c[ini:ini + 5000] += (d[:, :, :T - lag] * d[:, :, lag:]).sum(axis=(1, 2))
    return c


def efecto(N: np.ndarray, C: np.ndarray, falla: np.ndarray) -> tuple[float, float]:
    """Diferencia media de tasa de falla (C alto − C bajo) a igual decil de N, con su error."""
    cortes = np.quantile(N, np.linspace(0, 1, DECILES + 1)[1:-1])
    decil = np.searchsorted(cortes, N)
    difs, vars_ = [], []
    for q in range(DECILES):
        m = decil == q
        if m.sum() < 200:
            continue
        alto = C[m] > np.median(C[m])
        fa, fb = falla[m][alto], falla[m][~alto]
        if len(fa) < 50 or len(fb) < 50:
            continue
        difs.append(fa.mean() - fb.mean())
        vars_.append(fa.var() / len(fa) + fb.var() / len(fb))
    return float(np.mean(difs)), float(np.sqrt(np.sum(vars_)) / len(difs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rondas", type=int, default=110)
    a = ap.parse_args()
    filas = []
    for n, inst in enumerate([i for i in listar() if i.rondas == a.rondas and i.distancia >= 5]):
        circ, det, obs = cargar(inst)
        _, idx = indices_por_estabilizador(circ)
        ref = aristas_referencia(stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim")
                                 .detector_error_model(decompose_errors=True))
        dem = ajustar_dem(det, ref)
        deco = pymatching.Matching.from_detector_error_model(dem)
        sdet, sobs, _ = dem.compile_sampler(seed=500 + n).sample(inst.shots)
        fila = {"parche": inst.parche, "base": inst.base, "d": inst.distancia}
        for origen, x, o in (("real", det, obs), ("sim", sdet, sobs[:, 0])):
            falla = deco.decode_batch(x)[:, 0] != o
            dif, se = efecto(x[:, idx].sum(axis=(1, 2)), pares_con_memoria(x, idx), falla)
            fila |= {f"falla_{origen}": float(falla.mean()), f"dif_{origen}": dif, f"se_{origen}": se}
        filas.append(fila)
        print(f"{inst.parche} {inst.base}: falla real {fila['falla_real']:.2%} / sim {fila['falla_sim']:.2%} | "
              f"C alto − C bajo: real {fila['dif_real']:+.2%} ± {fila['se_real']:.2%}, "
              f"sim {fila['dif_sim']:+.2%} ± {fila['se_sim']:.2%}")

    with open("resultados/willow_memoria_fallas.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    for d in sorted({f["d"] for f in filas}):
        fs = [f for f in filas if f["d"] == d]
        for o in ("real", "sim"):
            m = np.mean([f[f"dif_{o}"] for f in fs])
            se = np.sqrt(np.sum([f[f"se_{o}"] ** 2 for f in fs])) / len(fs)
            print(f"d{d} {o:4s}: a igual ruido, los shots con más memoria fallan {m:+.2%} ± {se:.2%} "
                  f"(falla media {np.mean([f[f'falla_{o}'] for f in fs]):.1%})")


if __name__ == "__main__":
    main()
