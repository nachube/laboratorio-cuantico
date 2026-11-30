"""T18: ¿un modelo por qubit con fuga de q2 reproduce d=3 y d=5 de Tuna-17 a la vez?

Prueba honesta: todo se calibra SÓLO con las corridas de 1 ronda (y las calibraciones de
lectura de T13/T16); después se PREDICEN las de 2, 4 y 8 rondas y se comparan con el chip.
  - lectura de datos (r0): fracción leída 1 con el lógico |0⟩ a 1 ronda;
  - lectura de ancillas: calibraciones de la nota (tabla 2) y de T16 (cal_anc1);
  - T2 de cada ancilla: de su P(1) en la primera ronda con datos en |0⟩;
  - q2: p_fuga y p_baja por búsqueda en grilla contra la ronda 1 con lógico |1⟩
    (q2 leído 1 y P(1) de las dos ancillas vecinas). Se calibra por distancia porque q2
    se comportó distinto en las dos tandas (ver la nota, sección 4).
Variantes: "uniforme" (T05), "por qubit sin fuga" (sólo p_baja) y "por qubit con fuga".

Correr: .\\lab.ps1 -m experimentos.t18_tuna17_por_par
Salida: resultados/t18_prediccion.csv, t18_modelo.json y t18_prediccion.png
"""
import csv
import json
from dataclasses import asdict, replace
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from qlab.chip import Chip
from qlab.nivel2_aer import circuito_repeticion, error_mayoria, modelo_fisico, simular
from qlab.nivel2_tuna import Fuga, Modelo, Qubit, simular_tuna
from qlab.repeticion import CADENAS, crudo_a_mediciones

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "hallazgos/2026-11-30-tuna17-codigo-repeticion/datos/crudo"
SALIDA = RAIZ / "resultados"
RONDAS, SHOTS = (1, 2, 4, 8), 4096
VENTANA_NS = 160  # H + CZ + CZ + H
LECT_ANC = {4: (0.011, 0.058), 5: (0.040, 0.048), 6: (0.130, 0.023), 12: (0.005, 0.050)}  # (r0, r1)
T1 = {12: 17.0}  # el resto 28 µs
GRILLA_FUGA = np.arange(0, 0.46, 0.03)  # la 1.ª versión (hasta 0,24) quedaba en el borde para d=3
GRILLA_BAJA = np.arange(0, 0.31, 0.03)


def real(d, r, l):
    raw = json.loads((CRUDO / f"rep_d{d}_r{r}_l{l}_w0.json").read_text())["raw_shots_last_char_is_b0"]
    return crudo_a_mediciones(raw, d, r)


def observables(m, d):
    """Ronda 1: [q2 leído 1, P(1) de las ancillas vecinas de q2]."""
    return np.array([m[:, (d - 1) + 1].mean(), m[:, 0].mean(), m[:, 1].mean()])


def modelo_base(d) -> Modelo:
    datos, anc = CADENAS[d]
    m0 = real(d, 1, 0)
    qs = {}
    for i, q in enumerate(datos):  # datos: r0 medido, r1 típico
        qs[q] = Qubit(T1_us=T1.get(q, 28.0), T2_us=28.0, r0=float(m0[:, (d - 1) + i].mean()), r1=0.03)
    for k, a in enumerate(anc):  # ancillas: T2 a partir del error de paridad con datos en |0⟩
        r0, r1 = LECT_ANC[a]
        eps = max((m0[:, k].mean() - r0) / (1 - r0 - r1), 1e-4)
        t2 = -VENTANA_NS / np.log(max(1 - 2 * eps, 1e-3)) / 1e3
        qs[a] = Qubit(T1_us=T1.get(a, 28.0), T2_us=min(float(t2), 56.0), r0=r0, r1=r1)
    return Modelo(qubits=qs)


def _obs_sim(args):
    d, mod, semilla = args
    return observables(crudo_a_mediciones(simular_tuna(d, 1, 1, mod, 2048, semilla), d, 1), d)


def calibrar(d, con_fuga: bool) -> Modelo:
    base, objetivo = modelo_base(d), observables(real(d, 1, 1), d)
    pares = list(product(GRILLA_FUGA if con_fuga else [0.0], GRILLA_BAJA))
    mods = [replace(base, fugas={2: Fuga(p_fuga=float(f), p_baja=float(b))}) for f, b in pares]
    # secuencial: Aer ya reparte cada simulación entre todos los núcleos (y en Windows un pool de
    # procesos encima de Aer se cae)
    obs = [_obs_sim((d, m, 7)) for m in mods]
    costos = [float(np.sum((o - objetivo) ** 2)) for o in obs]
    i = int(np.argmin(costos))
    print(f"  d={d} {'con' if con_fuga else 'sin'} fuga: p_fuga={pares[i][0]:.2f} p_baja={pares[i][1]:.2f} "
          f"obs sim {np.round(obs[i], 3)} vs real {np.round(objetivo, 3)}")
    return mods[i]


def _predecir(args):
    d, r, l, nombre, mod = args
    if nombre == "uniforme (T05)":
        crudo = simular(circuito_repeticion(d, r, l), mod, SHOTS, semilla=10 * r + l)
    else:
        crudo = simular_tuna(d, r, l, mod, SHOTS, semilla=10 * r + l)
    return {"d": d, "rondas": r, "logico": l, "modelo": nombre, "simulado": error_mayoria(crudo, d, r, l),
            "real": error_mayoria_real(d, r, l)}


def error_mayoria_real(d, r, l):
    m = real(d, r, l)[:, r * (d - 1):]
    return float(((m.sum(axis=1) * 2 > d) != bool(l)).mean())


def main():
    SALIDA.mkdir(exist_ok=True)
    uniforme = modelo_fisico(Chip.desde_yaml(RAIZ / "chips/tuna17_2026-11-30.yaml"))
    modelos, guardar = {}, {}
    for d in (3, 5):
        print(f"Calibrando d={d} con la ronda 1…")
        sin, con = calibrar(d, False), calibrar(d, True)
        modelos[d] = {"uniforme (T05)": uniforme, "por qubit sin fuga": sin, "por qubit con fuga": con}
        guardar[d] = {"sin_fuga": asdict(sin), "con_fuga": asdict(con)}
    (SALIDA / "t18_modelo.json").write_text(json.dumps(guardar, indent=1, default=str), encoding="utf-8")

    trabajos = [(d, r, l, n, m) for d in (3, 5) for n, m in modelos[d].items() for r in RONDAS for l in (0, 1)]
    filas = [_predecir(t) for t in trabajos]
    with open(SALIDA / "t18_prediccion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=filas[0].keys())
        w.writeheader()
        w.writerows(filas)

    print("\nPredicción (rondas 2, 4, 8): error relativo medio |sim − real| / real, lógico |1⟩")
    for n in modelos[3]:
        for d in (3, 5):
            fs = [f for f in filas if f["modelo"] == n and f["d"] == d and f["logico"] == 1 and f["rondas"] > 1]
            rel = np.mean([abs(f["simulado"] - f["real"]) / f["real"] for f in fs])
            print(f"  {n:22s} d={d}: {rel:5.0%}   " + "  ".join(
                f"r{f['rondas']}: {f['simulado']:.3f}/{f['real']:.3f}" for f in fs))
    print("lógico |0⟩, 8 rondas (sim/real):")
    for n in modelos[3]:
        print(f"  {n:22s} " + "  ".join(f"d={f['d']}: {f['simulado']:.4f}/{f['real']:.4f}" for f in filas
                                         if f["modelo"] == n and f["logico"] == 0 and f["rondas"] == 8))

    fig, ejes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, d in zip(ejes, (3, 5)):
        ax.plot(RONDAS, [error_mayoria_real(d, r, 1) for r in RONDAS], "ko-", lw=2, label="Tuna-17 (real)")
        for n, estilo in zip(modelos[d], ("s:", "^--", "D-")):
            ax.plot(RONDAS, [f["simulado"] for f in filas if f["modelo"] == n and f["d"] == d and f["logico"] == 1],
                    estilo, label=n)
        ax.axvspan(0.9, 1.1, color="gray", alpha=0.15)
        ax.text(1.0, 0.47, "calibración", ha="center", fontsize=8, color="gray")
        ax.set(title=f"d = {d}, lógico |1⟩ — rondas 2–8 son PREDICCIÓN", xlabel="rondas", xscale="log")
        ax.set_xticks(RONDAS, [str(r) for r in RONDAS])
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.grid(alpha=0.3)
    ejes[0].set_ylabel("error lógico (voto de mayoría)")
    ejes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(SALIDA / "t18_prediccion.png", dpi=130)


if __name__ == "__main__":
    main()
