"""Nivel 3: corrección de errores a escala con el surface code (Stim + PyMatching).

Experimento de "memoria": se guarda un qubit lógico durante `rondas` ciclos de detección de
errores y al final se verifica si el decodificador lo recuperó bien.
"""
from dataclasses import dataclass
from math import ceil, log

import numpy as np
import pymatching
import stim

from qlab.chip import Chip


def qubits_fisicos(d: int) -> int:
    """Qubits de un surface code rotado de distancia d: d² de datos + d²-1 ancillas."""
    return 2 * d * d - 1


def construir_circuito(chip: Chip, d: int, rondas: int | None = None) -> stim.Circuit:
    """Circuito de memoria del surface code con el ruido del chip."""
    return stim.Circuit.generated(
        "surface_code:rotated_memory_z",
        distance=d,
        rounds=rondas or d,  # convención habitual: d rondas
        after_clifford_depolarization=chip.error_2q,
        before_round_data_depolarization=chip.error_reposo(),
        before_measure_flip_probability=chip.error_medicion,
        after_reset_flip_probability=chip.error_reset,
    )


@dataclass
class Resultado:
    d: int
    rondas: int
    shots: int
    errores: int

    @property
    def p_shot(self) -> float:
        """Probabilidad de error lógico en todo el experimento."""
        return self.errores / self.shots

    @property
    def p_ronda(self) -> float:
        """Error lógico por ronda: 1 - (1 - P)^(1/rondas)."""
        return 1 - (1 - self.p_shot) ** (1 / self.rondas)

    def intervalo_ronda(self, z: float = 1.96) -> tuple[float, float]:
        """Intervalo de confianza 95 % (Wilson) del error lógico por ronda.

        Obligatorio en cualquier hallazgo publicado (ver PUBLICAR.md): un número sin barra de
        error no sirve para la comunidad científica.
        """
        n, p = self.shots, self.p_shot
        centro = (p + z * z / (2 * n)) / (1 + z * z / n)
        margen = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
        a_ronda = lambda q: 1 - (1 - min(max(q, 0.0), 1.0)) ** (1 / self.rondas)
        return a_ronda(centro - margen), a_ronda(centro + margen)


def medir_error_logico(chip: Chip, d: int, rondas: int | None = None,
                       min_errores: int = 100, max_shots: int = 1_000_000,
                       lote: int = 20_000, semilla: int | None = None) -> Resultado:
    """Muestrea por lotes hasta juntar `min_errores` fallas o agotar `max_shots`."""
    circuito = construir_circuito(chip, d, rondas)
    # El decodificador se arma desde el modelo de errores del propio circuito
    decodificador = pymatching.Matching.from_detector_error_model(
        circuito.detector_error_model(decompose_errors=True))
    muestreador = circuito.compile_detector_sampler(seed=semilla)

    shots = errores = 0
    while errores < min_errores and shots < max_shots:
        n = min(lote, max_shots - shots)
        detecciones, observables = muestreador.sample(n, separate_observables=True)
        prediccion = decodificador.decode_batch(detecciones)
        errores += int(np.any(prediccion != observables, axis=1).sum())
        shots += n
    return Resultado(d, rondas or d, shots, errores)


def ajustar_lambda(resultados: list[Resultado], min_errores: int = 10):
    """Ajusta log(p_ronda) = a - d·ln(Λ)/2 con los puntos con suficientes errores.

    Λ ("lambda") es cuánto baja el error lógico cada vez que d sube en 2: la métrica que usa
    Google. Λ > 1 = debajo del umbral (agrandar el código ayuda).
    Devuelve (a, Λ) o None si hay menos de 2 puntos válidos.
    """
    pts = [(r.d, log(r.p_ronda)) for r in resultados if r.errores >= min_errores]
    if len(pts) < 2:
        return None
    ds, logs = map(np.array, zip(*pts))
    pendiente, a = np.polyfit(ds, logs, 1)
    return a, float(np.exp(-2 * pendiente))


def distancia_necesaria(a: float, lam: float, objetivo: float) -> int | None:
    """Menor d impar tal que el error extrapolado por ronda sea <= objetivo."""
    if lam <= 1:
        return None  # por encima del umbral: ningún tamaño alcanza
    d = ceil((a - log(objetivo)) / (log(lam) / 2))
    return max(3, d + (d % 2 == 0))
