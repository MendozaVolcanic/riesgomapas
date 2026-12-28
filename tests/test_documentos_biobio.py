"""Los documentos de los planes del Biobío, y los años que faltaban (27-dic-2026)."""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
m06 = importlib.import_module("06_areas_riesgo_prc")
biobio = importlib.import_module("geoide_biobio")

REVISADAS = yaml.safe_load((RAIZ / "config/laminas_revisadas_biobio.yaml").read_text(encoding="utf-8"))
CANDIDATAS = json.loads((RAIZ / "data/processed/biobio/eae/candidatas.json").read_text(encoding="utf-8"))
CATALOGO = json.loads((RAIZ / "web/data/biobio/catalogo-documentos.json").read_text(encoding="utf-8"))["comunas"]


def _areas(region):
    ruta = RAIZ / "web/data" / region / "areas-riesgo-inundacion.geojson"
    return [f["properties"] for f in json.loads(ruta.read_text(encoding="utf-8"))["features"]]


def test_cada_pagina_revisada_existe_en_su_pdf():
    for x in REVISADAS:
        pdf = [c for c in CANDIDATAS if c["archivo"] == x["archivo"]
               and (not x.get("dentro") or c["ruta"].endswith("/" + x["dentro"]))]
        assert len(pdf) == 1, (x["archivo"], x.get("dentro"))
        assert 1 <= min(x["paginas"]) and max(x["paginas"]) <= pdf[0]["paginas"], x


def test_lo_publicado_es_lo_revisado_y_nada_mas():
    publicado = {(d["archivo"], l.get("dentro"), l["pagina"])
                 for c in CATALOGO for d in c["documentos"] for l in d["laminas"]}
    assert publicado == {(x["archivo"], x.get("dentro"), p) for x in REVISADAS for p in x["paginas"]}
    assert len(publicado) == 79


def test_un_mapa_del_plan_metropolitano_no_se_cuenta_donde_no_dibuja_nada():
    por_comuna = {c["comuna"]: c["n_laminas"] for c in CATALOGO}
    assert por_comuna["Talcahuano"] == 2
    assert por_comuna["Santa Juana"] == por_comuna["Chiguayante"] == por_comuna["Florida"] == 0


def test_solo_el_seccional_el_venado_queda_sin_anio():
    sin = [p for r in ("araucania", "nuble", "biobio") for p in _areas(r) if not str(p["anio"])[:4].isdigit()]
    assert [p["origen_capa"] for p in sin] == ["GeoIDE Seccional_San_Pedro_de_La_Paz_Venado"] * 7


@pytest.mark.parametrize("region,comuna,anio", [
    ("biobio", "Arauco", "2014"), ("biobio", "Nacimiento", "2009"), ("biobio", "Hualqui", "2017"),
    ("araucania", "Loncoche", "1991")])
def test_el_anio_es_el_del_plan_que_trae_la_zona(region, comuna, anio):
    """Horcones no es de 1988 (plan original), ni Nacimiento de 2015 (decreto de expropiaciones)."""
    ps = [p for p in _areas(region) if p["comuna"] == comuna]
    assert ps and {p["anio"] for p in ps} == {anio}
    assert all("No es el año del estudio de riesgo" in p["anio_fuente"] for p in ps)


def test_se_cae_si_el_limite_urbano_deja_de_respaldar_el_anio(monkeypatch):
    lim = [{"attributes": {"COM": biobio.COMUNA_DE_CAPA[c], "N_DOC": d.split()[-1], "DO_1": f,
                           "INSTRUMENT": "Plan Regulador Comunal"}}
           for c, (d, f, _) in biobio.INSTRUMENTO_DE_CAPA.items()]
    monkeypatch.setattr(m06, "COMUNA_DE_CAPA", biobio.COMUNA_DE_CAPA)
    m06.comprobar_instrumentos(lim, biobio.INSTRUMENTO_DE_CAPA)
    lim[0]["attributes"]["DO_1"] = "01/01/1990"
    with pytest.raises(SystemExit):
        m06.comprobar_instrumentos(lim, biobio.INSTRUMENTO_DE_CAPA)


@pytest.mark.parametrize("region", ["araucania", "nuble", "biobio"])
def test_ninguna_area_de_riesgo_queda_con_la_forma_rota(region):
    """Al redondear, un borde fino se cruzaba consigo mismo (28-dic-2026)."""
    from shapely.geometry import shape
    ruta = RAIZ / "web/data" / region / "areas-riesgo-inundacion.geojson"
    malas = [f["properties"]["comuna"] for f in json.loads(ruta.read_text(encoding="utf-8"))["features"]
             if not shape(f["geometry"]).is_valid]
    assert malas == []
