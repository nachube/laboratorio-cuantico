"""T16: cuando q2 está en |1⟩, ¿q4 y q5 fallan juntas (causa común en q2: fuga o cambio real del
dato) o por separado (error propio de cada CZ)?  Sólo shots con los datos leídos = preparados.

Correr: .\\lab.ps1 -m experimentos.t16_correlacion
"""
from experimentos.t16_analizar import cargar

for prep in ("000", "101", "010", "110", "011", "111"):
    m = cargar(f"tabla_{prep}")
    x = [c == "1" for c in prep]
    ok = (m[:, 2:] == x).all(axis=1)
    e4 = m[ok, 0] != (x[0] ^ x[1])
    e5 = m[ok, 1] != (x[1] ^ x[2])
    print(f"datos {prep}: n={ok.sum():4d} (datos bien leídos {ok.mean():.2f})  falla q4 {e4.mean():.3f}  "
          f"falla q5 {e5.mean():.3f}  ambas {(e4 & e5).mean():.3f}  (independientes: {e4.mean() * e5.mean():.3f})")
