"""T25: en d5 de UNA ronda, ¿q5 y q6 leen mal porque otros qubits se miden mientras sus chequeos siguen?

Observación de T23/T24: la primera ronda es el mismo circuito en los trabajos de 1 y de 8 rondas,
pero q5 y q6 leen 1 en 39 % / 33 % con 1 ronda y 29 % / 21 % con 8. La diferencia: con 1 ronda los
datos se miden enseguida, y si el compilador agenda cada medición lo antes posible, q1 se mide
mientras q4, q5 y q6 todavía están en superposición. Prueba: una barrera sobre los 9 qubits justo
antes de TODAS las mediciones (variante "..._bmed"), para que ninguna medición empiece antes de que
terminen los cuatro chequeos.

Variantes (1 ronda): plano, w2 (wait(1) q[2] tras el chequeo de q4), cada una sin y con barrera
antes de medir; lógico 1 en las cuatro y lógico 0 en plano y plano_bmed.
Segunda tanda ("..._sep"): las ancillas se miden primero y los datos después de otra barrera, para
ver si lo que cambia entre 1 y 8 rondas es leer los 9 qubits a la vez (en las rondas intermedias
sólo se leen las 4 ancillas).
Correr: .\\lab.ps1 -m experimentos.t25_correr --hardware   (Tuna-17; reanudable)
"""
import json
import sys
from pathlib import Path

from experimentos.t24_correr import B9, repeticion5
from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t25", RAIZ / "resultados" / "t25"


def con_barrera_antes_de_medir(texto: str) -> str:
    lin = texto.splitlines()
    i = next(k for k, l in enumerate(lin) if l.startswith("b["))  # 1 ronda: todas las mediciones van al final
    return "\n".join(lin[:i] + [B9] + lin[i:]) + "\n"


def ancillas_y_despues_datos(texto: str) -> str:
    lin = con_barrera_antes_de_medir(texto).splitlines()
    i = next(k for k, l in enumerate(lin) if l.startswith("b[4]"))  # primer dato
    return "\n".join(lin[:i] + [B9] + lin[i:]) + "\n"


def plan() -> dict[str, tuple[str, int]]:
    p = {}
    for v, l in (("plano", 1), ("w2", 1), ("plano", 0)):
        base = repeticion5(1, l, v)
        p[f"rep5_{v}_l{l}"] = (base, 4096)
        p[f"rep5_{v}_bmed_l{l}"] = (con_barrera_antes_de_medir(base), 4096)
    for l in (1, 0):  # segunda tanda, con su propio control al lado
        p[f"rep5_plano2_l{l}"] = (repeticion5(1, l, "plano"), 4096)
        p[f"rep5_plano_sep_l{l}"] = (ancillas_y_despues_datos(repeticion5(1, l, "plano")), 4096)
    return p


def main():
    if "--hardware" not in sys.argv:
        sys.exit("T25 sólo corre con --hardware (el emulador rechaza los circuitos de d5).")
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    for nombre, (texto, shots) in plan().items():
        archivo = CIRC / f"{nombre}.cq"
        archivo.write_text(texto, encoding="utf-8")
        destino = RES / f"{nombre}.json"
        if destino.exists():
            continue
        r = correr(archivo, "tuna-17", shots, agente="claude", crudo=True, max_minutos=120,
                   nota="(T25 d5: barrera antes de medir)")
        m = [[c == "1" for c in s.zfill(9)[::-1]] for s in r["crudo"]]
        medias = [round(sum(col) / len(m), 3) for col in zip(*m)]  # q4 q5 q6 q12 | q1 q2 q3 q9 q15
        print(nombre, "→ P(1):", medias, flush=True)
        destino.write_text(json.dumps({"job": r["job"], "shots": shots,
                                       "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    main()
