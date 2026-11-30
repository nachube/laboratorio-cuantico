"""T13 calibración: ¿qué les pasa a los qubits de Tuna-17 cuando se los mide varias veces seguidas?

El diagnóstico (t13_diagnostico.py) sugiere que una ancilla medida en |1⟩ aparece en |0⟩ en la
ronda siguiente el 25–50 % de las veces. Acá se mide eso directamente, sin compuertas de dos
qubits de por medio. Tres circuitos (2048 shots cada uno):
    A: ancillas en |1⟩, datos en |1⟩      B: ancillas en |0⟩, datos en |1⟩
    C: ancillas en |0⟩, datos en |0⟩
En los tres: 4 rondas seguidas de medición de las 4 ancillas (q4, q5, q6, q12) y al final se
miden los 5 datos (q1, q2, q3, q9, q15), que estuvieron esperando esas 4 rondas.
Resultados:
  - lectura: P(leer 1 | preparado 0) y P(leer 0 | preparado 1) por qubit;
  - persistencia de la ancilla: P(m_{t+1} = 1 | m_t = 1) y P(m_{t+1} = 1 | m_t = 0);
  - caída de los datos en |1⟩ esperando 4 rondas (sin compuertas CZ).

Uso:  .\\lab.ps1 -u -m experimentos.t13_calibracion
"""
import json
from pathlib import Path

import numpy as np

from herramientas.qi_run import correr

ANC, DATOS, RONDAS, SHOTS = [4, 5, 6, 12], [1, 2, 3, 9, 15], 4, 2048
INDICE = Path("resultados/t13_calibracion.json")
CASOS = {"A": (1, 1), "B": (0, 1), "C": (0, 0)}   # (ancillas, datos)


def circuito(anc1: int, dat1: int) -> str:
    lin = ["version 3.0", "qubit[17] q", f"bit[{RONDAS * 4 + 5}] b"]
    lin += [f"X q[{q}]" for q in (ANC if anc1 else []) + (DATOS if dat1 else [])]
    for t in range(RONDAS):
        lin += [f"b[{t * 4 + k}] = measure q[{a}]" for k, a in enumerate(ANC)]
    lin += [f"b[{RONDAS * 4 + i}] = measure q[{q}]" for i, q in enumerate(DATOS)]
    return "\n".join(lin) + "\n"


def main():
    hecho = json.loads(INDICE.read_text()) if INDICE.exists() else {}
    Path("circuitos/t13").mkdir(parents=True, exist_ok=True)
    for caso, (a1, d1) in CASOS.items():
        if caso in hecho:
            continue
        archivo = Path(f"circuitos/t13/calibracion_{caso}.cq")
        archivo.write_text(circuito(a1, d1), encoding="utf-8")
        res = correr(archivo, "tuna-17", SHOTS, "claude", crudo=True, max_minutos=60,
                     nota="(T13 calibración de medición repetida)")
        hecho[caso] = f"resultados/qi_{res['job']}_tuna-17.json"
        INDICE.write_text(json.dumps(hecho, indent=1))

    n = RONDAS * 4 + 5
    datos = {}
    for caso, archivo in hecho.items():
        crudo = json.loads(Path(archivo).read_text(encoding="utf-8"))["crudo"]
        m = np.array([[c == "1" for c in s.zfill(n)[::-1]] for s in crudo], dtype=bool)
        datos[caso] = (m[:, :RONDAS * 4].reshape(-1, RONDAS, 4), m[:, RONDAS * 4:])

    print("ANCILLAS (medidas 4 veces seguidas)")
    for k, q in enumerate(ANC):
        a1, a0 = datos["A"][0][:, :, k], datos["C"][0][:, :, k]
        print(f"  q{q}: preparada en 1 → lee 1 en rondas 1..4: " + " ".join(f"{a1[:, t].mean():.1%}" for t in range(RONDAS))
              + f" | P(1|1 antes) = {a1[:, 1:][a1[:, :-1]].mean():.1%} | P(1|0 antes) = {a1[:, 1:][~a1[:, :-1]].mean():.1%}"
              + f" || preparada en 0 → lee 1: " + " ".join(f"{a0[:, t].mean():.1%}" for t in range(RONDAS)))
    print("DATOS (medidos una vez, tras esperar las 4 rondas)")
    for i, q in enumerate(DATOS):
        print(f"  q{q}: preparado en 1 → lee 0: {1 - datos['A'][1][:, i].mean():.1%} (ancillas en 1), "
              f"{1 - datos['B'][1][:, i].mean():.1%} (ancillas en 0) | preparado en 0 → lee 1: {datos['C'][1][:, i].mean():.1%}")


if __name__ == "__main__":
    main()
