"""Lectura y decodificación del dataset público de Willow (Google Quantum AI).

Fuente: "Data for 'Quantum error correction below the surface code threshold'",
Zenodo 10.5281/zenodo.13273331, licencia CC BY 4.0. Los datos NO se versionan (5,4 GB):
viven en la carpeta indicada por la variable de entorno WILLOW_DATOS.

Estructura: <parche>/<base X|Z>/r<rondas>/ con detection_events.b8, obs_flips_actual.b8,
circuit_ideal.stim, circuit_noisy_si1000.stim, metadata.json y decoding_results/ de Google.
"""
import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pymatching
import stim

# Carpeta del dataset (fuera del repo). Por defecto, en la carpeta personal del usuario;
# se cambia con la variable de entorno WILLOW_DATOS. Nunca escribir acá una ruta absoluta propia.
DATOS = Path(os.environ.get(
    "WILLOW_DATOS", Path.home() / "datos-cuanticos" / "willow" / "google_105Q_surface_code_d3_d5_d7"))


@dataclass(frozen=True)
class Instancia:
    """Un experimento: un parche de qubits, una base y una cantidad de ciclos."""
    carpeta: Path
    parche: str
    base: str
    distancia: int
    rondas: int
    shots: int


def listar(datos: Path = DATOS) -> list[Instancia]:
    """Todas las instancias del dataset, ordenadas por parche, base y rondas."""
    salida = []
    for meta in datos.glob("*/*/r*/metadata.json"):
        m = json.loads(meta.read_text())
        c = meta.parent
        salida.append(Instancia(c, c.parent.parent.name, m["basis"], m["distance"],
                                m["rounds"], m["shots"]))
    return sorted(salida, key=lambda i: (i.parche, i.base, i.rondas))


def cargar(inst: Instancia) -> tuple[stim.Circuit, np.ndarray, np.ndarray]:
    """Devuelve (circuito ideal, detecciones [shots × detectores], flips reales [shots])."""
    circ = stim.Circuit.from_file(inst.carpeta / "circuit_ideal.stim")
    det = stim.read_shot_data_file(path=str(inst.carpeta / "detection_events.b8"), format="b8",
                                   num_detectors=circ.num_detectors)
    obs = stim.read_shot_data_file(path=str(inst.carpeta / "obs_flips_actual.b8"), format="b8",
                                   num_observables=1)
    return circ, det, obs[:, 0]


def errores_pymatching(inst: Instancia, det: np.ndarray, obs: np.ndarray) -> int:
    """Decodifica con PyMatching usando el modelo de ruido SI1000 que trae el dataset."""
    ruidoso = stim.Circuit.from_file(inst.carpeta / "circuit_noisy_si1000.stim")
    m = pymatching.Matching.from_detector_error_model(
        ruidoso.detector_error_model(decompose_errors=True))
    return int((m.decode_batch(det)[:, 0] != obs).sum())


def errores_google(inst: Instancia, obs: np.ndarray, via: str) -> int:
    """Errores lógicos del decodificador de Google ya incluido en el dataset (para comparar)."""
    pred = stim.read_shot_data_file(
        path=str(inst.carpeta / "decoding_results" / via / "obs_flips_predicted.b8"),
        format="b8", num_observables=1)
    return int((pred[:, 0] != obs).sum())


def error_por_ciclo(rondas: list[int], errores: list[int], shots: list[int]) -> float:
    """Ajuste estándar (paper de Google): la fidelidad lógica F = 1 - 2·P decae como
    F(r) = A·(1 - 2ε)^r. Se ajusta ln F contra r y se despeja ε (error lógico por ciclo)."""
    r = np.array(rondas, float)
    f = 1 - 2 * np.array(errores) / np.array(shots)
    ok = f > 0.05  # puntos casi aleatorios no aportan información
    pendiente, _ = np.polyfit(r[ok], np.log(f[ok]), 1)
    return float((1 - np.exp(pendiente)) / 2)
