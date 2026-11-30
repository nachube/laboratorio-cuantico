"""Chequeos físicos del nivel 1 (QuTiP). Correr con: .\\lab.ps1 -m pytest tests -q"""
import math

from qlab.nivel1_pulsos import Transmon, calibrar, decaimiento_T1, evaluar

COHERENTE = Transmon()  # sin decoherencia


def test_decaimiento_sigue_T1():
    tr = Transmon(T1_us=10, T2_us=10)
    assert abs(decaimiento_T1(tr, 1000) - math.exp(-0.1)) < 1e-4


def test_drag_baja_la_fuga_sin_calibrar():
    sin, con = evaluar(COHERENTE, 8, beta=0.0), evaluar(COHERENTE, 8, beta=1.0)
    assert con["fuga"] < sin["fuga"] / 5


def test_pulso_calibrado_con_drag_es_casi_perfecto():
    c = calibrar(COHERENTE, 20)
    assert evaluar(COHERENTE, 20, **c)["error"] < 1e-5


def test_en_pulsos_cortos_drag_gana_aun_calibrando():
    sin = evaluar(COHERENTE, 6, **calibrar(COHERENTE, 6, drag=False))["error"]
    con = evaluar(COHERENTE, 6, **calibrar(COHERENTE, 6, drag=True))["error"]
    assert con < sin / 5


def test_con_decoherencia_el_error_es_el_limite_de_coherencia():
    # Espera de duración t: 1 − F ≈ t/(6·T1) + t/(3·T2). Durante un pulso X es parecido.
    tr, t = Transmon(T1_us=30, T2_us=30), 40
    limite = t / (6 * 30e3) + t / (3 * 30e3)
    r = evaluar(tr, t, **calibrar(tr, t))
    assert 0.7 * limite < r["error"] < 1.3 * limite
