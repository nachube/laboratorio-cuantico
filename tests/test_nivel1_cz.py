"""Chequeos del nivel 1 de dos qubits (CZ por flujo y crosstalk ZZ)."""
import numpy as np

from qlab.nivel1_cz import Par, calibrar_cz, error_paridad_por_zz, evaluar_cz, zz_mhz, zz_perturbativo_mhz
from qlab.nivel1_pulsos import Transmon


def test_zz_coincide_con_la_formula_perturbativa():
    p = Par(J_mhz=5.0, detuning_ghz=1.0)
    assert abs(zz_mhz(p) / zz_perturbativo_mhz(p) - 1) < 0.1


def test_zz_crece_como_J_al_cuadrado():
    r = zz_mhz(Par(J_mhz=10.0)) / zz_mhz(Par(J_mhz=5.0))
    assert 3.6 < r < 4.4


def test_error_paridad_zz():
    assert error_paridad_por_zz(0.0, 160, 2) == 0.0
    # ζ·t·n = 1/2 → rotación de π → paridad siempre al revés
    assert abs(error_paridad_por_zz(1e3 / 320, 160, 1) - 1.0) < 1e-12


def test_cz_calibrada_sin_decoherencia():
    p = Par()
    c = calibrar_cz(p, rampa_ns=5.0)
    r = evaluar_cz(p, 5.0, decoherencia=False, **c)
    assert r["error"] < 1e-3
    assert abs(r["fase_cond_rad"] - np.pi) < 0.05


def test_decoherencia_empeora_la_cz():
    p = Par(qa=Transmon(T1_us=28, T2_us=20), qb=Transmon(T1_us=28, T2_us=20))
    c = calibrar_cz(Par(), rampa_ns=5.0)  # misma calibración (no depende de T1/T2)
    sin = evaluar_cz(Par(), 5.0, decoherencia=False, **c)["error"]
    con = evaluar_cz(p, 5.0, **c)["error"]
    assert sin < con < 1e-2
