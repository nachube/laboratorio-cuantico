"""Nivel 1: física de pulsos de un transmón, simulada con QuTiP.

Un transmón no es un qubit perfecto: es un oscilador levemente anarmónico, con un tercer nivel
|2⟩ apenas α ≈ −300 MHz por debajo de la transición |0⟩↔|1⟩. Un pulso de microondas corto
(ancho en frecuencia) "se filtra" a |2⟩ (fuga) y además el qubit decae (T1) y pierde fase (T2)
mientras dura el pulso. Este módulo calcula el error real de una compuerta X según la duración
del pulso, con y sin la corrección DRAG (Motzoi et al., PRL 103, 110501, 2009).

Unidades: tiempo en ns, frecuencias angulares en rad/ns. Marco rotante a la frecuencia del qubit:
  H(t) = (α/2)·a†a†aa + Ωx(t)·(a + a†)/2 + Ωy(t)·i(a† − a)/2
  Ωx: gaussiana truncada de área π;  Ωy = −β·Ωx'(t)/α  (DRAG; β = 0 lo apaga)
Decoherencia (Lindblad): √(1/T1)·a  y  √(2/Tφ)·a†a,  con 1/Tφ = 1/T2 − 1/(2·T1).
"""
from dataclasses import dataclass

import numpy as np
import qutip as qt
from scipy.optimize import minimize

N = 3  # niveles del transmón que se simulan (|0⟩, |1⟩, |2⟩)
a = qt.destroy(N)
X_IDEAL = np.array([[0, 1], [1, 0]], dtype=complex)


@dataclass(frozen=True)
class Transmon:
    anarmonicidad_mhz: float = -300.0
    T1_us: float = 1e9  # 1e9 = sin decoherencia
    T2_us: float = 1e9

    @property
    def alfa(self) -> float:  # rad/ns
        return 2 * np.pi * self.anarmonicidad_mhz * 1e-3

    def colapsos(self) -> list:
        T1, T2 = self.T1_us * 1e3, min(self.T2_us, 2 * self.T1_us) * 1e3
        g_phi = max(1 / T2 - 1 / (2 * T1), 0.0)
        return [np.sqrt(1 / T1) * a, np.sqrt(2 * g_phi) * a.dag() * a]


def pulso(duracion_ns: float):
    """Gaussiana truncada en ±2σ (σ = duración/4), desplazada para empezar y terminar en 0,
    normalizada a área π (compuerta X). Devuelve Ωx(t) y su derivada."""
    s, t0 = duracion_ns / 4, duracion_ns / 2
    g0 = np.exp(-2.0)  # valor de la gaussiana en el borde (±2σ)
    area = np.sqrt(2 * np.pi) * s * _erf_2sig() - g0 * duracion_ns
    amp = np.pi / area

    def omega(t):
        return amp * (np.exp(-((t - t0) ** 2) / (2 * s**2)) - g0)

    def domega(t):
        return amp * np.exp(-((t - t0) ** 2) / (2 * s**2)) * (-(t - t0) / s**2)

    return omega, domega


def _erf_2sig() -> float:
    from math import erf, sqrt
    return erf(2 / sqrt(2))  # fracción del área gaussiana dentro de ±2σ


def hamiltoniano(tr: Transmon, duracion_ns: float, beta: float, escala: float = 1.0, delta: float = 0.0):
    """escala: ajuste fino de amplitud; delta: desintonía del pulso [rad/ns] (compensa el
    corrimiento Stark). Ambos se calibran en hardware real; ver calibrar()."""
    om, dom = pulso(duracion_ns)
    H0 = delta * a.dag() * a + tr.alfa / 2 * a.dag() * a.dag() * a * a
    Hx, Hy = (a + a.dag()) / 2, 1j * (a.dag() - a) / 2
    return [H0, [Hx, lambda t: escala * om(t)], [Hy, lambda t: -beta * escala * dom(t) / tr.alfa]]


def canal_qubit(tr: Transmon, duracion_ns: float, beta: float = 1.0, escala: float = 1.0, delta: float = 0.0):
    """Superoperador del pulso restringido al subespacio del qubit: función ρ(2×2) → ρ(2×2).
    Lo que se fuga a |2⟩ simplemente falta en la salida (traza < 1), y cuenta como error."""
    S = qt.propagator(hamiltoniano(tr, duracion_ns, beta, escala, delta), duracion_ns, c_ops=tr.colapsos(),
                      options={"atol": 1e-10, "rtol": 1e-8, "max_step": duracion_ns / 50})
    S = S.full() if S.issuper else qt.to_super(S).full()

    def E(rho2):
        rho = np.zeros((N, N), dtype=complex)
        rho[:2, :2] = rho2
        out = (S @ rho.reshape(-1, order="F")).reshape(N, N, order="F")
        return out[:2, :2]

    return E, S


# 6 estados de Pauli (forman un 2-diseño): promediar sobre ellos da la fidelidad media exacta
_ESTADOS = [np.array(v, dtype=complex) / np.linalg.norm(v)
            for v in ([1, 0], [0, 1], [1, 1], [1, -1], [1, 1j], [1, -1j])]


def _rz(phi):
    return np.diag([1, np.exp(1j * phi)])


def evaluar(tr: Transmon, duracion_ns: float, beta: float = 1.0, escala: float = 1.0,
            delta: float = 0.0) -> dict:
    """Error medio de la compuerta X (1 − fidelidad media) y fuga media fuera del qubit.
    Se permiten rotaciones Z virtuales antes y después (gratis en hardware real)."""
    E, _ = canal_qubit(tr, duracion_ns, beta, escala, delta)
    salidas = [E(np.outer(v, v.conj())) for v in _ESTADOS]

    def infidelidad(fases):
        U = _rz(fases[0]) @ X_IDEAL @ _rz(fases[1])
        f = 0.0
        for v, rho in zip(_ESTADOS, salidas):
            # Corregir con Rz virtuales antes/después equivale a comparar contra U = Rz·X·Rz:
            # el promedio sobre un 2-diseño no cambia al rotar los estados de entrada.
            w = U @ v
            f += np.real(w.conj() @ rho @ w)
        return 1 - f / len(_ESTADOS)

    mejor = minimize(infidelidad, [0.0, 0.0], method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-10})
    fuga = 1 - np.mean([np.real(np.trace(r)) for r in salidas])
    return {"duracion_ns": duracion_ns, "beta": beta, "escala": escala, "delta": delta,
            "error": float(mejor.fun), "fuga": float(fuga)}


def calibrar(tr: Transmon, duracion_ns: float, drag: bool = True) -> dict:
    """Ajusta amplitud, desintonía (y β si drag) para minimizar el error SIN decoherencia, como
    se calibra un chip real. Devuelve los parámetros; evaluarlos luego con el T1/T2 que se quiera."""
    coherente = Transmon(tr.anarmonicidad_mhz)

    def costo(x):  # x = (escala, delta, beta)
        return evaluar(coherente, duracion_ns, x[2] if drag else 0.0, x[0], x[1])["error"]

    r = minimize(costo, [1.0, 0.0, 1.0], method="Nelder-Mead",
                 options={"xatol": 1e-7, "fatol": 1e-12, "maxiter": 600})
    return {"beta": float(r.x[2]) if drag else 0.0, "escala": float(r.x[0]), "delta": float(r.x[1])}


def decaimiento_T1(tr: Transmon, t_ns: float) -> float:
    """Población de |1⟩ tras esperar t_ns partiendo de |1⟩ (control: debe ser e^(−t/T1))."""
    r = qt.mesolve(0 * a.dag() * a, qt.basis(N, 1) * qt.basis(N, 1).dag(), [0, t_ns], c_ops=tr.colapsos())
    return float(np.real(r.states[-1][1, 1]))
