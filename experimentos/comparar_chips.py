"""Experimento T04: ¿cuántos qubits físicos cuesta un qubit lógico en cada chip?

Para cada chip de chips/*.yaml mide el error lógico en d = 3, 5, 7, ajusta Λ (cuánto mejora
por cada +2 de distancia) y extrapola la distancia necesaria para llegar al objetivo.

Uso:  python -m experimentos.comparar_chips [--objetivo 1e-12] [--logicos 100]
Salida: resultados/comparar_chips.csv y .png
"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from qlab.chip import Chip
from qlab.nivel3_qec import (ajustar_lambda, distancia_necesaria, medir_error_logico,
                             qubits_fisicos)

DISTANCIAS = [3, 5, 7]
SALIDA = Path("resultados")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--objetivo", type=float, default=1e-12, help="error lógico por ronda buscado")
    ap.add_argument("--logicos", type=int, default=100, help="qubits lógicos de la máquina")
    ap.add_argument("--max-shots", type=int, default=2_000_000)
    args = ap.parse_args()
    SALIDA.mkdir(exist_ok=True)

    fig, ax = plt.subplots(figsize=(7, 5))
    tabla = []
    for ruta in sorted(Path("chips").glob("*.yaml")):
        chip = Chip.desde_yaml(ruta)
        res = [medir_error_logico(chip, d, max_shots=args.max_shots) for d in DISTANCIAS]
        ajuste = ajustar_lambda(res)
        d_nec = distancia_necesaria(*ajuste, args.objetivo) if ajuste else None
        q = qubits_fisicos(d_nec) if d_nec else None
        tabla.append([chip.nombre, f"{chip.error_reposo():.4f}",
                      *(f"{r.p_ronda:.2e}" if r.errores else "0" for r in res),
                      f"{ajuste[1]:.2f}" if ajuste else "n/a",
                      d_nec or "n/a", q or "n/a", q * args.logicos if q else "n/a"])

        # Gráfico: puntos medidos + recta extrapolada
        pts = [(r.d, r.p_ronda) for r in res if r.errores > 0]
        linea, = ax.semilogy(*zip(*pts), "o", label=f"{chip.nombre}  Λ={tabla[-1][5]}")
        if ajuste:
            ds = np.arange(3, (d_nec or 25) + 1)
            ax.semilogy(ds, np.exp(ajuste[0] - ds * np.log(ajuste[1]) / 2), "--",
                        color=linea.get_color(), lw=1)

    enc = ["chip", "err_reposo", *(f"pL_d{d}" for d in DISTANCIAS), "lambda",
           "d_necesaria", "qubits_x_logico", f"qubits_{args.logicos}_logicos"]
    with open(SALIDA / "comparar_chips.csv", "w", newline="") as f:
        csv.writer(f).writerows([enc, *tabla])
    for fila in [enc, *tabla]:
        print(" | ".join(str(c).ljust(12) for c in fila))

    ax.axhline(args.objetivo, color="k", lw=1, ls=":", label=f"objetivo {args.objetivo:g}")
    ax.set_xlabel("distancia del código d")
    ax.set_ylabel("error lógico por ronda")
    ax.set_title("Chips comparados: medido (puntos) y extrapolado (líneas)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(SALIDA / "comparar_chips.png", dpi=130)


if __name__ == "__main__":
    main()
