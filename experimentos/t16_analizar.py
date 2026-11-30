"""T16, paso 3: análisis del experimento de experimentos/t16_correr.py (ver ahí los circuitos).

Correr: .\\lab.ps1 -m experimentos.t16_analizar
Salida: resultados/t16_tabla.csv, t16_ramsey.csv, t16_origen_error.png
"""
import csv
import json
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / "resultados" / "t16"
ESPERAS = (7, 50, 150)
PREPS_RAMSEY = ("000", "010", "101", "111")
# Lectura falsa de un 1 con el qubit en |0⟩ (nota 2026-11-30, tabla 2, primera lectura con espera)
R0 = {4: 0.011, 5: 0.040}


def cargar(nombre):
    f = RES / f"{nombre}.json"
    if not f.exists():
        return None
    raw = json.loads(f.read_text())["raw_shots_last_char_is_b0"]
    return np.array([[c == "1" for c in s.zfill(5)[::-1]] for s in raw], dtype=bool)  # columnas b[0..4]


def wilson(k, n):
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return p, max(c - h, 0.0), min(c + h, 1.0)


def main():
    cal = cargar("cal_anc1")
    r1 = {4: 1 - cal[:, 0].mean(), 5: 1 - cal[:, 1].mean()}  # P(leer 0 | ancilla en |1⟩)
    print(f"línea de base: P(leer 0 | preparada en 1): q4 {r1[4]:.3f}, q5 {r1[5]:.3f}")

    # ---------- tabla de verdad ----------
    filas, err = [], {}
    for prep in ("".join(x) for x in product("01", repeat=3)):
        m = cargar(f"tabla_{prep}")
        if m is None:
            continue
        x = [int(c) for c in prep]
        ok_datos = np.all(m[:, 2:] == np.array(x, dtype=bool), axis=1)  # datos leídos = preparados
        for k, a in enumerate((4, 5)):
            ideal = x[k] ^ x[k + 1]
            e = m[:, k] != bool(ideal)
            p, lo, hi = wilson(int(e.sum()), e.size)
            pp, plo, phi = wilson(int(e[ok_datos].sum()), int(ok_datos.sum()))
            # error "verdadero" de la paridad, descontando el error de lectura de la ancilla
            base = r1[a] if ideal else R0[a]
            corregido = (pp - base) / (1 - R0[a] - r1[a])
            err[(a, x[k], x[k + 1], x[2 - 2 * k])] = (corregido, (phi - plo) / 2)
            filas.append({"prep_q1q2q3": prep, "ancilla": f"q{a}", "ideal": ideal, "error": round(p, 4),
                          "ci_lo": round(lo, 4), "ci_hi": round(hi, 4),
                          "error_con_datos_ok": round(pp, 4), "n_datos_ok": int(ok_datos.sum()),
                          "error_corregido_lectura": round(corregido, 4),
                          "datos_leidos_1": " ".join(f"{v:.3f}" for v in m[:, 2:].mean(axis=0))})
    _guardar(RES.parent / "t16_tabla.csv", filas)
    print("\nTabla de verdad (error de la paridad con datos leídos = preparados, corregido por lectura)")
    print(" ancilla  (izq,der)  otro dato=0   otro dato=1")
    for a in (4, 5):
        for izq, der in product((0, 1), repeat=2):
            v = [err.get((a, izq, der, o)) for o in (0, 1)]
            print(f"   q{a}     ({izq},{der})     " + "   ".join(f"{c:6.3f} ±{s:.3f}" if c is not None else "   —   " for c, s in v))
    print("\n¿Los errores se suman (incoherente) o se combinan como fases (coherente)?")
    for a in (4, 5):
        for o in (0, 1):
            e = {k: err[(a, *k, o)][0] for k in product((0, 1), repeat=2)}
            exc10, exc01 = max(e[(1, 0)] - e[(0, 0)], 0), max(e[(0, 1)] - e[(0, 0)], 0)
            # coherente: ángulos θ = 2·asin(√e); el de (1,1) es la suma (o resta) de los individuales
            th = {k: 2 * np.arcsin(np.sqrt(min(max(v, 0), 1))) for k, v in e.items()}
            coh = [np.sin((s0 * th[(0, 0)] + s1 * (th[(1, 0)]) + s2 * th[(0, 1)]) / 2) ** 2
                   for s0, s1, s2 in ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (1, -1, 1))]
            print(f"   q{a}, otro dato={o}: medido e(1,1) = {e[(1, 1)]:.3f} | suma incoherente = "
                  f"{e[(0, 0)] + exc10 + exc01:.3f} | coherente (según signos) = "
                  + ", ".join(f"{c:.3f}" for c in coh))

    # ---------- Ramsey condicional ----------
    filas_r, ram = [], {}
    for w in ESPERAS:
        for prep in PREPS_RAMSEY:
            m = cargar(f"ramsey_{prep}_w{w}")
            if m is None:
                continue
            for k, a in enumerate((4, 5)):
                p, lo, hi = wilson(int(m[:, k].sum()), m.shape[0])
                ram[(a, prep, w)] = (p, lo, hi)
                filas_r.append({"prep_q1q2q3": prep, "espera_ns": w * 20, "ancilla": f"q{a}", "p1": round(p, 4),
                                "ci_lo": round(lo, 4), "ci_hi": round(hi, 4),
                                "datos_leidos_1": " ".join(f"{v:.3f}" for v in m[:, 2:].mean(axis=0))})
    _guardar(RES.parent / "t16_ramsey.csv", filas_r)
    print("\nRamsey sin CZ: P(ancilla = 1) según el estado de los datos (ideal: 0 siempre)")
    for a in (4, 5):
        for w in ESPERAS:
            print(f"   q{a}, espera {w * 20:5d} ns: " + "  ".join(
                f"{prep}: {ram[(a, prep, w)][0]:.3f}" for prep in PREPS_RAMSEY if (a, prep, w) in ram))

    # ---------- figura ----------
    fig, ejes = plt.subplots(1, 3, figsize=(15, 4.2))
    for ax, a in zip(ejes[:2], (4, 5)):
        etiquetas, vals, sig = [], [], []
        for izq, der in product((0, 1), repeat=2):
            for o in (0, 1):
                if (a, izq, der, o) in err:
                    etiquetas.append(f"({izq},{der})|{o}")
                    vals.append(err[(a, izq, der, o)][0])
                    sig.append(err[(a, izq, der, o)][1])
        ax.bar(etiquetas, vals, yerr=sig, color=["tab:blue"] * 2 + ["tab:orange"] * 4 + ["tab:red"] * 2, capsize=3)
        ax.set(title=f"Paridad en q{a}: error según datos (izq,der)|otro", ylabel="error de paridad (corregido por lectura)")
        ax.grid(alpha=0.3, axis="y")
    ax = ejes[2]
    for a, estilo in ((4, "-"), (5, "--")):
        for prep, color in zip(PREPS_RAMSEY, ("tab:blue", "tab:orange", "tab:green", "tab:red")):
            pts = [(w * 20, *ram[(a, prep, w)]) for w in ESPERAS if (a, prep, w) in ram]
            if pts:
                t, p, lo, hi = map(np.array, zip(*pts))
                ax.errorbar(t, p, yerr=[p - lo, hi - p], fmt="o" + estilo, color=color, capsize=3,
                            label=f"q{a}, datos {prep}")
    ax.set(xscale="log", xlabel="espera [ns]", ylabel="P(ancilla = 1)", title="Ramsey sin CZ (¿hay ZZ permanente?)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(RES.parent / "t16_origen_error.png", dpi=130)


def _guardar(ruta, filas):
    if filas:
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=filas[0].keys())
            w.writeheader()
            w.writerows(filas)


if __name__ == "__main__":
    main()
