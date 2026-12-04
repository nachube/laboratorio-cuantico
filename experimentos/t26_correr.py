"""T26: réplicas de lo que la nota del 2026-12-04 dejó con un solo trabajo por configuración.

A) S para la espera (la nota sólo midió S con la barrera de cinco qubits). q2 en |1⟩, sin y con X final:
     ancla_ctrl   control sin CZ
     propias      CZ(2,4) y CZ(2,5) seguidas
     propiasw     lo mismo con `wait(1) q[2]` entre los dos chequeos
B) d5, lógico 1, `plano` contra `w2` (wait(1) q[2] tras el chequeo de q4), intercalados:
     8 rondas × 3 repeticiones y 4 rondas × 2 repeticiones (la nota no corrió w2 a 4 rondas).

Bits como en T23/T24.  Correr: .\\lab.ps1 -m experimentos.t26_correr --hardware   (Tuna-17; reanudable)
"""
import json
import sys
from pathlib import Path

from experimentos.t19_correr import circuito, una_cz
from experimentos.t24_correr import repeticion5
from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t26", RAIZ / "resultados" / "t26"


def plan() -> dict[str, tuple[str, int]]:
    p = {}
    for nombre, x in (("sinx", None), ("x", "X")):
        p[f"ancla_ctrl_{nombre}"] = (circuito([2], ["wait(9) q[2]"], x), 4096)
        p[f"propias_{nombre}"] = (circuito([2], una_cz(2, 4) + una_cz(2, 5), x), 4096)
        p[f"propiasw_{nombre}"] = (circuito([2], una_cz(2, 4) + ["wait(1) q[2]"] + una_cz(2, 5), x), 4096)
    for r, reps in ((8, 3), (4, 2)):
        for i in range(1, reps + 1):  # el orden plano/w2 se alterna en cada repetición
            for v in (("plano", "w2") if i % 2 else ("w2", "plano")):
                p[f"rep5_{v}_r{r}_l1_n{i}"] = (repeticion5(r, 1, v), 4096)
    return p


def main():
    if "--hardware" not in sys.argv:
        sys.exit("T26 sólo corre con --hardware (el emulador rechaza los circuitos de d5).")
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    for nombre, (texto, shots) in plan().items():
        archivo = CIRC / f"{nombre}.cq"
        archivo.write_text(texto, encoding="utf-8")
        destino = RES / f"{nombre}.json"
        if destino.exists():
            continue
        r = correr(archivo, "tuna-17", shots, agente="claude", crudo=True, max_minutos=120,
                   nota="(T26 réplicas de la nota del 4-dic)")
        print(nombre, "→", dict(sorted(r["resultados"].items(), key=lambda kv: -kv[1])[:2]), flush=True)
        destino.write_text(json.dumps({"job": r["job"], "shots": shots,
                                       "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    main()
