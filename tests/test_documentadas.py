"""Capa E: inundaciones documentadas por prensa o autoridad (script 23).

Qué mide: que cada evento publicado lleve su procedencia completa (fuente con
enlace, fecha, error de ubicación positivo y sello de capa), que no se cuele
ninguna evacuación, corte de ruta ni remoción, que la capa no entre al veredicto
y que el visor la guarde para uso sin señal.

Cómo sabría que se equivoca: cada comprobación tiene su control, que fabrica el
defecto sobre una copia del dato y exige que la regla lo denuncie (REGLAS §4.2).
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
GEOJSON = RAIZ / "web" / "data" / "araucania" / "documentadas" / "inundaciones-documentadas.geojson"
RUTA_WEB = "data/araucania/documentadas/inundaciones-documentadas.geojson"
INSUMO = RAIZ / "data" / "processed" / "araucania" / "documentadas" / "eventos.json"
APP = RAIZ / "web" / "app.js"
SW = RAIZ / "web" / "sw.js"

PROHIBIDOS = ("evacu", "corte de ruta", "remoci")


def _fc() -> dict:
    return json.loads(GEOJSON.read_text(encoding="utf-8"))


def _insumo() -> dict:
    return {e["id"]: e for e in json.loads(INSUMO.read_text(encoding="utf-8"))}


# ----------------------------------------------------------- reglas puras

def defectos_de_procedencia(f: dict) -> list[str]:
    p = f.get("properties") or {}
    mal = []
    if not str(p.get("fuente_url") or "").startswith(("http://", "https://")):
        mal.append("fuente_url")
    if not re.match(r"^\d{4}-\d{2}(-\d{2})?", str(p.get("fecha") or "")):
        mal.append("fecha")
    if not isinstance(p.get("error_m"), (int, float)) or p["error_m"] <= 0:
        mal.append("error_m")
    if p.get("capa_evidencia") != "E_documentado":
        mal.append("capa_evidencia")
    if p.get("fuente_tipo") not in ("prensa", "oficial"):
        mal.append("fuente_tipo")
    if p.get("confianza") not in ("alta", "media", "baja"):
        mal.append("confianza")
    if not p.get("segundo_lector"):
        mal.append("segundo_lector")
    if not p.get("fuente") or not p.get("anio"):
        mal.append("sello")
    return mal


def no_prueba_agua(f: dict, insumo: dict) -> bool:
    p = f["properties"]
    fen = str(p.get("fenomeno") or "").lower()
    origen = insumo.get(p.get("id"), {})
    return (any(k in fen for k in PROHIBIDOS)
            or origen.get("agua") != "confirmada por la fuente"
            or bool(origen.get("fuera_region")))


def cuerpo_de_evaluar(js: str) -> str:
    """El texto de `function evaluar(...)` hasta su llave de cierre."""
    i = js.index("function evaluar(")
    j = js.index("{", i)
    prof = 0
    for k in range(j, len(js)):
        prof += {"{": 1, "}": -1}.get(js[k], 0)
        if prof == 0:
            return js[i:k + 1]
    raise AssertionError("evaluar() sin cierre")


def menciona_documentadas(texto: str) -> bool:
    return bool(re.search(r"documentad|cap-doc|doc-fill|doc-punto", texto))


# ----------------------------------------------------------- sobre el dato

def test_entran_los_25_eventos_de_agua_confirmada():
    fc = _fc()
    esperados = [e for e in _insumo().values()
                 if e["agua"] == "confirmada por la fuente" and not e.get("fuera_region")
                 and e.get("lon") is not None and e.get("lat") is not None]
    assert len(esperados) == 25
    assert sorted(f["properties"]["id"] for f in fc["features"]) == \
        sorted(e["id"] for e in esperados)
    bajas = [f for f in fc["features"] if f["properties"]["confianza"] == "baja"]
    assert len(bajas) == 2


def test_cada_feature_trae_su_procedencia():
    fc = _fc()
    assert fc["procedencia"]["capa_evidencia"] == "E_documentado"
    mal = {f["properties"].get("id"): d for f in fc["features"]
           if (d := defectos_de_procedencia(f))}
    assert not mal, f"features sin procedencia completa: {mal}"


def test_control_procedencia_denuncia_el_defecto():
    f = json.loads(json.dumps(_fc()["features"][0]))
    assert defectos_de_procedencia(f) == []
    f["properties"]["error_m"] = 0
    del f["properties"]["fuente_url"]
    f["properties"]["capa_evidencia"] = "B_observado"
    assert set(defectos_de_procedencia(f)) >= {"error_m", "fuente_url", "capa_evidencia"}


def test_no_se_colo_ninguna_evacuacion_corte_ni_remocion():
    ins = _insumo()
    colados = [f["properties"]["id"] for f in _fc()["features"] if no_prueba_agua(f, ins)]
    assert not colados, f"eventos que no prueban agua: {colados}"


def test_control_evacuacion_se_detecta():
    ins = _insumo()
    evac = next(e for e in ins.values() if e["agua"] == "solo evacuación o aislamiento")
    falso = {"properties": {"id": evac["id"], "fenomeno": evac["fenomeno"]}}
    assert no_prueba_agua(falso, ins)
    corte = {"properties": {"id": "x", "fenomeno": "desborde + corte de ruta"}}
    assert no_prueba_agua(corte, ins)


def test_el_circulo_tiene_el_radio_del_error():
    """Un alfiler no: cada feature es un polígono cuyo borde está a `error_m`
    del lugar nombrado, con tolerancia de 1 %."""
    for f in _fc()["features"]:
        p = f["properties"]
        assert f["geometry"]["type"] == "Polygon"
        lat0 = math.radians(p["lat"])
        for lon, lat in f["geometry"]["coordinates"][0][::8]:
            dy = (lat - p["lat"]) * 111_195
            dx = (lon - p["lon"]) * 111_195 * math.cos(lat0)
            assert math.hypot(dx, dy) == pytest.approx(p["error_m"], rel=0.01), p["id"]


# ----------------------------------------------------------- sobre el visor

def test_la_capa_no_entra_a_evaluar():
    js = APP.read_text(encoding="utf-8")
    assert "${DATOS}documentadas/inundaciones-documentadas.geojson" in js
    assert not menciona_documentadas(cuerpo_de_evaluar(js)), \
        "evaluar() lee la capa documentada: no puede entrar al veredicto"


def test_control_evaluar_que_la_leyera_se_detecta():
    js = APP.read_text(encoding="utf-8")
    roto = js.replace("function evaluar(lon, lat) {",
                      "function evaluar(lon, lat) {\n  const doc = estado.documentadas;", 1)
    assert roto != js
    assert menciona_documentadas(cuerpo_de_evaluar(roto))


def test_sw_guarda_el_archivo_offline():
    sw = SW.read_text(encoding="utf-8")
    armazon = sw[sw.index("const ARMAZON"):sw.index("];", sw.index("const ARMAZON"))]
    assert f"'{RUTA_WEB}'" in armazon, "sw.js no precachea la capa documentada"
