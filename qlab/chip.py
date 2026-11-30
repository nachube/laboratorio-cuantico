"""Definición de un chip cuántico a partir de un archivo YAML (ver chips/)."""
from dataclasses import dataclass
from math import exp
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Chip:
    nombre: str
    error_2q: float        # error despolarizante tras cada compuerta de 2 qubits
    error_medicion: float  # probabilidad de invertir el resultado de una medición
    error_reset: float     # probabilidad de reset al estado equivocado
    T1_us: float = 1e9     # relajación de energía [µs]
    T2_us: float = 1e9     # coherencia de fase [µs]
    tiempo_idle_us: float = 0.0            # espera de los qubits de datos por ronda [µs]
    error_reposo_fijo: float | None = None  # si se define, pisa el cálculo desde T1/T2

    @classmethod
    def desde_yaml(cls, ruta: str | Path) -> "Chip":
        with open(ruta, encoding="utf-8") as f:
            return cls(**yaml.safe_load(f))

    @classmethod
    def uniforme(cls, p: float) -> "Chip":
        """Chip de juguete con todas las tasas = p (modelo estándar para medir umbrales)."""
        return cls(f"uniforme_p{p:g}", p, p, p, error_reposo_fijo=p)

    def error_reposo(self) -> float:
        """Error por ronda de un qubit en espera, derivado de T1/T2 (aproximación Pauli twirling).

        px = py = (1 - e^(-t/T1)) / 4
        pz      = (1 - e^(-t/T2)) / 2 - px
        Devuelve px + py + pz, que Stim usa como tasa despolarizante total.
        """
        if self.error_reposo_fijo is not None:
            return self.error_reposo_fijo
        t = self.tiempo_idle_us
        pxy = (1 - exp(-t / self.T1_us)) / 4
        pz = max((1 - exp(-t / self.T2_us)) / 2 - pxy, 0.0)
        return 2 * pxy + pz
