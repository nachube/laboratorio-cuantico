"""T09 paso 5a: ¿cuánto del error lógico de Willow NO puede explicar ningún modelo Pauli "sin memoria"?

Método (brecha contra el mejor modelo sin memoria):
  1. De cada dataset real se ajusta un modelo de errores de detectores (DEM) "de a pares":
     una probabilidad por cada arista del grafo estándar (las mismas aristas que genera el
     circuito SI1000 del dataset: pares de detectores vecinos en espacio y/o a 1 ronda), con
     la fórmula p_ij de Google (Nature 2021), más una arista de borde por detector que deja
     EXACTA la tasa de detección de cada detector.
     → Este modelo reproduce las tasas de detección y todas las correlaciones de corto alcance
       del chip, pero por construcción NO tiene correlaciones a 2+ rondas ni nada no-Pauli.
  2. Se simulan shots con ese modelo y se decodifican con PyMatching usando ese mismo modelo.
  3. Se decodifican los shots REALES con el mismo decodificador y el mismo modelo.
  4. Se compara ε por ciclo: la brecha (real − simulado) es el costo lógico de todo lo que el
     modelo sin memoria no tiene (memoria temporal, fugas, correlaciones de orden superior).

Limitaciones conocidas: los errores tipo Y (4 detectores) quedan partidos en dos aristas
independientes; el ajuste usa los mismos shots que luego se decodifican (ventaja leve para
los datos reales); las probabilidades chicas tienen ruido estadístico (50.000 shots).

Uso:  .\\lab.ps1 -u -m experimentos.willow_ajuste_pauli
Salida: resultados/willow_ajuste_pauli.csv y resumen por pantalla
"""
import csv
from collections import defaultdict

import numpy as np
import pymatching
import stim

from qlab.willow import cargar, error_por_ciclo, listar

RONDAS = [10, 30, 50, 70]
N_BOOT = 300
LOTE = 2000  # aristas por tanda al calcular <x_i x_j>


def aristas_referencia(dem: stim.DetectorErrorModel) -> dict:
    """Aristas (1 o 2 detectores) del DEM de referencia → ¿invierte el observable lógico?"""
    peso = defaultdict(lambda: [0.0, 0.0])
    for ins in dem.flattened():
        if ins.type != "error":
            continue
        p, dets, obs = ins.args_copy()[0], [], False
        for t in list(ins.targets_copy()) + [None]:
            if t is None or t.is_separator():
                if 1 <= len(dets) <= 2:
                    peso[tuple(sorted(dets))][int(obs)] += p
                dets, obs = [], False
            elif t.is_relative_detector_id():
                dets.append(t.val)
            elif t.is_logical_observable_id():
                obs = True
    return {k: v[1] > v[0] for k, v in peso.items()}


def ajustar_dem(det: np.ndarray, ref: dict, bordes_solo_ref: bool = True) -> stim.DetectorErrorModel:
    """DEM de a pares estimado de los datos, con las aristas de `ref`.

    bordes_solo_ref=True (corrección T14): sólo se agregan aristas de borde (1 detector) donde el
    modelo de referencia las tiene. Con False se cierra la tasa de CADA detector con una arista
    de borde, y eso crea errores de un solo detector en el interior del código, que ningún
    error físico produce y que el decodificador empareja con un borde lejano: en d7 eso
    triplicó la tasa de falla lógica del modelo (ver experimentos/diagnostico_pij2.py).
    """
    n = det.shape[1]
    m = det.mean(axis=0, dtype=np.float64)
    pares = np.array([k for k in ref if len(k) == 2])
    I, J = pares[:, 0], pares[:, 1]
    mij = np.concatenate([(det[:, I[a:a + LOTE]] & det[:, J[a:a + LOTE]]).mean(axis=0, dtype=np.float64)
                          for a in range(0, len(I), LOTE)])
    cov = mij - m[I] * m[J]
    xor = m[I] + m[J] - 2 * mij
    p = 0.5 - 0.5 * np.sqrt(np.clip(1 - 4 * cov / (1 - 2 * xor), 0, 1))
    p = np.clip(np.where(cov > 0, p, 0.0), 0, 0.45)

    # Arista de borde por detector: lo que falta para reproducir su tasa de detección exacta
    prod = np.ones(n)
    np.multiply.at(prod, I, 1 - 2 * p)
    np.multiply.at(prod, J, 1 - 2 * p)
    pb = np.clip(0.5 - (1 - 2 * m) / (2 * prod), 0, 0.45)

    # Piso de 1e-6 en todas las aristas del modelo de referencia: si una estimación da 0, el grafo
    # podría quedar sin camino al borde y el decodificador no encontraría solución (pasó en T13).
    PISO = 1e-6
    lineas = [f"error({max(x, PISO):.8g}) D{i} D{j}" + (" L0" if ref[(i, j)] else "")
              for i, j, x in zip(I, J, p)]
    lineas += [f"error({max(x, PISO):.8g}) D{i}" + (" L0" if ref.get((i,), False) else "")
               for i, x in enumerate(pb) if (i,) in ref or (not bordes_solo_ref and x > 1e-7)]
    lineas += [f"detector D{n - 1}", "logical_observable L0"]
    return stim.DetectorErrorModel("\n".join(lineas))


def procesar(inst, semilla: int) -> dict:
    _, det, obs = cargar(inst)
    ref = aristas_referencia(stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim")
                             .detector_error_model(decompose_errors=True))
    dem = ajustar_dem(det, ref)
    deco = pymatching.Matching.from_detector_error_model(dem)
    e_real = int((deco.decode_batch(det)[:, 0] != obs).sum())
    sdet, sobs, _ = dem.compile_sampler(seed=semilla).sample(inst.shots)
    e_sim = int((deco.decode_batch(sdet)[:, 0] != sobs[:, 0]).sum())
    return {"parche": inst.parche, "base": inst.base, "d": inst.distancia, "rondas": inst.rondas,
            "shots": inst.shots, "fallas_real": e_real, "fallas_sim": e_sim,
            "tasa_det_real": float(det.mean()), "tasa_det_sim": float(sdet.mean())}


def ajustar(filas, rng=None) -> dict:
    grupos = defaultdict(list)
    for f in filas:
        grupos[(f["parche"], f["base"], f["d"])].append(f)
    eps = {"real": defaultdict(list), "sim": defaultdict(list)}
    for (_, _, d), fs in grupos.items():
        r = [f["rondas"] for f in fs]; n = np.array([f["shots"] for f in fs])
        for k in eps:
            e = np.array([f[f"fallas_{k}"] for f in fs])
            if rng is not None:
                e = rng.binomial(n, e / n)
            eps[k][d].append(error_por_ciclo(r, e, n))
    return {k: {d: float(np.mean(v)) for d, v in sorted(e.items())} for k, e in eps.items()}


def main():
    insts = [i for i in listar() if i.rondas in RONDAS and i.distancia >= 5]
    insts.sort(key=lambda i: (-i.distancia, i.parche, i.base, i.rondas))  # d7 primero
    filas = []
    for n, inst in enumerate(insts, 1):
        filas.append(procesar(inst, semilla=1000 + n))
        f = filas[-1]
        print(f"[{n}/{len(insts)}] {f['parche']} {f['base']} r={f['rondas']}: fallas real "
              f"{f['fallas_real']} sim {f['fallas_sim']} | detección real {f['tasa_det_real']:.4f} "
              f"sim {f['tasa_det_sim']:.4f}")
        with open("resultados/willow_ajuste_pauli.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)

    base = ajustar(filas)
    rng = np.random.default_rng(2026)
    boots = [ajustar(filas, rng) for _ in range(N_BOOT)]
    print(f"\n===== ε por ciclo (PyMatching + modelo ajustado; rondas {RONDAS}) =====")
    for k in ("real", "sim"):
        txt = [f"d{d}: {e:.4%} ± {np.std([b[k][d] for b in boots]):.4%}" for d, e in base[k].items()]
        lam = [f"Λ{d}/{d + 2} = {base[k][d] / base[k][d + 2]:.3f} ± "
               f"{np.std([b[k][d] / b[k][d + 2] for b in boots]):.3f}"
               for d in base[k] if d + 2 in base[k]]
        print(f" {k:5s} " + "  ".join(txt) + "  |  " + "  ".join(lam))
    for d in base["real"]:
        brecha = 1 - base["sim"][d] / base["real"][d]
        se = np.std([1 - b["sim"][d] / b["real"][d] for b in boots])
        print(f" d{d}: el modelo sin memoria explica {1 - brecha:.1%} del error lógico; "
              f"brecha = {brecha:.1%} ± {se:.1%}")


if __name__ == "__main__":
    main()
