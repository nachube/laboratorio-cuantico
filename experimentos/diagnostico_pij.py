"""T14: diagnóstico del estimador de a pares — ¿qué aristas salen mal y por qué?

Compara, arista por arista, la probabilidad ajustada desde los datos (ajustar_dem) con la
verdadera (dem_de_a_pares_verdadero), separando las aristas por tipo:
  borde   = un solo detector,
  tiempo  = mismo estabilizador, rondas consecutivas,
  espacio = misma ronda, estabilizadores distintos,
  diag    = ronda distinta y estabilizador distinto (aristas "en diagonal", típicas de CZ/hook).
Muestra el sesgo medio (ajustada / verdadera) por tipo y cuántas probabilidades verdaderas
quedan sin explicar o "absorbidas" por otras aristas.

Uso:  .\\lab.ps1 -u -m experimentos.diagnostico_pij [--distancia 7]
"""
import argparse
from collections import defaultdict

import numpy as np
import stim

from experimentos.willow_ajuste_pauli import ajustar_dem, aristas_referencia
from experimentos.willow_control_estructura import dem_de_a_pares_verdadero
from experimentos.willow_control_metodo import escalar_ruido
from qlab.willow import listar


def probs(dem: stim.DetectorErrorModel) -> dict:
    out = {}
    for ins in dem.flattened():
        if ins.type == "error":
            k = tuple(sorted(t.val for t in ins.targets_copy() if t.is_relative_detector_id()))
            out[k] = ins.args_copy()[0]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--distancia", type=int, default=7)
    a = ap.parse_args()
    inst = next(i for i in listar() if i.distancia == a.distancia and i.rondas == 10 and i.base == "X")
    circ = escalar_ruido(stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim"), 2.3)
    verdadero = circ.detector_error_model(decompose_errors=True)
    coords = circ.get_detector_coordinates()
    datos, _ = circ.compile_detector_sampler(seed=3).sample(200_000, separate_observables=True)

    pv = probs(dem_de_a_pares_verdadero(verdadero))
    pa = probs(ajustar_dem(datos, aristas_referencia(verdadero)))

    def tipo(k):
        if len(k) == 1:
            return "borde"
        (x1, y1, t1), (x2, y2, t2) = (tuple(coords[i][:3]) for i in k)
        if (x1, y1) == (x2, y2):
            return "tiempo"
        return "espacio" if t1 == t2 else "diag"

    g = defaultdict(lambda: [0.0, 0.0, 0])
    for k in set(pv) | set(pa):
        t = tipo(k)
        g[t][0] += pv.get(k, 0); g[t][1] += pa.get(k, 0); g[t][2] += 1
    print(f"d{a.distancia}: suma de probabilidades por tipo de arista (verdadera → ajustada)")
    for t, (v, aj, n) in sorted(g.items()):
        print(f"  {t:8s} n={n:5d}  verdadera {v:8.4f}  ajustada {aj:8.4f}  ratio {aj / v if v else float('nan'):.2f}")
    rel = np.array([pa.get(k, 0) / pv[k] for k in pv if pv[k] > 1e-3])
    print(f"  aristas con p_verdadera > 1e-3: {len(rel)}; ajustada/verdadera mediana {np.median(rel):.2f}, "
          f"p10 {np.percentile(rel, 10):.2f}, p90 {np.percentile(rel, 90):.2f}")
    peores = sorted(((pa.get(k, 0) - pv.get(k, 0), k) for k in set(pv) | set(pa)), key=lambda x: -abs(x[0]))[:8]
    for dif, k in peores:
        print(f"   {tipo(k):8s} {k}: verdadera {pv.get(k, 0):.4f} ajustada {pa.get(k, 0):.4f}")


if __name__ == "__main__":
    main()
