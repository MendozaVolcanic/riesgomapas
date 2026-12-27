"""Hasta dónde llegaría una crecida del río Andalién, según el estudio del INH de 2015.

Por qué existe. Concepción no tiene ninguna zona de inundación publicada en su plan
regulador, y en julio de 2006 el Andalién y sus esteros inundaron un sector de la ciudad con
más de 100.000 personas (página 9 del PDF). Este estudio calcula el desborde con un modelo
de dos dimensiones y relieve medido con láser cada 1 m.

Qué se dibuja. La crecida de 100 años, figuras 5-25 y 5-26 (páginas 51 y 52). El estudio la
calculó dos veces: con las obras que había en 2015 (el 75 % del proyecto) y con el proyecto
terminado. Aquí va la unión: donde llega el agua en al menos uno de los dos casos. No se
publican por separado porque el color que los distingue se confunde con la foto aérea de
fondo, y elegir uno exigiría saber qué obras se construyeron después.

Cómo se ubica. Las figuras no traen coordenadas, pero sí una cuadrícula sin números. Se
detectan sus líneas y se le asigna a cada panel el cruce redondo de WGS 84 / UTM 18S que
calza con las calles. La medida contra las calles, que no participan en el ajuste fino, es de
tools/auditoria/andalien_corrimiento.py: el ajuste usa la cuadrícula, y las calles sólo
eligen entre cruces separados 200 a 500 m.

Requiere: 24 (límite de las comunas), tools/auditoria/andalien_corrimiento.json y el PDF en
        data/raw/levantamiento_2026-12_puntos-ciegos/biobio/mop/
Salida: web/data/biobio/estudio-andalien.geojson (manchas y, aparte, el área estudiada)
"""
from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_RAW, RAIZ, WEB_DATA, escribir_geojson, log, procedencia, solo_para  # noqa: E402

PDF = DATA_RAW / "levantamiento_2026-12_puntos-ciegos/biobio/mop/andalien_diagnostico_2015.pdf"
FICHA = "https://repositoriodirplan.mop.gob.cl/biblioteca/items/0116821d-a9f5-4f59-9b2a-0bc6454ff81c"
MEDIDA = RAIZ / "tools/auditoria/andalien_corrimiento.json"
EPSG = 32718
MIN_HA = 0.05

# imagen: número del objeto dentro del PDF. caja: interior del marco, en píxeles.
# cruce: (este, norte) del cruce de cuadrícula más cercano al centro del panel. celda: en metros.
# giro: ángulo de la normal de las líneas norte-sur. fuera: rectángulos (píxeles de la caja) donde
# el color de la foto imita a la mancha y el plano no dibuja contorno: canchas, jardines y tierra.
PANELES = {
    "Z1": dict(imagen=4459, caja=(14, 12, 678, 511), cruce=(675000, 5930000), celda=500, giro=0, fuera=[]),
    "Z2": dict(imagen=4460, caja=(14, 12, 680, 510), cruce=(675000, 5929000), celda=500, giro=0,
               fuera=[(262, 420, 300, 460)]),
    "Z3": dict(imagen=4461, caja=(15, 12, 680, 511), cruce=(676000, 5928000), celda=500, giro=0,
               fuera=[(20, 260, 250, 470), (140, 218, 245, 262), (225, 410, 272, 446)]),
    "Z4": dict(imagen=4485, caja=(13, 14, 421, 633), cruce=(676000, 5926400), celda=400, giro=0,
               fuera=[(0, 0, 100, 330)]),
    "Z5": dict(imagen=4485, caja=(468, 14, 837, 636), cruce=(676000, 5925200), celda=400, giro=0, fuera=[]),
    "Z6": dict(imagen=4486, caja=(18, 15, 838, 281), cruce=(676600, 5923600), celda=200, giro=-30, fuera=[]),
    "Z7": dict(imagen=4486, caja=(18, 308, 838, 630), cruce=(678000, 5923800), celda=200, giro=0,
               fuera=[(190, 135, 260, 230), (270, 180, 400, 290)]),
}


def leer(z: str) -> np.ndarray:
    import fitz
    from PIL import Image
    if not PDF.exists():
        raise SystemExit(f"falta {PDF}")
    d = fitz.open(PDF)
    im = Image.open(io.BytesIO(fitz.Pixmap(fitz.csRGB, fitz.Pixmap(d, PANELES[z]["imagen"])).tobytes("png")))
    x0, y0, x1, y1 = PANELES[z]["caja"]
    return np.asarray(im.convert("RGB")).astype(float)[y0:y1, x0:x1]


def familia(a: np.ndarray, centro: float, paso: float, ancho: float = 4):
    """(ángulo, paso, origen, residuo) de una familia de líneas paralelas de la cuadrícula."""
    from scipy.ndimage import uniform_filter
    osc = a.max(2) < 70
    y, x = np.nonzero(osc & (uniform_filter(osc.astype(float), 9) < .45))   # trazo fino, no bosque
    mejor = None
    for t in np.arange(centro - ancho, centro + ancho + 1e-9, .05):
        d = x * math.cos(math.radians(t)) + y * math.sin(math.radians(t))
        h, e = np.histogram(d, bins=np.arange(d.min() - 1, d.max() + 2, 1))
        s = (np.sort(h)[-8:].astype(float) ** 2).sum()
        if mejor is None or s > mejor[0]:
            mejor = (s, t, h, e)
    _, t, h, e = mejor
    p = []
    for i in np.argsort(h)[::-1]:
        if h[i] < .35 * h.max():
            break
        if all(abs(e[i] - q) > 12 for q in p):
            w = slice(max(i - 1, 0), i + 2)
            p.append(float((h[w] * (e[w] + .5)).sum() / h[w].sum()))
    p = np.array(sorted(p))
    base = max(p, key=lambda q: (np.abs((p - q) / paso - np.round((p - q) / paso)) * paso < 3).sum())
    i = np.round((p - base) / paso)
    ok = np.abs(p - base - i * paso) < 3
    if ok.sum() < 3:
        raise SystemExit(f"sólo {ok.sum()} líneas de cuadrícula: no alcanza para comprobar el ajuste")
    a1, b1 = np.polyfit(i[ok], p[ok], 1)
    return t, a1, b1, float(np.abs(p[ok] - a1 * i[ok] - b1).max())


def ajuste(z: str, a: np.ndarray):
    """Matriz 2x3 de (este - E0, norte - N0, 1) a píxel de la caja, y residuo de la cuadrícula en metros."""
    c = PANELES[z]
    paso = 85 if c["celda"] == 200 else 170.5
    (t1, a1, b1, r1), (t2, a2, b2, r2) = familia(a, c["giro"], paso), familia(a, c["giro"] + 90, paso)
    A = np.array([[math.cos(math.radians(t)), math.sin(math.radians(t))] for t in (t1, t2)])
    d = A @ np.array([(a.shape[1] - 1) // 2, (a.shape[0] - 1) // 2])
    k, m = round((d[0] - b1) / a1), round((d[1] - b2) / a2)

    def cruce(i, j):
        return np.linalg.solve(A, [b1 + a1 * (k + i), b2 + a2 * (m + j)])
    o = cruce(0, 0)
    M = np.column_stack([(cruce(1, 0) - o) / c["celda"], (cruce(0, -1) - o) / c["celda"], o])
    return M, max(r1, r2) * c["celda"] / paso


def mascaras(z: str, a: np.ndarray):
    """(mancha, área estudiada). La mancha es tinte verde (obras de 2015), naranjo (proyecto terminado) o ambos."""
    from scipy.ndimage import binary_closing, gaussian_filter, label, median_filter
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(2)
    linea = (mx < 62) | ((mx < 95) & (median_filter(mx, 9) - mx > 35))
    blanco = a.min(2) > 243
    tinte = ((2 * g - r - b > 38) & (g - b > 34)) | ((r - g > 7) & (g - b > 46))
    w = (~linea).astype(float)
    m = gaussian_filter(tinte * w, 2) / (gaussian_filter(w, 2) + 1e-6) > .5
    for x0, y0, x1, y1 in PANELES[z]["fuera"]:
        l, _ = label(m)
        caen = np.unique(l[y0:y1, x0:x1])
        for q in caen[caen > 0]:
            yy, xx = np.nonzero(l == q)
            # sólo se borra lo que está entero dentro del rectángulo: nunca un pedazo de la mancha
            if xx.min() >= x0 and xx.max() < x1 and yy.min() >= y0 and yy.max() < y1:
                m[l == q] = False
    for vale, tope in ((True, 60), (False, 60)):
        l, _ = label(m == vale)
        n = np.bincount(l.ravel())
        m = np.where((l > 0) & (n[l] < tope), not vale, m)
    estudiado = binary_closing(np.pad(~blanco, 6), iterations=4)[6:-6, 6:-6]
    l, _ = label(estudiado)
    n = np.bincount(l.ravel())
    estudiado = (l > 0) & (n[l] > 4000)
    return m & ~blanco & estudiado, estudiado


def poligonos(z: str, mascara: np.ndarray, M: np.ndarray, metros: float):
    from rasterio.features import shapes
    from shapely.affinity import affine_transform
    from shapely.geometry import shape
    from shapely.ops import unary_union
    inv = np.linalg.inv(M[:, :2])
    E0, N0 = PANELES[z]["cruce"]
    # las esquinas de los píxeles van de 0 a n; la cuadrícula se midió en centros
    t = np.array([E0, N0]) + inv @ (np.array([-.5, -.5]) - M[:, 2])
    g = [affine_transform(shape(s), [inv[0, 0], inv[0, 1], inv[1, 0], inv[1, 1], t[0], t[1]])
         for s, v in shapes(mascara.astype("uint8"), mask=mascara) if v]
    return unary_union(g).simplify(metros).buffer(0)


def sin_huecos(g, m2: float):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    return unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area >= m2])
                        for p in getattr(g, "geoms", [g])])


def main() -> None:
    solo_para("biobio")
    import geopandas as gpd
    from shapely import set_precision
    from shapely.geometry import mapping
    from shapely.ops import unary_union
    if not MEDIDA.exists():
        raise SystemExit("falta la medida contra las calles: corre tools/auditoria/andalien_corrimiento.py")
    med = json.loads(MEDIDA.read_text(encoding="utf-8"))
    error = med["error_declarado_m"]
    manchas, areas = {}, {}
    for z in PANELES:
        a = leer(z)
        M, resid = ajuste(z, a)
        m, e = mascaras(z, a)
        manchas[z], areas[z] = poligonos(z, m, M, 2), poligonos(z, e, M, 5)
        log(f"  {z}: cuadrícula ±{resid:.1f} m, {manchas[z].area / 1e4:.0f} ha con agua de {areas[z].area / 1e4:.0f} estudiadas")
    comun = areas["Z6"].buffer(-20) & areas["Z7"].buffer(-20)
    p, q = manchas["Z6"] & comun, manchas["Z7"] & comun
    igual = (p & q).area / (p | q).area
    log(f"  la misma zona en los paneles 6 y 7: {100 * igual:.0f} % en común")
    if igual < .8:
        raise SystemExit("los paneles 6 y 7 no dibujan lo mismo donde se montan: revisar el ajuste")
    # Se quitan los escalones del píxel, las islas de menos de 300 m² y, del área estudiada, los
    # restos de la cuadrícula que quedan sobre el papel blanco.
    agua = sin_huecos(unary_union(list(manchas.values())).buffer(3).buffer(-3), 300).simplify(3)
    estudio = sin_huecos(unary_union(list(areas.values())).buffer(8).buffer(-20).buffer(12), 1e9).simplify(5)
    comunas = gpd.read_file(WEB_DATA / "territorio/comunas.geojson").to_crs(EPSG)
    base = {"rio": "Andalién", "tipo_hidrico": "fluvial", "periodo_retorno": "100 años", "anio": "2015",
            "fuente": "Instituto Nacional de Hidráulica para la Dirección de Obras Hidráulicas (MOP), 2015",
            "efecto_legal": "ninguno: no es un plan regulador", "error_m": error, "url": FICHA}
    feats = []
    for clase, geo, nombre in (("mancha", agua, "Crecida de 100 años"), ("estudiado", estudio, "Área que cubrió el estudio")):
        for c, g in zip(comunas["comuna"], comunas.geometry.intersection(geo)):
            g = unary_union([x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and x.area >= MIN_HA * 1e4])
            if g.is_empty:
                continue
            s = set_precision(gpd.GeoSeries([g], crs=EPSG).to_crs(4326).iloc[0], 1e-5)
            feats.append({"type": "Feature", "geometry": mapping(s), "properties": {
                "clase": clase, "comuna": c, "zona": nombre, "hectareas": round(g.area / 1e4, 1), **base}})
            log(f"  {clase:10s} {c:20s} {g.area / 1e4:6.0f} ha")
    meta = procedencia(
        fuente="Instituto Nacional de Hidráulica, «Diagnóstico río Andalién 2015», para la Dirección de Obras Hidráulicas (MOP). "
               "Ubicación comprobada con calles de OpenStreetMap (ODbL)",
        url=FICHA, capa_evidencia="C_modelado",
        metodo="La fuente usa un modelo hidráulico de dos dimensiones (Iber) con relieve láser de 1 m. Dibujamos la crecida de 100 años "
               "de las figuras 5-25 y 5-26, uniendo sus dos casos: con las obras que había en 2015 y con el proyecto terminado.",
        incertidumbre=f"Ubicación: ±{error} m, medida contra calles (tools/auditoria/andalien_corrimiento.py). No incluye el error del propio "
                      "modelo, que el estudio no declara. Sólo cubre las orillas del Andalién: el estudio advierte que su límite es donde "
                      "terminaba su relieve, así que el agua podría seguir más allá.",
        escala_original="Figura dentro de un PDF, entre 2,3 y 2,9 m por píxel; los planos 1:2.000 no están publicados",
        fecha_dato="2015")
    meta["licencia"] = "no declarada por la fuente"
    meta["desvio_por_panel_m"] = med["paneles"]
    escribir_geojson(feats, WEB_DATA / "estudio-andalien.geojson", meta)


if __name__ == "__main__":
    main()
