"""Código de repetición (bit-flip) para Tuna-17: el mismo experimento en cQASM (chip real) y en
Stim (simulador), con la misma numeración de mediciones, para poder compararlos shot a shot.

Experimento de memoria: se preparan los qubits de datos en |0…0⟩ o |1…1⟩, se miden `rondas`
veces las paridades Z_i Z_j con qubits auxiliares (ancillas) y al final se miden los datos.
Cada ancilla junta la paridad con dos CNOT, que Tuna implementa como H · CZ · H.

SIN RESET de las ancillas: en Tuna-17 `reset` es una espera térmica de 200–500 µs y los datos
pierden su estado mientras tanto (medido: |1⟩ se lee como |0⟩ en ~60 % de los shots). Sin reset,
la ancilla arrastra lo medido: m_t = m_{t-1} ⊕ P_t (P_t = paridad de la ronda t), así que el
detector de la ronda t es m_t ⊕ m_{t-2} (con m_{-1} = m_{-2} = 0).

Cadenas de Tuna-17 usadas (dato – ancilla – dato …, todas conectadas en la topología):
  d=3: 1 –4– 2 –5– 3
  d=5: 1 –4– 2 –5– 3 –6– 9 –12– 15
"""
from dataclasses import dataclass

import numpy as np
import stim

CADENAS = {3: ([1, 2, 3], [4, 5]), 5: ([1, 2, 3, 9, 15], [4, 5, 6, 12])}


@dataclass(frozen=True)
class Ruido:
    """Modelo de ruido del simulador (probabilidades por operación)."""
    p1: float = 0.001      # tras cada compuerta de 1 qubit (despolarizante)
    p2: float = 0.01       # tras cada CZ (despolarizante de 2 qubits)
    pm: float = 0.02       # lectura invertida
    pr: float = 0.005      # reset que deja el estado equivocado
    pidle: float = 0.005   # datos esperando mientras se miden y reinician las ancillas (por ronda)
    # Relajación T1 (|1⟩ → |0⟩) de los datos por ronda. No es Pauli: sólo afecta a los qubits que
    # están en |1⟩. En este código los datos están siempre en |0…0⟩ o |1…1⟩, así que se modela
    # como X_ERROR sobre los datos únicamente en los experimentos con estado lógico |1⟩.
    pT1: float = 0.0

    def escalado(self, s: float, pT1: float | None = None) -> "Ruido":
        v = (min(x * s, 0.4) for x in (self.p1, self.p2, self.pm, self.pr, self.pidle))
        return Ruido(*v, pT1=self.pT1 if pT1 is None else pT1)


def n_bits(d: int, rondas: int) -> int:
    return rondas * (d - 1) + d


def circuito_cq(d: int, rondas: int, logico: int, espera: int = 0) -> str:
    """cQASM 3.0 para Tuna-17. Bits: ronda t, ancilla k → b[t·(d-1)+k]; datos al final.

    espera: ciclos de 20 ns que las ancillas esperan después de cada medición intermedia, para
    dejar que el resonador de lectura se vacíe antes de volver a operar sobre ellas.
    """
    datos, anc = CADENAS[d]
    lin = ["version 3.0", "qubit[17] q", f"bit[{n_bits(d, rondas)}] b"]
    if logico:
        lin += [f"X q[{q}]" for q in datos]
    for t in range(rondas):
        for k, a in enumerate(anc):
            lin += [f"H q[{a}]", f"CZ q[{datos[k]}], q[{a}]", f"CZ q[{datos[k + 1]}], q[{a}]",
                    f"H q[{a}]"]
        lin += [f"b[{t * (d - 1) + k}] = measure q[{a}]" for k, a in enumerate(anc)]
        if espera and t < rondas - 1:
            lin += [f"wait({espera}) q[{a}]" for a in anc]
    base = rondas * (d - 1)
    lin += [f"b[{base + i}] = measure q[{q}]" for i, q in enumerate(datos)]
    return "\n".join(lin) + "\n"


def circuito_stim(d: int, rondas: int, logico: int, r: Ruido | None = None) -> stim.Circuit:
    """El mismo experimento en Stim, con detectores y observable lógico (dato 0)."""
    datos, anc = CADENAS[d]
    c = stim.Circuit()
    ruido = r is not None
    if logico:
        c.append("X", datos)
        if ruido:
            c.append("DEPOLARIZE1", datos, r.p1)
    for t in range(rondas):
        for k, a in enumerate(anc):
            for op, q in (("H", [a]), ("CZ", [datos[k], a]), ("CZ", [datos[k + 1], a]), ("H", [a])):
                c.append(op, q)
                if ruido:
                    c.append("DEPOLARIZE1" if op == "H" else "DEPOLARIZE2", q, r.p1 if op == "H" else r.p2)
        # M(pm): error de LECTURA (clásico, no cambia el estado de la ancilla, que sigue sin reset)
        c.append("M", anc, r.pm if ruido else 0)
        if ruido:
            c.append("DEPOLARIZE1", datos, r.pidle)
            if logico and r.pT1:
                c.append("X_ERROR", datos, r.pT1)  # relajación: sólo si los datos están en |1⟩
        m = len(anc)
        for k in range(m):  # detector = m_t ⊕ m_{t-2}
            obj = [stim.target_rec(-m + k)] + ([stim.target_rec(-3 * m + k)] if t >= 2 else [])
            c.append("DETECTOR", obj, [k, t])
    c.append("M", datos, r.pm if ruido else 0)
    nd, m = len(datos), len(anc)
    for k in range(m):  # paridad final de los datos ⊕ última paridad medida (m_{R-1} ⊕ m_{R-2})
        obj = [stim.target_rec(-nd + k), stim.target_rec(-nd + k + 1), stim.target_rec(-nd - m + k)]
        if rondas >= 2:
            obj.append(stim.target_rec(-nd - 2 * m + k))
        c.append("DETECTOR", obj, [k, rondas])
    c.append("OBSERVABLE_INCLUDE", [stim.target_rec(-nd)], 0)
    return c


def crudo_a_mediciones(crudo: list[str], d: int, rondas: int) -> np.ndarray:
    """Strings del chip (último carácter = b[0]) → matriz bool [shots × mediciones] en el orden
    de grabación de Stim (b[0], b[1], …)."""
    n = n_bits(d, rondas)
    arr = np.array([[c == "1" for c in s.zfill(n)[::-1]] for s in crudo], dtype=bool)
    assert arr.shape[1] == n, f"se esperaban {n} bits por shot y llegaron {arr.shape[1]}"
    return arr


def detecciones(d: int, rondas: int, logico: int, mediciones: np.ndarray):
    """Detecciones y flip del observable a partir de las mediciones (respecto del caso ideal)."""
    conv = circuito_stim(d, rondas, logico).compile_m2d_converter()
    det, obs = conv.convert(measurements=mediciones, separate_observables=True)
    return det, obs[:, 0]
