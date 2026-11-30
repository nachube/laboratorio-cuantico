"""T14 (Deltakit #435): ¿el sesgo del DEM de a pares viene de la ESTIMACIÓN o de la ESTRUCTURA?

El control del paso 5c (willow_control_metodo.py) mostró que un DEM de a pares ajustado a datos
Pauli conocidos, usado como modelo generador, sobreestima las fallas lógicas un 24–50 %.
Dos causas posibles:
  (E) estimación: el estimador p_ij / bordes / etiquetado del observable se equivoca;
  (S) estructura: aun con las probabilidades VERDADERAS, partir los errores de 3–4 detectores
      en aristas independientes cambia la estadística lógica.
Prueba: se arma el DEM de a pares con las probabilidades verdaderas (las del DEM descompuesto
del circuito, sumadas por arista, mismas etiquetas de observable) y se compara con:
  - el DEM verdadero completo (sin partir: la respuesta exacta),
  - el DEM ajustado de los datos (paso 5c).
Todos se muestrean y se decodifican con el MISMO decodificador (PyMatching sobre el DEM
verdadero), así la única diferencia es el modelo que genera los datos.

Uso:  .\\lab.ps1 -u -m experimentos.willow_control_estructura
"""
from collections import defaultdict

import numpy as np
import pymatching
import stim

from experimentos.willow_ajuste_pauli import ajustar_dem, aristas_referencia
from experimentos.willow_control_metodo import escalar_ruido
from qlab.willow import listar

ESCALA, RONDAS, SHOTS = 2.3, 10, 200_000


def dem_de_a_pares_verdadero(dem: stim.DetectorErrorModel) -> stim.DetectorErrorModel:
    """Mismas aristas y etiquetas que aristas_referencia, con probabilidades verdaderas
    (componentes de la descomposición combinadas como eventos independientes)."""
    ref = aristas_referencia(dem)
    q = defaultdict(lambda: 0.0)        # prob. de que la arista se dispare un número impar de veces
    for ins in dem.flattened():
        if ins.type != "error":
            continue
        p, dets = ins.args_copy()[0], []
        for t in list(ins.targets_copy()) + [None]:
            if t is None or t.is_separator():
                if 1 <= len(dets) <= 2:
                    k = tuple(sorted(dets))
                    q[k] = q[k] * (1 - p) + p * (1 - q[k])
                dets = []
            elif t.is_relative_detector_id():
                dets.append(t.val)
    lineas = [f"error({p:.8g}) " + " ".join(f"D{d}" for d in k) + (" L0" if ref[k] else "")
              for k, p in q.items() if p > 1e-9]
    lineas += [f"detector D{dem.num_detectors - 1}", "logical_observable L0"]
    return stim.DetectorErrorModel("\n".join(lineas))


def fallas(dem: stim.DetectorErrorModel, deco: pymatching.Matching, semilla: int) -> float:
    det, obs, _ = dem.compile_sampler(seed=semilla).sample(SHOTS)
    return float((deco.decode_batch(det)[:, 0] != obs[:, 0]).mean())


def main():
    for d in (3, 5, 7):
        inst = next(i for i in listar() if i.distancia == d and i.rondas == RONDAS and i.base == "X")
        circ = escalar_ruido(stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim"), ESCALA)
        verdadero = circ.detector_error_model(decompose_errors=True)
        deco = pymatching.Matching.from_detector_error_model(verdadero)
        exacto = float((lambda r: (deco.decode_batch(r[0])[:, 0] != r[1][:, 0]).mean())(
            circ.compile_detector_sampler(seed=1).sample(SHOTS, separate_observables=True)))
        pares_verdad = fallas(dem_de_a_pares_verdadero(verdadero), deco, 2)
        datos, _ = circ.compile_detector_sampler(seed=3).sample(SHOTS, separate_observables=True)
        ajustado = fallas(ajustar_dem(datos, aristas_referencia(verdadero)), deco, 4)
        se = lambda p: (p * (1 - p) / SHOTS) ** 0.5
        print(f"d{d} ({inst.parche}, {RONDAS} rondas, {SHOTS} shots, decodificador = DEM verdadero):")
        print(f"   circuito verdadero (exacto)        {exacto:.3%} ± {se(exacto):.3%}")
        print(f"   de a pares, prob. VERDADERAS (S)   {pares_verdad:.3%} ± {se(pares_verdad):.3%}  "
              f"({pares_verdad / exacto - 1:+.0%})")
        print(f"   de a pares, prob. AJUSTADAS (E+S)  {ajustado:.3%} ± {se(ajustado):.3%}  "
              f"({ajustado / exacto - 1:+.0%})")


if __name__ == "__main__":
    main()
