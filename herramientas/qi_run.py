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
    """Consulta el estado cada 15 s hasta 'completed'.

    Devuelve (histograma, datos crudos). Los datos crudos son una lista de strings, uno por
    shot, con los bits del registro clásico al revés: el último carácter es b[0].
    """
    limite = time.time() + max_minutos * 60
    while time.time() < limite:
        estado = re.search(r"status: '(\w+)'", qi("jobs", "status", job))
        estado = estado.group(1) if estado else "?"
        if estado == "completed":
            texto = qi("jobs", "final-result", job)
            hist = ast.literal_eval(re.search(r"'results': (\{[^}]*\})", texto).group(1))
            crudo = re.search(r"'raw_data': (\[[^\]]*\])", texto)
            return hist, (ast.literal_eval(crudo.group(1)) if crudo else None)
        if estado in {"failed", "cancelled"}:
            sys.exit(f"✗ job {job} terminó como {estado}. Ver: qi jobs logs {job}")
        time.sleep(15)
    sys.exit(f"… job {job} sigue en cola. Retomar con: qi jobs final-result {job}")


def correr(archivo: Path, hardware: str | None = None, shots: int = 1024, agente: str = "?",
           crudo: bool = False, max_minutos: int = 30, nota: str = "") -> dict:
    """Envía un circuito, espera el resultado y lo guarda. Usable desde otros scripts.

    Aplica las mismas barreras que la línea de comandos: emulador por defecto, tope de shots
    en hardware y registro obligatorio en memoria/uso_hardware.md.
    """
    if hardware:
        if shots > TOPE_SHOTS_HARDWARE:
            sys.exit(f"✗ en hardware el tope es {TOPE_SHOTS_HARDWARE} shots (pediste {shots})")
        backend_id = HARDWARE[hardware]
    else:
        backend_id = EMULADORES["qx"]

    args = ["run", "--file", str(archivo), "--backend-type-id", str(backend_id),
            "--num-shots", str(shots)] + (["--store-raw-data"] if crudo else [])
    job = re.search(r"job id: (\d+)", qi(*args)).group(1)
    # Privacidad (D13): en registros y resultados va la ruta RELATIVA al proyecto, nunca la de la PC
    archivo = Path(archivo).resolve()
    archivo = archivo.relative_to(RAIZ) if archivo.is_relative_to(RAIZ) else Path(archivo.name)
    destino = hardware or "qx-emulador"
    print(f"→ job {job} enviado a {destino} ({shots} shots)")

    if hardware:  # registro obligatorio de todo uso de hardware real
        with open(REGISTRO, "a", encoding="utf-8") as f:
            f.write(f"| {datetime.now():%Y-%m-%d %H:%M} | {agente} | {destino} | {shots} "
                    f"| {job} | `{Path(archivo).as_posix()}` {nota} |\n")

    resultados, datos_crudos = esperar_resultado(job, max_minutos)
    salida = {"job": job, "backend": destino, "shots": shots,
              "circuito": Path(archivo).as_posix(), "resultados": resultados}
    if datos_crudos is not None:
        salida["crudo"] = datos_crudos
    (RAIZ / "resultados").mkdir(exist_ok=True)
    (RAIZ / "resultados" / f"qi_{job}_{destino}.json").write_text(
        json.dumps(salida, indent=1), encoding="utf-8")
    return salida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo", type=Path, help="circuito .cq (cQASM 3.0)")
    ap.add_argument("--hardware", choices=sorted(HARDWARE), help="chip real (si no, emulador QX)")
    ap.add_argument("--shots", type=int, default=1024)
    ap.add_argument("--agente", default="?", help="quién lo corre: claude / grok / chatgpt")
    ap.add_argument("--crudo", action="store_true", help="guardar el resultado de cada shot")
    ap.add_argument("--max-minutos", type=int, default=30)
    a = ap.parse_args()

    r = correr(a.archivo, a.hardware, a.shots, a.agente, a.crudo, a.max_minutos)
    total = sum(r["resultados"].values())
    for k, v in sorted(r["resultados"].items()):
        print(f"  {k}: {v:6d}  ({v / total:6.1%})")
    print(f"✓ guardado en resultados/qi_{r['job']}_{r['backend']}.json")


if __name__ == "__main__":
    main()
