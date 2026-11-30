"""T16, paso 1: ¿qué dicen los datos YA medidos sobre el origen del error de paridad que depende
del estado? (nota del 2026-11-30, sección 3).

Idea: en las corridas de 1 ronda, los datos se leen inmediatamente después de la paridad.
  - Si la ancilla marca 1 porque un dato vecino REALMENTE cambió antes de las CZ (mala
    preparación o relajación temprana), entonces "ancilla = 1" debe coincidir, shot a shot, con
    "paridad impar de los dos datos vecinos al final".
  - Si el error nace en la ancilla o en las CZ (fase, fuga), "ancilla = 1" es independiente de
    lo que se lee después en los datos.

Correr: .\\lab.ps1 -m experimentos.t16_existente
"""
import json
from pathlib import Path

import numpy as np

CRUDO = Path(__file__).resolve().parent.parent / "hallazgos/2026-11-30-tuna17-codigo-repeticion/datos/crudo"
CADENAS = {3: ([1, 2, 3], [4, 5]), 5: ([1, 2, 3, 9, 15], [4, 5, 6, 12])}


def cargar(d, r, l):
    n = r * (d - 1) + d
    raw = json.loads((CRUDO / f"rep_d{d}_r{r}_l{l}_w0.json").read_text())["raw_shots_last_char_is_b0"]
    m = np.array([[c == "1" for c in s.zfill(n)[::-1]] for s in raw], dtype=bool)
    return m[:, :r * (d - 1)].reshape(-1, r, d - 1), m[:, r * (d - 1):]


def main():
    for d in (3, 5):
        datos_q, anc_q = CADENAS[d]
        for l in (0, 1):
            anc, dat = cargar(d, 1, l)
            print(f"\n== d={d}, 1 ronda, datos preparados en |{l}⟩ ==")
            for k, a in enumerate(anc_q):
                m = anc[:, 0, k]
                izq, der = dat[:, k], dat[:, k + 1]
                impar = izq ^ der
                print(f" ancilla q{a} (entre q{datos_q[k]} y q{datos_q[k + 1]}): P(1) = {m.mean():.3f}")
                for nombre, sel in (("datos pares  ", ~impar), ("datos impares", impar)):
                    print(f"    {nombre}: n = {sel.sum():4d}   P(ancilla=1) = {m[sel].mean():.3f}")
                for (x, y) in ((0, 0), (0, 1), (1, 0), (1, 1)):
                    sel = (izq == x) & (der == y)
                    if sel.sum() >= 20:
                        print(f"    datos leídos ({x},{y}): n = {sel.sum():4d}   P(ancilla=1) = {m[sel].mean():.3f}")
                # correlación entre ancillas vecinas (comparten un dato): si el dato compartido
                # falla de verdad, ambas ancillas marcan a la vez
            for k in range(len(anc_q) - 1):
                x, y = anc[:, 0, k], anc[:, 0, k + 1]
                esperado = x.mean() * y.mean()
                print(f" q{anc_q[k]} y q{anc_q[k + 1]} marcan juntas: {np.mean(x & y):.3f} "
                      f"(si fueran independientes: {esperado:.3f})")


if __name__ == "__main__":
    main()
