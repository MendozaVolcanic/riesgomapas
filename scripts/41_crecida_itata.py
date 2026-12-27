"""Hasta dónde llegó el agua en la desembocadura del Itata en junio de 2015, según un modelo del MOP.

Por qué existe. Trehuaco no tiene ninguna zona de inundación de su plan regulador, y la crecida
del 6 de junio de 2015 inundó las dos riberas. La Dirección de Obras Portuarias la recalculó en
2019 con un modelo de dos dimensiones (HEC-RAS).

Qué se dibuja. La máxima mancha de las figuras 5.13 y 5.14 (páginas 74 y 75 del PDF). El estudio
la calculó dos veces porque no se sabe cuán abierta estaba la barra de arena: con apertura pequeña
y con apertura mayor. Va la unión: donde llega el agua en al menos uno de los dos casos.

Cómo se ubica. Las figuras son una foto aérea sin grilla. Se buscan giro, escala y posición que
ponen las calles de OpenStreetMap sobre los caminos de la foto. El giro sale casi cero sin
pedírselo, que es lo esperable en una foto orientada al norte. El error se mide dejando
fuera un sector a la vez: se ajusta con los otros y se ve cuánto queda corrido el que no participó.

Requiere: 24 y 27 de Ñuble, y el PDF en data/raw/levantamiento_2026-12_puntos-ciegos/nuble-araucania/dirplan/
Salida: web/data/nuble/estudio-itata.geojson
        con --control DIR, la figura con las calles encima
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_RAW, WEB_DATA, escribir_geojson, log, procedencia, solo_para  # noqa: E402

PDF = DATA_RAW / "levantamiento_2026-12_puntos-ciegos/nuble-araucania/dirplan/itata_etapa2_memoria.pdf"
FICHA = "https://repositoriodirplan.mop.gob.cl/biblioteca/server/api/core/bitstreams/b1706074-07d3-4791-aa96-be32bba844a5/content"
EPSG = 32718
ORIGEN = np.array([692500.0, 5970000.0])
CAJA = (-72.90, -36.43, -72.82, -36.36)
# imagen: número del objeto en el PDF. parte: (m por píxel, giro en grados, este y norte del centro
# respecto de ORIGEN), a ojo; el ajuste la mejora. Las dos salen de la misma pantalla: igual escala.
FIGURAS = {"5.14, apertura mayor": dict(imagen=269, parte=(5.08, 0.0, -390.0, 726.0)),
           "5.13, apertura pequeña": dict(imagen=264, parte=(5.08, 0.0, 11.0, 866.0))}
MIN_HA = 0.1


def leer(imagen: int) -> np.ndarray:
    import fitz
    from PIL import Image
    if not PDF.exists():
        raise SystemExit(f"falta {PDF}")
    d = fitz.open(PDF)
    return np.asarray(Image.open(io.BytesIO(fitz.Pixmap(fitz.csRGB, fitz.Pixmap(d, imagen)).tobytes("png"))).convert("RGB")).astype(float)


def calles() -> np.ndarray:
    """Puntos cada 12 m sobre las calles de OpenStreetMap del fondo de mapa."""
    import geopandas as gpd
    import pyogrio
    import shapely
    f = next((WEB_DATA / "fondo").glob("detalle-*.pmtiles"))
    caja = tuple(gpd.GeoSeries([shapely.box(*CAJA)], crs=4326).to_crs(3857).total_bounds)
    v = pyogrio.read_dataframe(f, layer="roads", bbox=caja, columns=["kind"]).to_crs(EPSG)
    u = shapely.union_all(v[v.geom_type.str.contains("Line")].geometry.values)
    return np.array([p.coords[0] for x in shapely.get_parts(u) for p in (x.interpolate(t) for t in np.arange(0, x.length, 12))])


def a_pixel(p, xy, forma) -> np.ndarray:
    m, giro, e, n = p
    c, s = np.cos(np.radians(giro)), np.sin(np.radians(giro))
    d = (xy - ORIGEN - [e, n]) / m * [1, -1]
    return d @ np.array([[c, s], [-s, c]]) + np.array([forma[1], forma[0]]) / 2


def a_metros(p, px, forma) -> np.ndarray:
    m, giro, e, n = p
    c, s = np.cos(np.radians(giro)), np.sin(np.radians(giro))
    d = (np.asarray(px) - np.array([forma[1], forma[0]]) / 2) @ np.array([[c, s], [-s, c]]).T
    return d * [1, -1] * m + ORIGEN + [e, n]


def es_agua(a: np.ndarray) -> np.ndarray:
    """La mancha va de celeste a azul marino, siempre con mucho más azul que rojo. El mar de la foto no."""
    return (a[..., 2] - a[..., 0] > 70) & (a[..., 2] > 120)


def caminos(a: np.ndarray) -> np.ndarray:
    """Qué tan camino es cada píxel: una línea más clara que lo que la rodea, fuera del agua."""
    from scipy.ndimage import binary_dilation, gaussian_filter
    g = a.mean(2)
    r = np.clip(gaussian_filter(g, 1) - gaussian_filter(g, 5), -10, 25)
    r[binary_dilation(es_agua(a), iterations=8)] = 0
    return r


def calce(p, r, xy) -> float:
    from scipy.ndimage import map_coordinates
    q = a_pixel(p, xy, r.shape)
    ok = (q > 2).all(1) & (q[:, 0] < r.shape[1] - 3) & (q[:, 1] < r.shape[0] - 3)
    return -map_coordinates(r, q[ok][:, ::-1].T, order=1).mean() if ok.mean() > .25 else 0.0


def ajustar(r, xy, parte, libres=4):
    """De grueso a fino, desde `parte`. Con libres=2 sólo mueve la posición."""
    from scipy.ndimage import gaussian_filter
    from scipy.optimize import minimize
    p = np.array(parte, float)
    paso = np.diag([.05, .4, 30, 30])[4 - libres:]
    for s in (4, 2, 1):
        rs = gaussian_filter(r, s) * s
        def f(x):
            return calce([*p[:4 - libres], *x], rs, xy)
        x0 = p[4 - libres:]
        x = minimize(f, x0, method="Nelder-Mead",
                     options={"maxiter": 200, "initial_simplex": np.vstack([x0, x0 + paso[:, 4 - libres:]])}).x
        p = np.array([*p[:4 - libres], *x])
    return p


def error(r, xy, p, libres=4) -> tuple[float, dict]:
    """Cuánto queda corrido un sector que no participó en el ajuste. Cuatro sectores por su posición."""
    q = a_pixel(p, xy, r.shape)
    dentro = (q > 2).all(1) & (q[:, 0] < r.shape[1] - 3) & (q[:, 1] < r.shape[0] - 3)
    xy, q = xy[dentro], q[dentro]
    norte = q[:, 1] < r.shape[0] * .45
    oeste = q[:, 0] < r.shape[1] * .6
    sectores = {"norte": norte, "suroeste": ~norte & oeste, "sureste": ~norte & ~oeste}
    des = {}
    for k, m in sectores.items():
        if m.sum() < 60:
            continue
        sin = ajustar(r, xy[~m], p, libres)
        solo = ajustar(r, xy[m], sin, libres=2)
        des[k] = round(float(np.hypot(*(a_metros(sin, q[m].mean(0), r.shape) - a_metros(solo, q[m].mean(0), r.shape)))), 1)
    return max(des.values()), des


def main() -> None:
    solo_para("nuble")
    import geopandas as gpd
    import shapely
    from PIL import Image
    from rasterio.features import shapes
    from scipy.ndimage import binary_closing, binary_opening
    from shapely import set_precision
    from shapely.geometry import mapping, shape
    xy = calles()
    ajustes, manchas, medidas = {}, [], {}
    for nombre, c in FIGURAS.items():
        a = leer(c["imagen"])
        r = caminos(a)
        # La segunda tapa con agua muchos caminos. Toma la escala y el giro de la primera, que es la misma
        # pantalla, y sólo busca su posición: con todo libre, tres sectores no alcanzan para fijarla.
        libres = 2 if ajustes else 4
        p = np.array(c["parte"])
        if ajustes:
            p[:2] = next(iter(ajustes.values()))[:2]
        p = ajustar(r, xy, p, libres)
        _, des = error(r, xy, p, libres)
        ajustes[nombre] = p
        medidas[nombre] = {"m_por_pixel": round(float(p[0]), 3), "giro_grados": round(float(p[1]), 2), "calce": round(float(-calce(p, r, xy)), 2),
                           "corrido_del_sector_que_no_participo_m": des}
        log(f"  {nombre}: {medidas[nombre]}")
        if abs(p[1]) > 1:
            raise SystemExit("la foto salió girada más de un grado: el calce no es creíble")
        m = binary_opening(binary_closing(es_agua(a), iterations=2), iterations=1)
        for g, v in shapes(m.astype("uint8"), mask=m):
            if v:
                manchas.append(shapely.transform(shape(g), lambda t, p=p, f=m.shape: a_metros(p, t - .5, f)))
        if "--control" in sys.argv:
            im = a.astype("uint8").copy()
            for x, y in a_pixel(p, xy, r.shape).round().astype(int):
                if 0 <= x < im.shape[1] and 0 <= y < im.shape[0]:
                    im[y, x] = (255, 0, 255)
            d = Path(sys.argv[sys.argv.index("--control") + 1])
            d.mkdir(parents=True, exist_ok=True)
            Image.fromarray(im).save(d / f"calce_{nombre[:4]}.png")
    peor = max(max(v["corrido_del_sector_que_no_participo_m"].values()) for v in medidas.values())
    error_m = int(np.ceil((peor + ajustes["5.14, apertura mayor"][0]) / 5) * 5)       # más un píxel de la figura
    comunas = gpd.read_file(WEB_DATA / "territorio/comunas.geojson").to_crs(EPSG)
    agua = gpd.read_file(WEB_DATA / "territorio/agua.geojson").to_crs(EPSG)
    mar = agua[agua.tipo == "mar"].union_all().buffer(20)
    mancha = shapely.union_all(manchas).buffer(4).buffer(-4).simplify(3).difference(mar)
    feats = []
    for comuna, g in zip(comunas.comuna, comunas.geometry.buffer(0).intersection(mancha)):
        partes = [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > MIN_HA * 1e4]
        if not partes:
            continue
        g = shapely.union_all(partes)
        s = set_precision(gpd.GeoSeries([g], crs=EPSG).to_crs(4326).iloc[0], 1e-5)
        feats.append({"type": "Feature", "geometry": mapping(s), "properties": {
            "clase": "mancha", "comuna": comuna, "rio": "Itata", "caso": "junio de 2015", "tipo_hidrico": "fluvial", "anio": "2019",
            "hectareas": round(g.area / 1e4, 1), "error_m": error_m, "efecto_legal": "ninguno: no es un plan regulador", "url": FICHA,
            "fuente": "Dirección de Obras Portuarias (MOP), análisis hidráulico de la desembocadura del río Itata, etapa 2, 2019"}})
        log(f"  {comuna}: {g.area / 1e4:.0f} ha")
    meta = procedencia(
        fuente="Dirección de Obras Portuarias (MOP), «Análisis Hidráulico Desembocadura Río Itata, Comunas de Trehuaco y Coelemu», etapa 2. "
               "Ubicación con calles de OpenStreetMap (ODbL)",
        url=FICHA, capa_evidencia="C_modelado",
        metodo="La fuente recalculó la crecida del 6 de junio de 2015 (1.498 m3/s en Coelemu) con HEC-RAS en dos dimensiones. Dibujamos la mancha máxima de "
               "las figuras 5.13 y 5.14 y unimos sus dos casos, porque no se sabe cuán abierta estaba la barra de arena.",
        incertidumbre=f"Ubicación: ±{error_m} m, medida con los caminos que no participaron en el ajuste. No incluye el error del modelo, que el estudio no "
                      "declara. Incluye el cauce del río. La figura se corta al este y al sur: más allá no hay dato.",
        escala_original="Figura dentro de un PDF, cerca de 5 m por píxel", fecha_dato="2019, para la crecida de junio de 2015")
    meta["licencia"] = "no declarada por la fuente"
    meta["ajuste_por_figura"] = medidas
    escribir_geojson(feats, WEB_DATA / "estudio-itata.geojson", meta)


if __name__ == "__main__":
    main()
