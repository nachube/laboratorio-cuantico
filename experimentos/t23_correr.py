"""T23: tres días después, ¿sigue ahí el efecto de q2 con q4 y q5? Y dos preguntas nuevas.

A) Persistencia (mismos circuitos que T19, para comparar número contra número):
     ancla_ctrl, ancla_cz, propias, propiasb — cada uno sin y con X final sobre q2.
B) ¿Qué parte de la barrera importa? Con q2 en |1⟩: H4 CZ(2,4) H4 [algo] H5 CZ(2,5) H5, donde [algo] es:
     b24     barrier q[2,4]  → q4 termina su chequeo antes de la segunda CZ de q2 (q5 queda libre)
     b25     barrier q[2,5]  → q5 no empieza su chequeo hasta que termine la primera CZ de q2
     w1/w3/w10  wait de 20 / 60 / 200 ns sobre q2, SIN barrera (sólo separa en el tiempo las dos CZ)
   (sin barrera = `propias_sinx`; barrera sobre los cinco qubits = `propiasb_sinx`)
C) Código de repetición de distancia 5 (datos q1,q2,q3,q9,q15; ancillas q4,q5,q6,q12; sin reset),
   con y sin una barrera entre el chequeo de q4 y el de q5 en cada ronda.

Bits: 5 bits → b[0],b[1] = q4,q5; b[2..4] = q1,q2,q3.  d5 → bit 4t+k = ancilla k en la ronda t; datos al final.
Correr: .\\lab.ps1 -m experimentos.t23_correr              (emulador: valida sintaxis)
        .\\lab.ps1 -m experimentos.t23_correr --hardware   (Tuna-17; reanudable)
"""
import json
import sys
from pathlib import Path

from experimentos.t19_correr import B, RONDA, circuito, una_cz
from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t23", RAIZ / "resultados" / "t23"
DATOS5, ANC5 = [1, 2, 3, 9, 15], [4, 5, 6, 12]


def repeticion5(rondas: int, logico: int, barrera: bool) -> str:
    lin = ["version 3.0", "qubit[17] q", f"bit[{rondas * 4 + 5}] b"] + ([f"X q[{q}]" for q in DATOS5] if logico else [])
    for t in range(rondas):
        for k, a in enumerate(ANC5):
            lin += [f"H q[{a}]", f"CZ q[{DATOS5[k]}], q[{a}]", f"CZ q[{DATOS5[k + 1]}], q[{a}]", f"H q[{a}]"]
            if barrera and a == 4:
                lin += [B]  # sólo entre el chequeo de q4 y el de q5, los dos que comparten q2
        lin += [f"b[{t * 4 + k}] = measure q[{a}]" for k, a in enumerate(ANC5)]
    lin += [f"b[{rondas * 4 + i}] = measure q[{q}]" for i, q in enumerate(DATOS5)]
    return "\n".join(lin) + "\n"


def plan() -> dict[str, tuple[str, int]]:
    p = {}
    for nombre, x in (("sinx", None), ("x", "X")):
        p[f"ancla_ctrl_{nombre}"] = (circuito([2], ["wait(9) q[2]"], x), 4096)
        p[f"ancla_cz_{nombre}"] = (circuito([2], RONDA, x), 4096)
        p[f"propias_{nombre}"] = (circuito([2], una_cz(2, 4) + una_cz(2, 5), x), 4096)
        p[f"propiasb_{nombre}"] = (circuito([2], una_cz(2, 4) + [B] + una_cz(2, 5), x), 4096)
    for nombre, medio in (("b24", ["barrier q[2, 4]"]), ("b25", ["barrier q[2, 5]"]), ("w1", ["wait(1) q[2]"]),
                          ("w3", ["wait(3) q[2]"]), ("w10", ["wait(10) q[2]"])):
        p[f"medio_{nombre}"] = (circuito([2], una_cz(2, 4) + medio + una_cz(2, 5), None), 4096)
    for r, l in ((1, 1), (4, 1), (8, 1), (4, 0)):
        p[f"rep5_plano_r{r}_l{l}"] = (repeticion5(r, l, False), 4096)
        p[f"rep5_barrera_r{r}_l{l}"] = (repeticion5(r, l, True), 4096)
    return p


def main():
    hardware = "tuna-17" if "--hardware" in sys.argv else None
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    trabajos = plan()
    if not hardware:
        trabajos = {k: trabajos[k] for k in ("medio_b24", "medio_w3", "rep5_barrera_r1_l1")}
    for nombre, (texto, shots) in trabajos.items():
        archivo = CIRC / f"{nombre}.cq"
        archivo.write_text(texto, encoding="utf-8")
        destino = RES / f"{nombre}.json"
        if hardware and destino.exists():
            continue
        r = correr(archivo, hardware, shots if hardware else 64, agente="claude", crudo=True,
                   max_minutos=120, nota="(T23 persistencia, barrera parcial, d5)")
        print(nombre, "→", dict(sorted(r["resultados"].items(), key=lambda kv: -kv[1])[:3]), flush=True)
        if hardware:
            destino.write_text(json.dumps({"job": r["job"], "shots": shots,
                                           "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    main()
