"""T14: diagnóstico 2 — las probabilidades ajustadas coinciden (±13 %) pero la tasa de falla lógica
no (+190 % en d7). Se aísla la causa construyendo modelos híbridos: el DEM de a pares verdadero
al que se le reemplaza UNA familia de aristas por su valor ajustado, y se mide la falla lógica
con el mismo decodificador (DEM verdadero). También compara las aristas que invierten L0.

Uso:  .\\lab.ps1 -u -m experimentos.diagnostico_pij2
"""
import pymatching
import stim

from experimentos.diagnostico_pij import probs
from experimentos.willow_ajuste_pauli import ajustar_dem, aristas_referencia
from experimentos.willow_control_estructura import dem_de_a_pares_verdadero
from experimentos.willow_control_metodo import escalar_ruido
from qlab.willow import listar

SHOTS = 200_000


def con_l0(dem):
    """Conjunto de aristas (tuplas de detectores) que invierten el observable."""
    return {tuple(sorted(t.val for t in i.targets_copy() if t.is_relative_detector_id()))
            for i in dem.flattened() if i.type == "error"
            and any(t.is_logical_observable_id() for t in i.targets_copy())}


def armar(p: dict, l0: set, n: int) -> stim.DetectorErrorModel:
    lin = [f"error({v:.8g}) " + " ".join(f"D{d}" for d in k) + (" L0" if k in l0 else "")
           for k, v in p.items() if v > 1e-9]
    return stim.DetectorErrorModel("\n".join(lin + [f"detector D{n - 1}", "logical_observable L0"]))


def main():
    inst = next(i for i in listar() if i.distancia == 7 and i.rondas == 10 and i.base == "X")
    circ = escalar_ruido(stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim"), 2.3)
    verdadero = circ.detector_error_model(decompose_errors=True)
    n = verdadero.num_detectors
    deco = pymatching.Matching.from_detector_error_model(verdadero)
    datos, _ = circ.compile_detector_sampler(seed=3).sample(SHOTS, separate_observables=True)
    dv, da = dem_de_a_pares_verdadero(verdadero), ajustar_dem(datos, aristas_referencia(verdadero))
    pv, pa = probs(dv), probs(da)
    lv, la = con_l0(dv), con_l0(da)
    print(f"aristas con L0: verdadero {len(lv)} (Σp {sum(pv[k] for k in lv):.4f}) | "
          f"ajustado {len(la)} (Σp {sum(pa[k] for k in la):.4f}) | iguales: {lv == la}")
    print(f"  sólo en verdadero: {sorted(lv - la)[:10]} | sólo en ajustado: {sorted(la - lv)[:10]}")

    def falla(dem, s):
        det, obs, _ = dem.compile_sampler(seed=s).sample(SHOTS)
        return (deco.decode_batch(det)[:, 0] != obs[:, 0]).mean()

    print(f"verdadero de a pares: {falla(dv, 1):.3%} | ajustado: {falla(da, 2):.3%}")
    print(f"probabilidades ajustadas + etiquetas L0 verdaderas: {falla(armar(pa, lv, n), 3):.3%}")
    print(f"probabilidades verdaderas + etiquetas L0 ajustadas: {falla(armar(pv, la, n), 4):.3%}")
    for fam, cond in (("bordes", lambda k: len(k) == 1), ("pares", lambda k: len(k) == 2)):
        h = {k: (pa.get(k, 0) if cond(k) else v) for k, v in pv.items()}
        h |= {k: v for k, v in pa.items() if cond(k) and k not in pv}
        print(f"verdadero con {fam} ajustados: {falla(armar(h, lv, n), 5):.3%}")


if __name__ == "__main__":
    main()
