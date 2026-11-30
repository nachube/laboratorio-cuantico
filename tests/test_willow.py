"""Chequeos del lector de Willow. Se saltean si el dataset no está descargado."""
import pytest

from qlab.willow import DATOS, cargar, error_por_ciclo, listar

hay_datos = pytest.mark.skipif(not DATOS.exists(), reason="dataset de Willow no descargado")


def test_ajuste_error_por_ciclo():
    # F(r) = (1-2ε)^r con ε = 1 %: el ajuste debe recuperar ε
    eps, n = 0.01, 10**6
    rondas = [10, 30, 50, 70]
    errores = [round(n * (1 - (1 - 2 * eps) ** r) / 2) for r in rondas]
    assert abs(error_por_ciclo(rondas, errores, [n] * 4) - eps) < 1e-4


@hay_datos
def test_dataset_completo_y_legible():
    insts = listar()
    assert len(insts) == 420
    circ, det, obs = cargar(insts[0])
    assert det.shape == (insts[0].shots, circ.num_detectors) and obs.shape == (insts[0].shots,)
