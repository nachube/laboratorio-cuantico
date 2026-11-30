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
