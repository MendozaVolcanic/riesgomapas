"""Zonas de la DGA en el Biobío: que estén en su lugar, digan qué son y no prometan de más."""
import importlib.util
import json
import sys
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.affinity import translate
from shapely.geometry import Point, box

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_s = importlib.util.spec_from_file_location("m33", RAIZ / "scripts/33_zonas_dga.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
CAPA = RAIZ / "web/data/biobio/zonas-dga.geojson"
FC = json.loads(CAPA.read_text(encoding="utf-8"))
Z = gpd.read_file(CAPA).to_crs(32718)

# Hitos de la crecida de 2006 que construyó la DGA (informe, tabla 18.1, p415 y p416), en UTM 18 WGS 84.
# Sólo los del tramo que la mancha cubre. No participaron en dibujarla ni en medir su error.
HITOS = {"Chiguayante": (675066, 5914340), "Hualqui": (683218, 5905383), "Coronel": (674683, 5907207),
         "Santa Juana": (683389, 5883891), "Nacimiento 1": (706309, 5846867), "Nacimiento 2": (707013, 5846350),
         "Laja 1": (702422, 5871173), "Laja 2": (702075, 5872610), "Negrete": (718607, 5837604),
         "Mulchén 1": (743453, 5820198), "Mulchén 2": (743302, 5822737), "Los Ángeles 1": (714832, 5839466),
         "Los Ángeles 2": (720995, 5839325), "Los Ángeles 3": (729036, 5840634), "Santa Bárbara 1": (763818, 5826462),
         "Quilaco": (764364, 5825759), "Cabrero": (734342, 5878600)}


def dentro(g):
    return sum(g.covers(Point(p)) for p in HITOS.values())


def test_los_hitos_de_2006_caen_dentro():
    u = Z.union_all()
    assert dentro(u) >= 12
    lejos = [n for n, p in HITOS.items() if u.distance(Point(p)) > FC["features"][0]["properties"]["error_m"]]
    assert lejos == ["Los Ángeles 3"]       # el único que la mancha no explica: queda a unos 730 m


def rio_cubierto(dx=0, dy=0) -> float:
    """Parte del Biobío entre Santa Juana y Hualqui (agua del mapa de fondo) que la mancha cubre.
    Los hitos no sirven para esto: con la mancha corrida 420 m caen dentro casi los mismos."""
    import pyogrio
    tramo = box(677000, 5877000, 700000, 5904000)
    m = gpd.GeoSeries([tramo], crs=32718).to_crs(3857).total_bounds
    agua = pyogrio.read_dataframe(next((RAIZ / "web/data/biobio/fondo").glob("detalle-*.pmtiles")), layer="water", bbox=tuple(m))
    agua = agua[agua.geom_type.str.contains("Polygon")].to_crs(32718).make_valid().union_all().intersection(tramo)
    rio = max(agua.buffer(5).geoms, key=lambda g: g.area)
    assert rio.area > 1e7
    return rio.intersection(translate(Z.union_all(), dx, dy)).area / rio.area


def test_la_mancha_cubre_el_rio_y_corrida_no():
    bien = rio_cubierto()
    assert bien > .93
    assert rio_cubierto(190, 375) < bien - .1       # PSAD56 leído como WGS 84


def test_ganan_zona_las_comunas_que_no_tenian():
    con = {f["properties"]["comuna"] for f in FC["features"]}
    assert {"Santa Juana", "Quilaco", "San Rosendo", "Quilleco"} <= con
    # Más angostas que el error: publicarlas diría algo que el dato no sostiene.
    assert not {"Concepción", "Curanilahue"} & con


def test_dice_lo_que_es_y_no_se_hace_pasar_por_plan_ni_por_modelo():
    assert FC["procedencia"]["capa_evidencia"] == "E_documentado"
    for clave in ("fuente", "url", "metodo", "incertidumbre", "fecha_dato", "licencia"):
        assert FC["procedencia"][clave]
    for f in FC["features"]:
        p = f["properties"]
        assert p["metodo_original"] == "encuesta" and p["incluye_cauce"] is True
        assert p["anio"] == p["periodo_retorno"] == "no declarado por la fuente"
        assert p["anio_documento"] == "2019" and p["url"].startswith("https://snia.mop.gob.cl/")
        assert "no es un plan regulador" in p["efecto_legal"]
        assert 0 <= p["pct_cauce_osm"] <= 100 and p["hectareas"] > 0


def test_el_error_publicado_es_el_medido():
    medido = json.loads((RAIZ / "tools/auditoria/dga_corrimiento.json").read_text(encoding="utf-8"))
    for f in FC["features"]:
        assert f["properties"]["error_m"] >= medido["distancia_sin_mover_m"]["p90"]


def test_una_mancha_que_pide_moverse_no_se_publica(tmp_path, monkeypatch):
    (tmp_path / "tools/auditoria").mkdir(parents=True)
    (tmp_path / "tools/auditoria/dga_corrimiento.json").write_text(
        json.dumps({"mover_m": [-190, -375], "distancia_sin_mover_m": {"p90": 160}}), encoding="utf-8")
    monkeypatch.setattr(M, "RAIZ", tmp_path)
    with pytest.raises(SystemExit):
        M.error_m()


def test_geometria_valida_y_dentro_de_su_comuna():
    assert Z.is_valid.all()
    com = gpd.read_file(RAIZ / "web/data/biobio/territorio/comunas.geojson").to_crs(32718).set_index("comuna").geometry
    for r in Z.itertuples():
        assert r.geometry.difference(com[r.comuna].buffer(5)).area < 100
        assert abs(r.geometry.area / 1e4 - r.hectareas) < max(1, .01 * r.hectareas)


def test_lo_mas_angosto_que_el_error_no_se_publica():
    a = gpd.GeoDataFrame({"VINCULO": ["Rio X"]}, geometry=[box(0, 0, 1000, 5000)], crs=32718)
    c = gpd.GeoDataFrame({"comuna": ["Ancha", "Hilacha"]}, geometry=[box(-9000, -9000, 900, 9000), box(900, -9000, 9000, 9000)], crs=32718)
    z, fuera = M.zonas(a, c, 170)
    assert list(z.comuna) == ["Ancha"] and fuera["Hilacha"] == pytest.approx(50)
    assert set(M.zonas(a, c, 60)[0].comuna) == {"Ancha", "Hilacha"}
