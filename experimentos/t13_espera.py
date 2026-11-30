"""T13 prueba de hipótesis: ¿las mediciones intermedias de Tuna-17 necesitan un tiempo de espera?

Hallazgo de t13_calibracion.py: al medir una ancilla varias veces SEGUIDAS, todas las lecturas
menos la última salen mal (q4, q5, q6 leen "1" el ~40 % de las veces estando en |0⟩; la última
lectura, que no tiene nada después, sale bien). Hipótesis: después de un pulso de lectura el
resonador tarda en vaciarse, y lo que se haga enseguida sobre ese qubit (otra lectura o una
compuerta) sale corrompido. Si es así, una espera después de cada medición lo arregla.

Trabajos (resumibles), con espera W ∈ {50, 250} ciclos de 20 ns (1 µs y 5 µs):
  - calibración A (ancillas en 1) y C (todo en 0) con espera entre las 4 lecturas;
  - código de repetición d=3, 4 rondas, |0⟩ y |1⟩, con espera tras cada medición intermedia.
Comparación contra W = 0 (ya medido).

Uso:  .\\lab.ps1 -u -m experimentos.t13_espera
"""
import json
from pathlib import Path

import numpy as np

from herramientas.qi_run import correr
from qlab.repeticion import circuito_cq, crudo_a_mediciones

ANC, DATOS = [4, 5, 6, 12], [1, 2, 3, 9, 15]
ESPERAS = (50, 250)
INDICE = Path("resultados/t13_espera.json")


def calibracion_cq(anc1: int, espera: int) -> str:
    lin = ["version 3.0", "qubit[17] q", "bit[21] b"]
    lin += [f"X q[{q}]" for q in (ANC if anc1 else [])]
    for t in range(4):
        lin += [f"b[{t * 4 + k}] = measure q[{a}]" for k, a in enumerate(ANC)]
        if t < 3:
            lin += [f"wait({espera}) q[{a}]" for a in ANC]
    lin += [f"b[{16 + i}] = measure q[{q}]" for i, q in enumerate(DATOS)]
    return "\n".join(lin) + "\n"


def leer(archivo: str, n: int) -> np.ndarray:
    crudo = json.loads(Path(archivo).read_text(encoding="utf-8"))["crudo"]
    return np.array([[c == "1" for c in s.zfill(n)[::-1]] for s in crudo], dtype=bool)


def main():
    hecho = json.loads(INDICE.read_text()) if INDICE.exists() else {}
    plan = {}
    for w in ESPERAS:
        plan[f"calA_w{w}"] = (calibracion_cq(1, w), 2048)
        plan[f"calC_w{w}"] = (calibracion_cq(0, w), 2048)
        plan[f"rep_d3_r4_l0_w{w}"] = (circuito_cq(3, 4, 0, w), 4096)
        plan[f"rep_d3_r4_l1_w{w}"] = (circuito_cq(3, 4, 1, w), 4096)
    for clave, (texto, shots) in plan.items():
        if clave in hecho:
            continue
        archivo = Path(f"circuitos/t13/{clave}.cq")
        archivo.write_text(texto, encoding="utf-8")
        res = correr(archivo, "tuna-17", shots, "claude", crudo=True, max_minutos=60,
                     nota="(T13 prueba de espera tras medir)")
        hecho[clave] = f"resultados/qi_{res['job']}_tuna-17.json"
        INDICE.write_text(json.dumps(hecho, indent=1))
        print(f"  {clave}: listo")

    cal0 = json.loads(Path("resultados/t13_calibracion.json").read_text())
    rep0 = json.loads(Path("resultados/t13_trabajos.json").read_text())
    print("\nLECTURAS REPETIDAS — fracción de '1' en las rondas 1..4, por ancilla (q4 q5 q6 q12)")
    for w, a, c in [(0, cal0["A"], cal0["C"])] + [(w, hecho[f"calA_w{w}"], hecho[f"calC_w{w}"]) for w in ESPERAS]:
        for nombre, arch in (("preparadas en 1", a), ("preparadas en 0", c)):
            anc = leer(arch, 21)[:, :16].reshape(-1, 4, 4).mean(axis=0)
            print(f"  espera {w * 20 / 1000:4.1f} µs, {nombre}: " +
                  " | ".join(" ".join(f"{anc[t, k]:4.0%}" for t in range(4)) for k in range(4)))

    print("\nCÓDIGO DE REPETICIÓN d=3, 4 rondas — error por voto de mayoría y fiabilidad de la ancilla")
    for w in (0,) + ESPERAS:
        for l in (0, 1):
            arch = rep0[f"d3_r4_l{l}"] if w == 0 else hecho[f"rep_d3_r4_l{l}_w{w}"]
            m = crudo_a_mediciones(json.loads(Path(arch).read_text(encoding="utf-8"))["crudo"], 3, 4)
            anc, dat = m[:, :8].reshape(-1, 4, 2), m[:, 8:]
            falla = ((dat.sum(axis=1) > 1) != bool(l)).mean()
            fiab = np.mean([((dat[:, k] ^ dat[:, k + 1]) == (anc[:, -1, k] ^ anc[:, -2, k])).mean() for k in range(2)])
            print(f"  espera {w * 20 / 1000:4.1f} µs |{l}⟩: error mayoría {falla:6.2%} | la ancilla acierta la paridad final "
                  f"{fiab:5.1%} | '1' en ancillas {anc.mean():5.1%} | datos leídos en 1: {dat.mean():5.1%}")


if __name__ == "__main__":
    main()
