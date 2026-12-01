"""T22: mapa de Tuna-17 — ¿en qué qubits dos CZ seguidas necesitan una barrera?

Para cada qubit D con al menos dos vecinos y cada par de vecinos (A1, A2) se corren dos circuitos:
  plano:    X D | H A1, CZ(D,A1), H A1, H A2, CZ(D,A2), H A2 | medir
  barrera:  lo mismo con `barrier` entre el chequeo de A1 y el de A2
Con D en |1⟩ cada chequeo debería dar 1. Se mide cuánto falla cada ancilla con y sin barrera
(T19 mostró en q2 con q4 y q5: 19 % / 26 % sin barrera, 9 % / 16 % con barrera).
Son 50 ternas = 100 trabajos de 2048 shots. Reanudable: saltea lo ya hecho.

Bits: b[0] = A1, b[1] = A2, b[2] = D.
Correr: .\\lab.ps1 -m experimentos.t22_mapa              (emulador: valida la sintaxis)
        .\\lab.ps1 -m experimentos.t22_mapa --hardware   (Tuna-17)
"""
import json
import sys
from itertools import combinations
from pathlib import Path

from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t22", RAIZ / "resultados" / "t22"
# Acoples de Tuna-17 según `qi backends get 7` (2026-11-30)
ACOPLES = [(0, 1), (0, 2), (1, 4), (2, 4), (4, 7), (4, 8), (2, 5), (3, 5), (5, 8), (5, 9), (3, 6), (6, 9),
           (7, 10), (10, 13), (7, 11), (8, 11), (11, 13), (11, 14), (8, 12), (9, 12), (12, 14), (12, 15),
           (14, 16), (15, 16)]
SHOTS = 2048


def ternas() -> list[tuple[int, int, int]]:
    """(D, A1, A2) para todo qubit D y todo par de vecinos suyos, A1 < A2."""
    vecinos = {q: sorted({b for a, b in ACOPLES if a == q} | {a for a, b in ACOPLES if b == q}) for q in range(17)}
    return [(d, a1, a2) for d in range(17) for a1, a2 in combinations(vecinos[d], 2)]


def circuito(d: int, a1: int, a2: int, barrera: bool) -> str:
    b = f"barrier q[{d}, {a1}, {a2}]"
    lin = ["version 3.0", "qubit[17] q", "bit[3] b", f"X q[{d}]", b,
           f"H q[{a1}]", f"CZ q[{d}], q[{a1}]", f"H q[{a1}]"] + ([b] if barrera else []) + [
           f"H q[{a2}]", f"CZ q[{d}], q[{a2}]", f"H q[{a2}]", b,
           f"b[0] = measure q[{a1}]", f"b[1] = measure q[{a2}]", f"b[2] = measure q[{d}]"]
    return "\n".join(lin) + "\n"


def main():
    hardware = "tuna-17" if "--hardware" in sys.argv else None
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    lista = ternas() if hardware else [(2, 4, 5)]
    for d, a1, a2 in lista:
        for tipo in ("plano", "barrera"):  # los dos trabajos de una terna quedan contiguos en el tiempo
            nombre = f"d{d}_a{a1}_a{a2}_{tipo}"
            archivo = CIRC / f"{nombre}.cq"
            archivo.write_text(circuito(d, a1, a2, tipo == "barrera"), encoding="utf-8")
            destino = RES / f"{nombre}.json"
            if hardware and destino.exists():
                continue
            r = correr(archivo, hardware, SHOTS if hardware else 64, agente="claude", crudo=True,
                       max_minutos=120, nota="(T22 mapa de barreras)")
            print(nombre, "→", dict(sorted(r["resultados"].items(), key=lambda kv: -kv[1])[:3]), flush=True)
            if hardware:
                destino.write_text(json.dumps({"job": r["job"], "shots": SHOTS,
                                               "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    print(f"{len(ternas())} ternas")
    main()
