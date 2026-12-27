"""Lo que el visor daba a entender y no era: calles anegadas calladas y zonas sin amenaza
declarada contadas como inundación (auditoría del 26-dic-2026)."""
import importlib
import json
import sys
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web" / "data"
sys.path.insert(0, str(WEB.parent.parent / "scripts"))      # sin esto sólo pasaba junto a otras pruebas
REGIONES = ("araucania", "nuble", "biobio")
DUDA = ("La ordenanza nombra esta zona como área de riesgo sin decir",
        "El nombre de la zona no dice por qué se restringe")


def _lee(r, a):
    return json.loads((WEB / r / a).read_text(encoding="utf-8"))


@pytest.mark.parametrize("r", REGIONES)
def test_las_calles_anegadas_van_aparte_y_estan_todas(r):
    calles = _lee(r, "calles-anegadas.geojson")["features"]
    todos = [f for p in (WEB / r / "puntos-criticos").glob("*.geojson")
             for f in json.loads(p.read_text(encoding="utf-8"))["features"]]
    drenaje = [f for f in todos if any(x in (f["properties"]["causa"] or "")
                                       for x in ("colectores", "Anegamiento de caminos"))]
    assert len(calles) == len(drenaje) > 0
    desborde = {f["properties"]["causa"] for f in _lee(r, "puntos-criticos-inundacion.geojson")["features"]}
    assert not desborde & {f["properties"]["causa"] for f in calles}


def test_elegir_deja_fuera_las_demas_causas():
    m = importlib.import_module("34_calles_anegadas")
    f = lambda c: {"geometry": None, "properties": {"causa": c}}  # noqa: E731
    assert len(m.elegir([f(m.CAUSAS[0]), f("Acumulación de nieve"),
                         f("Inundación por desborde de cauce")])) == 1


@pytest.mark.parametrize("r", REGIONES)
def test_zona_sin_amenaza_declarada_lleva_la_marca(r):
    for f in _lee(r, "areas-riesgo-inundacion.geojson")["features"]:
        p = f["properties"]
        # O el plan no dice de qué es el riesgo, o lo dice y no es agua (Tomé y Santa Bárbara).
        motivo = str(p.get("nota_fuente") or "").startswith(DUDA) or bool(p.get("el_plan_la_llama"))
        assert (p.get("amenaza_declarada") is False) == motivo, p["zona"]


def test_esas_zonas_no_suman_gente_a_la_inundacion_de_rio():
    d = _lee("biobio", "poblacion-expuesta.json")
    sp = {c["subcapa"]: c["comunas"].get("SAN PEDRO DE LA PAZ") for c in d["capas"]}
    assert sp["sin_amenaza_declarada"]["personas"]["reparto"] > sp["fluvial"]["personas"]["reparto"]
    assert sp["fluvial"]["personas"]["reparto"] < 5000   # con ellas eran unas 17.100


def test_los_mapas_que_no_podemos_dibujar_se_enlazan():
    d = _lee("biobio", "mapas-de-otros.json")["mapas"]
    assert {"Lota", "Curanilahue", "Talcahuano"} <= {c for m in d for c in m["comunas"]}
    assert all(m["url"].startswith("https://") and m["por_que_no_esta"] for m in d)
