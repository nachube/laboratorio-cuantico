"""T24: en distancia 5, ¿separar las CZ consecutivas de cada dato baja también q5 y q6?

T23 mostró que la barrera entre los chequeos de q4 y q5 sólo corrige q4; q5 y q6 siguen altos.
Mismo código que T23 (datos q1,q2,q3,q9,q15; ancillas q4,q5,q6,q12; sin reset), cuatro variantes
de lo que va DESPUÉS de cada chequeo, corridas intercaladas en la misma sesión:
  plano    nada (control de la sesión)
  w2       wait(1) q[2] tras el chequeo de q4          (20 ns entre las dos CZ de q2, sin barrera)
  wtodos   wait(1) sobre el dato compartido tras cada chequeo: q2, q3, q9
  btodos   barrier sobre los 9 qubits tras cada chequeo (los cuatro chequeos en serie)

Bits: bit 4t+k = ancilla k en la ronda t; los 5 datos al final.  No se valida en el emulador
(rechaza los circuitos de d5, también el plano de T23, sin dar registro).
Correr: .\\lab.ps1 -m experimentos.t24_correr --hardware   (Tuna-17; reanudable)
"""
import json
import sys
from pathlib import Path

from experimentos.t23_correr import ANC5, DATOS5
from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t24", RAIZ / "resultados" / "t24"
B9 = "barrier q[1, 2, 3, 4, 5, 6, 9, 12, 15]"
VARIANTES = ("plano", "w2", "wtodos", "btodos")


def repeticion5(rondas: int, logico: int, variante: str) -> str:
    lin = ["version 3.0", "qubit[17] q", f"bit[{rondas * 4 + 5}] b"] + ([f"X q[{q}]" for q in DATOS5] if logico else [])
    for t in range(rondas):
        for k, a in enumerate(ANC5):
            lin += [f"H q[{a}]", f"CZ q[{DATOS5[k]}], q[{a}]", f"CZ q[{DATOS5[k + 1]}], q[{a}]", f"H q[{a}]"]
            compartido = DATOS5[k + 1]  # el dato que usa también el chequeo siguiente
            if variante == "btodos":
                lin += [B9]
            elif (variante == "w2" and a == 4) or (variante == "wtodos" and k < 3):
                lin += [f"wait(1) q[{compartido}]"]
        lin += [f"b[{t * 4 + k}] = measure q[{a}]" for k, a in enumerate(ANC5)]
    lin += [f"b[{rondas * 4 + i}] = measure q[{q}]" for i, q in enumerate(DATOS5)]
    return "\n".join(lin) + "\n"


def plan() -> dict[str, tuple[str, int]]:
    p = {}
    for r in (1, 8):  # intercalado: las cuatro variantes seguidas para cada número de rondas
        for v in VARIANTES:
            p[f"rep5_{v}_r{r}_l1"] = (repeticion5(r, 1, v), 4096)
    for v in ("wtodos", "btodos"):
        p[f"rep5_{v}_r4_l1"] = (repeticion5(4, 1, v), 4096)
    return p


def main():
    if "--hardware" not in sys.argv:
        sys.exit("T24 sólo corre con --hardware (ver docstring).")
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    for nombre, (texto, shots) in plan().items():
        archivo = CIRC / f"{nombre}.cq"
        archivo.write_text(texto, encoding="utf-8")
        destino = RES / f"{nombre}.json"
        if destino.exists():
            continue
        r = correr(archivo, "tuna-17", shots, agente="claude", crudo=True, max_minutos=120,
                   nota="(T24 d5: separar las CZ de cada dato)")
        print(nombre, "→", dict(sorted(r["resultados"].items(), key=lambda kv: -kv[1])[:3]), flush=True)
        destino.write_text(json.dumps({"job": r["job"], "shots": shots,
                                       "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    main()
