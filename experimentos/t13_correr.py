"""T13 paso 1: correr el código de repetición en Tuna-17 (chip real de QuTech).

Configuraciones: d ∈ {3, 5}, rondas ∈ {1, 2, 4, 8}, estado lógico ∈ {0, 1}  →  16 trabajos de
4096 shots, guardando el resultado de cada shot. Se pueden retomar: los trabajos ya hechos
(listados en resultados/t13_trabajos.json) no se vuelven a enviar.

Uso:  .\\lab.ps1 -u -m experimentos.t13_correr [--emulador]
"""
import argparse
import json
from pathlib import Path

from herramientas.qi_run import correr
from qlab.repeticion import circuito_cq

DISTANCIAS, RONDAS, SHOTS = (3, 5), (1, 2, 4, 8), 4096
INDICE = Path("resultados/t13_trabajos.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emulador", action="store_true", help="prueba en el emulador (no gasta cuota)")
    a = ap.parse_args()
    hecho = json.loads(INDICE.read_text()) if INDICE.exists() and not a.emulador else {}
    Path("circuitos/t13").mkdir(parents=True, exist_ok=True)
    for d in DISTANCIAS:
        for r in RONDAS:
            for logico in (0, 1):
                clave = f"d{d}_r{r}_l{logico}"
                if clave in hecho:
                    continue
                archivo = Path(f"circuitos/t13/{clave}.cq")
                archivo.write_text(circuito_cq(d, r, logico), encoding="utf-8")
                res = correr(archivo, None if a.emulador else "tuna-17", SHOTS, "claude",
                             crudo=True, max_minutos=60, nota="(T13 código de repetición)")
                if a.emulador:
                    print(f"  emulador {clave}: {res['resultados']}")
                    return  # una sola prueba alcanza
                hecho[clave] = f"resultados/qi_{res['job']}_tuna-17.json"
                INDICE.write_text(json.dumps(hecho, indent=1))
                print(f"  {clave}: listo ({len(res['crudo'])} shots)")


if __name__ == "__main__":
    main()
