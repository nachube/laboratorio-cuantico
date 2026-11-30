"""T09 cierre: calibrar un chip de nuestro simulador (nivel 3) contra Willow.

Objetivo: un `chips/willow_2024.yaml` cuyo error lógico por ciclo, con NUESTRO simulador y el
MISMO decodificador (PyMatching), coincida con el de los datos reales de Willow decodificados
con PyMatching + SI1000 (experimentos/willow_lambda.py):
    d3: 1,042 %   d5: 0,674 %   d7: 0,422 %   (Λ3/5 = 1,55, Λ5/7 = 1,60)

Método: se parte de las proporciones de chips/actual_2026.yaml y se multiplica TODO el ruido
por un único factor s; se busca el s que minimiza el error cuadrático en escala logarítmica
para d5 y d7 (d3 tiene mucho efecto de borde). Después se reporta cómo queda d3 y Λ.

Limitación (documentada en el YAML): nuestro circuito es el surface code CNOT de Stim, no el
XZZX con CZ de Google; un único factor de escala sobre ruido Pauli sin memoria reproduce el
error lógico a una distancia, pero no tiene por qué reproducir la pendiente (Λ) ni la tasa de
detección a la vez (ver bitácora, T09 paso 5).

Uso:  .\\lab.ps1 -u -m experimentos.calibrar_willow
"""
from dataclasses import replace
from math import log

import numpy as np
import yaml

from qlab.chip import Chip
from qlab.nivel3_qec import medir_error_logico

OBJETIVO = {3: 0.01042, 5: 0.00674, 7: 0.00422}   # Willow, PyMatching + SI1000 (todas las rondas)
AJUSTE_EN = (5, 7)


def escalado(base: Chip, s: float) -> Chip:
    return replace(base, nombre=f"willow_s{s:.3f}", error_2q=base.error_2q * s,
                   error_medicion=base.error_medicion * s, error_reset=base.error_reset * s,
                   error_reposo_fijo=base.error_reposo() * s)


def eps(chip: Chip, d: int) -> tuple[float, float, float]:
    r = medir_error_logico(chip, d, rondas=3 * d, min_errores=400, max_shots=400_000, semilla=d)
    lo, hi = r.intervalo_ronda()
    return r.p_ronda, lo, hi


def costo(base: Chip, s: float) -> float:
    return sum((log(eps(escalado(base, s), d)[0]) - log(OBJETIVO[d])) ** 2 for d in AJUSTE_EN)


def main():
    base = Chip.desde_yaml("chips/actual_2026.yaml")
    # 1) barrido grueso
    grilla = np.geomspace(0.6, 2.0, 8)
    costos = [costo(base, s) for s in grilla]
    for s, c in zip(grilla, costos):
        print(f"  s={s:.3f}  costo={c:.4f}")
    # 2) refinamiento por sección áurea alrededor del mejor punto
    k = int(np.argmin(costos))
    a, b = grilla[max(k - 1, 0)], grilla[min(k + 1, len(grilla) - 1)]
    g = (5 ** 0.5 - 1) / 2
    for _ in range(8):
        c1, c2 = b - g * (b - a), a + g * (b - a)
        if costo(base, c1) < costo(base, c2):
            b = c2
        else:
            a = c1
    s = (a + b) / 2
    chip = escalado(base, s)

    print(f"\nFactor calibrado s = {s:.3f}")
    res = {}
    for d in (3, 5, 7):
        e, lo, hi = eps(chip, d)
        res[d] = e
        print(f"  d{d}: simulador {e:.3%} [{lo:.3%}, {hi:.3%}]  vs Willow {OBJETIVO[d]:.3%}  "
              f"({e / OBJETIVO[d] - 1:+.0%})")
    print(f"  Λ3/5 sim {res[3] / res[5]:.2f} (Willow 1,55) | Λ5/7 sim {res[5] / res[7]:.2f} (Willow 1,60)")

    datos = {
        "nombre": "willow_2024",
        # float(): yaml no sabe escribir los np.float64 que salen de la grilla de numpy
        "error_2q": round(float(chip.error_2q), 6), "error_medicion": round(float(chip.error_medicion), 6),
        "error_reset": round(float(chip.error_reset), 6),
        "error_reposo_fijo": round(float(chip.error_reposo()), 6),
    }
    cabecera = (
        "# Chip calibrado contra los datos públicos de Google Willow (Zenodo 10.5281/zenodo.13273331).\n"
        f"# = actual_2026.yaml con todo el ruido × {s:.3f}, ajustado para que NUESTRO simulador con\n"
        "#   PyMatching dé el mismo error lógico por ciclo que Willow decodificado con PyMatching+SI1000.\n"
        f"# Resultado: d3 {res[3]:.3%} (Willow 1,042 %), d5 {res[5]:.3%} (0,674 %), d7 {res[7]:.3%} (0,422 %).\n"
        f"#   Λ5/7 simulador {res[5] / res[7]:.2f} vs Willow 1,60.\n"
        "# NO reproduce: memoria temporal, episodios localizados (TLS), ni el Λ=2,04 de los\n"
        "#   decodificadores de Google (son mejores que PyMatching). Ver memoria/bitacoras/claude.md, T09.\n"
    )
    with open("chips/willow_2024.yaml", "w", encoding="utf-8") as f:
        f.write(cabecera)
        yaml.safe_dump(datos, f, allow_unicode=True, sort_keys=False)
    print("Guardado chips/willow_2024.yaml")


if __name__ == "__main__":
    main()
