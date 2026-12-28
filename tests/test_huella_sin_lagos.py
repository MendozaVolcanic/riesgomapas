"""La huella del satélite no puede marcar como inundación el agua de un lago (28-dic-2026)."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("region", ["araucania", "nuble", "biobio"])
def test_no_hay_inundacion_dentro_de_un_lago(region):
    lagos = gpd.read_file(RAIZ / f"data/processed/{region}/lagos_embalses.geojson").to_crs(32718)
    huella = gpd.read_file(RAIZ / f"web/data/{region}/sar/huella-observada.geojson").to_crs(32718)
    dentro = gpd.overlay(huella.assign(geometry=huella.make_valid())[["geometry"]],
                         lagos.assign(geometry=lagos.make_valid())[["geometry"]], keep_geom_type=True)
    assert dentro.area.sum() / 1e4 < 1, "hectáreas dentro de lagos"


@pytest.mark.parametrize("region", ["araucania", "nuble"])
def test_las_cifras_salen_de_lo_publicado(region):
    base = RAIZ / f"web/data/{region}/sar"
    fs = json.loads((base / "huella-observada.geojson").read_text(encoding="utf-8"))["features"]
    i = json.loads((base / "indice.json").read_text(encoding="utf-8"))
    for e in i.get("eventos") or [i]:
        suyas = [f for f in fs if f["properties"]["evento"] == e["evento"]["nombre"]]
        assert e["resumen"]["poligonos"] == len(suyas) == sum(t["poligonos"] for t in e["tracks"])
