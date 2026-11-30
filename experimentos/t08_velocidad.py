"""T08: cuánto más rápido es el cálculo en paralelo (misma carga de trabajo, mismo criterio).

Carga: d = 7 y 9, seis valores de p, hasta 500 errores lógicos cada punto.
Uso:  .\\lab.ps1 -u -m experimentos.t08_velocidad
"""
import time

import numpy as np

from qlab.chip import Chip
from qlab.nivel3_qec import construir_circuito, medir_error_logico
from qlab.paralelo import medir_en_paralelo

PUNTOS = [(d, p) for d in (7, 9) for p in np.geomspace(0.003, 0.008, 6)]


def main():
    t = time.time()
    sec = {(d, p): medir_error_logico(Chip.uniforme(p), d, min_errores=500, max_shots=2_000_000)
           for d, p in PUNTOS}
    t_sec = time.time() - t
    t = time.time()
    par = medir_en_paralelo([(f"{d}|{p}", construir_circuito(Chip.uniforme(p), d), d) for d, p in PUNTOS],
                            max_errores=500)
    t_par = time.time() - t
    shots = sum(r.shots for r in sec.values())
    print(f"secuencial: {t_sec:.0f} s ({shots:,} shots) | paralelo: {t_par:.0f} s | {t_sec / t_par:.1f}× más rápido")


if __name__ == "__main__":
    main()
