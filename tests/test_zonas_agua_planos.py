"""Las zonas de agua de los planes propuestos: qué son, que no rigen y dónde están.

Se escribió cuando la imagen de los planos salió del visor. Esa imagen mostraba usos de
suelo que se leían como riesgo, y dos de sus hojas estaban corridas 24 y 31 metros sin que
nada lo dijera: el ajuste de la grilla daba 0,2 m.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import yaml
from shapely.geometry import Point, shape

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "web" / "data" / "araucania"
FC = json.loads((WEB / "propuestas" / "zonas-agua.geojson").read_text(encoding="utf-8"))
CFG = yaml.safe_load((RAIZ / "config" / "zonas_agua_planos.yaml").read_text(encoding="utf-8"))
INDICE = json.loads((WEB / "planos" / "indice.json").read_text(encoding="utf-8"))

# Códigos impresos en los planos y su posición: el rótulo en el PDF, no el polígono.
# Los de Teodoro Schmidt y Hualpín sólo caen adentro con el corrimiento descontado.
IMPRESOS = [
    ("Galvarino", -72.794156, -38.410035, "AR-3"),
    ("Galvarino", -72.771493, -38.411701, "AR-2"),
    ("Pucón", -72.002659, -39.28954, "ZPBCL"),
    ("Barros Arana", -72.92746, -38.988947, "R-1"),
    ("Hualpín", -73.192643, -39.080631, "R-1"),
    ("Teodoro Schmidt", -73.089411, -38.999035, "R-1"),
]


def problemas(fc) -> list[str]:
    malos = []
    for i, f in enumerate(fc["features"]):
        p = f["properties"]
        q = f"{p.get('localidad')} {i}"
        if "no rige" not in (p.get("situacion") or "") or p.get("estado_tramite") != "Anteproyecto":
            malos.append(f"{q}: no dice que es una propuesta que no rige")
        if p.get("clase") not in ("riesgo", "proteccion"):
            malos.append(f"{q}: no dice si es riesgo o protección")
        if not p.get("nombre") or not p.get("plan") or not p.get("comuna"):
            malos.append(f"{q}: no dice qué es ni de qué plan")
        if not 0 < (p.get("error_m") or 0) < 15:
            malos.append(f"{q}: sin error en metros, o fuera de lo creíble ({p.get('error_m')})")
        if not str(p.get("url")).startswith("https://eae.mma.gob.cl/") or not p.get("pagina"):
            malos.append(f"{q}: sin enlace al documento")
        if p.get("efecto_legal"):
            malos.append(f"{q}: una propuesta no tiene efecto legal")
        if not shape(f["geometry"]).is_valid:
            malos.append(f"{q}: geometría inválida")
    return malos


def test_toda_zona_dice_que_es_y_que_no_rige():
    assert FC["features"] and problemas(FC) == []
    # Control: la prueba tiene que ver lo que falta.
    for campo, valor in (("situacion", "vigente"), ("error_m", None), ("clase", None), ("url", None)):
        malo = copy.deepcopy(FC)
        malo["features"][0]["properties"][campo] = valor
        assert problemas(malo), campo


def test_nunca_se_junta_con_lo_que_rige():
    vigente = json.loads((WEB / "areas-riesgo-inundacion.geojson").read_text(encoding="utf-8"))
    archivos = {f["properties"]["fuente"] for f in FC["features"]}
    assert not [f for f in vigente["features"]
                if f["properties"].get("fuente") in archivos or f["properties"].get("situacion")]


def test_los_codigos_impresos_caen_en_su_zona():
    for localidad, lon, lat, codigo in IMPRESOS:
        assert any(f["properties"]["localidad"] == localidad and f["properties"]["codigo"] == codigo
                   and shape(f["geometry"]).contains(Point(lon, lat)) for f in FC["features"]), (localidad, codigo)


def test_el_corrimiento_de_dos_hojas_esta_descontado_y_escrito():
    corr = {f["properties"]["localidad"]: f["properties"]["corregido_m"] for f in FC["features"]}
    assert 20 < corr["Hualpín"] < 28 and 27 < corr["Teodoro Schmidt"] < 35
    assert not any(v for k, v in corr.items() if k not in ("Hualpín", "Teodoro Schmidt"))


def test_solo_pasa_lo_que_tiene_que_ver_con_agua():
    permitido = {f["nombre"] for ley in CFG["leyendas"].values() for f in ley or []}
    assert {f["properties"]["nombre"] for f in FC["features"]} <= permitido
    assert not [n for n in permitido if any(x in n.lower() for x in ("residencial", "comercial", "productiva", "mixta"))]


def test_cada_plano_tiene_sus_zonas_o_se_dice_que_no_trae():
    con = {(f["properties"]["comuna"], f["properties"]["localidad"]) for f in FC["features"]}
    sin = {(x["comuna"], x["localidad"]) for x in FC["sin_agua"]}
    todos = {(p["comuna"], p["localidad"]) for p in INDICE["planos"]}
    assert con | sin == todos and not con & sin
    assert sin == {("Pitrufquén", "Comuy")}
    estado = json.loads((WEB / "estado-comunas.json").read_text(encoding="utf-8"))["comunas"]
    assert [c["planos_sin_agua"] for c in estado if c["comuna"].startswith("Pitrufqu")] == [["Comuy"]]


def test_la_imagen_del_plano_salio_del_visor():
    for a in ("index.html", "app.js", "globos.js"):
        t = (RAIZ / "web" / a).read_text(encoding="utf-8")
        assert "cap-planos" not in t and "btn-plano" not in t, a
