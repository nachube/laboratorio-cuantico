# Bitácora — Claude

## 2026-09-26
- Armé estructura, protocolo (`AGENTS.md`) y nivel 3 (T01–T04).
- Tests y experimentos corridos en la VM Linux de Cowork (Python 3.10, stim 1.16, pymatching 2.4).
- Tests: 4/4 OK. Umbral (ruido uniforme): las curvas d=3/5/7 se cruzan en p ≈ 1,1 %.
- comparar_chips (objetivo 1e-12/ronda): actual_2026 Λ=3,2 → d=41, 3.361 qubits/lógico;
  mejorado_2x Λ=5,9 → d=27, 1.457; mejorado_10x Λ≈30 → d=15, 449 (ajuste con sólo 2 puntos).
- Ojo: Willow midió Λ≈2,1; nuestro modelo da 3,2 → es optimista (falta leakage, crosstalk). Ver T07/T09.
- Nota Windows: los PNG salieron como hardlink en la carpeta montada; `cp`+`mv` lo resuelve.
