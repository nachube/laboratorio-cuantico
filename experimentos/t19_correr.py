"""T19: experimentos pedidos por la revisión de Codex a la nota de q2 (bitácora claude 2026-11-30).

Pregunta: tras una ronda de paridad con q2 en |1⟩, S = P(q2=1 | sin X final) + P(q2=1 | con X final) − 1
sube ~0,15. ¿Es fuga de q2, o un sesgo de LECTURA de q2 causado por el circuito?

  ancla_*      repite la prueba original y su control en esta sesión (deriva del chip).
  s0_*         q2 en |0⟩ y vecinos en |1⟩ (prep 101): las ancillas terminan en 1 igual que en la
               prueba original, pero q2 NUNCA está excitado durante las CZ. Si el sesgo de lectura
               viene de la historia del circuito o del estado final de las ancillas, S sube igual;
               si S queda como en el control, el efecto exige q2 excitado durante las CZ.
  cz4_*, cz5_* una sola CZ de q2 (con q4 o con q5): ¿cuál de las dos produce el efecto?
  q1_*         la misma prueba sobre un qubit "sano": q1 en |1⟩, una CZ con q4. Control del método.
  y90_*        Y90 final en vez de X, con ronda y sin ronda: contraste de la respuesta de q2.

Bits: b[0], b[1] = q4, q5;  b[2..4] = q1, q2, q3.
Correr: .\\lab.ps1 -m experimentos.t19_correr              (emulador: valida sintaxis)
        .\\lab.ps1 -m experimentos.t19_correr --hardware   (Tuna-17; reanudable)
"""
import json
import sys
from pathlib import Path

from herramientas.qi_run import correr

RAIZ = Path(__file__).resolve().parent.parent
CIRC, RES = RAIZ / "circuitos" / "t19", RAIZ / "resultados" / "t19"
B = "barrier q[1, 2, 3, 4, 5]"
MEDIR = [f"b[{i}] = measure q[{q}]" for i, q in enumerate((4, 5, 1, 2, 3))]
RONDA = ["H q[4]", "CZ q[1], q[4]", "CZ q[2], q[4]", "H q[4]", "H q[5]", "CZ q[2], q[5]", "CZ q[3], q[5]", "H q[5]"]


def circuito(prep: list[int], cuerpo: list[str], final: str | None, sobre: int = 2) -> str:
    lin = ["version 3.0", "qubit[17] q", "bit[5] b"] + [f"X q[{q}]" for q in prep] + [B] + cuerpo + [B]
    if final:
        lin += [f"{final} q[{sobre}]", B]
    return "\n".join(lin + MEDIR) + "\n"


def una_cz(dato: int, anc: int) -> list[str]:
    return [f"H q[{anc}]", f"CZ q[{dato}], q[{anc}]", f"H q[{anc}]"]


def repeticion(rondas: int, logico: int, barrera: bool) -> str:
    """Código de repetición d=3 (datos q1,q2,q3; ancillas q4,q5; sin reset), con o sin una barrera
    entre los dos chequeos de paridad de cada ronda. Bits: 2t+k = ancilla k en la ronda t; datos al final."""
    lin = ["version 3.0", "qubit[17] q", f"bit[{rondas * 2 + 3}] b"] + ([f"X q[{q}]" for q in (1, 2, 3)] if logico else [])
    for t in range(rondas):
        lin += RONDA[:4] + ([B] if barrera else []) + RONDA[4:]
        lin += [f"b[{t * 2}] = measure q[4]", f"b[{t * 2 + 1}] = measure q[5]"]
    lin += [f"b[{rondas * 2 + i}] = measure q[{q}]" for i, q in enumerate((1, 2, 3))]
    return "\n".join(lin) + "\n"


def plan() -> dict[str, str]:
    p = {}
    for nombre, x in (("sinx", None), ("x", "X")):  # intercalado: cada par sin X / con X queda contiguo
        p[f"ancla_cz_{nombre}"] = circuito([2], RONDA, x)
        p[f"ancla_ctrl_{nombre}"] = circuito([2], ["wait(9) q[2]"], x)
        p[f"s0_{nombre}"] = circuito([1, 3], RONDA, x)
        p[f"cz4_{nombre}"] = circuito([2], una_cz(2, 4), x)
        p[f"cz5_{nombre}"] = circuito([2], una_cz(2, 5), x)
        p[f"q1_{nombre}"] = circuito([1], una_cz(1, 4), x, sobre=1)
    # Segunda tanda (tras ver que ninguna CZ de q2 sola reproduce el efecto): ¿q2 sufre como
    # ESPECTADOR de las CZ de sus vecinos (q1-q4, q3-q5), o por encadenar sus dos CZ propias?
    for nombre, x in (("sinx", None), ("x", "X")):
        p[f"ancla2_cz_{nombre}"] = circuito([2], RONDA, x)                    # anclas de ESTA tanda
        p[f"ancla2_ctrl_{nombre}"] = circuito([2], ["wait(9) q[2]"], x)       # (dos horas después)
        p[f"esp4_{nombre}"] = circuito([2], una_cz(1, 4), x)                  # sólo CZ(q1,q4); q2 mira
        p[f"esp5_{nombre}"] = circuito([2], una_cz(3, 5), x)                  # sólo CZ(q3,q5); q2 mira
        p[f"propias_{nombre}"] = circuito([2], una_cz(2, 4) + una_cz(2, 5), x)  # las dos CZ de q2, sin vecinos
    # Tercera tanda: el efecto exige las DOS CZ de q2 seguidas. ¿Depende de que una ancilla siga
    # en superposición (sin su H final) mientras q2 hace la otra CZ? Una barrera entre los dos
    # chequeos obliga a terminar el primero antes de empezar el segundo.
    for nombre, x in (("sinx", None), ("x", "X")):
        p[f"propiasb_{nombre}"] = circuito([2], una_cz(2, 4) + [B] + una_cz(2, 5), x)
        p[f"rondab_{nombre}"] = circuito([2], RONDA[:4] + [B] + RONDA[4:], x)
    # Cuarta tanda: la barrera quita el efecto. ¿Mejora el código de repetición? (intercalado)
    for r, l in ((1, 1), (4, 1), (8, 1), (4, 0)):
        p[f"rep_plano_r{r}_l{l}"] = repeticion(r, l, False)
        p[f"rep_barrera_r{r}_l{l}"] = repeticion(r, l, True)
    p["y90_cz"] = circuito([2], RONDA, "Y90")
    p["y90_ctrl"] = circuito([2], ["wait(9) q[2]"], "Y90")
    return p


def main():
    hardware = "tuna-17" if "--hardware" in sys.argv else None
    CIRC.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    trabajos = plan()
    if not hardware:
        trabajos = {k: trabajos[k] for k in ("cz4_x", "y90_cz")}
    for nombre, texto in trabajos.items():
        archivo = CIRC / f"{nombre}.cq"
        archivo.write_text(texto, encoding="utf-8")
        destino = RES / f"{nombre}.json"
        if hardware and destino.exists():
            continue
        r = correr(archivo, hardware, 4096 if hardware else 64, agente="claude", crudo=True,
                   max_minutos=120, nota="(T19 fuga o lectura)")
        print(nombre, "→", dict(sorted(r["resultados"].items(), key=lambda kv: -kv[1])[:3]), flush=True)
        if hardware:
            destino.write_text(json.dumps({"job": r["job"], "shots": 4096,
                                           "raw_shots_last_char_is_b0": r["crudo"]}), encoding="utf-8")


if __name__ == "__main__":
    main()
