"""Corre un circuito cQASM en Quantum Inspire (QuTech, TU Delft) con barreras de seguridad.

- Por defecto usa el EMULADOR (QX). El chip real exige el flag --hardware.
- En hardware: tope de repeticiones (shots) y registro obligatorio en memoria/uso_hardware.md.
- Quantum Inspire es gratis sólo para uso no comercial / científico (ver D09 en DECISIONES.md).

Uso (desde la raíz):
    .\\lab.ps1 -m herramientas.qi_run circuitos\\bell.cq                       # emulador
    .\\lab.ps1 -m herramientas.qi_run circuitos\\bell.cq --hardware tuna-17 --agente claude
Requiere haber hecho una vez: qi login (la sesión queda en %USERPROFILE%\\.quantuminspire).
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
QI = Path(sys.executable).parent / "qi.exe"  # CLI instalado en el mismo entorno

EMULADORES = {"qx": 1}
HARDWARE = {"tuna-5": 4, "tuna-9": 6, "tuna-17": 7, "ry": 5}  # Ry figura como hardware: se trata igual
TOPE_SHOTS_HARDWARE = 4096  # suficiente para estadística; evita abusar de la cuota compartida
REGISTRO = RAIZ / "memoria" / "uso_hardware.md"


def qi(*args: str) -> str:
    r = subprocess.run([str(QI), *args], cwd=RAIZ, text=True, capture_output=True,
                       env={**os.environ, "COLUMNS": "200"})  # ancho fijo: evita cortes de texto
    if r.returncode:
        sys.exit(f"✗ qi {' '.join(args)} falló:\n{r.stdout}{r.stderr}")
    return r.stdout


def esperar_resultado(job: str, max_minutos: int) -> dict:
    """Consulta el estado cada 15 s hasta 'completed'; devuelve el histograma de resultados."""
    limite = time.time() + max_minutos * 60
    while time.time() < limite:
        estado = re.search(r"status: '(\w+)'", qi("jobs", "status", job))
        estado = estado.group(1) if estado else "?"
        if estado == "completed":
            texto = qi("jobs", "final-result", job)
            return ast.literal_eval(re.search(r"'results': (\{[^}]*\})", texto).group(1))
        if estado in {"failed", "cancelled"}:
            sys.exit(f"✗ job {job} terminó como {estado}. Ver: qi jobs logs {job}")
        time.sleep(15)
    sys.exit(f"… job {job} sigue en cola. Retomar con: qi jobs final-result {job}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo", type=Path, help="circuito .cq (cQASM 3.0)")
    ap.add_argument("--hardware", choices=sorted(HARDWARE), help="chip real (si no, emulador QX)")
    ap.add_argument("--shots", type=int, default=1024)
    ap.add_argument("--agente", default="?", help="quién lo corre: claude / grok / chatgpt")
    ap.add_argument("--max-minutos", type=int, default=30)
    a = ap.parse_args()

    if a.hardware:
        if a.shots > TOPE_SHOTS_HARDWARE:
            sys.exit(f"✗ en hardware el tope es {TOPE_SHOTS_HARDWARE} shots (pediste {a.shots})")
        backend_id = HARDWARE[a.hardware]
    else:
        backend_id = EMULADORES["qx"]

    salida = qi("run", "--file", str(a.archivo), "--backend-type-id", str(backend_id),
                "--num-shots", str(a.shots))
    job = re.search(r"job id: (\d+)", salida).group(1)
    destino = a.hardware or "qx-emulador"
    print(f"→ job {job} enviado a {destino} ({a.shots} shots)")

    if a.hardware:  # registro obligatorio de todo uso de hardware real
        with open(REGISTRO, "a", encoding="utf-8") as f:
            f.write(f"| {datetime.now():%Y-%m-%d %H:%M} | {a.agente} | {destino} | {a.shots} "
                    f"| {job} | `{a.archivo.as_posix()}` |\n")

    resultados = esperar_resultado(job, a.max_minutos)
    total = sum(resultados.values())
    for k, v in sorted(resultados.items()):
        print(f"  {k}: {v:6d}  ({v / total:6.1%})")

    (RAIZ / "resultados").mkdir(exist_ok=True)
    archivo = RAIZ / "resultados" / f"qi_{job}_{destino}.json"
    archivo.write_text(json.dumps({"job": job, "backend": destino, "shots": a.shots,
                                   "circuito": a.archivo.as_posix(), "resultados": resultados},
                                  indent=2), encoding="utf-8")
    print(f"✓ guardado en {archivo.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
