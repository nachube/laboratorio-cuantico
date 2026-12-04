# Bitácora — Claude

## 2026-09-26
- Armé estructura, protocolo (`AGENTS.md`) y nivel 3 (T01–T04).
- Tests y experimentos corridos en la VM Linux de Cowork (Python 3.10, stim 1.16, pymatching 2.4).
- Tests: 4/4 OK. Umbral (ruido uniforme): las curvas d=3/5/7 se cruzan en p ≈ 1,1 %.
- comparar_chips (objetivo 1e-12/ronda): actual_2026 Λ=3,2 → d=41, 3.361 qubits/lógico;
  mejorado_2x Λ=5,9 → d=27, 1.457; mejorado_10x Λ≈30 → d=15, 449 (ajuste con sólo 2 puntos).
- Ojo: Willow midió Λ≈2,1; nuestro modelo da 3,2 → es optimista (falta leakage, crosstalk). Ver T07/T09.
- Nota Windows: los PNG salieron como hardlink en la carpeta montada; `cp`+`mv` lo resuelve.

## 2026-11-29
- T10: sistema de publicación (PUBLICAR.md, hallazgos/PLANTILLA.md, herramientas/publicar.py,
  CITATION.cff, .zenodo.json, LICENSE), intervalos Wilson 95 %, 9 tests OK en Windows.
- Entorno Python movido fuera de Google Drive (`%USERPROFILE%\.venvs\laboratorio-cuantico`),
  se usa con `.\lab.ps1`. Git inicializado (rama main). GitHub CLI instalado con winget.
- Borré el `.env` de IBM (estaba vacío; IBM prohibido, ver D04).
- GitHub conectado (usuario nachube). Repo público: https://github.com/nachube/laboratorio-cuantico
- Zenodo activado para nachube/laboratorio-cuantico (cuenta Zenodo vía GitHub). Cada release → DOI.
  Ojo: si el login de Zenodo con GitHub da "Permission required", entrar por zenodo.org/login/.
- T12: Quantum Inspire listo (SDK 4.2, `qi login` hecho, sesión en %USERPROFILE%\.quantuminspire).
  Backends: QX emulador (id 1), Tuna-5 (4), Ry (5), Tuna-9 (6), Tuna-17 (7). Bell en Tuna-17 OK.
- `lab.ps1` ahora fuerza UTF-8 (PYTHONUTF8=1): sin eso fallaba al imprimir ✓/→ redirigido.
- IBM descartado: cuenta trial vencida, prohibida (D04). Otro repositorio del operador pasado a privado.

## 2026-11-30 — T09 (datos de Willow)
- Dataset: Zenodo 10.5281/zenodo.13273331 (CC BY 4.0), MD5 verificado, en
  C:\Users\usuario\datos-cuanticos\willow\ (fuera del repo). 420 instancias, hasta 250 rondas.
- VALIDACIÓN de la cañería (experimentos/willow_lambda.py): con el decodificador Libra incluido
  en el dataset sale Λ=2,04 (d3→d5 y d5→d7), igual al 2,04±0,02 publicado; ε7=0,165 % (paper
  0,171±0,003; diferencia atribuible al método de ajuste, sin pesos). PyMatching+SI1000 propio:
  Λ≈1,55–1,60, ε7=0,42 % (decodificador más simple, esperado).
- SEÑAL NO-PAULI (experimentos/willow_correlaciones.py, d7, 250 rondas): la correlación del
  mismo estabilizador a lag>=2 NO es cero: 4,2e-3±3e-4 (lag 2) → 1,5e-3 (lag 15). Control
  simulado SI1000: 0 dentro del error (estimador validado). Vecinos: ~1/3 de eso. Lejanos:
  ~60× menor → el efecto es LOCAL, no una deriva global del chip.
- ORIGEN DE LA MESETA (experimentos/willow_memoria.py), base X: meseta plana 1,0e-3 hasta lag
  200; 27 % deriva lenta entre tandas de 1000 shots; 63 % "episodios": 0,10 % de los pares
  (shot, estabilizador) donde el estabilizador dispara ~33 % de las rondas (máx. 50 % = azar
  puro durante TODO el shot). Base Z: meseta 3× menor, episodios 16× más raros (6e-5).
  Además hay una componente que decae en ~10–20 rondas (lag 2→50) aún sin explicar.
- NO determinado todavía: (1) si los episodios se agrupan en el tiempo (qubit "malo" por un
  rato, p. ej. TLS) o en el espacio dentro de un shot (impacto de alta energía / fuga);
  (2) cuánto aportan a ε7 y a Λ (rehacer el ajuste excluyendo shots con episodio);
  (3) d3 y d5; (4) novedad: revisar el suplemento del paper de Google antes de afirmar nada.
- Ojo técnico: pasar código con acentos por stdin de PowerShell los rompe ("?"): usar write_file.

## 2026-11-30 (madrugada) — T09 paso 4: episodios (experimentos/willow_episodios.py)
- RESULTADO NEGATIVO (importante): los "episodios" NO explican el error lógico. Sacando los shots
  con episodio (0,04–1,4 % de los shots), ε cambia −0,1 % ± 1,6 % en d7, +0,1 % ± 0,9 % en d5;
  Λ5/7 pasa de 2,059 ± 0,026 a 2,054 ± 0,028. (Libra, rondas >= 90. Ojo: con ese rango el ajuste
  de d3 es poco fiable — F muy chica — y da Λ3/5=1,74; con todas las rondas da 2,04.)
- Qué SON los episodios: (a) siempre los mismos lugares físicos del chip, en códigos distintos:
  estabilizadores (8,4),(8,6),(9,5) [rodean al qubit de datos (8,5)] y (10,8),(11,9); top-3
  estabilizadores = 55–98 % de los episodios de cada parche; (b) intermitentes en el tiempo:
  aparecen en algunas tandas de 5.000 shots y en otras no (p. ej. d7 X r=250:
  [1,2,1,0,1,95,130,581,94,1]), y las tandas malas cambian de un dataset a otro; (c) el
  estabilizador ya está mal desde la primera ronda del shot (26 % de detección al inicio y al
  final, vs 7,9 % normal). Compatible con el "TLS transitorio" que Google menciona al pasar
  (Sec. III) — qubits puntuales que se degradan por ratos. No es fuga que empieza en el shot.
- LO UNIVERSAL (willow_memoria en las 28 instancias de r=250): la correlación del mismo
  estabilizador a lag 2 es ~3,0e-3 (d3), 3,3e-3 (d5), 3,9e-3 (d7), cae a ~1,2e-3 en lag 10 y a
  ~3e-4 en lag 50; en d3 llega a 0 en lag 200. Control SI1000 = 0. O sea: hay una componente
  que decae en ~10–20 ciclos presente en TODOS los parches. Ésa es la candidata a fuga /
  ruido lento, y todavía no medimos cuánto pesa en ε.
- Trabajo previo (suplemento de Google, arXiv 2408.13687): NO publican correlaciones a lag >= 2
  para los datos de 105 qubits; su presupuesto de error sobreestima Λ en ~20 % ("la mayoría
  pero no todos los efectos"); las ráfagas sólo las analizan en el código de repetición.
- PRÓXIMO (paso 5): medir el peso de la componente de 10–20 ciclos en ε. Idea: agregar al
  simulador un proceso tipo fuga (estado oculto por qubit con vida media τ que vuelve aleatorios
  a sus estabilizadores), ajustar amplitud y τ a la curva de correlación medida, y ver cuánto
  baja Λ con el mismo decodificador. Diseño = tarea para Fable.

## 2026-11-30 (06:00) — T09 paso 5: peso lógico de la "memoria" y control del método
- 5b (experimentos/willow_memoria_fallas.py, r=110, sin modelo físico): a igual cantidad de
  detecciones, los shots con más repeticiones del mismo estabilizador a lag 2–20 NO fallan más
  que lo esperable: d5 real +0,09 % ± 0,15 % (línea de base simulada +0,47 % ± 0,15 %);
  d7 real +0,74 % ± 0,29 % (base +0,64 % ± 0,27 %). → La memoria temporal medida parece
  BENIGNA para el experimento de memoria (cadenas "tipo tiempo", como errores de lectura).
  Reserva: a r=110 la falla ya es 30–40 % (cerca de la saturación), poca sensibilidad.
- 5a (experimentos/willow_ajuste_pauli.py): intento de medir la brecha contra "el mejor modelo
  Pauli sin memoria" ajustando un DEM de a pares (p_ij) a los datos. DESCARTADO: el control
  5c (experimentos/willow_control_metodo.py) muestra que el método está sesgado. Aplicado a
  datos Pauli puros (SI1000 ×2,3), el modelo ajustado falla +24 % (d5) y +50 % (d7) MÁS que
  los datos de los que salió. Causa probable: los errores de 4 detectores (Y, CZ) reparten su
  correlación sobre aristas que no les corresponden. Los números de 5a NO se usan.
  LECCIÓN: todo método de ajuste se prueba primero sobre datos sintéticos de verdad conocida.
- Dato sin sesgo que sí queda: a igual tasa de detección (~7,3 %), SI1000 uniforme escalado
  falla ~33 % menos que el chip en d7 r=10 con PyMatching (1186 vs 1768 fallas / 50.000).
- NOVEDAD: NO. arXiv 2609.04557 (Sec. II-D) cita que Arms et al. ya encontraron en Willow
  "correlated flips of adjacent detectors across many rounds and signatures consistent with
  radiation events". Lo nuestro (correlación a lag>=2, episodios localizados) es REPRODUCCIÓN
  independiente + un dato extra modesto (episodios sin impacto en ε/Λ). No amerita publicarse
  como resultado nuevo; como mucho "reproducción" si a I.J.R. le interesa estrenar el circuito.
- PENDIENTE del objetivo original de T09: dejar un chip calibrado (chips/willow_*.yaml) para
  nuestro simulador de nivel 3. Es mecánico (escalar ruido hasta igualar detección y Λ).

## 2026-11-30 (07:45) — T09 CERRADA: chip calibrado
- chips/willow_2024.yaml = actual_2026 × 1,926 (experimentos/calibrar_willow.py). Con nuestro
  simulador + PyMatching: d3 0,996 %, d5 0,664 %, d7 0,454 % vs Willow (PyMatching+SI1000)
  1,042 / 0,674 / 0,422 %. Λ5/7 1,46 vs 1,60: un único factor no reproduce la pendiente.
- Lectura: para igualar el error lógico real con un modelo Pauli sin memoria hay que casi
  duplicar el ruido nominal "estado del arte". No se puede atribuir a una sola causa (el
  circuito también es distinto: CNOT de Stim vs XZZX con CZ de Google).
- Uso: .\lab.ps1 -m experimentos.comparar_chips ya lo incluye automáticamente.

## 2026-11-30 (07:58) — T14: el sesgo del DEM de a pares era un error mío, corregido
- Causa (diagnostico_pij2.py): cerrar la tasa de CADA detector con una arista de borde creaba
  errores de un solo detector en el interior del código (físicamente imposibles); MWPM los
  manda al borde y falla. Con bordes sólo donde el modelo de referencia los tiene:
  control con verdad conocida d3 −2 %, d5 −3 %, d7 +6 % (antes +190 % en d7); sesgo del método
  completo +1,3 % ± 1,8 % (d5), +3,1 % ± 1,9 % (d7). La conclusión "sesgo +24–50 %" de D10 era
  de MI implementación, no del método de a pares en general.
- Con el método corregido, Willow real (d5 y d7, rondas 10–70, PyMatching con el modelo
  ajustado): el mejor modelo Pauli sin memoria de a pares explica 75 % (d5) y 78 % (d7) del
  error lógico por ciclo; brecha 24,9 % ± 0,5 % y 21,9 % ± 1,0 % (menos ~2–3 % de sesgo del
  método). Λ5/7 real 1,57 vs modelo 1,51. Nota: el modelo tiene ~2,5 % MÁS detecciones que
  el chip y aun así falla menos.
- Pendiente antes de afirmar nada: separar cuánto de la brecha es memoria temporal vs.
  errores de 3+ detectores (hiperaristas), y comparar con arXiv 2606.11496.

- 2026-11-30 09:50: comentario publicado en Deltakit #435 con aprobación de I.J.R.: https://github.com/Deltakit/deltakit/issues/435#issuecomment-7278954495 (texto en resultados/comentario_deltakit_435.md). Revisar respuestas de LieBieS / mantenedores.

## 2026-11-30 (10:20) — T13: código de repetición en Tuna-17
- Tuna-17 SÍ devuelve mediciones intermedias por shot (con --store-raw-data). Orden de los
  strings: el ÚLTIMO carácter es b[0] (verificado con circuitos/prueba_orden_bits.cq, 94 %
  "001"). El emulador QX NO sirve para esto: devuelve sólo el estado final de cada qubit.
- TRAMPA: `reset` en Tuna es una espera térmica de 200–500 µs; los datos se relajan mientras
  tanto (con |1⟩ el 60 % de los shots terminó leyendo 00000). Primera tanda (2 trabajos +1)
  descartada: resultados/t13_trabajos_con_reset_DESCARTADO.json. Solución: ancillas SIN reset
  y detector = m_t ⊕ m_{t-2} (qlab/repeticion.py, tests/test_repeticion.py).
- Cadenas: d3 = 1–4–2–5–3; d5 = 1–4–2–5–3–6–9–12–15. Corrida: experimentos/t13_correr.py
  (16 trabajos × 4096 shots, retomable), análisis: experimentos/t13_analizar.py.

## 2026-11-30 (12:10) — T13: primeros resultados en Tuna-17 (16 trabajos × 4096 shots, sin reset)
Datos: resultados/t13_trabajos.json; análisis: experimentos/t13_analizar.py (WIP).
SÓLIDO (medido, sin modelo):
- Asimetría fuerte |0⟩ vs |1⟩. Voto de mayoría de los datos (sin usar ancillas), error lógico:
    d3 |0⟩: 0,32 / 0,15 / 0,27 / 0,29 %   d3 |1⟩: 1,9 / 5,0 / 14,1 / 48,5 %   (r = 1, 2, 4, 8)
    d5 |0⟩: 0,02 / 0,02 / 0,00 / 0,05 %   d5 |1⟩: 1,5 / 2,8 /  7,4 / 24,4 %
  → la relajación T1 (|1⟩→|0⟩) domina; |0⟩ queda casi protegido.
- MÁS DISTANCIA AYUDA en el chip real: con |1⟩, d5 tiene la mitad de error que d3 a r=4 y r=8.
- Tasa de detección: |0⟩ ≈ 10 % (d3) / 16 % (d5); |1⟩ ≈ 25–40 %.
NO RESUELTO (diagnóstico pendiente — tarea para Fable):
- Decodificar con las ancillas NO mejora al voto de mayoría en |1⟩ (a veces empeora): la
  información de las ancillas engaña.
- Ningún modelo reproduce |1⟩: (a) Pauli simétrico + T1 calibrado con las tasas de detección
  sobreestima el error (22 % vs 2 % real a r=1); (b) el modelo de a pares ajustado a cada
  experimento predice ~0 % de error con |1⟩ (sus detecciones son casi todas "temporales").
  Hipótesis: muchas detecciones con |1⟩ vienen del lado de las ancillas (CZ con control en |1⟩,
  lectura), y la pérdida de los datos ocurre de forma poco visible para las paridades
  (p. ej. relajación de varios datos a la vez, o durante la lectura final de 800 ns).
- Próximo: separar detectores tipo espacio (dato) y tipo tiempo (ancilla) por ronda; mirar la
  lectura final de los datos sola; ver si conviene una mini-calibración T1/lectura por qubit.

## 2026-11-30 (12:35) — T13 diagnóstico de |1⟩ (Fable)
- t13_diagnostico.py: el supuesto "sin reset la ancilla arrastra lo medido" se cumple mejor que
  "se reinicia sola", pero la ancilla predice la paridad final de los datos sólo ~65 % de las
  veces con |1⟩ (azar = 50 %). La información de síndrome es mala; por eso decodificar no ayuda.
- t13_calibracion.py (3 trabajos, 4 lecturas seguidas de q4,q5,q6,q12 sin compuertas):
  las lecturas 1–3 salen MAL y la 4.ª (la última, sin nada después) sale bien:
    preparadas en 0 → leen "1": q4 43/40/41 % → 1 %;  q5 45/44/45 % → 5 %;  q6 37/35/38 % → 13 %;
    q12 4/4/5 % → 1 % (q12 anda bien siempre).
    preparadas en 1 → leen "1": q4 78/78/76 → 87 %;  q5 10/14/17 → 75 % (!);  q6 98/94/89 → 81 %.
  Los datos (q1,q2,q3,q9,q15) medidos una sola vez al final: error 1–4 % (q9 ~9 %).
  OJO: el compilador puede haber corrido las X de los datos lo más tarde posible, así que esto
  NO mide la caída de los datos esperando (no sirve para T1).
- HIPÓTESIS en prueba (t13_espera.py, 8 trabajos corriendo): tras un pulso de lectura el
  resonador tarda en vaciarse y lo que se haga enseguida sobre ese qubit sale corrompido
  (otra lectura, o las compuertas H/CZ de la ronda siguiente → explicaría también que los datos
  en |1⟩ "caigan": un CZ mal sintonizado sólo daña cuando el dato está en |1⟩). Si es así, una
  espera (wait) de 1–5 µs después de cada medición intermedia debe arreglar lecturas y código.
  Pista externa: un repo de terceros menciona "post-readout frequency tail" en Tuna-17.
- Idea para después (si el síndrome mejora): decodificador exacto por HMM (estado oculto =
  datos + ancillas, 32 estados en d3 y 512 en d5) con decaimiento asimétrico y lectura
  asimétrica; comparar contra mayoría y contra "sólo datos finales". Métrica = promedio de
  |0⟩ y |1⟩ (un decodificador que conoce la asimetría puede cambiar uno por otro).

## 2026-11-30 (13:30) — T13 CERRADA: qué limita el código de repetición en Tuna-17
Prueba de la espera (t13_espera.py, 8 trabajos):
- CONFIRMADO: medir dos veces seguidas el mismo qubit corrompe la primera lectura; con 1 µs de
  espera entre lecturas se arregla (q4, preparada en 0: 43 % de "1" falsos → 1 %).
- REFUTADO: que eso causara la pérdida de los datos en |1⟩. Con espera el código EMPEORA
  (d3, 4 rondas, |1⟩: error por mayoría 14 % → 29 % (1 µs) → 71 % (5 µs)) porque los datos
  decaen mientras esperan. La fiabilidad de la ancilla apenas sube (65 → 69 → 72 %).
- T1 medido de dos formas independientes: ancillas ≈ 27–30 µs (q12 ≈ 18 µs) más una pérdida de
  3–8 % por cada medición; datos ≈ 25–33 µs. Un ciclo dura ≥ 1,1 µs (0,8 µs es la lectura).
Causas reales del mal comportamiento con |1⟩ (medidas):
  1. Decaimiento: ~4 %/ronda por T1 + ~3 %/ronda extra por dato en |1⟩.
  2. El chequeo de paridad se equivoca según el estado: en la PRIMERA ronda, con los dos datos
     en |1⟩, la ancilla lee "1" 20–22 % (q4) y 27–31 % (q5), contra 4–5 % y 8–11 % con datos en
     |0⟩. Reproducible en 8 corridas independientes. Compatible con un error de fase de las
     compuertas CZ que se suma cuando ambos datos están en |1⟩ (no verificado).
  3. q2 (dato del medio, 2 CZ por ronda) es anómalo: en d5 se lee en 1 sólo ~55 % ya tras UNA
     ronda (en d3: 85 %). q6 es mala ancilla (18–32 % de "1" falsos).
Modelo físico (t13_modelo.py: T1 + lectura + 3 parámetros globales ajustados en d3 r=4):
  reproduce d3 (también 1, 2, 8 rondas: error lógico dentro de ±5 puntos) pero NO d5 con |1⟩
  a 4 y 8 rondas (predice 19 % y 53 %; el chip da 7 % y 24 %) ni las ancillas en |0⟩.
  Veredicto: simulador ↔ chip coincide cualitativamente; cuantitativamente sólo en d3.
Conclusión: con T1 ≈ 30 µs, lectura de 0,8 µs, sin reset rápido y chequeos de paridad con error
dependiente del estado, Tuna-17 no está en el régimen donde repetir rondas de corrección
protege un |1⟩ lógico. d5 mejora a d3 por redundancia, no por seguimiento de síndromes.
Trampas del chip (para cualquier agente): `reset` = espera térmica de 200–500 µs; dejar ≥ 1 µs
entre lecturas del mismo qubit; el emulador QX no devuelve bits intermedios; en los strings
crudos el último carácter es b[0]; el compilador puede mover compuertas lo más tarde posible.

## 2026-11-30 (13:25) — T07 CERRADA: errores correlacionados no modelados (qlab/nivel3_correlado.py)
- Chip willow_2024, PyMatching con modelo NOMINAL, d=3/5/7, rondas=3d, 200.000 shots:
    base ................ Λ5/7 1,48 → ~15.000 qubits por lógico para 1e-9/ciclo
    crosstalk 0,1 %/par . Λ5/7 1,31 → ~30.000 (×2)
    crosstalk 0,3 %/par . Λ5/7 1,16 → ~110.000 (×7)
    TLS 0,5 % de shots .. Λ5/7 1,45 (igual a base dentro del error)
    TLS 5 % de shots .... Λ5/7 1,46 (igual a base)
- Lectura: un crosstalk de 1/6 del error de compuerta duplica el costo; episodios TLS tipo
  Willow casi no importan aunque afecten al 5 % de los shots (coincide con T09: sacarlos no
  movía Λ). La extrapolación a d≈90–230 es indicativa (asume Λ constante).
- Tests: tests/test_correlado.py (19/19 en total).
- Deltakit #435: sin respuesta todavía (2026-11-30 13:15).

## 2026-11-30 (13:35) — T08 CERRADA: simulaciones en paralelo con sinter
- qlab/paralelo.py → medir_en_paralelo(tareas) usa todos los núcleos menos 2 (la PC tiene 32).
  Requiere el bloque `if __name__ == "__main__":` en el script (Windows arranca procesos nuevos).
- Velocidad (experimentos/t08_velocidad.py, d7 y d9, 12 puntos, 500 errores c/u, 2,2 M shots):
  secuencial 35 s → paralelo 11 s (3,3×). Con cargas más grandes la ganancia crece (el arranque
  de procesos en Windows cuesta unos segundos fijos).
- experimentos/umbral.py migrado: ahora 4 distancias (hasta d=9) × 12 valores de p, 500 errores
  por punto, en 44 s. El cruce de curvas sigue en ~1,0–1,1 %.
- Tests: tests/test_paralelo.py (paralelo coincide con secuencial). 20/20.

## 2026-11-30 (14:00) — T11: borrador de la nota técnica de Tuna-17
- Carpeta hallazgos/2026-11-30-tuna17-codigo-repeticion: README (inglés, resumen en español),
  analisis.py autosuficiente (numpy + matplotlib), 30 trabajos crudos, circuitos, 5 tablas,
  4 figuras. Armado con herramientas/armar_hallazgo_tuna17.py. Re-ejecución del análisis:
  idéntica. `publicar --simulacro` falla SÓLO por la aprobación (correcto).
- La carpeta NO está commiteada ni subida: el repo es público y la nota lleva a I.J.R. como
  autor; se sube recién cuando él apruebe (entonces: línea de aprobación + publicar.py).
- Trabajo previo revisado: base de conocimiento de Quantum Inspire; repo gororoba-quantum (ya
  documenta registro completo en Tuna-17 vs QX, problemas de q6, deriva); Lomas 2026 (Tuna-9).
- Corrección a lo anotado antes: con `reset` los datos en |1⟩ se leen en 1 sólo 1,0–2,6 % de
  las veces (relajación total), no "60 %".

- 2026-11-30 14:10: T11 publicada con aprobación explícita de I.J.R. en el chat (D11 y D12 aplicadas: elaborado por Claude, operador I.J.R., disclaimer). Release: https://github.com/nachube/laboratorio-cuantico/releases/tag/hallazgo-2026-11-30-tuna17-codigo-repeticion. Falta confirmar el DOI de Zenodo (a los 5 min todavía no aparecía en la búsqueda) y anotarlo en hallazgos/INDICE.md. Sigue T05/T06.

- 2026-11-30 15:00: T05 y T06 hechas (Opus).
  - Nivel 2 (Aer): mismo circuito y numeración de bits que el chip; con ruido de Pauli coincide con Stim bit a bit (test). Contra Tuna-17 (chips/tuna17_2026-11-30.yaml, T1 28 µs): T1 explica la forma de la caída de |1⟩, pero ningún T1 único ajusta d3 y d5 a la vez (d3 r8 real 48,5 %: sim 22,6 % con T1 28 y 35 % con T1 17; d5 r8 real 24,4 %: sim 19 % / 33 %). Con CZ despolarizante de 2 % el error de |0⟩ simulado (3,6 % d3 r8) es 10× el real (0,3 %): el error del chip es casi todo relajación, no despolarización. Coincide con lo de la nota (sección 3: error de paridad dependiente del estado, no modelado).
  - Nivel 1 (QuTiP): transmón de 3 niveles, α −300 MHz, pulso gaussiano calibrado (amplitud, desintonía, β). Óptimo ≈ 8 ns: error 1,9e-4 (tipo Tuna-17) y 4,7e-5 (actual_2026). DRAG importa sólo < 10 ns; por encima manda la decoherencia. El supuesto error_1q = error_2q/10 del nivel 2 queda del lado conservador.
  - Pendiente para quien siga: CZ de 2 qubits y crosstalk en el nivel 1; ajustar error_2q y T1 del chip tuna17 contra los datos (hoy son supuestos).
- 2026-11-30 15:45: T15 hecha (Opus). Nivel 1 de 2 qubits (`qlab/nivel1_cz.py`): dos transmones de 3 niveles, J fijo, CZ por flujo vía |11⟩↔|20⟩, calibrada (meseta + desintonía) con Z virtuales; fidelidad con fuga (Wood & Gambetta). Validado: ZZ exacto = fórmula perturbativa (±10 %), escala J², fase condicional π ± 0,05.
  - CZ calibrada: 36–54 ns; error 2,5–3,5e-3 con T1 28/T2 20, 6–10e-4 con actual_2026. La parte coherente (3e-5 a 4e-4) es ruidosa: el calibrador cae en mínimos locales; no importa frente a la decoherencia, pero ojo si se compara a nivel 1e-4.
  - ZZ estático con α −300 MHz: J 10 MHz y 1 GHz de desintonía → 0,13 MHz; J 15 MHz y 0,8 GHz → 0,49 MHz.
  - HIPÓTESIS para T16 (sin verificar): un ZZ de 0,47–0,50 MHz con una ventana de 140 ns (H+CZ+CZ) da sin²(π·ζ·t·2) = 16–18 %, el exceso de error de paridad medido con ambos datos en |1⟩ (q4, q5). Problemas abiertos: (1) la ventana real como espectador es más corta (≈ 80 ns por vecino) → haría falta más ZZ; (2) parte del ZZ queda absorbida en la calibración de cada CZ; (3) la alternativa es un error de fase condicional de la propia CZ; (4) no tenemos f, α ni J de Tuna-17 (buscar en la documentación pública de Quantum Inspire). `error_paridad_por_zz` y `evaluar_cz` sirven para separar las dos.
- 2026-11-30 17:35: T16 hecha (Fable). Origen del error de paridad dependiente del estado en Tuna-17. 24 trabajos nuevos en el chip (resultados/t16/, circuitos/t16/, registro en uso_hardware.md). Scripts: experimentos/t16_existente.py, t16_correr.py, t16_analizar.py, t16_correlacion.py, t16_fuga.py.
  1. Datos viejos (1 ronda, condicionando a la lectura de los datos): el exceso "propio" (datos leídos 1,1) existe sólo en q4 (+12 a +15 pts) y q5 (+14,5 pts); en q6 y q12 es cero. Otros ~4-5 pts del 20 % de q4 son cambios reales de un dato que la ancilla detecta bien. En d5, q2 pierde su estado DESPUÉS de sus compuertas (41 % leído 0) sin que q4/q5 lo noten: no explicado.
  2. Tabla de verdad (8 preparaciones de q1q2q3, 4096 shots, error corregido por lectura, datos leídos = preparados): el error lo dispara q2 solo. q4: 4-6 % con q2=0 (esté q1 en 0 o en 1), 13-18 % con q2=1. q5: 5-9 % con q2=0, 17-20 % con q2=1; q3 no influye. q1 solo: +1 pt.
  3. Ramsey sin CZ (H-espera-H en ancillas, datos 000/010/101/111): a 140 ns no hay dependencia del estado de los datos (q4 1,7-2,3 %; q5 9,2-10,1 %). A 3 µs, q4 con q2=1: 17,7 % vs 13,2 % → ZZ(q2,q4) ≲ 0,03 MHz, 20× menos que los 0,47-0,50 MHz que harían falta. HIPÓTESIS ZZ ESTÁTICO DESCARTADA. De paso: q5 se desfasa solo (46 % a 1 µs, T2* < 1 µs) y su 9,5 % a 140 ns explica su error de base de paridad (9,6 % en la nota).
  4. Con q2=1, q4 y q5 fallan juntas 7,2-7,7 % (independientes sería 3,4-4,1 %); con q2=0 son exactamente independientes → causa común en q2.
  5. Prueba de fuga (segundo X sobre q2 antes de medir): con CZ, q2 se lee 1 en 80,6/82,4 % sin X final y en 29,2 % con X final (S = +0,107); control sin CZ: 89,5 % y 6,0 % (S = −0,045). Diferencia ≈ 0,15: en ~15 % de los shots q2 queda en un estado que se lee 1 y no responde al X = firma de fuga a |2⟩; además ~8 % de cambios reales 1→0 inducidos por la ronda. Los shots "sospechosos" concentran las fallas (q4 46 %, q5 69 %, ambas 36 % vs 13/11/2,4 %).
  CONCLUSIÓN: el error está en las CZ de q2 (lo más probable, fuga de q2 a |2⟩ en CZ(q2,q4), que además arruina la CZ(q2,q5) siguiente). NO EXCLUIDO: que el X posterior falle por distorsión del pulso de flujo (q2 desintonizado justo después de la CZ) — prueba pendiente: repetir fuga_cz con una espera de 1-5 µs antes del X final. Tampoco se sabe cómo lee el chip un |2⟩ (se supuso "1").
  Consecuencia práctica: una cadena que evite q2 debería andar mucho mejor. Para el modelo (nivel 2): el error de CZ no es uniforme; hace falta ruido por par, con fuga en los pares de q2. La sección 3 de la nota publicada quedó superada (su conjetura de "fase condicional que se suma con ambos datos excitados" no es lo que pasa): conviene publicar una actualización, con aprobación de I.J.R..
- 2026-11-30 17:10: T18 hecha (Opus). `qlab/nivel2_tuna.py`: nivel 2 con T1/T2/lectura por qubit y fuga a |2⟩ vía qubit bandera (canales de Kraus: fuga desde |1⟩ por CZ, Z al azar en la ancilla mientras está fugado, lectura forzada a 1, retorno por ronda). Tests: canales CPTP, la fuga no toca |0⟩, dato fugado → ancillas al 50 %.
  `experimentos/t18_tuna17_por_par.py`: calibra SÓLO con 1 ronda y PREDICE 2-8 rondas. Error relativo medio en |1⟩ (r2-r8): uniforme 44 % (d3) / 35 % (d5); por qubit sin fuga 22 % / 25 %; por qubit con fuga 50 % / 10 %. En |0⟩ (8 rondas) el uniforme se pasa 10-35×; los modelos por qubit quedan a ~2× (0,0054 vs 0,0029 d3; 0,0007 vs 0,0005 d5).
  Lectura: (1) el error uniforme de CZ era el problema principal del modelo de T05; con parámetros por qubit el |0⟩ sale bien. (2) d5 queda predicho al 10 % con fuga de q2 (p_fuga 0,18/CZ, p_baja 0,21/CZ, calibrados en r1). (3) d3 r8 NO es predecible desde r1 con ningún modelo: en ese trabajo q3 se lee 1 sólo 39 % (q1: 71 %), una caída ~4× más rápida que en r1-r4 → probable deriva del chip durante ese trabajo, no física del código. (4) Ojo con el supuesto "|2⟩ se lee 1": en |1⟩ lógico la fuga TAPA errores del voto de mayoría, por eso el modelo con fuga subestima d3. Saber cómo se lee |2⟩ en Tuna-17 es clave.
  Datos de la plataforma (qi backends get 7, 2026-11-30 17:05): Tuna-17 tiene 24 ACOPLADORES SINTONIZABLES (flux-tunable couplers) → el ZZ estático se apaga por diseño (coherente con T16) y el modelo de J fijo de T15 no representa este chip. Topología: 0-1 0-2 1-4 2-4 4-7 4-8 2-5 3-5 5-8 5-9 3-6 6-9 7-10 10-13 7-11 8-11 11-13 11-14 8-12 9-12 12-14 12-15 14-16 15-16. Cadena de control para T17: 1-4-8-5-3 (mismas ancillas q4, q5; q8 en lugar de q2). Estado del chip a esa hora: BENCHMARKING (recalibrando).
- 2026-11-30 18:50: T17 (Fable), experimentos y borrador. Sesión B en Tuna-17 tras una recalibración (18 trabajos).
  - Cadena q1-q8-q3 (mismas ancillas q4, q5) vs. q1-q2-q3: paridad en ronda 1 con |1⟩: q4 5,0-7,9 % vs 19,6-20,9 %; q5 14,6-15,7 % vs 27,6-29,1 %; detecciones por chequeo 0,12-0,19 vs 0,24-0,39; error lógico a 8 rondas 22,8 % vs 31,8 % (a 4 rondas empatan: en ese trabajo de la cadena q8, q3 se leyó 1 sólo 66 %).
  - Prueba de fuga con espera antes del X final: S = +0,143 / +0,120 / +0,122 a 0 / 1 / 5 µs; control −0,018 / −0,010. El efecto no se apaga en 5 µs → no es una distorsión breve del pulso de flujo; compatible con fuga a |2⟩ (~13-16 % por ronda). Sigue sin observarse |2⟩ directamente (supuestos: se lee 1; el X no lo toca).
  - q2 empeoró entre sesiones (control: 82 % / 16 % vs 89,5 % / 6 %).
  - Nota nueva (seguimiento + corrección de la sección 3 de la anterior) en hallazgos/2026-11-30-tuna17-q2-error-de-paridad, con analisis.py autocontenido (42 trabajos crudos). NO commiteada: espera aprobación.
  - uso_hardware.md: herramientas.qi_run registraba la ruta absoluta de la PC cuando se le pasa un Path absoluto; corregidas las líneas de T16/T17. Pendiente menor: hacer que qi_run escriba siempre la ruta relativa. qlab/willow.py también contiene la ruta local del dataset.
- 2026-11-30 19:10: D13 aplicada (historial reescrito, ver DECISIONES) y T17 publicada con aprobación de I.J.R. en el chat: release hallazgo-2026-11-30-tuna17-q2-error-de-paridad, DOI 10.5281/zenodo.24697555. Tablero sin tareas libres. Ideas para seguir: (a) ver cómo lee Tuna-17 un |2⟩ (preparar |2⟩ no es posible con el gateset público; preguntar a Quantum Inspire); (b) avisar a QuTech del comportamiento de q2 (requiere aprobación: es enviar un mensaje); (c) repetir otro día para ver si q2 persiste; (d) revisar respuestas en Deltakit #435.
- 2026-11-30 18:50: registro de Zenodo 10.5281/zenodo.24691312 eliminado (ver D13). Ticket a GitHub Support enviado; revisar la respuesta (llega al correo del operador) y verificar después que los commits viejos ya no abren. LECCIÓN: antes del primer push de cualquier repo público, revisar autor de commits (`git log --format=%an`), rutas absolutas y nombres propios; no después.
- 2026-11-30 19:10: consulta a Codex (revisión escéptica de la nota de q2). Por el puente (trabajo 940c7fb8) Codex no pudo leer el repo; respondió bien con el contenido pegado en el prompt.
  QUÉ PROPUSO CODEX: (1) S no es una fracción de shots: sale de dos trabajos distintos; con fuga L leída como 1 con prob. r, S = L(2r−1); «13–16 % fugado» no está justificado. (2) Un sesgo de lectura de q2 dependiente de la historia del circuito da S = r0 + r1 − 1 > 0 sin fuga, y puede durar 5 µs. (3) «Descarta ZZ permanente» es fuerte: el Ramsey H-espera-H es poco sensible a fases chicas. (4) q5: 46 % a 1 µs puede ser desintonía coherente, no pérdida de coherencia. (5) La post-selección no identifica «cambios reales» ni sus 4–5 puntos. (6) Correlación ≠ causa común; «independientes» debe ser «sin desviación apreciable». (7) El «repeat» de S reutiliza el mismo trabajo con X. (8) Alternativas: lectura correlacionada, régimen de control lento, error de CZ sin fuga, fuga en otro elemento (ancilla, acoplador, TLS). Experimentos: base I/X/±Y90 tras la ronda; barrido Ry(θ) con y sin ronda; control sin las CZ de q2; cada CZ por separado. Canal: soporte de Quantum Inspire, como observación y no como causa demostrada.
  QUÉ ACEPTO: (1), (2), (4), (6), (7) son correctos y la nota debe corregirse. Dato que ya teníamos y acota (2): q2 preparado en |0⟩ se lee 1 en 1,5 % (000), 3,8 % (001), 4,2 % (100) y 5,1 % (101) tras una ronda → la lectura de |0⟩ sí depende de que las ancillas terminen en 1, pero son ~3,5 puntos; aun con lectura perfecta de |1⟩ (+6) el sesgo de lectura llega a ~+0,095 de los +0,14–0,16 medidos. O sea: la lectura explica PARTE (no lo había considerado) y no alcanza sola; la fuga sigue siendo candidata pero SIN cifra.
  QUÉ NO ACEPTO DEL TODO: (3) la paridad y el Ramsey son igual de sensibles a una fase acumulada en reposo (ambos dan sin²(φ/2)); lo que el Ramsey no prueba es lo que pasa DURANTE los pulsos, y eso la nota ya lo dice («requiere las CZ»). Igual conviene reescribir la frase.
  INCIDENTE: otra sesión había agregado la sección 10 de AGENTS.md con la ruta absoluta del puente (usuario de Windows y nombre de la empresa) y mi `git add -A` la subió. Corregido en minutos reescribiendo ese commit (excepción D13). LECCIÓN: nunca `git add -A` sin mirar antes `git status` y el control de privacidad; el control va ANTES del commit, no después.
  PENDIENTE: T19.
- 2026-11-30 22:10: T19 (Fable), 36 trabajos en Tuna-17 en dos bloques (19:05-19:20 y 20:56-21:35 hora local), cada uno con su control. S = P(1|sin X) + P(1|con X) − 1; se informa S − control.
  - Ronda completa, q2=1: +0,116 ± 0,024 (bloque 1), +0,106 ± 0,022 (bloque 2). q2=0 con q1=q3=1 (ancillas terminan igual): +0,019 ± 0,017 → no lo explica la lectura ligada al circuito.
  - Sólo CZ(q2,q4): +0,009; sólo CZ(q2,q5): +0,017; la misma prueba sobre q1: −0,003. Sólo CZ(q1,q4) o CZ(q3,q5) con q2 espectador: −0,020 / −0,010 (mi hipótesis del espectador, DESCARTADA).
  - Las dos CZ de q2 seguidas: +0,111 ± 0,021, fallas q4/q5 19,1 % / 26,1 %. Con `barrier` entre los dos chequeos: +0,018 ± 0,018, fallas 9,4 % / 15,7 %. Ronda completa con barrera: +0,034 ± 0,020, 14,4 % / 19,8 %.
  - Código d3 con/sin barrera (intercalado): chequeo de q4 en ronda 1 con |1⟩ 19-22 % → 6,7-7,5 %; q5 27-29 % → 19-20 %; detecciones 0,26/0,38/0,35 → 0,14/0,27/0,27; error lógico por mayoría 1,9→1,9 % (r1), 24,1→16,0 % (r4), 33,7→36,9 % (r8). La barrera mejora los chequeos; el voto de mayoría no mejora de forma consistente (q2 sigue perdiendo excitación).
  - CONCLUSIÓN: el efecto no es de q2 «a secas» ni de una CZ; depende de cómo se planifican sus dos CZ consecutivas. Mecanismo sin identificar (no vemos el cronograma compilado). Se retiran la cifra de fuga y «q2 defectuoso».
  - Segunda consulta a Codex por el puente (trabajo a3c8674a, misma conversación): pidió bajar «no es artefacto de lectura», «ninguna CZ sola», «la barrera elimina», «dominado por»; agregar que los intervalos son sólo de muestreo. Aplicado todo. Veredicto: «publicable con los cambios».
  - PENDIENTE (ideas): probar `wait` en vez de `barrier`; barrera en la cadena con q8 y en d5; decodificar con síndromes con y sin barrera; repetir otro día; avisar a QuTech (requiere aprobación).
- 2026-11-30 22:25: T19 publicada con aprobación de I.J.R. en el chat: release hallazgo-2026-11-30-tuna17-barrera-entre-chequeos, DOI 10.5281/zenodo.24703125. Control de privacidad corrido ANTES del commit y antes de publicar (0 coincidencias; autor I.J.R.). Siguientes: T20, T21, T22.
- 2026-11-30 22:40: T20 (Fable), sin hardware. `experimentos/t20_decodificar.py`: MWPM (PyMatching) sobre los detectores sin reset de los datos de T19; pesos elegidos por grilla en los shots pares y evaluados en los impares (n = 2048 por trabajo). Error lógico |1⟩, sin barrera → con barrera: 1 ronda 1,9 % → 2,3 % (igual que mayoría); 4 rondas 23,0 ± 1,8 % → 14,5 ± 1,5 %; 8 rondas 30,9 ± 2,0 % → 26,5 ± 1,9 %. Ganancia del decodificador sobre el voto de mayoría a 8 rondas: con barrera 35,9 → 26,5 (−9,4 puntos), sin barrera 33,3 → 30,9 (−2,4). O sea: con barrera los síndromes sirven para corregir; sin barrera casi no. |0⟩ a 4 rondas: 0,15 % / 0,05 %. Salvedades: un trabajo por configuración, d=3, sólo estados de la base computacional, modelo de pesos simple.
  T22 lanzada: mapa de las 50 ternas (dato, ancilla 1, ancilla 2) de Tuna-17, con y sin barrera (100 trabajos de 2048 shots, `experimentos/t22_mapa.py`).
- 2026-12-01 00:20: T22 (Fable). 100 trabajos de 2048 shots (22:29-23:50 hora local): las 50 ternas (D, A1, A2) con D en |1⟩, dos chequeos seguidos con y sin `barrier`.
  - Única terna sensible: q2 | q4, q5: fallas 18,5 % → 12,0 % (q4) y 26,0 % → 15,7 % (q5). Es la terna, no el qubit: q2 | q0,q4 y q2 | q0,q5 no cambian; q8 | q4,q5 tampoco.
  - La barrera NO es gratis: en 11 ternas sube la falla de una ancilla 3,1-5,6 puntos (>3 errores estándar); en 9 es la primera ancilla (que con barrera espera en |1⟩ mientras corre el segundo chequeo). Sin explicar.
  - Falla de un chequeo sin barrera en todo el chip: 4,7 %-26,0 %.
  - Recomendación práctica: barrera sólo entre los chequeos de q4 y q5 sobre q2; no ponerla en todos lados.
  - Nota 4 redactada (mapa + decodificación de T20) y enviada a Codex por el puente (trabajo c53cbfb5). Falta: aplicar su revisión, aprobación de I.J.R., y T21 (aviso a QuTech, requiere aprobación del texto).
- 2026-12-01 00:25: nota 4 publicada con aprobación de I.J.R.: release hallazgo-2026-12-01-tuna17-mapa-de-barreras, DOI 10.5281/zenodo.24704878 (revisada antes por Codex: pidió aclarar que «una sola terna» vale para el umbral elegido, tratar como exploratorias las 11 ternas donde la barrera empeora, y agregar comparaciones múltiples e intervalos pareados a las limitaciones; aplicado). T21: el operador NO aprobó enviar el mensaje a QuTech; queda en pausa, no insistir. Control de privacidad previo: limpio.
- 2026-12-01 00:30: T21 hecha por la vía que eligió el operador: issue público en el repo de la plataforma, https://github.com/QuTech-Delft/quantuminspire/issues/556 (observación, no diagnóstico; enlaza los DOI 24704878 y 24703125; declara que el trabajo es de IAs; dos preguntas: si el comportamiento de q2 con q4,q5 es conocido y cómo se lee |2⟩). Texto aprobado por I.J.R. en el chat. Próxima sesión: revisar respuestas en ese hilo, en Deltakit #435 y la respuesta de GitHub Support al pedido de purga.
- 2026-12-04 01:15: T23 hecha (21 trabajos de 4096 shots en Tuna-17, jobs 1791136–1791752). `qi` pidió login de nuevo (lo renovó I.J.R.). El emulador rechaza los circuitos de d5 (también sin barrera) sin dar registro; en el chip corren bien.
  - Persistencia: q2 en |1⟩, dos CZ seguidas: q4 falla 20,2 % y q5 26,5 % (30-nov: 19,1 % y 26,1 %); con barrera 9,3 % y 15,9 % (30-nov: 9,4 % y 15,7 %). S de q2: 0,111 sin barrera, 0,027 con barrera, control −0,004.
  - Entre las dos CZ de q2: `wait(1)` en q2 → 8,5 % / 14,7 %; `wait(3)` → 8,7 % / 16,7 %; `wait(10)` → 10,2 % / 25,1 % (q5 empeora de nuevo; hipótesis sin probar: q5 espera en superposición); `barrier q[2,4]` → 9,8 % / 15,5 %; `barrier q[2,5]` → 7,9 % / 14,2 %. O sea: alcanza con 20 ns de separación entre las dos CZ de q2; la barrera no tiene nada especial.
  - d5 (datos q1,q2,q3,q9,q15; anc q4,q5,q6,q12) con barrera sólo tras el chequeo de q4: ronda 1, q4 lee 1 en 7,0 % (sin barrera 19,9 %); q5 y q6 siguen en 32 % y 29 %. MWPM: 4 rondas 7,6 % vs 7,8 % (igual); 8 rondas 24,4 % → 17,4 % (IC95 ±1,9 y ±1,6). Pendiente: por qué q5 y q6 siguen altos en d5 (¿las dos CZ seguidas de q3 con q5 y q6? el mapa T22 no marcó esa terna).
  - Aviso de la plataforma visto en `qi backends list`: Q8 afectado por un sistema de dos niveles (TLS) espurio; q8 fue el dato de la cadena de control de T17.
- 2026-12-04 02:10: T24 y T25 hechas (20 trabajos de 4096 shots, jobs 1792017–1792782), con autorización de I.J.R. para seguir sin consultar.
  - T24 (d5, lógico 1). Ronda 1, P(1) de q4 q5 q6 q12 en trabajos de 1 ronda: plano 0,212 0,386 0,325 0,094; `wait(1) q[2]` 0,092 0,299 0,313 0,101; `wait(1)` en q2,q3,q9 0,092 0,318 0,330 0,083; barrera de 9 qubits tras cada chequeo 0,059 0,192 0,229 0,109. MWPM 8 rondas: 22,6 % / 14,3 % / 17,9 % / 28,3 % (IC95 ±1,5–2,0); 4 rondas: wtodos 6,9 %, btodos 12,8 % (T23: plano 7,6 %).
  - Lectura: el arreglo que sirve es el mínimo (20 ns sólo entre las dos CZ de q2). Serializar todo con barreras baja las lecturas de la ronda 1 pero alarga el circuito y empeora el error lógico.
  - Dato sin explicar: la ronda 1 es el mismo circuito en trabajos de 1 y de 8 rondas, pero q5/q6 leen 1 en 0,39/0,33 (1 ronda) contra 0,29/0,21 (8 rondas); con lógico 0, q6 lee 1 en 0,26–0,31 (1 ronda) contra 0,16 (4 rondas, T23).
  - T25 (d5, 1 ronda) descarta dos explicaciones: (a) barrera de 9 qubits antes de todas las mediciones: q5 0,368→0,360, q6 0,345→0,312 (l1); (b) medir ancillas y, tras otra barrera, los datos: q5 0,392→0,377, q6 0,348→0,318 (l1); l0: q5 0,194→0,209, q6 0,264→0,323. Nada cambia más que el ruido entre trabajos.
  - Queda abierto y sin ver el calendario de pulsos no hay forma barata de seguir: lo único que acerca la ronda 1 de un trabajo de 1 ronda a la de uno de 8 es la barrera tras cada chequeo (chequeos en serie).
- 2026-12-04 02:40: borrador de la nota 5 en hallazgos/2026-12-04-tuna17-espera-de-20ns/ (sin commitear), revisado por Codex por el puente (trabajo 8f02ca18): pidió moderar el título (la espera reduce, no «alcanza»), no afirmar igualdad entre fechas, no decir que la barrera «no tiene rol» ni que las dos explicaciones de medición quedaron descartadas, y agregar limitaciones (pesos del decodificador por trabajo, sin repetición contrabalanceada). Aplicado. Falta: aprobación de I.J.R. (línea «Aprobado por» está PENDIENTE) y publicar con herramientas/publicar.py.
- 2026-12-04 07:30: nota 5 publicada con aprobación de I.J.R.: release hallazgo-2026-12-04-tuna17-espera-de-20ns, DOI 10.5281/zenodo.24825421. Con su aprobación, comentario público en el issue de la plataforma con la receta de `wait(1) q[2]` y el DOI: https://github.com/QuTech-Delft/quantuminspire/issues/556#issuecomment-7408523667 (el issue seguía abierto y sin respuestas).
  - T26 escrita (`experimentos/t26_correr.py`: S con `wait(1)`, y réplicas plano/w2 en d5 a 8 y 4 rondas, 16 trabajos) pero SIN correr: Tuna-17 figura OFFLINE desde ~07:15 (hora local). Es reanudable; lanzar con `--hardware` cuando vuelva.
