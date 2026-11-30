"""T16, paso 2: experimento en Tuna-17 para ubicar el error de paridad que depende del estado.

Dos familias de circuitos sobre la cadena q1 -q4- q2 -q5- q3 (datos q1,q2,q3; ancillas q4,q5):

  tabla_XYZ   "tabla de verdad" de la paridad: se preparan q1,q2,q3 en los 8 estados XYZ, se hace
              UNA ronda de paridad (H–CZ–CZ–H, igual que el código de repetición) y se mide todo.
              Dice qué dato vecino dispara el error y si los errores se suman (incoherente) o se
              combinan como amplitudes (fase coherente).
  ramsey_XYZ_wN  SIN compuertas CZ: H – espera(N·20 ns) – H en las ancillas, con los datos en XYZ.
              Si existe acople ZZ permanente, la ancilla gira según el estado del vecino y el
              resultado depende de XYZ y crece con la espera. Si no depende, el error está en la CZ.
  cal_anc1    ancillas preparadas en |1⟩ y medidas: línea de base de lectura de un 1.

Bits: b[0], b[1] = q4, q5;  b[2..4] = q1, q2, q3.

Correr: .\\lab.ps1 -m experimentos.t16_correr            (emulador: sólo valida la sintaxis)
        .\\lab.ps1 -m experimentos.t16_correr --hardware (Tuna-17; reanudable: saltea lo ya hecho)
"""
import json
import sys
from itertools import product
from pathlib import Path

from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t16", RAIZ / "resultados" / "t16"
DATOS, ANC = [1, 2, 3], [4, 5]
TODOS = "q[1, 2, 3, 4, 5]"
ESPERAS = (7, 50, 150)             # ciclos de 20 ns: 140 ns (ventana real de la paridad), 1 µs, 3 µs
PREPS_RAMSEY = ("000", "010", "101", "111")


def _cabecera(prep: str) -> list[str]:
    lin = ["version 3.0", "qubit[17] q", "bit[5] b"]
    lin += [f"X q[{q}]" for q, x in zip(DATOS, prep) if x == "1"]
    return lin + [f"barrier {TODOS}"]  # los datos quedan preparados ANTES de tocar las ancillas


def _medir() -> list[str]:
    return [f"barrier {TODOS}"] + [f"b[{i}] = measure q[{q}]" for i, q in enumerate(ANC + DATOS)]


def tabla(prep: str) -> str:
    lin = _cabecera(prep)
    for k, a in enumerate(ANC):
        lin += [f"H q[{a}]", f"CZ q[{DATOS[k]}], q[{a}]", f"CZ q[{DATOS[k + 1]}], q[{a}]", f"H q[{a}]"]
    return "\n".join(lin + _medir()) + "\n"


def ramsey(prep: str, espera: int) -> str:
    lin = _cabecera(prep) + [f"H q[{a}]" for a in ANC]
    lin += [f"wait({espera}) q[{a}]" for a in ANC] + [f"H q[{a}]" for a in ANC]
    return "\n".join(lin + _medir()) + "\n"


def cal_anc1() -> str:
    return "\n".join(["version 3.0", "qubit[17] q", "bit[5] b"] + [f"X q[{a}]" for a in ANC] + _medir()) + "\n"


def fuga(con_cz: bool) -> str:
    """Detector de fuga de q2 a |2⟩: q2 en |1⟩, ronda de paridad (o una espera igual de larga),
    y un segundo X sobre q2 antes de medir. Si q2 sigue en |1⟩, el X lo baja a |0⟩; si se fugó
    a |2⟩, el X no lo afecta y NO baja. Se compara con tabla_010 (lo mismo sin el segundo X)."""
    lin = _cabecera("010")
    if con_cz:
        for k, a in enumerate(ANC):
            lin += [f"H q[{a}]", f"CZ q[{DATOS[k]}], q[{a}]", f"CZ q[{DATOS[k + 1]}], q[{a}]", f"H q[{a}]"]
    else:
        lin += ["wait(9) q[2]"]  # 180 ns ≈ lo que dura la ronda de paridad
    lin += [f"barrier {TODOS}", "X q[2]"]
    return "\n".join(lin + _medir()) + "\n"


def plan() -> dict[str, tuple[str, int]]:
    """nombre → (circuito, shots). El orden intercala familias para repartir la deriva del chip."""
    p = {"cal_anc1": (cal_anc1(), 2048)}
    for prep in ("".join(x) for x in product("01", repeat=3)):
        p[f"tabla_{prep}"] = (tabla(prep), 4096)
    for w in ESPERAS:
        for prep in PREPS_RAMSEY:
            p[f"ramsey_{prep}_w{w}"] = (ramsey(prep, w), 2048)
    p["fuga_cz"] = (fuga(True), 4096)
    p["fuga_control"] = (fuga(False), 4096)
    p["tabla_010_bis"] = (tabla("010"), 4096)  # repetición contemporánea de tabla_010
    return p


def main():
    hardware = "tuna-17" if "--hardware" in sys.argv else None
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    trabajos = plan()
    if not hardware:  # emulador: una muestra de cada familia alcanza para validar la sintaxis
        trabajos = {k: trabajos[k] for k in ("cal_anc1", "tabla_110", "ramsey_010_w50")}
    for nombre, (texto, shots) in trabajos.items():
        archivo = CIRC / f"{nombre}.cq"
        archivo.write_text(texto, encoding="utf-8")
        destino = RES / f"{nombre}.json"
        if hardware and destino.exists():
            continue
        r = correr(archivo, hardware, shots if hardware else 64, agente="claude", crudo=True,
                   max_minutos=45, nota="(T16 origen del error de paridad)")
        print(nombre, "→", dict(sorted(r["resultados"].items(), key=lambda kv: -kv[1])[:4]), flush=True)
        if hardware:
            destino.write_text(json.dumps({"job": r["job"], "shots": shots,
                                           "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    main()
