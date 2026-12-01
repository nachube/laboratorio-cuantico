"""T22: análisis del mapa de barreras (experimentos/t22_mapa.py).

Para cada terna (D, A1, A2) con D en |1⟩: fracción de shots en que cada ancilla NO lee 1 (falla),
sin barrera y con barrera entre los dos chequeos, y la diferencia con su error estándar.
"Sensible" = alguna de las dos ancillas falla al menos 5 puntos más sin barrera, con la
diferencia a más de 3 errores estándar.

Correr: .\\lab.ps1 -m experimentos.t22_analizar
Salida: resultados/t22_mapa.csv y t22_mapa.png
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from experimentos.t22_mapa import ternas

RES = Path(__file__).resolve().parent.parent / "resultados"


def cargar(nombre):
    f = RES / "t22" / f"{nombre}.json"
    if not f.exists():
        return None
    raw = json.loads(f.read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(3)[::-1]] for s in raw], dtype=bool)  # b0=A1, b1=A2, b2=D


def main():
    filas = []
    for d, a1, a2 in ternas():
        p, b = cargar(f"d{d}_a{a1}_a{a2}_plano"), cargar(f"d{d}_a{a1}_a{a2}_barrera")
        if p is None or b is None:
            continue
        fila = {"D": d, "A1": a1, "A2": a2}
        sensible = False
        for k, nombre in ((0, "A1"), (1, "A2")):
            fp, fb = (~p[:, k]).mean(), (~b[:, k]).mean()
            se = np.sqrt(fp * (1 - fp) / len(p) + fb * (1 - fb) / len(b))
            fila.update({f"falla_{nombre}_plano": round(float(fp), 4), f"falla_{nombre}_barrera": round(float(fb), 4),
                         f"dif_{nombre}": round(float(fp - fb), 4), f"dif_{nombre}_se": round(float(se), 4)})
            sensible |= bool(fp - fb >= 0.05 and fp - fb > 3 * se)
        fila.update({"D_lee_1_plano": round(float(p[:, 2].mean()), 4), "D_lee_1_barrera": round(float(b[:, 2].mean()), 4),
                     "sensible": int(sensible)})
        filas.append(fila)
    if not filas:
        print("sin datos todavía")
        return
    with open(RES / "t22_mapa.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} ternas analizadas; sensibles: {sum(f['sensible'] for f in filas)}")
    for f in sorted(filas, key=lambda f: -max(f["dif_A1"], f["dif_A2"])):
        print(f"  D=q{f['D']:<2} A1=q{f['A1']:<2} A2=q{f['A2']:<2}  A1: {f['falla_A1_plano']:.3f} → {f['falla_A1_barrera']:.3f}   "
              f"A2: {f['falla_A2_plano']:.3f} → {f['falla_A2_barrera']:.3f}   D lee 1: {f['D_lee_1_plano']:.3f}/"
              f"{f['D_lee_1_barrera']:.3f}  {'SENSIBLE' if f['sensible'] else ''}")

    fig, ax = plt.subplots(figsize=(max(10, 0.34 * len(filas)), 4.6))
    x = np.arange(len(filas))
    etiquetas = [f"{f['D']}|{f['A1']},{f['A2']}" for f in filas]
    for desp, nombre, marca in ((-0.17, "A1", "o"), (0.17, "A2", "s")):
        ax.vlines(x + desp, [f[f"falla_{nombre}_barrera"] for f in filas], [f[f"falla_{nombre}_plano"] for f in filas],
                  color="gray", lw=1)
        ax.plot(x + desp, [f[f"falla_{nombre}_plano"] for f in filas], marca, color="tab:red", ms=4,
                label=f"{nombre}, no barrier")
        ax.plot(x + desp, [f[f"falla_{nombre}_barrera"] for f in filas], marca, color="tab:green", ms=4,
                label=f"{nombre}, barrier")
    ax.set_xticks(x, etiquetas, rotation=90, fontsize=7)
    ax.set(xlabel="data qubit | ancilla 1, ancilla 2", ylabel="ancilla does not read 1 (ideal: 1)",
           title="Tuna-17: two consecutive CZ gates on one qubit, with and without a barrier between the checks")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=7, ncol=4)
    fig.tight_layout()
    fig.savefig(RES / "t22_mapa.png", dpi=140)


if __name__ == "__main__":
    main()
