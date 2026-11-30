"""T06: ¿qué duración de pulso minimiza el error de una compuerta X en un transmón?
Pulsos cortos → fuga a |2⟩ y errores coherentes; pulsos largos → decoherencia (T1, T2).
Cada pulso se calibra (amplitud, desintonía y β de DRAG) como en un chip real.

Correr: .\\lab.ps1 -m experimentos.t06_duracion_pulso
Salida: resultados/t06_duracion_pulso.csv y .png
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qlab.nivel1_pulsos import Transmon, calibrar, evaluar

SALIDA = Path(__file__).resolve().parent.parent / "resultados"
DURACIONES = [4, 6, 8, 10, 12, 16, 20, 30, 40, 60]
CHIPS = {  # T1 y T2 en µs (ver chips/*.yaml)
    "tipo Tuna-17 (T1 28, T2 20)": Transmon(T1_us=28, T2_us=20),
    "actual_2026 (T1 70, T2 100)": Transmon(T1_us=70, T2_us=100),
}


def una(args):
    dur, drag = args
    c = calibrar(Transmon(), dur, drag=drag)  # la calibración no depende de T1/T2
    filas = [{"chip": "sin decoherencia", "drag": drag, **evaluar(Transmon(), dur, **c)}]
    filas += [{"chip": n, "drag": drag, **evaluar(tr, dur, **c)} for n, tr in CHIPS.items()]
    return filas


def main():
    trabajos = [(d, g) for d in DURACIONES for g in (False, True)]
    with ProcessPoolExecutor(max_workers=6) as ex:  # con más procesos QuTiP se cae en Windows
        filas = [f for bloque in ex.map(una, trabajos) for f in bloque]
    SALIDA.mkdir(exist_ok=True)
    with open(SALIDA / "t06_duracion_pulso.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    for chip, color in zip(["sin decoherencia", *CHIPS], ("gray", "tab:red", "tab:blue")):
        for drag, estilo in ((False, "--"), (True, "-")):
            ys = [f["error"] for f in filas if f["chip"] == chip and f["drag"] == drag]
            ax.plot(DURACIONES, ys, estilo, color=color, marker="o", ms=3,
                    label=f"{chip}, {'con' if drag else 'sin'} DRAG")
        mejor = min((f for f in filas if f["chip"] == chip and f["drag"]), key=lambda f: f["error"])
        print(f"{chip}: mínimo con DRAG = {mejor['error']:.2e} a {mejor['duracion_ns']} ns")
    ax.set(xscale="log", yscale="log", xlabel="duración del pulso X [ns]",
           ylabel="error medio de la compuerta", title="Compuerta X en un transmón (α = −300 MHz)")
    ax.set_xticks(DURACIONES, [str(d) for d in DURACIONES])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(SALIDA / "t06_duracion_pulso.png", dpi=130)


if __name__ == "__main__":
    main()
