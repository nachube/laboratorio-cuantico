"""Nivel 2: circuitos con ruido realista, simulados con Qiskit Aer.

A diferencia del nivel 3 (Stim), acá el ruido NO tiene que ser de Pauli: la relajación T1
(|1⟩ → |0⟩) es asimétrica, como en el chip real. El precio es la escala (≈ 25 qubits como máximo).

Modelo físico por operación (tiempos en ns, por defecto los de Tuna-17):
  compuerta 1q (x, h) : despolarizante p1 + relajación térmica durante t1q
  CZ                  : despolarizante p2 + relajación térmica de ambos qubits durante t2q
  espera              : relajación térmica durante med_ns (datos ociosos mientras se miden ancillas)
  medición            : lectura invertida con probabilidad pm (simétrica)

Los circuitos usan la misma numeración de bits que el chip real (qlab/repeticion.py): el string
de cada shot tiene b[0] como ÚLTIMO carácter, igual que Quantum Inspire. Así los resultados
del simulador pasan por exactamente el mismo análisis que los datos de Tuna-17.
"""
from dataclasses import dataclass

from qiskit import QuantumCircuit
from qiskit.circuit.library import IGate
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error, thermal_relaxation_error

from .chip import Chip
from .repeticion import CADENAS, Ruido, n_bits

ESPERA = "espera"  # etiqueta de la identidad que marca tiempo ocioso (lleva su propio ruido)


@dataclass(frozen=True)
class Tiempos:
    """Duración de cada operación [ns] (Quantum Inspire, 'Tuna backends: Operational specifics')."""
    t1q_ns: float = 20
    t2q_ns: float = 60
    med_ns: float = 800


def _depol(p: float, n: int):
    """Despolarizante con la convención de Stim: p = probabilidad TOTAL de un Pauli no trivial.
    Qiskit usa λ (mezcla con I/2^n), con p = λ·(4^n − 1)/4^n, de ahí la conversión."""
    return depolarizing_error(p * 4**n / (4**n - 1), n)


def _relax(chip: Chip, t_ns: float):
    T1 = chip.T1_us * 1e3
    T2 = min(chip.T2_us * 1e3, 2 * T1)  # físicamente T2 ≤ 2·T1
    return thermal_relaxation_error(T1, T2, t_ns)


def _lectura(pm: float) -> ReadoutError:
    return ReadoutError([[1 - pm, pm], [pm, 1 - pm]])


def modelo_fisico(chip: Chip, tiempos: Tiempos = Tiempos(), error_1q: float | None = None) -> NoiseModel:
    """Ruido realista a partir de un chip (T1/T2 + errores de compuerta y lectura).
    error_1q: si no se da, se toma error_2q/10 (relación típica en transmones)."""
    p1 = chip.error_2q / 10 if error_1q is None else error_1q
    nm = NoiseModel()
    nm.add_all_qubit_quantum_error(_depol(p1, 1).compose(_relax(chip, tiempos.t1q_ns)), ["x", "h"])
    r2 = _relax(chip, tiempos.t2q_ns)
    nm.add_all_qubit_quantum_error(_depol(chip.error_2q, 2).compose(r2.expand(r2)), ["cz"])
    nm.add_all_qubit_quantum_error(_relax(chip, tiempos.med_ns), [ESPERA])
    nm.add_all_qubit_readout_error(_lectura(chip.error_medicion))
    return nm


def modelo_pauli(r: Ruido) -> NoiseModel:
    """El MISMO ruido de Pauli que qlab.repeticion.circuito_stim (para validar Aer contra Stim)."""
    nm = NoiseModel()
    nm.add_all_qubit_quantum_error(_depol(r.p1, 1), ["x", "h"])
    nm.add_all_qubit_quantum_error(_depol(r.p2, 2), ["cz"])
    nm.add_all_qubit_quantum_error(_depol(r.pidle, 1), [ESPERA])
    nm.add_all_qubit_readout_error(_lectura(r.pm))
    return nm


def circuito_repeticion(d: int, rondas: int, logico: int) -> QuantumCircuit:
    """Código de repetición sin reset, idéntico a qlab.repeticion.circuito_cq / circuito_stim.
    Qubits compactos: datos 0..d-1, ancillas d..2d-2 (el ruido es igual en todos los qubits)."""
    nd, na = d, d - 1
    datos, anc = list(range(nd)), list(range(nd, nd + na))
    qc = QuantumCircuit(nd + na, n_bits(d, rondas))
    if logico:
        qc.x(datos)
    for t in range(rondas):
        for k, a in enumerate(anc):
            qc.h(a)
            qc.cz(datos[k], a)
            qc.cz(datos[k + 1], a)
            qc.h(a)
        for k, a in enumerate(anc):
            qc.measure(a, t * na + k)
        for q in datos:  # los datos esperan mientras se leen las ancillas
            qc.append(IGate(label=ESPERA), [q])
    for i, q in enumerate(datos):
        qc.measure(q, rondas * na + i)
    return qc


def simular(qc: QuantumCircuit, ruido: NoiseModel, shots: int, semilla: int | None = None) -> list[str]:
    """Devuelve un string por shot, con el mismo formato que los datos crudos del chip."""
    sim = AerSimulator(noise_model=ruido, seed_simulator=semilla)
    return sim.run(qc, shots=shots, memory=True).result().get_memory()


def error_mayoria(crudo: list[str], d: int, rondas: int, logico: int) -> float:
    """Error lógico de un voto de mayoría sobre la lectura final de los datos."""
    from .repeticion import crudo_a_mediciones
    m = crudo_a_mediciones(crudo, d, rondas)[:, rondas * (d - 1):]
    return float(((m.sum(axis=1) * 2 > d) != bool(logico)).mean())


__all__ = ["Tiempos", "modelo_fisico", "modelo_pauli", "circuito_repeticion", "simular",
           "error_mayoria", "CADENAS"]
