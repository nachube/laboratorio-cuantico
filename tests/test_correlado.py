"""Chequeos de T07: los errores correlacionados se insertan bien y empeoran el error lógico."""
from qlab.chip import Chip
from qlab.nivel3_correlado import _datos_y_vecinos, circuito_correlado, medir_correlado
from qlab.nivel3_qec import construir_circuito

CHIP = Chip.desde_yaml("chips/willow_2024.yaml")


def test_vecinos_del_surface_code():
    # d=3: 9 datos en grilla 3×3 → 12 pares vecinos
    datos, vecinos = _datos_y_vecinos(construir_circuito(CHIP, 3, 3), CHIP.error_reposo())
    assert len(datos) == 9 and len(vecinos) == 12


def test_sin_efectos_es_el_circuito_nominal():
    assert circuito_correlado(CHIP, 3, 3) == construir_circuito(CHIP, 3, 3)


def test_crosstalk_agrega_un_canal_por_par_y_ronda():
    c = circuito_correlado(CHIP, 3, 4, p_xtalk=0.002)
    # Stim junta los canales iguales de una ronda en una instrucción: se cuentan pares de targets
    pares = sum(len(op.targets_copy()) // 2 for op in c.flattened() if op.name == "PAULI_CHANNEL_2")
    assert pares == 12 * 4


def test_crosstalk_empeora_el_error():
    base = medir_correlado(CHIP, 5, shots=40_000, semilla=1)
    peor = medir_correlado(CHIP, 5, p_xtalk=0.01, shots=40_000, semilla=1)
    assert peor.errores > base.errores
