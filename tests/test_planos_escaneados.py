"""Planos escaneados: que caigan donde deben. El control los lee con el datum equivocado."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml
from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_s = importlib.util.spec_from_file_location("m28", RAIZ / "scripts/28_planos_escaneados.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
PLANOS = yaml.safe_load((RAIZ / "config/planos_escaneados.yaml").read_text(encoding="utf-8"))["planos"]
CON_GRILLA = [p for p in PLANOS if "grilla" in p]
SIN_GRILLA = [p for p in PLANOS if "cruces" in p]


@pytest.mark.parametrize("p", CON_GRILLA, ids=lambda p: p["id"])
def test_la_grilla_calza(p):
    assert M.ajustar(p["grilla"])[2] < 5


@pytest.mark.parametrize("p", CON_GRILLA, ids=lambda p: p["id"])
def test_control_un_rotulo_mal_leido_se_nota(p):
    malo = [list(x) for x in p["grilla"]]
    malo[1][3] += 500
    assert M.ajustar(malo)[2] > 50


@pytest.mark.parametrize("p", SIN_GRILLA, ids=lambda p: p["id"])
def test_control_un_cruce_mal_leido_agranda_el_error(p):
    malo = {**p, "cruces": [list(x) for x in p["cruces"]]}
    malo["cruces"][1][2] += 0.003          # unos 260 m al este
    assert M.ubicar(p)[3] < M.MAXIMO_M < M.ubicar(malo)[3]


def test_trovolhue_calza_con_lo_que_ya_publica_el_minvu():
    """Comprobación independiente del método: el dato oficial no participó en el ajuste."""
    import shapely
    def lee(ruta, filtro):
        fs = json.loads((RAIZ / ruta).read_text(encoding="utf-8"))["features"]
        return shapely.unary_union([shapely.make_valid(shape(f["geometry"])) for f in fs if filtro(f["properties"])])
    nuestro = lee("data/processed/araucania/planos_escaneados/trovolhue-pr2-1987.geojson", lambda p: True)
    oficial = lee("web/data/araucania/areas-riesgo-inundacion.geojson", lambda p: p["comuna"] == "Carahue" and p["zona"] in ("ZR1a", "ZR-1b"))
    assert nuestro.intersection(oficial).area / nuestro.area > 0.9


def test_control_leerlo_como_wgs84_lo_corre_cientos_de_metros():
    p = next(p for p in PLANOS if "control_px" in p)
    X, o, _ = M.ajustar(p["grilla"])
    assert np.hypot(*M.corrimiento(p, X, o)[0]) < 40
    assert np.hypot(*M.corrimiento(p, X, o, 32718)[0]) > 300


@pytest.mark.parametrize("p", PLANOS, ids=lambda p: p["id"])
def test_cae_en_su_comuna(p):
    ruta = RAIZ / "data/processed/araucania/planos_escaneados" / f"{p['id']}.geojson"
    com = {f["properties"]["comuna"]: shape(f["geometry"]) for f in json.loads(
        (RAIZ / "web/data/araucania/territorio/comunas.geojson").read_text(encoding="utf-8"))["features"]}
    for f in json.loads(ruta.read_text(encoding="utf-8"))["features"]:
        assert com[p["comuna"]].contains(shape(f["geometry"]))
        assert f["properties"]["error_ubicacion_m"] < M.MAXIMO_M
