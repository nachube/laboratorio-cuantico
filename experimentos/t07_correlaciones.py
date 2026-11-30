"""T07: ¿cuánto cuestan los errores correlacionados que nadie modela?

Chip base: chips/willow_2024.yaml (calibrado contra Willow). Escenarios:
  - base: sólo ruido independiente;
  - crosstalk entre datos vecinos, p_xtalk ∈ {0,1 %, 0,3 %} por par y por ronda;
  - episodios tipo TLS como los vistos en Willow: f ∈ {0,5 %, 5 %} de los shots con un qubit
    malo todo el shot (p_tls = 10 % por ronda).
Para cada escenario: error lógico por ciclo en d = 3, 5, 7 (rondas = 3d), Λ, y qubits físicos
por qubit lógico para llegar a 1e-9 por ciclo (extrapolando Λ5/7).

Uso:  .\\lab.ps1 -u -m experimentos.t07_correlaciones
Salida: resultados/t07_correlaciones.csv y .png
"""
import csv
from math import ceil, log

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qlab.chip import Chip
from qlab.nivel3_correlado import medir_correlado
from qlab.nivel3_qec import qubits_fisicos

ESCENARIOS = {
    "base": {},
    "crosstalk 0,1 %": {"p_xtalk": 0.001},
    "crosstalk 0,3 %": {"p_xtalk": 0.003},
    "TLS en 0,5 % de shots": {"f_tls": 0.005, "p_tls": 0.10},
    "TLS en 5 % de shots": {"f_tls": 0.05, "p_tls": 0.10},
}
DISTANCIAS, SHOTS, OBJETIVO = (3, 5, 7), 200_000, 1e-9


def main():
    chip = Chip.desde_yaml("chips/willow_2024.yaml")
    filas = []
    for nombre, kw in ESCENARIOS.items():
        eps = {}
        for d in DISTANCIAS:
            r = medir_correlado(chip, d, 3 * d, shots=SHOTS, semilla=d, **kw)
            lo, hi = r.intervalo_ronda()
            eps[d] = r.p_ronda
            filas.append({"escenario": nombre, "d": d, "eps": r.p_ronda, "eps_lo": lo, "eps_hi": hi})
        lam = eps[5] / eps[7]
        # d necesaria extrapolando con Λ5/7 desde d=7
        d_nec = 7 + 2 * ceil(log(eps[7] / OBJETIVO) / log(lam)) if lam > 1 else None
        q = qubits_fisicos(d_nec) if d_nec else None
        for f in filas[-3:]:
            f.update({"lambda57": lam, "d_necesaria": d_nec, "qubits_por_logico": q})
        print(f"{nombre:24s} ε d3 {eps[3]:.3%}  d5 {eps[5]:.3%}  d7 {eps[7]:.3%} | Λ5/7 {lam:.2f} | "
              f"para 1e-9: d={d_nec}, {q} qubits por lógico")

    with open("resultados/t07_correlaciones.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)

    fig, ax = plt.subplots(figsize=(7.5, 5))
    for nombre in ESCENARIOS:
        fs = [f for f in filas if f["escenario"] == nombre]
        ax.errorbar([f["d"] for f in fs], [f["eps"] for f in fs],
                    yerr=[[f["eps"] - f["eps_lo"] for f in fs], [f["eps_hi"] - f["eps"] for f in fs]],
                    fmt="o-", capsize=3, label=f"{nombre} (Λ={fs[0]['lambda57']:.2f})")
    ax.set_yscale("log"); ax.set_xticks(DISTANCIAS)
    ax.set_xlabel("distancia del código d"); ax.set_ylabel("error lógico por ciclo")
    ax.set_title("Chip calibrado contra Willow + errores correlacionados no modelados")
    ax.grid(alpha=0.3, which="both"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig("resultados/t07_correlaciones.png", dpi=130)
    print("Guardado resultados/t07_correlaciones.png")


if __name__ == "__main__":
    main()
