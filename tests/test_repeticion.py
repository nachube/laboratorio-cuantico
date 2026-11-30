"""Chequeos del código de repetición: cQASM y Stim deben describir el mismo experimento."""
import numpy as np

from qlab.repeticion import Ruido, circuito_cq, circuito_stim, crudo_a_mediciones, detecciones, n_bits


def test_sin_ruido_no_hay_detecciones_ni_errores():
    for d in (3, 5):
        for logico in (0, 1):
            c = circuito_stim(d, 3, logico)
            m = c.compile_sampler(seed=1).sample(50)
            det, obs = detecciones(d, 3, logico, m)
            assert not det.any() and not obs.any()


def test_conversion_de_strings_del_chip():
    # b[0]=1, b[1]=0, b[2]=1 llega del chip como "101" (b[0] es el último carácter)
    d, r = 3, 1  # 1 ronda: 2 ancillas + 3 datos = 5 bits
    m = crudo_a_mediciones(["00110"], d, r)
    assert m.tolist() == [[False, True, True, False, False]]
    assert n_bits(d, r) == 5


def test_cq_tiene_la_cantidad_de_mediciones_de_stim():
    for d in (3, 5):
        cq = circuito_cq(d, 4, 1)
        assert cq.count("measure") == circuito_stim(d, 4, 1).num_measurements


def test_corregir_ayuda_con_ruido_bajo():
    import pymatching
    r = Ruido().escalado(0.5)
    c = circuito_stim(5, 4, 0, r)
    deco = pymatching.Matching.from_detector_error_model(c.detector_error_model())
    det, obs = c.compile_detector_sampler(seed=2).sample(20000, separate_observables=True)
    corregido = (deco.decode_batch(det)[:, 0] != obs[:, 0]).mean()
    crudo = obs[:, 0].mean()  # leer el dato 0 sin corregir
    assert corregido < crudo
