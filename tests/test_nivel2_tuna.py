"""Chequeos del nivel 2 por qubit y con fuga (qlab/nivel2_tuna.py)."""
from qlab.nivel2_aer import error_mayoria
from qlab.nivel2_tuna import (Fuga, Modelo, Qubit, canal_fuga, canal_lectura_fugado, canal_mezcla,
                              canal_retorno, simular_tuna)
from qlab.repeticion import crudo_a_mediciones

LIMPIO = Qubit(T1_us=1e6, T2_us=1e6, r0=0.0, r1=0.0)
SIN_RUIDO = {q: LIMPIO for q in (1, 2, 3, 4, 5)}


def test_canales_son_fisicos():
    for k in (canal_fuga(0.3), canal_mezcla(0.5), canal_lectura_fugado(), canal_retorno(0.1)):
        assert k.is_cptp()


def test_la_fuga_no_toca_el_logico_cero():
    # La fuga sólo nace desde |1⟩: con los datos en |0⟩ no debe pasar nada aunque p_fuga = 1
    mod = Modelo(qubits=SIN_RUIDO, fugas={2: Fuga(p_fuga=1.0, p_retorno=0.0)}, error_1q=0, error_2q=0)
    crudo = simular_tuna(3, 2, 0, mod, 300, semilla=1)
    assert error_mayoria(crudo, 3, 2, 0) == 0.0
    assert not crudo_a_mediciones(crudo, 3, 2).any()


def test_dato_fugado_se_lee_1_y_vuelve_azar_las_ancillas():
    mod = Modelo(qubits=SIN_RUIDO, fugas={2: Fuga(p_fuga=1.0, p_retorno=0.0, mezcla=0.5)}, error_1q=0, error_2q=0)
    m = crudo_a_mediciones(simular_tuna(3, 1, 1, mod, 4000, semilla=2), 3, 1)
    assert m[:, 3].all()                      # q2 (dato del medio) se lee 1
    assert abs(m[:, 0].mean() - 0.5) < 0.04   # ancilla q4: paridad al azar
    assert abs(m[:, 1].mean() - 0.5) < 0.04   # ancilla q5: paridad al azar
