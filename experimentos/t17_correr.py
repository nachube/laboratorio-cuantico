"""T17 (parte de hardware): dos pruebas en Tuna-17 que dejó abiertas T16.

A) ¿Es q2? Código de repetición d=3 en dos cadenas que comparten TODO salvo el dato del medio:
     original: datos q1, q2, q3 — ancillas q4, q5
     control : datos q1, q8, q3 — ancillas q4, q5   (topología: 1-4, 4-8, 8-5, 5-3)
   Mismos circuitos (sin reset, como en la nota), corridos intercalados en la misma sesión.

B) ¿Fuga a |2⟩ o pulso de flujo distorsionado? Prueba de fuga de T16 (q2 en |1⟩, ronda de paridad,
   X final sobre q2) con una ESPERA antes del X final: 0, 1 µs y 5 µs. Una distorsión de flujo
   se apaga en ≲ 1 µs (el X vuelve a funcionar); una fuga a |2⟩ dura ~T1/2 (≈ 10–15 µs).
   S = P(q2=1 | sin X) + P(q2=1 | con X) − 1 se compara con el control sin CZ.

Bits: repetición como en qlab/repeticion.py; fuga: b[0], b[1] = q4, q5; b[2..4] = q1, q2, q3.
Correr: .\\lab.ps1 -m experimentos.t17_correr              (emulador: valida sintaxis)
        .\\lab.ps1 -m experimentos.t17_correr --hardware   (Tuna-17; reanudable)
"""
import json
import sys
from pathlib import Path

from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t17", RAIZ / "resultados" / "t17"
CADENAS = {"orig": ([1, 2, 3], [4, 5]), "ctrl": ([1, 8, 3], [4, 5])}
TODOS = "q[1, 2, 3, 4, 5]"


def repeticion(cadena: str, rondas: int, logico: int) -> str:
    datos, anc = CADENAS[cadena]
    lin = ["version 3.0", "qubit[17] q", f"bit[{rondas * 2 + 3}] b"]
    lin += [f"X q[{q}]" for q in datos] if logico else []
    for t in range(rondas):
        for k, a in enumerate(anc):
            lin += [f"H q[{a}]", f"CZ q[{datos[k]}], q[{a}]", f"CZ q[{datos[k + 1]}], q[{a}]", f"H q[{a}]"]
        lin += [f"b[{t * 2 + k}] = measure q[{a}]" for k, a in enumerate(anc)]
    lin += [f"b[{rondas * 2 + i}] = measure q[{q}]" for i, q in enumerate(datos)]
    return "\n".join(lin) + "\n"


def fuga(con_cz: bool, x_final: bool, espera: int) -> str:
    lin = ["version 3.0", "qubit[17] q", "bit[5] b", "X q[2]", f"barrier {TODOS}"]
    if con_cz:
        for k, a in enumerate((4, 5)):
            d = ([1, 2, 3])
            lin += [f"H q[{a}]", f"CZ q[{d[k]}], q[{a}]", f"CZ q[{d[k + 1]}], q[{a}]", f"H q[{a}]"]
    else:
        lin += ["wait(9) q[2]"]
    lin += [f"barrier {TODOS}"]
    if espera:
        lin += [f"wait({espera}) q[2]"]
    if x_final:
        lin += ["X q[2]"]
    lin += [f"barrier {TODOS}"] + [f"b[{i}] = measure q[{q}]" for i, q in enumerate((4, 5, 1, 2, 3))]
    return "\n".join(lin) + "\n"


def plan() -> dict[str, tuple[str, int]]:
    p = {}
    for r, l in ((1, 1), (4, 1), (8, 1), (4, 0)):  # intercalado: original y control seguidos
        for c in ("orig", "ctrl"):
            p[f"rep_{c}_r{r}_l{l}"] = (repeticion(c, r, l), 4096)
    for w in (0, 50, 250):
        for x in (False, True):
            p[f"fuga_cz_w{w}_{'x' if x else 'sinx'}"] = (fuga(True, x, w), 4096)
    for w in (0, 250):
        for x in (False, True):
            p[f"fuga_ctrl_w{w}_{'x' if x else 'sinx'}"] = (fuga(False, x, w), 4096)
    return p


def main():
    hardware = "tuna-17" if "--hardware" in sys.argv else None
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    trabajos = plan()
    if not hardware:
        trabajos = {k: trabajos[k] for k in ("rep_ctrl_r1_l1", "fuga_cz_w50_x")}
    for nombre, (texto, shots) in trabajos.items():
        archivo = CIRC / f"{nombre}.cq"
        archivo.write_text(texto, encoding="utf-8")
        destino = RES / f"{nombre}.json"
        if hardware and destino.exists():
            continue
        r = correr(archivo, hardware, shots if hardware else 64, agente="claude", crudo=True,
                   max_minutos=120, nota="(T17 ¿es q2? / ¿fuga o flujo?)")
        print(nombre, "→", dict(sorted(r["resultados"].items(), key=lambda kv: -kv[1])[:3]), flush=True)
        if hardware:
            destino.write_text(json.dumps({"job": r["job"], "shots": shots,
                                           "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    main()
