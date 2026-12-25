"""Las solicitudes por Ley 20.285 cubren las 32 comunas y sólo citan códigos cotejados.

Las dos preguntas del instrumento:
  - Qué mide: que cada comuna tenga su bloque, que todo código del Banco de Proyectos
    citado esté en cotejo_bip.json, y que ningún enlace local esté roto.
  - Cómo sabría que se equivoca: `test_control_*` fabrica un código sin cotejar y exige
    que se denuncie. No sabe si el organismo elegido es el competente.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
DOC = RAIZ / "docs" / "SOLICITUDES_TRANSPARENCIA.md"
COTEJO = RAIZ / "docs/auditorias/2026-12-25-levantamiento/cotejo_bip.json"


def sin_cotejar(texto: str) -> set[str]:
    hechos = {p["codigo"] for p in json.loads(COTEJO.read_text(encoding="utf-8"))["proyectos"]}
    return set(re.findall(r"\b[2-5]0\d{6}\b", texto)) - hechos


def test_todo_codigo_citado_esta_cotejado():
    assert sin_cotejar(DOC.read_text(encoding="utf-8")) == set()


def test_control_denuncia_un_codigo_sin_cotejar():
    assert sin_cotejar("la iniciativa 30101998 y la 30101997") == {"30101998"}


def test_estan_las_32_comunas():
    planes = yaml.safe_load((RAIZ / "config/planes.yaml").read_text(encoding="utf-8"))["planes"]
    titulos = re.findall(r"^### (?!\d)(.+)$", DOC.read_text(encoding="utf-8"), re.M)
    assert len(titulos) == 32 and set(titulos) == {p["comuna"] for p in planes}


def test_enlaces_locales_existen():
    for ruta in re.findall(r"\]\((?!https?:)([^)#]+)", DOC.read_text(encoding="utf-8")):
        assert (DOC.parent / ruta).exists(), ruta
