"""T15: compuerta CZ por flujo y crosstalk ZZ entre dos transmones (nivel 1).

(a) Error de la CZ calibrada según la duración de las rampas, con y sin decoherencia.
(b) ZZ estático según desintonía y acople J, y qué ZZ haría falta para producir el exceso de error
    de paridad medido en Tuna-17 con ambos vecinos en |1⟩ (16–18 puntos, nota del 2026-11-30,
    sección 3). Esto último es una HIPÓTESIS a evaluar, no una conclusión.

Correr: .\\lab.ps1 -m experimentos.t15_cz_zz
Salida: resultados/t15_cz.csv, t15_zz.csv y t15_cz_zz.png
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from qlab.nivel1_cz import Par, calibrar_cz, error_paridad_por_zz, evaluar_cz, zz_mhz
from qlab.nivel1_pulsos import Transmon

SALIDA = Path(__file__).resolve().parent.parent / "resultados"
RAMPAS = [1, 2, 3, 5, 8, 12]
CHIPS = {"sin decoherencia": None,
         "tipo Tuna-17 (T1 28, T2 20)": Transmon(T1_us=28, T2_us=20),
         "actual_2026 (T1 70, T2 100)": Transmon(T1_us=70, T2_us=100)}
VENTANA_NS = 140      # ancilla en superposición en H–CZ–CZ–H de Tuna-17 (20+60+60 ns)
EXCESO = (0.159, 0.180)  # exceso de error de paridad medido (q4, q5) con datos en |1⟩


def una_rampa(rampa):
    c = calibrar_cz(Par(), rampa)
    filas = []
    for nombre, tr in CHIPS.items():
        p = Par() if tr is None else Par(qa=tr, qb=tr)
        filas.append({"chip": nombre, **evaluar_cz(p, rampa, decoherencia=tr is not None, **c)})
    return filas


def main():
    SALIDA.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as ex:
        cz = [f for bloque in ex.map(una_rampa, RAMPAS) for f in bloque]
    _guardar(SALIDA / "t15_cz.csv", cz)

    detunings = np.linspace(0.4, 1.6, 25)
    zz = [{"J_mhz": J, "detuning_ghz": round(float(D), 3), "zz_mhz": zz_mhz(Par(J_mhz=J), D)}
          for J in (5, 10, 15) for D in detunings]
    _guardar(SALIDA / "t15_zz.csv", zz)

    # ZZ que produciría el exceso medido: sin²(π·ζ·t·2) = exceso
    necesario = [np.arcsin(np.sqrt(e)) / (np.pi * VENTANA_NS * 2) * 1e3 for e in EXCESO]
    print(f"ZZ necesario para un exceso de {EXCESO[0]:.0%}–{EXCESO[1]:.0%} con ventana de {VENTANA_NS} ns: "
          f"{necesario[0]:.2f}–{necesario[1]:.2f} MHz")
    for nombre in CHIPS:
        m = min((f for f in cz if f["chip"] == nombre), key=lambda f: f["error"])
        print(f"CZ {nombre}: mínimo {m['error']:.2e} en {m['duracion_ns']:.0f} ns (fuga {m['fuga']:.1e})")

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15, 4.3))
    for nombre, color in zip(CHIPS, ("gray", "tab:red", "tab:blue")):
        fs = [f for f in cz if f["chip"] == nombre]
        ax1.plot([f["duracion_ns"] for f in fs], [f["error"] for f in fs], "o-", color=color, label=nombre)
    ax1.set(yscale="log", xlabel="duración total de la CZ [ns]", ylabel="error medio de la CZ",
            title="(a) CZ por flujo, calibrada (J = 10 MHz)")
    ax1.legend(fontsize=8)
    for J, color in zip((5, 10, 15), ("tab:green", "tab:orange", "tab:purple")):
        fs = [f for f in zz if f["J_mhz"] == J]
        ax2.plot([f["detuning_ghz"] for f in fs], [abs(f["zz_mhz"]) for f in fs], color=color, label=f"J = {J} MHz")
    ax2.axhspan(*necesario, color="tab:red", alpha=0.2, label="ZZ que explicaría Tuna-17 (hipótesis)")
    ax2.set(yscale="log", xlabel="desintonía f_a − f_b en reposo [GHz]", ylabel="|ZZ| [MHz]",
            title="(b) crosstalk ZZ estático (α = −300 MHz)")
    ax2.legend(fontsize=8)
    zs = np.linspace(0, 1.0, 200)
    for n, estilo in ((1, "--"), (2, "-")):
        ax3.plot(zs, [error_paridad_por_zz(z, VENTANA_NS, n) for z in zs], estilo, color="k",
                 label=f"{n} vecino(s) en |1⟩")
    ax3.axhspan(*EXCESO, color="tab:red", alpha=0.2, label="exceso medido en Tuna-17")
    ax3.set(xlabel="|ZZ| [MHz]", ylabel="error de paridad agregado",
            title=f"(c) efecto en H–CZ–CZ–H (ventana {VENTANA_NS} ns)")
    ax3.legend(fontsize=8)
    for ax in (ax1, ax2, ax3):
        ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(SALIDA / "t15_cz_zz.png", dpi=130)


def _guardar(ruta, filas):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
