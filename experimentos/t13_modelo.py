"""T13 cierre: un modelo físico simple de Tuna-17 que reproduce el código de repetición medido.

Todo el experimento ocurre en la base computacional (los datos están en 0…0 o 1…1 y los errores
relevantes son caídas 1→0 y lecturas equivocadas), así que alcanza con una simulación clásica
de Monte Carlo, shot por shot:
  - cada qubit en |1⟩ decae a |0⟩ con probabilidad 1 − exp(−t/T1) durante un tiempo t;
  - una ancilla medida en |1⟩ pierde además su estado con probabilidad `a` (pérdida por medición);
  - la lectura se equivoca con e01 (lee 1 estando en 0) y e10 (lee 0 estando en 1);
  - sin reset: la ancilla arrastra su estado, s ← s ⊕ paridad de los dos datos vecinos.
Parámetros MEDIDOS aparte (t13_calibracion.py / t13_espera.py, lecturas repetidas con espera):
  T1, `a` y errores de lectura de cada ancilla; errores de lectura de cada dato.
Parámetros AJUSTADOS (3 globales), sólo con d=3, 4 rondas, esperas 0 / 1 / 5 µs:
  T1 de los datos, pérdida extra por ronda de un dato en |1⟩ (compuertas CZ), y probabilidad de
  que una ancilla se invierta en las compuertas de una ronda.
PREDICCIÓN fuera de muestra: d=5 completo y d=3 con 1, 2 y 8 rondas.

Uso:  .\\lab.ps1 -u -m experimentos.t13_modelo
Salida: resultados/t13_modelo.csv y .png
"""
import csv
import itertools
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from qlab.repeticion import CADENAS, crudo_a_mediciones

T_MED, T_BLOQUE = 0.8, 0.16          # µs: lectura; bloque H·CZ·CZ·H de una ancilla (supuesto: en serie)
# Ancillas — de las lecturas repetidas con espera de 1 y 5 µs (ver bitácora 2026-11-30)
ANC = {4: dict(T1=30.0, a=0.028, e01=0.010, e10=0.05), 5: dict(T1=26.8, a=0.079, e01=0.035, e10=0.04),
       6: dict(T1=29.0, a=0.042, e01=0.135, e10=0.03), 12: dict(T1=18.0, a=0.0, e01=0.007, e10=0.01)}
# Datos — lectura única al final (calibración A y C)
DAT = {1: dict(e01=0.028, e10=0.031), 2: dict(e01=0.010, e10=0.020), 3: dict(e01=0.021, e10=0.044),
       9: dict(e01=0.023, e10=0.096), 15: dict(e01=0.061, e10=0.016)}
N_SIM = 40_000


def simular(d, rondas, logico, espera_us, T1d, extra, pg, rng):
    """Devuelve (ancillas leídas [shot, ronda, k], datos leídos [shot, i])."""
    datos, anc = CADENAS[d]
    x = np.full((N_SIM, d), bool(logico))
    s = np.zeros((N_SIM, d - 1), dtype=bool)
    leidas = np.zeros((N_SIM, rondas, d - 1), dtype=bool)
    t_puertas = T_BLOQUE * (d - 1)
    for t in range(rondas):
        x &= rng.random(x.shape) >= (1 - np.exp(-t_puertas / T1d)) + extra     # caída en las compuertas
        for k in range(d - 1):
            s[:, k] ^= x[:, k] ^ x[:, k + 1]
        s ^= rng.random(s.shape) < pg
        ultima = t == rondas - 1
        t_ronda = T_MED + (0 if ultima else espera_us)
        for k, q in enumerate(anc):
            p = ANC[q]
            u = rng.random(N_SIM)
            leidas[:, t, k] = np.where(s[:, k], u >= p["e10"], u < p["e01"])
            s[:, k] &= rng.random(N_SIM) >= p["a"] + (1 - np.exp(-t_ronda / p["T1"]))
        x &= rng.random(x.shape) >= 1 - np.exp(-t_ronda / T1d)                  # datos esperando
    fin = np.zeros_like(x)
    for i, q in enumerate(datos):
        u = rng.random(N_SIM)
        fin[:, i] = np.where(x[:, i], u >= DAT[q]["e10"], u < DAT[q]["e01"])
    return leidas, fin


def resumen(anc, dat, d, logico):
    """Cuatro números que describen un experimento (iguales para chip y modelo)."""
    r = {"mayoria": float(((dat.sum(axis=1) > d // 2) != bool(logico)).mean()),
         "datos_en_1": float(dat.mean()), "anc_en_1": float(anc.mean())}
    if anc.shape[1] >= 2:
        r["fiabilidad"] = float(np.mean([((dat[:, k] ^ dat[:, k + 1]) == (anc[:, -1, k] ^ anc[:, -2, k])).mean()
                                         for k in range(d - 1)]))
    return r


def cargar(archivo, d, r):
    m = crudo_a_mediciones(json.loads(Path(archivo).read_text(encoding="utf-8"))["crudo"], d, r)
    return m[:, :r * (d - 1)].reshape(-1, r, d - 1), m[:, r * (d - 1):]


def main():
    base = json.loads(Path("resultados/t13_trabajos.json").read_text())
    esp = json.loads(Path("resultados/t13_espera.json").read_text())
    exps = {}                                                    # (d, r, l, espera µs) → resumen real
    for clave, arch in base.items():
        d, r, l = (int(v[1:]) for v in clave.split("_"))
        exps[(d, r, l, 0.0)] = resumen(*cargar(arch, d, r), d, l)
    for clave, arch in esp.items():
        if clave.startswith("rep_"):
            _, d, r, l, w = clave.split("_")
            d, r, l, w = int(d[1:]), int(r[1:]), int(l[1:]), int(w[1:]) * 0.02
            exps[(d, r, l, w)] = resumen(*cargar(arch, d, r), d, l)

    entreno = [k for k in exps if k[0] == 3 and k[1] == 4]

    def costo(par, claves, semilla=0):
        rng, c = np.random.default_rng(semilla), 0.0
        for k in claves:
            sim = resumen(*simular(*k, *par, rng), k[0], k[2])
            c += sum((sim[m] - exps[k][m]) ** 2 for m in sim)
        return c

    # Ajuste por grilla de los 3 parámetros globales (sólo d=3, r=4, las tres esperas)
    grilla = itertools.product([25, 30, 35, 40, 50], [0.0, 0.015, 0.03, 0.045, 0.06], [0.02, 0.04, 0.06, 0.08])
    mejor = min(grilla, key=lambda p: costo(p, entreno))
    T1d, extra, pg = mejor
    print(f"Ajustado con d=3, 4 rondas: T1 de los datos = {T1d:.0f} µs, pérdida extra por ronda en |1⟩ = "
          f"{extra:.1%}, inversión de ancilla por ronda = {pg:.0%}")

    rng, filas = np.random.default_rng(1), []
    print("\n d  r |L⟩ espera | error mayoría chip/modelo | datos en 1 chip/modelo | ancillas en 1 chip/modelo | uso")
    for k in sorted(exps):
        sim = resumen(*simular(*k, T1d, extra, pg, rng), k[0], k[2])
        uso = "ajuste" if k in entreno else "PREDICCIÓN"
        e = exps[k]
        filas.append({"d": k[0], "rondas": k[1], "logico": k[2], "espera_us": k[3], "uso": uso,
                      **{f"{m}_chip": e[m] for m in e}, **{f"{m}_modelo": sim[m] for m in sim}})
        print(f" {k[0]}  {k[1]}  {k[2]}  {k[3]:3.0f} µs |      {e['mayoria']:6.2%} / {sim['mayoria']:6.2%}      |"
              f"    {e['datos_en_1']:5.1%} / {sim['datos_en_1']:5.1%}     |      {e['anc_en_1']:5.1%} / {sim['anc_en_1']:5.1%}"
              f"      | {uso}")

    campos = sorted({c for f in filas for c in f})
    with open("resultados/t13_modelo.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos); w.writeheader(); w.writerows(filas)

    fig, ejes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    for eje, metrica, titulo in zip(ejes, ("mayoria", "datos_en_1"),
                                    ("Error lógico (voto de mayoría)", "Fracción de datos leídos en 1")):
        for uso, marca, color in (("ajuste", "s", "tab:gray"), ("PREDICCIÓN", "o", "tab:blue")):
            fs = [f for f in filas if f["uso"] == uso]
            eje.plot([f[f"{metrica}_chip"] for f in fs], [f[f"{metrica}_modelo"] for f in fs], marca,
                     color=color, label="usado para ajustar" if uso == "ajuste" else "predicción (no usado)")
        eje.plot([0, 1], [0, 1], "k--", lw=1)
        eje.set_xlabel("medido en Tuna-17"); eje.set_ylabel("modelo"); eje.set_title(titulo)
        eje.grid(alpha=0.3); eje.legend()
    fig.suptitle("Código de repetición: chip real vs modelo físico (T1 + lectura)")
    fig.tight_layout(); fig.savefig("resultados/t13_modelo.png", dpi=130)
    pred = [f for f in filas if f["uso"] == "PREDICCIÓN"]
    err = np.mean([abs(f["mayoria_chip"] - f["mayoria_modelo"]) for f in pred])
    print(f"\nError medio absoluto del modelo en el error lógico, sobre {len(pred)} predicciones: {err:.1%}")


if __name__ == "__main__":
    main()
