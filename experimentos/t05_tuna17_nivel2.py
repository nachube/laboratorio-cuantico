"""T05: ¿el nivel 2 (Aer, con relajación T1 asimétrica) reproduce el código de repetición
medido en Tuna-17? Compara el error lógico por voto de mayoría simulado contra el real.

Correr: .\\lab.ps1 -m experimentos.t05_tuna17_nivel2
Salida: resultados/t05_tuna17_nivel2.csv y .png
"""
import csv
from dataclasses import replace
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qlab.chip import Chip
from qlab.nivel2_aer import circuito_repeticion, error_mayoria, modelo_fisico, simular

RAIZ = Path(__file__).resolve().parent.parent
REAL = RAIZ / "hallazgos/2026-11-30-tuna17-codigo-repeticion/datos/table3_repetition_code.csv"
SALIDA = RAIZ / "resultados"
SHOTS, RONDAS = 4096, (1, 2, 4, 8)


def cargar_real() -> dict:
    """(d, rondas, lógico) → error medido en el chip (sólo las corridas sin espera)."""
    with open(REAL, encoding="utf-8") as f:
        return {(int(r["distance"]), int(r["rounds"]), int(r["logical_state"])): float(r["majority_vote_error"])
                for r in csv.DictReader(f) if float(r["wait_us"]) == 0}


def main():
    base = Chip.desde_yaml(RAIZ / "chips/tuna17_2026-11-30.yaml")
    # Sensibilidad: T1 medido y un T1 menor (el de q12) para ver cuánto depende de eso
    variantes = {"T1 = 28 µs": base, "T1 = 17 µs": replace(base, T1_us=17)}
    real = cargar_real()
    filas = []
    for nombre, chip in variantes.items():
        nm = modelo_fisico(chip)
        for d in (3, 5):
            for r in RONDAS:
                for l in (0, 1):
                    crudo = simular(circuito_repeticion(d, r, l), nm, SHOTS, semilla=100 * d + 10 * r + l)
                    filas.append({"modelo": nombre, "d": d, "rondas": r, "logico": l,
                                  "simulado": error_mayoria(crudo, d, r, l), "real": real[(d, r, l)]})
                    print(filas[-1])
    SALIDA.mkdir(exist_ok=True)
    with open(SALIDA / "t05_tuna17_nivel2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)

    # Figura: error de |1⟩ en función de las rondas, real vs. simulado
    fig, ejes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, d in zip(ejes, (3, 5)):
        ax.plot(RONDAS, [real[(d, r, 1)] for r in RONDAS], "ko-", label="Tuna-17 (real)")
        for nombre, estilo in zip(variantes, ("s--", "^:")):
            ax.plot(RONDAS, [f["simulado"] for f in filas if f["modelo"] == nombre and f["d"] == d
                             and f["logico"] == 1], estilo, label=f"nivel 2, {nombre}")
        ax.set(title=f"d = {d}, lógico |1⟩", xlabel="rondas", xscale="log", xticks=RONDAS)
        ax.set_xticklabels(RONDAS)
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.grid(alpha=0.3)
    ejes[0].set_ylabel("error lógico (voto de mayoría)")
    ejes[0].legend()
    fig.tight_layout()
    fig.savefig(SALIDA / "t05_tuna17_nivel2.png", dpi=130)


if __name__ == "__main__":
    main()
