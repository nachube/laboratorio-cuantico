"""Publica un hallazgo: valida → busca secretos → tests → commit → push → release de GitHub.

Zenodo (integración GitHub ↔ Zenodo) archiva cada release y le asigna un DOI.
Reglas completas en PUBLICAR.md.

Uso (desde la raíz del proyecto):
    python -m herramientas.publicar hallazgos/AAAA-MM-DD-slug --simulacro   # sólo chequea
    python -m herramientas.publicar hallazgos/AAAA-MM-DD-slug               # publica
"""
import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

SECCIONES = ["Resumen", "Abstract (EN)", "Pregunta", "Método", "Resultados", "Limitaciones",
             "Trabajo previo", "Cómo reproducir", "Declaración de uso de IA"]
TIPOS = {"reproducción", "nota técnica", "resultado nuevo"}
# Sólo I.J.R. completa esta línea (ver PUBLICAR.md §2.6)
APROBACION = re.compile(r"Aprobado por:\**\s*(?:I\.J\.R\.|I.J.R.)\s*[—–-]\s*\d{4}-\d{2}-\d{2}")
SECRETOS = re.compile(r"(ghp_|github_pat_|sk-[A-Za-z0-9]{10}|xai-|AKIA[0-9A-Z]{12}|"
                      r"(token|api[_-]?key|password|secret)\s*[=:]\s*\S{8,})", re.I)


def fallar(msg: str):
    sys.exit(f"✗ {msg}")


def correr(*cmd: str, capturar=False) -> str:
    r = subprocess.run(cmd, cwd=RAIZ, text=True, capture_output=capturar)
    if r.returncode:
        fallar(f"falló: {' '.join(cmd)}\n{r.stderr or ''}")
    return r.stdout if capturar else ""


def validar(carpeta: Path) -> tuple[str, str]:
    """Chequea estructura y contenido. Devuelve (título, tipo)."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+", carpeta.name):
        fallar("la carpeta debe llamarse AAAA-MM-DD-slug (minúsculas, guiones)")
    readme = carpeta / "README.md"
    if not readme.exists():
        fallar("falta README.md (copiar hallazgos/PLANTILLA.md)")
    texto = readme.read_text(encoding="utf-8")

    faltan = [s for s in SECCIONES if not re.search(rf"^## {re.escape(s)}\s*$", texto, re.M)]
    if faltan:
        fallar(f"faltan secciones: {', '.join(faltan)}")
    if "<Título" in texto or "**Fecha:** AAAA" in texto or "3–5 líneas" in texto or "<agente" in texto:
        fallar("quedaron campos de la plantilla sin completar")
    # D11: atribución honesta y disclaimer obligatorio arriba de todo
    if "**Elaborado por:**" not in texto or "**Disclaimer" not in texto.split("## Resumen")[0]:
        fallar("falta 'Elaborado por' o el disclaimer obligatorio antes del Resumen (PUBLICAR.md §2.7)")
    tipo = re.search(r"\*\*Tipo:\*\*\s*(.+)", texto)
    if not tipo or tipo.group(1).strip() not in TIPOS:
        fallar(f"el tipo debe ser uno de: {', '.join(sorted(TIPOS))}")
    if not APROBACION.search(texto):
        fallar("falta la aprobación de I.J.R. ('Aprobado por: I.J.R. — AAAA-MM-DD')")
    if not (carpeta / "reproducir.txt").exists():
        fallar("falta reproducir.txt con el comando para reproducir")
    if not list(carpeta.glob("datos/*.csv")) + list(carpeta.glob("datos/*.json")):
        fallar("faltan datos crudos en datos/ (.csv o .json)")

    titulo = texto.splitlines()[0].lstrip("# ").strip()
    return titulo, tipo.group(1).strip()


def buscar_secretos(carpeta: Path):
    for f in carpeta.rglob("*"):
        if f.is_file() and f.suffix in {".md", ".txt", ".csv", ".json", ".py", ".yaml"}:
            if m := SECRETOS.search(f.read_text(encoding="utf-8", errors="ignore")):
                fallar(f"posible secreto en {f.relative_to(carpeta)}: '{m.group(0)[:12]}…'")


def actualizar_indice(carpeta: Path, titulo: str, tipo: str):
    indice = RAIZ / "hallazgos" / "INDICE.md"
    linea = f"- {date.today()} · {tipo} · {titulo} · `{carpeta.name}/`\n"
    if carpeta.name not in indice.read_text(encoding="utf-8"):
        with open(indice, "a", encoding="utf-8") as f:
            f.write(linea)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--simulacro", action="store_true", help="valida todo sin subir nada")
    args = ap.parse_args()
    carpeta = (RAIZ / args.carpeta).resolve()

    titulo, tipo = validar(carpeta)
    buscar_secretos(carpeta)
    print(f"✓ estructura y aprobación OK: «{titulo}» ({tipo})")
    correr(sys.executable, "-m", "pytest", "tests", "-q")
    print("✓ tests OK")
    if args.simulacro:
        print("Simulacro terminado: no se subió nada.")
        return

    etiqueta = f"hallazgo-{carpeta.name}"
    actualizar_indice(carpeta, titulo, tipo)
    correr("git", "add", "-A")
    # Segunda barrera: revisar TODO lo que se va a subir, no sólo la carpeta del hallazgo
    if m := SECRETOS.search(correr("git", "diff", "--cached", capturar=True)):
        correr("git", "reset", "-q")
        fallar(f"posible secreto en los cambios a subir: '{m.group(0)[:12]}…' — no se subió nada")
    correr("git", "commit", "-m", f"Hallazgo: {titulo}")
    correr("git", "tag", etiqueta)
    correr("git", "push", "origin", "HEAD", "--tags")
    correr("gh", "release", "create", etiqueta, "--title", titulo,
           "--notes-file", str(carpeta / "README.md"))
    print(f"✓ publicado como release {etiqueta}. Zenodo asigna el DOI en unos minutos.")


if __name__ == "__main__":
    main()
