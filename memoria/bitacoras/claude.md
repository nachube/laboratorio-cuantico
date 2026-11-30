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
- Sacudí la duda de IBM: cuenta trial vencida, prohibida (D04). Otro repositorio del operador pasado a privado.
