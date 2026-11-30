"""Chequeos del nivel 2 (Qiskit Aer). Correr con: .\\lab.ps1 -m pytest tests -q"""
import math

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import IGate

from qlab.chip import Chip
from qlab.nivel2_aer import (ESPERA, circuito_repeticion, error_mayoria, modelo_fisico,
                             modelo_pauli, simular)
from qlab.repeticion import Ruido, circuito_stim, crudo_a_mediciones

CHIP = Chip("t", error_2q=0.0, error_medicion=0.0, error_reset=0.0, T1_us=10, T2_us=10)


def test_relajacion_en_espera_sigue_T1():
    # |1⟩ + una espera de 800 ns con T1 = 10 µs → P(1) = e^(-0.08) ≈ 0.923
    qc = QuantumCircuit(1, 1)
    qc.x(0)
    qc.append(IGate(label=ESPERA), [0])
    qc.measure(0, 0)
    n = 40000
    p1 = simular(qc, modelo_fisico(CHIP, error_1q=0.0), n, semilla=1).count("1") / n
    esperado = math.exp(-(20 + 800) / 10_000)  # 20 ns de la compuerta X + 800 ns de espera
    assert abs(p1 - esperado) < 4 * math.sqrt(esperado * (1 - esperado) / n)


def test_sin_ruido_el_codigo_no_falla():
    nm = modelo_pauli(Ruido(0, 0, 0, 0, 0))
    for logico in (0, 1):
        crudo = simular(circuito_repeticion(3, 3, logico), nm, 200, semilla=2)
        assert error_mayoria(crudo, 3, 3, logico) == 0.0


def test_aer_coincide_con_stim_con_ruido_de_pauli():
    # El mismo circuito y el mismo ruido de Pauli en ambos simuladores → mismas estadísticas.
    r = Ruido(p1=0.005, p2=0.03, pm=0.03, pr=0.0, pidle=0.02)
    d, rondas, n = 3, 4, 20000
    for logico in (0, 1):
        crudo = simular(circuito_repeticion(d, rondas, logico), modelo_pauli(r), n, semilla=3)
        m_aer = crudo_a_mediciones(crudo, d, rondas)
        m_stim = circuito_stim(d, rondas, logico, r).compile_sampler(seed=3).sample(n)
        # fracción de 1 en cada bit medido: deben coincidir dentro del ruido estadístico
        fa, fs = m_aer.mean(axis=0), m_stim.mean(axis=0)
        sigma = np.sqrt((fa * (1 - fa) + fs * (1 - fs)) / n) + 1e-9
        assert np.all(np.abs(fa - fs) < 5 * sigma), (logico, fa, fs)
