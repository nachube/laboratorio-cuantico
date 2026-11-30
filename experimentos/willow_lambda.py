"""T09 paso 1: reproducir Λ de Willow desde los datos crudos (verifica la cañería de datos).

Para cada parche y base: decodifica todas las rondas, ajusta el error lógico por ciclo ε y
promedia por distancia. Λ = ε(d) / ε(d+2). Compara PyMatching+SI1000 (nuestro) contra el
decodificador de Google incluido en el dataset (correlated matching + prior RL).

Uso:  .\\lab.ps1 -m experimentos.willow_lambda
Salida: resultados/willow_lambda.csv
"""
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from qlab.willow import cargar, error_por_ciclo, errores_google, errores_pymatching, listar

VIA_GOOGLE = "correlated_matching_decoder_with_rl_optimized_prior"


def main():
    grupos = defaultdict(list)  # (parche, base) -> instancias
    for inst in listar():
        grupos[(inst.parche, inst.base, inst.distancia)].append(inst)

    filas, por_d = [], defaultdict(lambda: defaultdict(list))
    for (parche, base, d), insts in sorted(grupos.items()):
        r, e_pm, e_g, n = [], [], [], []
        for inst in insts:
            _, det, obs = cargar(inst)
            r.append(inst.rondas); n.append(inst.shots)
            e_pm.append(errores_pymatching(inst, det, obs))
            e_g.append(errores_google(inst, obs, VIA_GOOGLE))
        eps_pm, eps_g = error_por_ciclo(r, e_pm, n), error_por_ciclo(r, e_g, n)
        por_d[d]["pymatching"].append(eps_pm); por_d[d]["google"].append(eps_g)
        filas.append([parche, base, d, f"{eps_pm:.5f}", f"{eps_g:.5f}"])
        print(f"{parche:12s} {base}  d={d}  ε PyMatching={eps_pm:.4%}  ε Google={eps_g:.4%}")

    print("\nPromedio por distancia (ε por ciclo) y Λ:")
    for dec in ("pymatching", "google"):
        eps = {d: np.mean(v[dec]) for d, v in sorted(por_d.items())}
        lam = [f"Λ{d}/{d+2}={eps[d] / eps[d + 2]:.2f}" for d in eps if d + 2 in eps]
        print(f"  {dec:10s} " + "  ".join(f"d{d}: {e:.4%}" for d, e in eps.items()), *lam)

    Path("resultados").mkdir(exist_ok=True)
    with open("resultados/willow_lambda.csv", "w", newline="") as f:
        csv.writer(f).writerows([["parche", "base", "d", "eps_pymatching", "eps_google"], *filas])


if __name__ == "__main__":
    main()
