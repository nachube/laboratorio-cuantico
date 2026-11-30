"""Nivel 2 con parámetros POR QUBIT y POR PAR, y fuga a |2⟩ (T18).

Extiende qlab/nivel2_aer.py para el código de repetición en Tuna-17 (cadenas de
qlab/repeticion.py), con lo aprendido en T16:
  - cada qubit tiene su T1, T2 y lectura asimétrica (P(1|0) = r0, P(0|1) = r1);
  - un qubit de datos "con fuga" (q2) puede, en cada CZ y sólo si está en |1⟩, escaparse a |2⟩.

Aer no simula qutrits, así que la fuga se representa con un qubit BANDERA extra por qubit con
fuga (bandera = 1 ⇔ fugado). Mientras la bandera está en 1:
  - cada CZ con ese qubit aplica una Z al azar (prob. `mezcla`) sobre la ancilla: la paridad
    que mide sale al azar (T16: las ancillas fallan ~50 % en los shots fugados);
  - al medirlo se lee 1 (|2⟩ se lee como 1 en Tuna-17; supuesto compatible con T16);
  - cada ronda vuelve a |1⟩ con prob. `p_retorno` (decaimiento de |2⟩, ~ 2/T1).
Además `p_baja` es una caída extra |1⟩→|0⟩ por CZ en ese qubit (T16: ~8 % por ronda en q2).
"""
from dataclasses import dataclass, field

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import IGate
from qiskit.quantum_info import Kraus
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, amplitude_damping_error, thermal_relaxation_error

from .nivel2_aer import ESPERA, Tiempos, _depol
from .repeticion import CADENAS, n_bits

P0, P1 = np.diag([1, 0]).astype(complex), np.diag([0, 1]).astype(complex)
I2, X, Z = np.eye(2, dtype=complex), np.array([[0, 1], [1, 0]], complex), np.diag([1, -1]).astype(complex)
SUBE, BAJA = np.array([[0, 0], [1, 0]], complex), np.array([[0, 1], [0, 0]], complex)  # |1⟩⟨0|, |0⟩⟨1|


@dataclass(frozen=True)
class Qubit:
    T1_us: float = 28.0
    T2_us: float = 28.0
    r0: float = 0.025  # P(leer 1 | estado 0)
    r1: float = 0.03   # P(leer 0 | estado 1)


@dataclass(frozen=True)
class Fuga:
    p_fuga: float = 0.0     # por CZ, sólo desde |1⟩
    p_baja: float = 0.0     # caída extra |1⟩→|0⟩ por CZ
    p_retorno: float = 0.075  # por ronda, |2⟩→|1⟩
    mezcla: float = 0.5     # prob. de Z al azar sobre la ancilla por CZ mientras está fugado


@dataclass(frozen=True)
class Modelo:
    qubits: dict = field(default_factory=dict)  # número físico → Qubit (los que falten usan Qubit())
    fugas: dict = field(default_factory=dict)   # número físico → Fuga
    error_1q: float = 0.0005
    error_2q: float = 0.005
    tiempos: Tiempos = Tiempos()

    def q(self, fisico: int) -> Qubit:
        return self.qubits.get(fisico, Qubit())


# ---- canales de la bandera (Kraus). append(K, [a, b]) ⇒ matriz = kron(op_b, op_a) ----

def canal_fuga(p: float) -> Kraus:
    """[dato, bandera]: si dato=|1⟩ y bandera=0, la bandera pasa a 1 con prob. p."""
    k0 = np.kron(I2, P0) + np.kron(P1, P1) + np.sqrt(1 - p) * np.kron(P0, P1)
    k1 = np.sqrt(p) * np.kron(SUBE, P1)
    return Kraus([k0, k1])


def canal_mezcla(s: float) -> Kraus:
    """[ancilla, bandera]: si bandera=1, Z sobre la ancilla con prob. s."""
    return Kraus([np.kron(P0, I2) + np.sqrt(1 - s) * np.kron(P1, I2), np.sqrt(s) * np.kron(P1, Z)])


def canal_lectura_fugado() -> Kraus:
    """[dato, bandera]: si bandera=1, el dato queda en |1⟩ (un |2⟩ se lee como 1)."""
    return Kraus([np.kron(P0, I2), np.kron(P1, SUBE), np.kron(P1, P1)])


def canal_retorno(p: float) -> Kraus:
    """[bandera]: vuelve de |2⟩ a |1⟩ con prob. p (el dato ya está en |1⟩)."""
    return Kraus([P0 + np.sqrt(1 - p) * P1, np.sqrt(p) * BAJA])


# ---- construcción ----

def _relax(q: Qubit, t_ns: float):
    T1 = q.T1_us * 1e3
    return thermal_relaxation_error(T1, min(q.T2_us * 1e3, 2 * T1), t_ns)


def construir(d: int, rondas: int, logico: int, mod: Modelo):
    """Circuito (qubits compactos: datos, ancillas, banderas) y su modelo de ruido."""
    datos_f, anc_f = CADENAS[d]
    nd, na = len(datos_f), len(anc_f)
    fisico = datos_f + anc_f
    idx = {f: i for i, f in enumerate(fisico)}
    con_fuga = [f for f in datos_f if f in mod.fugas]
    bandera = {f: nd + na + i for i, f in enumerate(con_fuga)}
    t = mod.tiempos

    nm = NoiseModel()
    for f, i in idx.items():
        q = mod.q(f)
        nm.add_quantum_error(_depol(mod.error_1q, 1).compose(_relax(q, t.t1q_ns)), ["x", "h"], [i])
        nm.add_quantum_error(_relax(q, t.med_ns), ESPERA, [i])
        nm.add_readout_error(ReadoutError([[1 - q.r0, q.r0], [q.r1, 1 - q.r1]]), [idx[f]])
    for k, a in enumerate(anc_f):
        for dq in (datos_f[k], datos_f[k + 1]):
            r_d, r_a = _relax(mod.q(dq), t.t2q_ns), _relax(mod.q(a), t.t2q_ns)
            if dq in mod.fugas and mod.fugas[dq].p_baja:
                r_d = r_d.compose(amplitude_damping_error(mod.fugas[dq].p_baja))
            # qubits [dato, ancilla]: el error del qubit 1 (ancilla) va a la izquierda del producto
            nm.add_quantum_error(_depol(mod.error_2q, 2).compose(r_a.tensor(r_d)), "cz", [idx[dq], idx[a]])

    qc = QuantumCircuit(nd + na + len(con_fuga), n_bits(d, rondas))
    if logico:
        qc.x([idx[f] for f in datos_f])
    for r in range(rondas):
        for k, a in enumerate(anc_f):
            qc.h(idx[a])
            for dq in (datos_f[k], datos_f[k + 1]):
                qc.cz(idx[dq], idx[a])
                if dq in bandera:
                    fu = mod.fugas[dq]
                    qc.append(canal_fuga(fu.p_fuga), [idx[dq], bandera[dq]])
                    qc.append(canal_mezcla(fu.mezcla), [idx[a], bandera[dq]])
            qc.h(idx[a])
        for k, a in enumerate(anc_f):
            qc.measure(idx[a], r * na + k)
        for f in datos_f:
            qc.append(IGate(label=ESPERA), [idx[f]])
        for f, b in bandera.items():
            qc.append(canal_retorno(mod.fugas[f].p_retorno), [b])
    for f, b in bandera.items():
        qc.append(canal_lectura_fugado(), [idx[f], b])
    for i, f in enumerate(datos_f):
        qc.measure(idx[f], rondas * na + i)
    return qc, nm


def simular_tuna(d: int, rondas: int, logico: int, mod: Modelo, shots: int, semilla: int | None = None) -> list[str]:
    """Un string por shot, con el formato de los datos crudos del chip (último carácter = b[0])."""
    qc, nm = construir(d, rondas, logico, mod)
    sim = AerSimulator(noise_model=nm, seed_simulator=semilla)
    return sim.run(qc, shots=shots, memory=True).result().get_memory()
