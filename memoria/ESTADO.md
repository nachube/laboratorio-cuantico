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
| T05 | Nivel 2: circuitos con ruido realista (Qiskit Aer) | claude | hecho | `qlab/nivel2_aer.py`; validado contra Stim; `experimentos/t05_tuna17_nivel2.py` compara con Tuna-17 real |
| T06 | Nivel 1: física de pulsos 1–2 qubits (QuTiP) | claude | hecho | `qlab/nivel1_pulsos.py` (1 qubit, 3 niveles, DRAG calibrado); `experimentos/t06_duracion_pulso.py` |
| T15 | Nivel 1 de 2 qubits: CZ por flujo + crosstalk ZZ (QuTiP) | claude | hecho | `qlab/nivel1_cz.py`, `experimentos/t15_cz_zz.py`: CZ ≈ 36–54 ns, error 2,5e-3 (tipo Tuna-17) / 6e-4 (actual_2026); ZZ 0,47–0,50 MHz explicaría el exceso de paridad de Tuna-17 (hipótesis) |
| T16 | Ajustar el modelo de Tuna-17 a los datos reales (error_2q, T1, error dependiente del estado) y poner a prueba hipótesis: ZZ estático vs. fase condicional de la CZ vs. otras | claude | hecho | El error lo dispara q2 solo (sus CZ con q4 y q5); ZZ estático descartado (≲ 0,03 MHz); firma de fuga de q2 a \|2⟩ en ~15 % de los shots. Detalle en bitácora claude 2026-11-30 17:35; `experimentos/t16_*.py`, `resultados/t16*` |
| T17 | Actualizar la nota de Tuna-17 con T16 (nueva versión; requiere aprobación) + prueba pendiente: fuga_cz con espera antes del X final + cadena que evite q2 | claude | hecho | publicado 2026-11-30 (aprobado por I.J.R.): `hallazgos/2026-11-30-tuna17-q2-error-de-paridad` — DOI 10.5281/zenodo.24697555. Cadena sin q2: error lógico a 8 rondas 22,8 % vs 31,8 % |
| T19 | Revisión de Codex a la nota de q2: experimentos que faltan y versión corregida de la nota (bajar el tono: «firma compatible con fuga», sin cuantificar 13–16 %) | claude | hecho | publicado 2026-11-30 (aprobado por I.J.R.): `hallazgos/2026-11-30-tuna17-barrera-entre-chequeos` — DOI 10.5281/zenodo.24703125. Una `barrier` entre los dos chequeos reduce el efecto; se retiran la cifra de fuga y «q2 defectuoso» |
| T20 | Decodificar con síndromes los datos de T19 (código d3 con y sin barrera): ¿mejora el error lógico decodificado? Sin hardware | claude | hecho | `experimentos/t20_decodificar.py`: MWPM con barrera 14,5 % (4 rondas) y 26,5 % (8 rondas) vs 23,0 % y 30,9 % sin barrera |
| T21 | Aviso a QuTech / soporte de Quantum Inspire con las observaciones y los DOI | claude | hecho | Aviso público publicado el 2026-12-01 con aprobación de I.J.R.: https://github.com/QuTech-Delft/quantuminspire/issues/556. El envío por correo NO fue aprobado: no escribirle a QuTech por mail. Revisar respuestas en ese hilo |
| T22 | Mapa del chip: la prueba de la barrera como programa para cualquier terna dato-ancilla-ancilla | claude | hecho | `experimentos/t22_mapa.py` y `t22_analizar.py`: de 50 ternas sólo q2 con q4,q5 mejora con barrera; en 11 la barrera empeora una ancilla 3-6 puntos. Publicado 2026-12-01 (aprobado por I.J.R.): `hallazgos/2026-12-01-tuna17-mapa-de-barreras` — DOI 10.5281/zenodo.24704878 |
| T23 | Repetir q2–q4–q5 días después, barrera parcial / `wait`, y distancia 5 con barrera | claude | hecho | `experimentos/t23_correr.py` y `t23_analizar.py` (21 trabajos, 2026-12-04): el efecto persiste igual que el 30-nov; un `wait(1)` (20 ns) sobre q2 entre sus dos CZ lo quita tanto como la barrera; en d5 la barrera sólo corrige q4 (MWPM 8 rondas 24,4 % → 17,4 %; 4 rondas sin cambio). Sin nota publicada todavía |
| T24 | d5: ¿separar las CZ consecutivas de cada dato baja también q5 y q6? | claude | hecho | `experimentos/t24_correr.py` y `t24_analizar.py` (10 trabajos): MWPM a 8 rondas, plano 22,6 %, `wait(1)` sólo en q2 14,3 %, `wait(1)` en q2, q3, q9 17,9 %, barrera tras cada chequeo 28,3 %. Las esperas no cambian q5 ni q6 |
| T25 | d5 de 1 ronda: ¿q5 y q6 leen mal por mediciones simultáneas o adelantadas? | claude | hecho | `experimentos/t25_correr.py` (10 trabajos): ni una barrera antes de medir ni medir primero las ancillas cambia q5/q6. Hipótesis descartadas; queda sin explicar por qué la ronda 1 lee peor en trabajos de 1 ronda que en los de 4–8 |
| T18 | Nivel 2 con ruido por par de qubits y fuga (para reproducir d3 y d5 de Tuna-17 a la vez) | claude | hecho | `qlab/nivel2_tuna.py`; calibrado en 1 ronda predice d5 (2-8 rondas) al 10 %; d3 r8 no predecible (q3 se derrumba en ese trabajo: deriva); \|0⟩ bien con parámetros por qubit. Tuna-17 tiene acopladores sintonizables (ver bitácora) |
| T07 | Ruido con crosstalk / errores correlacionados en nivel 3 | claude | hecho | qlab/nivel3_correlado.py: crosstalk 0,1 % duplica qubits/lógico, 0,3 % ×7; episodios TLS ~sin efecto |
| T08 | Paralelizar barridos con `sinter` | claude | hecho | qlab/paralelo.py (sinter, 30 núcleos); umbral.py migrado (d hasta 9 en 44 s) |
| T09 | Calibrar actual_2026 contra datos publicados de Willow (Λ≈2,1) — usar el dataset público de Google (memoria d=3/5/7, 420 configuraciones) en vez de hardware | claude | hecho | `chips/willow_2024.yaml` (ruido ×1,93 de actual_2026; ε d5/d7 ±8 %); análisis en bitácora |
| T12 | Quantum Inspire (QuTech, Tuna-17) como hardware real gratis | claude | hecho | `herramientas/qi_run.py`, D09; Bell en Tuna-17: 96,3 % |
| T14 | Deltakit #435: control con respuesta conocida del DEM de a pares + brecha Willow | claude | hecho | comentario publicado 2026-11-30 (issuecomment-7278954495); seguir respuestas |
| T13 | Experimento de corrección de errores chico (código de repetición) en Tuna-17 vs. nuestro simulador | claude | hecho | d5 mejor que d3 en el chip; límites: T1≈30 µs, lectura 0,8 µs, paridad con error dependiente del estado; modelo reproduce sólo d3 (bitácora 2026-11-30) |
| T10 | Sistema de publicación (GitHub + Zenodo), venv Windows, intervalos 95 % | claude | hecho | `PUBLICAR.md`, `herramientas/publicar.py` |
| T11 | Primer hallazgo: nota técnica "Código de repetición en Tuna-17" | claude | hecho | publicado 2026-11-30 (aprobado por I.J.R.): https://github.com/nachube/laboratorio-cuantico/releases/tag/hallazgo-2026-11-30-tuna17-codigo-repeticion — DOI 10.5281/zenodo.24691312 |
