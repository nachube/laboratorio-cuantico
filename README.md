# Laboratorio Cuántico Virtual

Emula chips cuánticos para probar ideas sin hardware. Agentes: leer `AGENTS.md` primero.

## Niveles
| Nivel | Qué emula | Escala | Herramienta | Estado |
|---|---|---|---|---|
| 1 | Física de pulsos, T1/T2, crosstalk | 1–5 qubits | QuTiP | pendiente (T06) |
| 2 | Circuitos con ruido realista | ~15–25 qubits | Qiskit Aer | pendiente (T05) |
| 3 | Corrección de errores (surface code) | miles de qubits | Stim + PyMatching | **listo** |

## Uso
```powershell
python -m venv .venv; .\.venv\Scripts\python -m pip install -r requirements.txt   # una sola vez
.\.venv\Scripts\python -m pytest tests -q                 # chequeos físicos
.\.venv\Scripts\python -m experimentos.umbral             # dónde está el umbral
.\.venv\Scripts\python -m experimentos.comparar_chips     # costo de un qubit lógico por chip
```
Hallazgos publicados: `hallazgos/INDICE.md`. Cómo se publica: `PUBLICAR.md`.
Cómo citar: `CITATION.cff`. Licencias: código MIT, hallazgos CC BY 4.0.
Para probar un chip nuevo: copiar un `chips/*.yaml`, cambiar parámetros y correr `comparar_chips`.

## Estructura
- `qlab/` — motor de simulación · `chips/` — parámetros físicos · `experimentos/` — scripts
- `resultados/` — CSV y gráficos · `memoria/` — coordinación entre agentes
