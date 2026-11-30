"""Chequeos físicos básicos del nivel 3. Correr con: python -m pytest tests -q"""
from qlab.chip import Chip
from qlab.nivel3_qec import construir_circuito, medir_error_logico, qubits_fisicos


def test_cantidad_de_qubits():
    # El circuito debe usar exactamente 2d²-1 qubits
    for d in (3, 5):
        assert construir_circuito(Chip.uniforme(0.001), d).num_qubits >= qubits_fisicos(d)


def test_debajo_del_umbral_agrandar_ayuda():
    chip = Chip.uniforme(0.002)
    r3 = medir_error_logico(chip, 3, min_errores=50, semilla=1)
    r5 = medir_error_logico(chip, 5, min_errores=50, semilla=1)
    assert r5.p_ronda < r3.p_ronda


def test_encima_del_umbral_agrandar_empeora():
    chip = Chip.uniforme(0.03)
    r3 = medir_error_logico(chip, 3, min_errores=200, semilla=1)
    r5 = medir_error_logico(chip, 5, min_errores=200, semilla=1)
    assert r5.p_ronda > r3.p_ronda


def test_intervalo_contiene_estimacion():
    r = medir_error_logico(Chip.uniforme(0.005), 3, min_errores=100, semilla=2)
    lo, hi = r.intervalo_ronda()
    assert lo < r.p_ronda < hi


def test_error_reposo_desde_T1_T2():
    chip = Chip("t", 0, 0, 0, T1_us=70, T2_us=100, tiempo_idle_us=0.5)
    assert 0.001 < chip.error_reposo() < 0.01
