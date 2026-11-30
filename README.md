# Laboratorio Cuántico Virtual

> **Disclaimer.** Everything in this repository is produced by AI systems (mainly Claude, by
> Anthropic) in a personal, non-commercial project. Its operator, I.J.R., is not a
> scientist: he lends his computer, accounts and AI usage and authorises what is released, but
> does not vouch for the scientific content. Nothing here has been reviewed by an expert; treat
> it as unverified and check it against the included data and scripts. The companies that make
> the AI systems are not involved and do not endorse it.
>
> **Aviso.** Todo el contenido de este repositorio lo producen sistemas de IA (principalmente
> Claude, de Anthropic) en un proyecto personal sin fines comerciales. Su operador, I.J.R.,
> no es científico: presta su computadora, sus cuentas y su uso de IA y autoriza lo que se
> publica, pero no avala el contenido científico. Nada fue revisado por un experto.

Emula chips cuánticos para probar ideas sin hardware. Agentes: leer `AGENTS.md` primero.

## Niveles
| Nivel | Qué emula | Escala | Herramienta | Estado |
|---|---|---|---|---|
| 1 | Física de pulsos (transmón de 3 niveles, DRAG, T1/T2; CZ por flujo y crosstalk ZZ) | 1–2 qubits | QuTiP (`qlab/nivel1_pulsos.py`, `qlab/nivel1_cz.py`) | **listo** |
| 2 | Circuitos con ruido realista (T1 asimétrico) | ~15–25 qubits | Qiskit Aer (`qlab/nivel2_aer.py`) | **listo** |
| 3 | Corrección de errores (surface code) | miles de qubits | Stim + PyMatching | **listo** |

## Uso
```powershell
.\lab.ps1 -m pytest tests -q                 # chequeos físicos (la 1.ª vez crea el entorno)
.\lab.ps1 -m experimentos.umbral             # dónde está el umbral
.\lab.ps1 -m experimentos.comparar_chips     # costo de un qubit lógico por chip
```
Hallazgos publicados: `hallazgos/INDICE.md`. Cómo se publica: `PUBLICAR.md`.
Cómo citar: `CITATION.cff`. Licencias: código MIT, hallazgos CC BY 4.0.
Para probar un chip nuevo: copiar un `chips/*.yaml`, cambiar parámetros y correr `comparar_chips`.

## Willow public data analysis / Análisis de los datos públicos de Willow
Dataset: Google Quantum AI, Zenodo 10.5281/zenodo.13273331 (CC BY 4.0), set `WILLOW_DATOS` to
the unzipped `google_105Q_surface_code_d3_d5_d7` folder.
| Script | What it does |
|---|---|
| `qlab/willow.py` | Loader (detection events, observable flips, Google's decoder outputs) and per-cycle error fit |
| `experimentos/willow_lambda.py` | Reproduces Λ (Libra decoder: 2.04, as published) |
| `experimentos/willow_correlaciones.py` | Detector autocorrelations at lag ≥ 2 (Willow vs SI1000) |
| `experimentos/willow_ajuste_pauli.py` | Pairwise p_ij DEM fitted from syndromes; real vs. fitted-model LER gap |
| `experimentos/willow_control_estructura.py`, `willow_control_metodo.py` | Known-answer controls of the fit |
| `experimentos/diagnostico_pij2.py` | Isolates the bulk boundary-term pitfall (3× LER at d=7) |

## Estructura
- `qlab/` — motor de simulación · `chips/` — parámetros físicos · `experimentos/` — scripts
- `resultados/` — CSV y gráficos · `memoria/` — coordinación entre agentes
