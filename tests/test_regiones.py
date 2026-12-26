"""Guardas de tener más de una región.

Qué se exige y por qué: una corrida de una región no puede escribir en la carpeta de
otra, ni una comuna quedar muda porque su nombre no calza entre fuentes. Las dos fallas
son mudas: el archivo existe y el mapa se dibuja.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
REGIONES = sorted(p.stem for p in (RAIZ / "config" / "regiones").glob("*.yaml"))


def k(t):
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().upper().strip()


def cfg(r):
    return yaml.safe_load((RAIZ / "config" / "regiones" / f"{r}.yaml").read_text(encoding="utf-8"))


def web(r, rel):
    return json.loads((RAIZ / "web" / "data" / r / rel).read_text(encoding="utf-8"))


def comunas(r):
    return {k(c) for prov in cfg(r)["provincias"].values() for c in prov}


def regiones_js() -> dict:
    """Lo que lee el visor y el service worker (scripts/30_regiones.py)."""
    t = (RAIZ / "web" / "regiones.js").read_text(encoding="utf-8")
    return json.loads(t[t.index("{"):t.rindex("}") + 1])


def archivos_guardados(r) -> set[str]:
    """Lo que un celular guarda para ver esa región sin señal."""
    return {f"data/{r}/{a}" for a in regiones_js()[r]["archivos"]}


def _comun(*args):
    codigo = "import comun; print(comun.REGION, comun.WEB_DATA.name, comun.DATA_PROC.name, comun.sys.argv[1:])"
    entorno = {**os.environ, "PYTHONPATH": str(RAIZ / "scripts")}
    entorno.pop("RIESGOMAPAS_REGION", None)
    return subprocess.run([sys.executable, "-c", codigo, *args], env=entorno,
                          capture_output=True, text=True)


def test_la_region_pedida_cambia_las_rutas_y_no_estorba_a_argparse():
    assert _comun("--region", "nuble", "--limite", "3").stdout.split(maxsplit=3) == [
        "nuble", "nuble", "nuble", "['--limite', '3']\n"]
    assert _comun().stdout.startswith("araucania araucania araucania")


def test_una_region_que_no_existe_detiene_el_script():
    r = _comun("--region", "ñublee")
    assert r.returncode != 0 and "no existe" in r.stderr
    assert _comun("--region").returncode != 0


@pytest.mark.parametrize("r", REGIONES)
def test_las_mismas_comunas_en_todas_las_fuentes(r):
    c = comunas(r)
    assert {k(f["properties"]["comuna"]) for f in web(r, "territorio/comunas.geojson")["features"]} == c
    assert {k(x["comuna"]) for x in web(r, "estado-comunas.json")["comunas"]} == c
    alias = {k(a): k(b) for a, b in (cfg(r).get("correcciones_nombre_comuna") or {}).items()}
    raras = {k(x["comuna"]).replace(" ", "") for x in web(r, "indice-comunas.json")["comunas"]}
    assert raras <= {alias.get(x, x).replace(" ", "") for x in c}
    assert {k(f["properties"]["comuna"]) for f in
            web(r, "areas-riesgo-inundacion.geojson")["features"]} <= c


@pytest.mark.parametrize("r", REGIONES)
def test_ningun_dato_cae_fuera_del_recuadro_de_su_region(r):
    o, s, e, n = cfg(r)["region"]["bbox"]
    vo, vs, ve, vn = cfg(r)["vista"]
    assert vo <= o and vs <= s and ve >= e and vn >= n

    def puntos(c):
        if isinstance(c[0], (int, float)):
            yield c
        else:
            for x in c:
                yield from puntos(x)
    for rel in ("puntos-criticos-inundacion.geojson", "areas-riesgo-inundacion.geojson",
                "territorio/comunas.geojson"):
        for f in web(r, rel)["features"]:
            for x, y, *_ in puntos(f["geometry"]["coordinates"]):
                assert o - .01 <= x <= e + .01 and s - .01 <= y <= n + .01, (rel, x, y)


def test_nuble_publica_lo_medido_en_el_servicio():
    """Contado en los servicios el 25-dic-2026, antes de escribir la configuración."""
    assert len(web("nuble", "puntos-criticos-inundacion.geojson")["features"]) == 379
    fs = [f["properties"] for f in web("nuble", "areas-riesgo-inundacion.geojson")["features"]]
    por = {}
    for p in fs:
        por[p["tipo_hidrico"]] = por.get(p["tipo_hidrico"], 0) + 1
    assert por == {"anegamiento": 74, "fluvial": 42}
    assert sum(c["personas"] for c in web("nuble", "estado-comunas.json")["comunas"]) == 508_206


def test_donde_no_se_busco_no_se_dice_que_no_hay():
    for c in web("nuble", "estado-comunas.json")["comunas"]:
        assert c["laminas_localizadas"] is None
        assert not any("no le encontramos ninguna lámina" in x for x in c["le_falta"])


@pytest.mark.parametrize("r", REGIONES)
def test_cada_crecida_del_satelite_va_con_su_nombre(r):
    if not (RAIZ / "web" / "data" / r / "sar" / "indice.json").exists():
        pytest.skip("la región no tiene huella")
    i = web(r, "sar/indice.json")
    nombres = {e["evento"]["nombre"]: e["resumen"]["poligonos"] for e in i.get("eventos") or [i]}
    fs = web(r, "sar/huella-observada.geojson")["features"]
    cuenta = {}
    for f in fs:
        cuenta[f["properties"]["evento"]] = cuenta.get(f["properties"]["evento"], 0) + 1
    assert cuenta == nombres


def test_la_lista_que_baja_cada_celular_esta_al_dia():
    """Un archivo nuevo que no entra a regiones.js no existe sin señal, y no avisa."""
    import importlib.util
    sys.path.insert(0, str(RAIZ / "scripts"))
    s = importlib.util.spec_from_file_location("m30", RAIZ / "scripts/30_regiones.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    hoy = regiones_js()
    assert hoy == {r: d for r in m.ORDEN if (m.REGIONES / f"{r}.yaml").exists() and (d := m.region(r))}
    for r in hoy:
        for a in archivos_guardados(r):
            assert (RAIZ / "web" / a).exists(), a


def test_el_armazon_existe_y_trae_las_regiones():
    sw = (RAIZ / "web/sw.js").read_text(encoding="utf-8")
    armazon = re.findall(r"'([^']+)'", sw.split("const ARMAZON", 1)[1].split("];", 1)[0])
    assert {"regiones.js", "region.js", "app.js", "que-hacer.html"} <= set(armazon)
    # La instalación falla si falta uno: un nombre mal escrito dejaría a todos en la versión anterior.
    for a in armazon:
        assert (RAIZ / "web" / a).exists(), a


def test_las_descargas_de_cada_region_existen():
    for r, d in regiones_js().items():
        i = json.loads((RAIZ / "web" / d["descargas"] / "indice.json").read_text(encoding="utf-8"))
        for ruta in [i["gpkg"], *[c[x] for c in i["capas"] for x in ("kml", "geojson")]]:
            assert (RAIZ / "web" / ruta).exists(), ruta
        for c in i["capas"]:
            assert c["elementos"] == len(json.loads((RAIZ / "web" / c["geojson"]).read_text(encoding="utf-8"))["features"])
