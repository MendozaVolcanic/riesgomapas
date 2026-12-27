"""De qué instrumento y de qué año es cada área de riesgo de Ñuble (26-dic-2026).

GeoIDE no trae documento en esas capas. Lo que se exige: que el año vaya por capa, que
diga de dónde salió, y que el script se caiga si el MINVU deja de respaldarlo.
"""
from __future__ import annotations

import collections
import importlib
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
m06 = importlib.import_module("06_areas_riesgo_prc")
nuble = importlib.import_module("geoide_nuble")

ESPERADO = {                       # comuna: (polígonos, año, documento)
    "Bulnes": (10, "2015", "Resolución 125"),
    "Chillán": (59, "2016", "Decreto Alcaldicio 7458"),
    "Chillán Viejo": (28, "2012", "Decreto Alcaldicio 4505"),
    "Cobquecura": (7, "2001", "Resolución 132"),
    "Coelemu": (3, "2010", "Resolución 163"),
    "Pemuco": (5, "2014", "Resolución 190"),
    "Yungay": (4, "1993", "Resolución 2"),
}


def _publicado():
    ruta = RAIZ / "web" / "data" / "nuble" / "areas-riesgo-inundacion.geojson"
    return [f["properties"] for f in json.loads(ruta.read_text(encoding="utf-8"))["features"]]


def _limites(cambio=None):
    cambio = cambio or {}
    return [{"attributes": {"COM": nuble.COMUNA_DE_CAPA[capa],
                            "INSTRUMENT": f"Plan Regulador Comunal de {nuble.COMUNA_DE_CAPA[capa]}",
                            "N_DOC": doc.split()[-1], "DO": cambio.get(capa, fecha)}}
            for capa, (doc, fecha, _) in nuble.INSTRUMENTO_DE_CAPA.items()]


def test_cada_poligono_dice_su_instrumento_su_anio_y_de_donde_salio():
    ps = _publicado()
    assert collections.Counter(p["comuna"] for p in ps) == {c: v[0] for c, v in ESPERADO.items()}
    for p in ps:
        _, anio, doc = ESPERADO[p["comuna"]]
        assert p["anio"] == anio
        assert p["instrumento"].startswith(f"Plan Regulador Comunal de {p['comuna']}, {doc},")
        assert p["instrumento"].endswith(anio)
        assert "Diario Oficial" in p["anio_fuente"] and "estudio de riesgo" in p["anio_fuente"]


def test_coelemu_no_lleva_el_anio_de_su_modificacion():
    """PRC_NUBLE llama a la capa «PRC_Coelemu_20160121»: es otra resolución, de otra zona."""
    assert {p["anio"] for p in _publicado() if p["comuna"] == "Coelemu"} == {"2010"}


def test_toda_capa_con_agua_tiene_instrumento():
    assert set(nuble.INSTRUMENTO_DE_CAPA) == {k[0] for k in nuble.ZONAS_GEOIDE}


def test_se_cae_si_el_limite_urbano_ya_no_calza(monkeypatch):
    monkeypatch.setattr(m06, "COMUNA_DE_CAPA", nuble.COMUNA_DE_CAPA)
    tabla = nuble.INSTRUMENTO_DE_CAPA
    ley = {"attributes": {"COM": "Yungay", "INSTRUMENT": "Ley General de Urbanismo",
                          "N_DOC": "9", "DO": "01/01/1999"}}
    m06.comprobar_instrumentos(_limites() + [ley], tabla)
    with pytest.raises(SystemExit, match="PRC_Coelemu"):
        m06.comprobar_instrumentos(_limites({"PRC_Coelemu": "21/01/2016"}), tabla)
    with pytest.raises(SystemExit, match="nada"):
        m06.comprobar_instrumentos([], tabla)


def test_lo_que_no_es_de_agua_no_hereda_el_anio():
    """Las zonas del agregado nacional no pasaron por esta comprobación."""
    ruta = RAIZ / "data" / "processed" / "nuble" / "areas_riesgo_prc.geojson"
    otros = [f["properties"] for f in json.loads(ruta.read_text(encoding="utf-8"))["features"]
             if not f["properties"]["es_inundacion"]]
    assert otros
    assert {p["anio"] for p in otros} == {"no declarado por la fuente"}


def test_las_descargas_llevan_el_instrumento_y_conservan_su_estilo():
    """Regenerar sobre un KML existente lo escribía con otro controlador, que anida los
    documentos y pierde el estilo: Google Earth lo pinta de blanco opaco. Va semitransparente, para ver la foto."""
    dl = RAIZ / "web" / "descargas" / "nuble"
    for capa in ("a_plan_regulador", "b_huella_satelite"):
        kml = (dl / f"{capa}.kml").read_text(encoding="utf-8")
        assert kml.count("<Document") == 1 and "<PolyStyle><color>59" in kml, capa
    kml = (dl / "a_plan_regulador.kml").read_text(encoding="utf-8")
    assert kml.count("instrumento: Plan Regulador Comunal de") == 116
