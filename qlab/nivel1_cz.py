"""Nivel 1, dos qubits: compuerta CZ por flujo entre dos transmones acoplados, y crosstalk ZZ.

Modelo (dos transmones de 3 niveles, acople capacitivo fijo J, siempre encendido):
  H(t) = Δ(t)·n_a + (α_a/2)·a†a†aa + (α_b/2)·b†b†bb + J·(a†b + a b†)
en el marco que rota a la frecuencia del qubit b. Δ(t) = f_a − f_b: el qubit a se sintoniza con
flujo. En reposo Δ = Δ0 (≈ 1 GHz). Para la CZ se lo baja hasta Δ ≈ −α_a, donde |11⟩ es resonante
con |20⟩: |11⟩ da una vuelta completa por |20⟩ y vuelve con fase −1 (eso es la CZ).

Crosstalk ZZ: como J nunca se apaga, la energía de |11⟩ no es la suma de |10⟩ y |01⟩. La
diferencia ζ = E11 − E10 − E01 + E00 hace que un qubit "sienta" en qué estado está su vecino
(gira en Z a ritmo ζ cuando el vecino está en |1⟩). Es una fuente clásica de error que depende
del estado de los vecinos.

Unidades: tiempo en ns, frecuencias angulares en rad/ns; entradas y salidas "humanas" en GHz/MHz.
"""
from dataclasses import dataclass, field

import numpy as np
import qutip as qt
from scipy.optimize import minimize

from .nivel1_pulsos import Transmon

N = 3
a = qt.tensor(qt.destroy(N), qt.qeye(N))
b = qt.tensor(qt.qeye(N), qt.destroy(N))
na, nb = a.dag() * a, b.dag() * b
COMP = [i * N + j for i in (0, 1) for j in (0, 1)]  # índices de |00⟩,|01⟩,|10⟩,|11⟩ (a primero)
DOS_PI = 2 * np.pi


@dataclass(frozen=True)
class Par:
    """Dos transmones acoplados. a: sintonizable (el de frecuencia más alta)."""
    qa: Transmon = field(default_factory=Transmon)
    qb: Transmon = field(default_factory=Transmon)
    detuning_ghz: float = 1.0  # f_a − f_b en reposo
    J_mhz: float = 10.0

    @property
    def J(self) -> float:
        return DOS_PI * self.J_mhz * 1e-3

    def H_fijo(self):
        return (self.qa.alfa / 2 * a.dag() * a.dag() * a * a + self.qb.alfa / 2 * b.dag() * b.dag() * b * b
                + self.J * (a.dag() * b + a * b.dag()))

    def colapsos(self) -> list:
        ops = []
        for q, op in ((self.qa, a), (self.qb, b)):
            T1, T2 = q.T1_us * 1e3, min(q.T2_us, 2 * q.T1_us) * 1e3
            g_phi = max(1 / T2 - 1 / (2 * T1), 0.0)
            ops += [np.sqrt(1 / T1) * op, np.sqrt(2 * g_phi) * op.dag() * op]
        return ops


# ---------- crosstalk ZZ ----------

def zz_mhz(p: Par, detuning_ghz: float | None = None) -> float:
    """ZZ estático [MHz] por diagonalización exacta (estados vestidos ↔ estados desnudos)."""
    D = DOS_PI * (p.detuning_ghz if detuning_ghz is None else detuning_ghz)
    vals, vecs = (p.H_fijo() + D * na).eigenstates()
    E = {}
    for k in COMP:  # para cada estado desnudo, el autoestado con más solapamiento
        E[k] = vals[int(np.argmax([abs(v.full()[k, 0]) for v in vecs]))]
    zeta = E[COMP[3]] - E[COMP[2]] - E[COMP[1]] + E[COMP[0]]
    return zeta / DOS_PI * 1e3


def zz_perturbativo_mhz(p: Par, detuning_ghz: float | None = None) -> float:
    """Fórmula de segundo orden: ζ = 2J²(α_a+α_b) / ((Δ+α_a)(Δ−α_b)), todo en GHz."""
    D = p.detuning_ghz if detuning_ghz is None else detuning_ghz
    J, aa, ab = p.J_mhz * 1e-3, p.qa.anarmonicidad_mhz * 1e-3, p.qb.anarmonicidad_mhz * 1e-3
    return 2 * J**2 * (aa + ab) / ((D + aa) * (D - ab)) * 1e3


def error_paridad_por_zz(zz: float, t_ns: float, vecinos_en_1: int) -> float:
    """Probabilidad de leer mal una paridad H–CZ–CZ–H si la ancilla, en superposición durante
    t_ns, gira por ZZ con `vecinos_en_1` vecinos excitados: P = sin²(π·ζ·t·n). Supone que la
    fase con los vecinos en |0⟩ está calibrada (por eso sólo cuenta cuando están en |1⟩)."""
    return float(np.sin(np.pi * zz * 1e-3 * t_ns * vecinos_en_1) ** 2)


# ---------- compuerta CZ ----------

def trayectoria(p: Par, rampa_ns: float, meseta_ns: float, eps_mhz: float):
    """Δ(t): rampa coseno desde Δ0 hasta Δ* = −α_a + eps, meseta, y vuelta. Devuelve (Δ(t), T)."""
    D0 = DOS_PI * p.detuning_ghz
    Ds = -p.qa.alfa + DOS_PI * eps_mhz * 1e-3
    T = 2 * rampa_ns + meseta_ns

    def D(t):
        if t <= 0 or t >= T:
            s = 0.0
        elif t < rampa_ns:
            s = (1 - np.cos(np.pi * t / rampa_ns)) / 2
        elif t <= rampa_ns + meseta_ns:
            s = 1.0
        else:
            s = (1 + np.cos(np.pi * (t - rampa_ns - meseta_ns) / rampa_ns)) / 2
        return D0 + (Ds - D0) * s

    return D, T


def _canal(p: Par, rampa_ns, meseta_ns, eps_mhz, decoherencia: bool):
    D, T = trayectoria(p, rampa_ns, meseta_ns, eps_mhz)
    S = qt.propagator([p.H_fijo(), [na, lambda t: D(t)]], T, c_ops=p.colapsos() if decoherencia else [],
                      options={"atol": 1e-10, "rtol": 1e-8, "max_step": min(rampa_ns, 5) / 10,
                               "nsteps": 1_000_000})
    S = (S if S.issuper else qt.to_super(S)).full()
    d = N * N

    def E(m4):  # canal restringido al subespacio computacional (4×4 → 4×4)
        rho = np.zeros((d, d), dtype=complex)
        rho[np.ix_(COMP, COMP)] = m4
        out = (S @ rho.reshape(-1, order="F")).reshape(d, d, order="F")
        return out[np.ix_(COMP, COMP)]

    return E, T


def evaluar_cz(p: Par, rampa_ns: float, meseta_ns: float, eps_mhz: float = 0.0,
               decoherencia: bool = True) -> dict:
    """Error medio de la CZ (con correcciones Z virtuales locales gratis), fuga y fase condicional."""
    E, T = _canal(p, rampa_ns, meseta_ns, eps_mhz, decoherencia)
    base = np.eye(4)
    choi = sum(np.kron(E(np.outer(base[i], base[j])), np.outer(base[i], base[j]))
               for i in range(4) for j in range(4)) / 4
    fuga = 1 - np.mean([np.real(np.trace(E(np.outer(base[i], base[i])))) for i in range(4)])
    # fase condicional: arg(U00·U11 / (U01·U10)) a partir de los elementos diagonales del canal
    # E(|i⟩⟨0|)[i,0] ≈ U_ii·U_00*  (exacto sin decoherencia)
    c = [E(np.outer(base[i], base[0]))[i, 0] for i in range(4)]
    fase_cond = float(np.angle(c[3] * c[0].conjugate() / (c[1] * c[2])) % DOS_PI)

    def infid(f):
        U = np.diag([1, np.exp(1j * f[1]), np.exp(1j * f[0]), -np.exp(1j * (f[0] + f[1]))])
        psi = sum(np.kron(U[:, i], base[i]) for i in range(4)) / 2
        F_pro = np.real(psi.conj() @ choi @ psi)
        return 1 - (4 * F_pro + 1 - fuga) / 5  # Wood & Gambetta (2018), con fuga

    f0 = [-np.angle(c[2]), -np.angle(c[1])]  # arranque cerca de las fases locales
    r = minimize(infid, f0, method="Nelder-Mead", options={"xatol": 1e-8, "fatol": 1e-12})
    return {"rampa_ns": rampa_ns, "meseta_ns": meseta_ns, "eps_mhz": eps_mhz, "duracion_ns": T,
            "error": float(r.fun), "fuga": float(fuga), "fase_cond_rad": fase_cond}


def calibrar_cz(p: Par, rampa_ns: float) -> dict:
    """Busca meseta y desintonía que minimizan el error sin decoherencia (como en un chip real)."""
    meseta0 = max(np.pi / (np.sqrt(2) * p.J) - rampa_ns, 1.0)  # una vuelta completa |11⟩↔|20⟩

    def costo(x):
        if not 0.1 < x[0] < 200 or abs(x[1]) > 100:  # fuera de lo físico: descartar
            return 1.0
        return evaluar_cz(p, rampa_ns, x[0], x[1], decoherencia=False)["error"]

    mejor = None
    for eps0 in (0.0, -5.0, 5.0):  # varios arranques: el paisaje tiene mínimos locales
        r = minimize(costo, [meseta0, eps0], method="Nelder-Mead",
                     options={"xatol": 1e-4, "fatol": 1e-10, "maxiter": 400})
        if mejor is None or r.fun < mejor.fun:
            mejor = r
    return {"meseta_ns": float(mejor.x[0]), "eps_mhz": float(mejor.x[1])}
