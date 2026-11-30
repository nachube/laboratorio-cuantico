"""Nivel 3 con errores CORRELACIONADOS (T07): lo que un modelo de ruido independiente no tiene.

Dos efectos, inspirados en lo medido en Willow (T09) y Tuna-17 (T13):
  1. Crosstalk: en cada ronda, cada par de qubits de datos vecinos sufre un error conjunto
     XX o ZZ con probabilidad p_xtalk (cada uno p_xtalk/2).
  2. Episodios tipo TLS: en una fracción f_tls de los shots, UN qubit de datos al azar queda
     "malo" todo el shot, con un error despolarizante extra p_tls por ronda.
El decodificador usa el modelo NOMINAL (sin estos efectos), como en un chip real donde no se
conocen de antemano. Así se mide cuánto cuestan si nadie los modela.
"""
import numpy as np
import pymatching
import stim

from qlab.chip import Chip
from qlab.nivel3_qec import Resultado, construir_circuito


def _datos_y_vecinos(circ: stim.Circuit, p_reposo: float):
    """Qubits de datos (los del ruido de reposo de cada ronda) y sus pares vecinos."""
    for op in circ.flattened():
        if op.name == "DEPOLARIZE1" and abs(op.gate_args_copy()[0] - p_reposo) < 1e-12:
            datos = [t.value for t in op.targets_copy()]
            break
    else:
        raise ValueError("el chip necesita error de reposo > 0 para ubicar las rondas")
    xy = circ.get_final_qubit_coordinates()
    vecinos = [(a, b) for i, a in enumerate(datos) for b in datos[i + 1:]
               if abs(xy[a][0] - xy[b][0]) + abs(xy[a][1] - xy[b][1]) == 2
               and (xy[a][0] == xy[b][0] or xy[a][1] == xy[b][1])]
    return datos, vecinos


def _insertar(circ: stim.Circuit, p_reposo: float, extra: stim.Circuit) -> stim.Circuit:
    """Copia el circuito agregando `extra` justo después del ruido de reposo de cada ronda
    (también dentro de los bloques REPEAT)."""
    nuevo = stim.Circuit()
    for op in circ:
        if isinstance(op, stim.CircuitRepeatBlock):
            nuevo.append(stim.CircuitRepeatBlock(op.repeat_count, _insertar(op.body_copy(), p_reposo, extra)))
            continue
        nuevo.append(op)
        if op.name == "DEPOLARIZE1" and abs(op.gate_args_copy()[0] - p_reposo) < 1e-12:
            nuevo += extra
    return nuevo


def circuito_correlado(chip: Chip, d: int, rondas: int, p_xtalk: float = 0.0,
                       tls_qubit: int | None = None, p_tls: float = 0.0) -> stim.Circuit:
    base = construir_circuito(chip, d, rondas)
    p0 = chip.error_reposo()
    _, vecinos = _datos_y_vecinos(base, p0)
    extra = stim.Circuit()
    if p_xtalk > 0:
        args = [0.0] * 15
        args[4], args[14] = p_xtalk / 2, p_xtalk / 2      # índices de XX y ZZ en PAULI_CHANNEL_2
        for a, b in vecinos:
            extra.append("PAULI_CHANNEL_2", [a, b], args)
    if tls_qubit is not None and p_tls > 0:
        extra.append("DEPOLARIZE1", [tls_qubit], p_tls)
    return _insertar(base, p0, extra) if len(extra) else base


def medir_correlado(chip: Chip, d: int, rondas: int | None = None, p_xtalk: float = 0.0,
                    f_tls: float = 0.0, p_tls: float = 0.0, shots: int = 200_000,
                    semilla: int = 0) -> Resultado:
    """Error lógico con el decodificador nominal. Los shots con episodio TLS se reparten al azar
    entre los qubits de datos (mezcla de circuitos)."""
    rondas = rondas or d
    rng = np.random.default_rng(semilla)
    nominal = construir_circuito(chip, d, rondas)
    deco = pymatching.Matching.from_detector_error_model(nominal.detector_error_model(decompose_errors=True))
    datos, _ = _datos_y_vecinos(nominal, chip.error_reposo())
    n_tls = rng.binomial(shots, f_tls) if f_tls > 0 else 0
    lotes = [(None, shots - n_tls)] + [(q, k) for q, k in zip(datos, rng.multinomial(n_tls, [1 / len(datos)] * len(datos))) if k]
    errores = 0
    for i, (q, n) in enumerate(lotes):
        c = circuito_correlado(chip, d, rondas, p_xtalk, q, p_tls if q is not None else 0.0)
        det, obs = c.compile_detector_sampler(seed=semilla * 1000 + i).sample(n, separate_observables=True)
        errores += int((deco.decode_batch(det)[:, 0] != obs[:, 0]).sum())
    return Resultado(d, rondas, shots, errores)
