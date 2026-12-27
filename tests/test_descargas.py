"""Lo que se descarga dice lo mismo que el visor.

  - Qué mide: que cada capa del GeoPackage tenga los mismos elementos y la misma superficie
    que su GeoJSON, que el KML también, y que todo caiga en La Araucanía.
  - Cómo sabría que se equivoca: el control quita un polígono y exige que se note.
"""
import importlib.util
import json
import sys
from pathlib import Path

import geopandas as gpd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_s = importlib.util.spec_from_file_location("m29", RAIZ / "scripts/29_descargas.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)


def iguales(a, b) -> bool:
    ha, hb = (float(x.to_crs(32718).area.sum()) for x in (a, b))
    return len(a) == len(b) and abs(ha - hb) <= max(ha, hb) * 1e-4


@pytest.mark.parametrize("capa", M.CAPAS)
def test_descarga_igual_al_visor(capa):
    visor, _ = M.leer(M.CAPAS[capa][0])
    gpkg = gpd.read_file(M.SALIDA / M.GPKG, layer=capa)
    assert iguales(visor, gpkg) and gpkg.is_valid.all()
    assert iguales(visor, gpd.read_file(M.SALIDA / f"{capa}.kml"))
    assert not iguales(visor, gpkg.iloc[1:])          # control


@pytest.mark.parametrize("capa", M.CAPAS)
def test_los_atributos_no_se_corren_de_columna(capa):
    visor, _ = M.leer(M.CAPAS[capa][0])
    gpkg = gpd.read_file(M.SALIDA / M.GPKG, layer=capa)
    kml = gpd.read_file(M.SALIDA / f"{capa}.kml")
    texto = lambda s: s.map(lambda v: "" if v is None or v != v else str(v)).tolist()
    for c in ("comuna", "clase", "zona", "sector", "track", "causa"):
        if c in visor:
            assert texto(visor[c]) == texto(gpkg[c]), c
            col = next(x for x in kml.columns if x.lower() == "description")
            assert all(not v or f"{c}: {v}" in d for v, d in zip(texto(visor[c]), kml[col])), c


def test_todo_cae_en_la_region():
    com = gpd.read_file(RAIZ / "web/data/araucania/territorio/comunas.geojson").to_crs(32718).buffer(300).union_all()
    for capa in M.CAPAS:
        assert gpd.read_file(M.SALIDA / M.GPKG, layer=capa).to_crs(32718).intersects(com).all(), capa


def test_cada_capa_lleva_su_procedencia():
    t = gpd.read_file(M.SALIDA / M.GPKG, layer="leeme_procedencia")
    assert set(t["capa"]) == set(M.CAPAS) and t["incertidumbre"].str.len().min() > 40
    assert {c["capa"] for c in json.loads((M.SALIDA / "indice.json").read_text(encoding="utf-8"))["capas"]} == set(M.CAPAS)


@pytest.mark.parametrize("capa", M.CAPAS)
def test_el_kml_trae_color_y_nombres_en_palabras(capa):
    """Sin estilo, Google Earth pinta de blanco opaco; y «CHILLÁN, ARA» no le dice nada a nadie."""
    kml = (M.SALIDA / f"{capa}.kml").read_text(encoding="utf-8")
    n = kml.count("<Placemark")
    assert n and kml.count("<styleUrl>#c") == n and "<PolyStyle><color>59" in kml
    assert f"<name>{capa}</name>" not in kml
