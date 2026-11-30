"""T09 paso 5c: CONTROL del método del paso 5a (¿la brecha es física o un artefacto del ajuste?).

El paso 5a encuentra que el chip real falla más que el modelo Pauli sin memoria ajustado a sus
propios datos. Antes de creerlo hay que descartar que el propio método fabrique esa brecha
(por partir los errores Y en dos aristas, por ruido estadístico del ajuste, etc.).

Control: se aplica EXACTAMENTE el mismo procedimiento a datos sintéticos generados con un
modelo Pauli de circuito conocido (el SI1000 del dataset, con el ruido escalado para que la
tasa de detección sea parecida a la del chip). Esos datos no tienen memoria ni nada no-Pauli:
si el método es correcto, la brecha "datos sintéticos − modelo ajustado" debe dar ~0.

Uso:  .\\lab.ps1 -u -m experimentos.willow_control_metodo [--escala 2.3]
Salida: resultados/willow_control_metodo.csv
"""
import argparse
import csv
from collections import defaultdict

import numpy as np
import pymatching
import stim

from experimentos.willow_ajuste_pauli import ajustar_dem, aristas_referencia
from qlab.willow import error_por_ciclo, listar

RONDAS = [10, 30, 50, 70]


def escalar_ruido(circ: stim.Circuit, factor: float) -> stim.Circuit:
    """Multiplica por `factor` todas las probabilidades de error del circuito."""
    nuevo = stim.Circuit()
    for op in circ.flattened():
        args = op.gate_args_copy()
        if args and op.name not in ("DETECTOR", "QUBIT_COORDS", "SHIFT_COORDS", "OBSERVABLE_INCLUDE"):
            args = [min(a * factor, 0.4) for a in args]
        nuevo.append(op.name, op.targets_copy(), args)
    return nuevo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--escala", type=float, default=2.3)
    a = ap.parse_args()
    # d7 (las 2 bases) y un parche de d5: alcanza para ver si el método sesga
    insts = [i for i in listar() if i.rondas in RONDAS
             and (i.distancia == 7 or i.parche == "d5_at_q6_5")]
    filas = []
    for n, inst in enumerate(insts):
        ruidoso = escalar_ruido(stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim"),
                                a.escala)
        det, obs = ruidoso.compile_detector_sampler(seed=7000 + n).sample(
            inst.shots, separate_observables=True)
        ref = aristas_referencia(ruidoso.detector_error_model(decompose_errors=True))
        dem = ajustar_dem(det, ref)                       # mismo ajuste que con datos reales
        deco = pymatching.Matching.from_detector_error_model(dem)
        e_datos = int((deco.decode_batch(det)[:, 0] != obs[:, 0]).sum())
        sdet, sobs, _ = dem.compile_sampler(seed=9000 + n).sample(inst.shots)
        e_modelo = int((deco.decode_batch(sdet)[:, 0] != sobs[:, 0]).sum())
        filas.append({"parche": inst.parche, "base": inst.base, "d": inst.distancia,
                      "rondas": inst.rondas, "shots": inst.shots, "fallas_datos": e_datos,
                      "fallas_modelo": e_modelo, "det_datos": float(det.mean()),
                      "det_modelo": float(sdet.mean())})
        f = filas[-1]
        print(f"{f['parche']} {f['base']} r={f['rondas']}: fallas datos sintéticos {e_datos} / "
              f"modelo ajustado {e_modelo} | detección {f['det_datos']:.4f} / {f['det_modelo']:.4f}")

    with open("resultados/willow_control_metodo.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)

    def ajustar(rng=None):
        grupos = defaultdict(list)
        for f in filas:
            grupos[(f["parche"], f["base"], f["d"])].append(f)
        sal = defaultdict(list)
        for (_, _, d), fs in grupos.items():
            r = [f["rondas"] for f in fs]; n = np.array([f["shots"] for f in fs])
            e = {k: np.array([f[f"fallas_{k}"] for f in fs]) for k in ("datos", "modelo")}
            if rng is not None:
                e = {k: rng.binomial(n, v / n) for k, v in e.items()}
            sal[d].append(1 - error_por_ciclo(r, e["modelo"], n) / error_por_ciclo(r, e["datos"], n))
        return {d: float(np.mean(v)) for d, v in sal.items()}

    base, rng = ajustar(), np.random.default_rng(1)
    boots = [ajustar(rng) for _ in range(300)]
    for d, b in sorted(base.items()):
        print(f"d{d}: brecha del MÉTODO sobre datos Pauli puros = {b:+.1%} ± "
              f"{np.std([x[d] for x in boots]):.1%}  (debe ser ~0)")


if __name__ == "__main__":
    main()
