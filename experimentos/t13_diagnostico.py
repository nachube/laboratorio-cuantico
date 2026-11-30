"""T13 diagnóstico: ¿cómo se comporta de verdad la ancilla de Tuna-17 después de medirla?

El circuito no reinicia las ancillas y el análisis supone que, tras medirla, la ancilla QUEDA en
el estado medido (medición "no destructiva"): m_t = m_{t-1} ⊕ P_t, con P_t la paridad de los
dos datos vecinos. Si en cambio la ancilla vuelve sola a |0⟩ después de cada medición, entonces
m_t = P_t directamente, y los detectores del análisis estarían mal definidos.

Prueba sin modelo, con los datos ya tomados: la paridad FINAL de cada par de datos vecinos
(medida directamente al final) se compara con lo que predice cada hipótesis a partir de las
últimas mediciones de la ancilla:
    H_arrastra (sin reset efectivo):  paridad = m_{R-1} ⊕ m_{R-2}
    H_reinicia (reset efectivo):      paridad = m_{R-1}
La hipótesis correcta acierta mucho más seguido. También se mira P(m_t = 1 | m_{t-1} = 1).

Uso:  .\\lab.ps1 -u -m experimentos.t13_diagnostico
"""
import json
from pathlib import Path

import numpy as np

from qlab.repeticion import crudo_a_mediciones


def main():
    trabajos = json.loads(Path("resultados/t13_trabajos.json").read_text())
    print("config        ancilla | acierto H_arrastra  H_reinicia | P(1|1)  P(1|0) | frac. de 1 en la ancilla | paridad final = 1")
    for clave, archivo in sorted(trabajos.items()):
        d, r, l = (int(x[1:]) for x in clave.split("_"))
        if r < 2:
            continue
        m = crudo_a_mediciones(json.loads(Path(archivo).read_text(encoding="utf-8"))["crudo"], d, r)
        na = d - 1
        anc = m[:, :r * na].reshape(-1, r, na)        # [shot, ronda, ancilla]
        datos = m[:, r * na:]                         # [shot, dato]
        for k in range(na):
            par = datos[:, k] ^ datos[:, k + 1]
            a = anc[:, :, k]
            h_arr = (par == (a[:, -1] ^ a[:, -2])).mean()
            h_rei = (par == a[:, -1]).mean()
            prev, sig = a[:, :-1].ravel(), a[:, 1:].ravel()
            p11 = sig[prev].mean() if prev.any() else float("nan")
            p10 = sig[~prev].mean()
            print(f"{clave:12s}  k={k}     |      {h_arr:6.1%}          {h_rei:6.1%}   | {p11:5.1%}  {p10:5.1%}  |"
                  f"        {a.mean():5.1%}            |      {par.mean():5.1%}")


if __name__ == "__main__":
    main()
