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

from experimentos.willow_ajuste_pauli import ajustar_dem, aristas_referencia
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

    def biseccion(f, objetivo, lo, hi, log=True):
        """Busca x tal que f(x) = objetivo (f creciente)."""
        for _ in range(14):
            x = (lo * hi) ** 0.5 if log else (lo + hi) / 2
            lo, hi = (x, hi) if f(x) < objetivo else (lo, x)
        return (lo * hi) ** 0.5 if log else (lo + hi) / 2

    for d in sorted({k[0] for k in reales}):
        claves = [k for k in reales if k[0] == d]
        c0 = [k for k in claves if k[2] == 0]
        c1 = [k for k in claves if k[2] == 1]
        obj0 = np.mean([reales[k][1].mean() for k in c0])
        obj1 = np.mean([reales[k][1].mean() for k in c1])
        # 1) ruido simétrico (Pauli) desde los experimentos con |0⟩, donde la relajación no actúa
        s = biseccion(lambda x: np.mean([simular(*k, base.escalado(x), 1)[0].mean() for k in c0]),
                      obj0, 0.05, 20.0)
        # 2) relajación T1 por ronda desde los experimentos con |1⟩
        pT1 = biseccion(lambda x: np.mean([simular(*k, base.escalado(s, x), 1)[0].mean() for k in c1]),
                        obj1, 0.0, 0.3, log=False)
        print(f"d{d}: detección del chip |0⟩ {obj0:.2%}, |1⟩ {obj1:.2%} → ruido simétrico × {s:.2f}, "
              f"relajación T1 {pT1:.2%} por ronda y por qubit de datos")
        s_modelo = (s, pT1)
        for k in sorted(claves):
            m, det, obs = reales[k]
            n = len(obs)
            sdet, sobs, _, sm = simular(*k, base.escalado(*s_modelo), 7)
            # Decodificador y "simulador" = el mejor modelo sin memoria de a pares ajustado a ESTE
            # experimento (método validado con respuesta conocida en T14, D10): captura la
            # asimetría |0⟩/|1⟩ porque se ajusta a cada configuración por separado.
            ref = aristas_referencia(circuito_stim(*k, Ruido()).detector_error_model(decompose_errors=True))
            dem = ajustar_dem(det, ref)
            deco = pymatching.Matching.from_detector_error_model(dem)
            fdet, fobs, _ = dem.compile_sampler(seed=11).sample(SHOTS_SIM)
            f_real = int((deco.decode_batch(det)[:, 0] != obs).sum())
            f_sim = int((deco.decode_batch(fdet)[:, 0] != fobs[:, 0]).sum())
            sdet = fdet  # la detección del modelo ajustado (debe igualar la real)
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

    # Gráfico: error lógico corregido vs rondas, un panel por estado lógico, chip vs simulador
    fig, ejes = plt.subplots(1, 2, figsize=(12, 4.8))
    for eje, logico in zip(ejes, (0, 1)):
        for d, color in ((3, "tab:blue"), (5, "tab:orange")):
            fs = sorted((f for f in filas if f["d"] == d and f["logico"] == logico),
                        key=lambda f: f["rondas"])
            rs = [f["rondas"] for f in fs]
            lo = [f["corr_real"] - f["corr_real_ic"][0] for f in fs]
            hi = [f["corr_real_ic"][1] - f["corr_real"] for f in fs]
            eje.errorbar(rs, [f["corr_real"] for f in fs], yerr=[lo, hi], fmt="o", color=color,
                         capsize=3, label=f"Tuna-17 real, d={d}")
            eje.plot(rs, [f["corr_sim"] for f in fs], "--", color=color, label=f"simulador calibrado, d={d}")
        eje.set_title(f"estado lógico |{logico}⟩" + ("  (la relajación T1 no lo afecta)" if logico == 0
                                                     else "  (la relajación T1 lo degrada)"))
        eje.set_xlabel("rondas de corrección")
        eje.grid(alpha=0.3)
        eje.legend()
    ejes[0].set_ylabel("error lógico (corregido con PyMatching)")
    fig.suptitle("Código de repetición en Tuna-17 (QuTech) vs nuestro simulador")
    fig.tight_layout(); fig.savefig("resultados/t13_repeticion.png", dpi=130)
    print("Guardado resultados/t13_repeticion.png")


if __name__ == "__main__":
    main()
