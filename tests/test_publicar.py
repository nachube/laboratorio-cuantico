"""El publicador debe frenar todo lo que no cumpla PUBLICAR.md, sobre todo sin aprobación."""
from pathlib import Path

import pytest

from herramientas.publicar import buscar_secretos, validar

PLANTILLA = (Path(__file__).parent.parent / "hallazgos" / "PLANTILLA.md").read_text(encoding="utf-8")


def armar(tmp_path, texto: str) -> Path:
    c = tmp_path / "2026-12-01-prueba"
    (c / "datos").mkdir(parents=True)
    (c / "datos" / "r.csv").write_text("d,p\n3,0.01\n")
    (c / "reproducir.txt").write_text("python -m experimentos.umbral\n")
    (c / "README.md").write_text(texto, encoding="utf-8")
    return c


def completo(aprobado: bool) -> str:
    t = (PLANTILLA.replace("<Título corto y concreto>", "Prueba")
         .replace("**Tipo:** reproducción | nota técnica | resultado nuevo", "**Tipo:** reproducción")
         .replace("**Fecha:** AAAA-MM-DD", "**Fecha:** 2026-12-01")
         .replace("3–5 líneas", "Resumen real")
         .replace('<agente(s) de IA que hicieron el trabajo, p. ej. "Claude, an AI assistant made by Anthropic">',
                  "Claude, an AI assistant made by Anthropic")
         .replace("<agente>", "Claude"))
    if aprobado:
        t = t.replace("_(pendiente — sólo lo completa I.J.R.)_", "I.J.R. — 2026-12-01")
    return t


def test_plantilla_sin_completar_se_rechaza(tmp_path):
    with pytest.raises(SystemExit):
        validar(armar(tmp_path, PLANTILLA))


def test_sin_aprobacion_se_rechaza(tmp_path):
    with pytest.raises(SystemExit, match="aprobación"):
        validar(armar(tmp_path, completo(aprobado=False)))


def test_completo_y_aprobado_pasa(tmp_path):
    assert validar(armar(tmp_path, completo(aprobado=True))) == ("Prueba", "reproducción")


def test_detecta_secretos(tmp_path):
    c = armar(tmp_path, completo(aprobado=True))
    (c / "notas.txt").write_text("IBM_QUANTUM_TOKEN=abcdef1234567890")
    with pytest.raises(SystemExit, match="secreto"):
        buscar_secretos(c)
