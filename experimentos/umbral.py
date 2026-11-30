"""Experimento T03: encontrar el umbral del surface code.

Barre el error físico p (igual para todas las operaciones) y mide el error lógico para varias
distancias d. Donde las curvas se cruzan está el umbral: a la izquierda, agrandar el código
ayuda; a la derecha, empeora.

Uso (desde la raíz del proyecto):  python -m experimentos.umbral
Salida: resultados/umbral_uniforme.csv y .png
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # sin ventana: sólo guarda el PNG
import matplotlib.pyplot as plt
import numpy as np

from qlab.chip import Chip
from qlab.nivel3_qec import construir_circuito
from qlab.paralelo import medir_en_paralelo

# T08: con sinter (todos los núcleos) el barrido es más fino y llega a d=9
DISTANCIAS = [3, 5, 7, 9]
PS = np.geomspace(0.002, 0.015, 12)
SALIDA = Path("resultados")


def main():
    SALIDA.mkdir(exist_ok=True)
    tareas = [(f"{d}|{p}", construir_circuito(Chip.uniforme(p), d), d) for d in DISTANCIAS for p in PS]
    res = medir_en_paralelo(tareas, max_errores=500, max_shots=2_000_000)
    filas = []
    for d in DISTANCIAS:
        for p in PS:
            r = res[f"{d}|{p}"]
            filas.append((d, p, r.shots, r.errores, r.p_ronda))
            print(f"d={d} p={p:.4f}  errores={r.errores}/{r.shots}  p_L/ronda={r.p_ronda:.2e}")

    with open(SALIDA / "umbral_uniforme.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["d", "p_fisico", "shots", "errores", "p_logico_ronda"])
        w.writerows(filas)

    fig, ax = plt.subplots(figsize=(7, 5))
    for d in DISTANCIAS:
        pts = [(p, pl) for dd, p, _, e, pl in filas if dd == d and e > 0]
        ax.loglog(*zip(*pts), "o-", label=f"d = {d}  ({2*d*d-1} qubits)")
    ax.loglog(PS, PS, "k--", lw=1, label="sin corrección (p_L = p)")
    ax.set_xlabel("error físico p")
    ax.set_ylabel("error lógico por ronda")
    ax.set_title("Umbral del surface code (ruido uniforme)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(SALIDA / "umbral_uniforme.png", dpi=130)
    print(f"Guardado en {SALIDA}/umbral_uniforme.png")


if __name__ == "__main__":
    main()
