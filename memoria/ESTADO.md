# Estado del proyecto

Objetivo: laboratorio virtual para emular chips cuánticos y responder preguntas del tipo
"si mejoro X, ¿cuánto gano?". Tres niveles de simulación (ver `README.md`).

## Tablero de tareas
| ID | Tarea | Dueño | Estado | Resultado |
|---|---|---|---|---|
| T01 | Estructura del proyecto + protocolo multi-agente | claude | hecho | `AGENTS.md`, `memoria/` |
| T02 | Nivel 3: memoria de surface code con Stim + PyMatching | claude | hecho | `qlab/nivel3_qec.py` |
| T03 | Experimento de umbral (barrido p × d) | claude | hecho | `experimentos/umbral.py` |
| T04 | Comparar chips: qubits físicos por qubit lógico | claude | hecho | `experimentos/comparar_chips.py` |
| T05 | Nivel 2: circuitos con ruido realista (Qiskit Aer) | — | libre | |
| T06 | Nivel 1: física de pulsos 1–2 qubits (QuTiP) | — | libre | |
| T07 | Ruido con crosstalk / errores correlacionados en nivel 3 | — | libre | |
| T08 | Paralelizar barridos con `sinter` | — | libre | |
| T09 | Calibrar actual_2026 contra datos publicados de Willow (Λ≈2,1) | — | libre | |
| T10 | Sistema de publicación (GitHub + Zenodo), venv Windows, intervalos 95 % | claude | hecho | `PUBLICAR.md`, `herramientas/publicar.py` |
| T11 | Primer hallazgo publicable (candidato: T07+T09 → presupuesto de error calibrado) | — | libre | depende de T07 y T09 |
