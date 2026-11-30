"""T13 paso 2: chip real (Tuna-17) vs nuestro simulador en el código de repetición.

Para cada configuración (d, rondas, estado lógico) del paso 1:
  - tasa de detección del chip (cuántas veces "salta" una paridad);
  - error lógico SIN usar las ancillas (voto de mayoría de los datos al final);
  - error lógico CORREGIDO (PyMatching con el modelo de ruido calibrado);
Calibración: un único factor s sobre el modelo de ruido base (qlab.repeticion.Ruido), elegido
por distancia para que el simulador tenga la MISMA tasa media de detección que el chip.
Predicción: con ese s, el simulador dice cuánto error lógico debería haber → se compara con
lo medido. Si coincide, nuestro modelo de ruido describe bien el chip; si no, falta algo.

Uso:  .\\lab.ps1 -u -m experimentos.t13_analizar
Salida: resultados/t13_repeticion.csv y .png
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pymatching

from qlab.repeticion import CADENAS, Ruido, circuito_stim, crudo_a_mediciones, detecciones

SHOTS_SIM = 40_000


def ic(k: int, n: int) -> tuple[float, float]:
    """Intervalo de Wilson 95 %."""
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return c - m, c + m


def simular(d, r, logico, ruido, semilla):
    c = circuito_stim(d, r, logico, ruido)
    deco = pymatching.Matching.from_detector_error_model(c.detector_error_model())
    m = c.compile_sampler(seed=semilla).sample(SHOTS_SIM)
    det, obs = detecciones(d, r, logico, m)
    return det, obs, deco, m


def mayoria(m: np.ndarray, d: int, logico: int) -> np.ndarray:
    """Falla del voto de mayoría de los datos finales (sin usar ancillas)."""
    datos = m[:, -d:]
    return (datos.sum(axis=1) > d // 2) != bool(logico)


def main():
    trabajos = json.loads(Path("resultados/t13_trabajos.json").read_text())
    reales = {}
    for clave, archivo in trabajos.items():
        d, r, l = (int(x[1:]) for x in clave.split("_"))
        crudo = json.loads(Path(archivo).read_text(encoding="utf-8"))["crudo"]
        m = crudo_a_mediciones(crudo, d, r)
        det, obs = detecciones(d, r, l, m)
        reales[(d, r, l)] = (m, det, obs)

    base, filas = Ruido(), []
    for d in sorted({k[0] for k in reales}):
        claves = [k for k in reales if k[0] == d]
        objetivo = np.mean([reales[k][1].mean() for k in claves])
        # calibración: bisección en log(s) para igualar la tasa media de detección
        lo, hi = 0.05, 20.0
        for _ in range(14):
            s = (lo * hi) ** 0.5
            sim = np.mean([simular(*k, base.escalado(s), 1)[0].mean() for k in claves])
            lo, hi = (s, hi) if sim < objetivo else (lo, s)
        s = (lo * hi) ** 0.5
        print(f"d{d}: detección del chip {objetivo:.2%} → factor de ruido calibrado s = {s:.2f} "
              f"({base.escalado(s)})")
        for k in sorted(claves):
            m, det, obs = reales[k]
            n = len(obs)
            sdet, sobs, deco, sm = simular(*k, base.escalado(s), 7)
            f_real = int((deco.decode_batch(det)[:, 0] != obs).sum())
            f_sim = int((deco.decode_batch(sdet)[:, 0] != sobs).sum())
            may_real, may_sim = int(mayoria(m, d, k[2]).sum()), int(mayoria(sm, d, k[2]).sum())
            filas.append({"d": d, "rondas": k[1], "logico": k[2], "shots": n,
                          "det_real": float(det.mean()), "det_sim": float(sdet.mean()),
                          "corr_real": f_real / n, "corr_sim": f_sim / SHOTS_SIM,
                          "may_real": may_real / n, "may_sim": may_sim / SHOTS_SIM,
                          "corr_real_ic": ic(f_real, n)})
            f = filas[-1]
            print(f"  r={k[1]} |{k[2]}⟩: detección {f['det_real']:.2%}/{f['det_sim']:.2%} | "
                  f"corregido real {f['corr_real']:.2%} [{f['corr_real_ic'][0]:.2%}–{f['corr_real_ic'][1]:.2%}] "
                  f"sim {f['corr_sim']:.2%} | mayoría real {f['may_real']:.2%} sim {f['may_sim']:.2%}")

    with open("resultados/t13_repeticion.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[k for k in filas[0] if k != "corr_real_ic"], extrasaction="ignore")
        w.writeheader(); w.writerows(filas)

    # Gráfico: error lógico corregido vs rondas (promedio de |0⟩ y |1⟩), chip vs simulador
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for d, color in ((3, "tab:blue"), (5, "tab:orange")):
        g = defaultdict(list)
        for f in filas:
            if f["d"] == d:
                g[f["rondas"]].append(f)
        rs = sorted(g)
        real = [np.mean([f["corr_real"] for f in g[r]]) for r in rs]
        n = [sum(f["shots"] for f in g[r]) for r in rs]
        err = [1.96 * (p * (1 - p) / k) ** 0.5 for p, k in zip(real, n)]
        ax.errorbar(rs, real, yerr=err, fmt="o", color=color, capsize=3, label=f"Tuna-17 real, d={d}")
        ax.plot(rs, [np.mean([f["corr_sim"] for f in g[r]]) for r in rs], "--", color=color,
                label=f"simulador calibrado, d={d}")
    ax.set_xlabel("rondas de corrección")
    ax.set_ylabel("error lógico (corregido con PyMatching)")
    ax.set_title("Código de repetición en Tuna-17 (QuTech) vs nuestro simulador")
    ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig("resultados/t13_repeticion.png", dpi=130)
    print("Guardado resultados/t13_repeticion.png")


if __name__ == "__main__":
    main()
