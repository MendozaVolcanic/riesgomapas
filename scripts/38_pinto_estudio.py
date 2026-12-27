"""Área de riesgo de inundación que propone el plan de Pinto, desde la lámina de su estudio de riesgos.

Por qué existe. Pinto no tenía ninguna zona de agua en el visor. Los planos firmados de su plan
en trámite traen la zonificación y no dibujan las áreas de riesgo; la memoria (página 263) las
muestra en un esquema chico. La lámina del estudio (página 63) sí se puede ubicar.

Qué se dibuja. El cuadro 13-2 del estudio llama área de riesgo a las clases muy alta y alta. La
moderada no, y no va. Se corta con el límite urbano propuesto, que viene como trazo en el plano
de zonificación: es lo que hace la figura 7-30 de la memoria. Fuera de ese límite el plan no rige.

Qué no va. Las láminas de Recinto y Las Trancas: sus zonas son hilos más angostos que el error.

Requiere: 32 (zonas-agua.geojson, al que se suma sin tocar lo demás), 27 (calles del fondo) y
        los PDF en data/raw/levantamiento_2026-12_puntos-ciegos/nuble-araucania/eae/pinto/
Salida: web/data/nuble/propuestas/zonas-agua.geojson
"""
from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_RAW, WEB_DATA, log, solo_para  # noqa: E402

BASE = DATA_RAW / "levantamiento_2026-12_puntos-ciegos/nuble-araucania/eae/pinto"
PAGINA = 63
EPSG = 32719
TRAZADO = "lámina del estudio"
URL = "https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_Estudios_Técnicos_II_Dic_2023_PRC_Pinto.rar.rar"
# Extremos aproximados de cada línea de la cuadrícula, en puntos del PDF. El valor es el rótulo impreso.
LINEAS = {("E", 240000): ((137.5, 261.8), (293.9, 690.5)), ("E", 244000): ((401.2, 111.9), (612.0, 690.5)),
          ("E", 248000): ((720.0, 111.9), (930.8, 690.5)), ("N", 5936000): ((115.2, 387.5), (873.8, 111.9)),
          ("N", 5932000): ((209.5, 672.2), (1093.7, 350.2))}
CERO = (244000, 5934000)


def uno(patron: str) -> Path:
    xs = sorted(BASE.rglob(patron))
    if len(xs) != 1:
        raise SystemExit(f"se esperaba un {patron} en {BASE} y hay {len(xs)}")
    return xs[0]


def lamina():
    import fitz
    from PIL import Image
    d = fitz.open(uno("*RIESGOS_Y_PROTECCION_(2023_12_20)*.pdf"))
    p = d[PAGINA - 1]
    x = next(q for q in p.get_images() if q[2] > 2000)
    r = p.get_image_rects(x[0])[0]
    a = np.asarray(Image.open(io.BytesIO(fitz.Pixmap(fitz.csRGB, fitz.Pixmap(d, x[0])).tobytes("png"))).convert("RGB")).astype(float)
    return a, r


def ajuste(a: np.ndarray, r) -> tuple[np.ndarray, float]:
    """Matriz 2x3 de (este, norte) relativos a CERO a píxel, y el mayor residuo en metros."""
    from scipy.ndimage import median_filter
    H, W = a.shape[:2]
    lum = a.mean(2)
    oscuro = np.clip(median_filter(lum, 9) - lum, 0, 60)

    def en_pixel(x, y):
        return np.array([(x - r.x0) * W / r.width, (y - r.y0) * H / r.height])

    def linea(p, q):
        p, q = en_pixel(*p), en_pixel(*q)
        largo = np.linalg.norm(q - p)
        u = (q - p) / largo
        n = np.array([-u[1], u[0]])
        t = np.linspace(15, largo - 15, 700)
        mejor = (-1, None, None)
        for d0 in np.arange(-14, 14.1, .5):
            for d1 in np.arange(-14, 14.1, .5):
                c = p + np.outer(t, u) + np.outer(d0 + (d1 - d0) * t / t[-1], n)
                x = np.clip(np.round(c[:, 0]).astype(int), 0, W - 1)
                y = np.clip(np.round(c[:, 1]).astype(int), 0, H - 1)
                s = oscuro[y, x].mean()
                if s > mejor[0]:
                    mejor = (s, c[0], c[-1])
        if mejor[0] < 30:
            raise SystemExit("una línea de la cuadrícula no se encuentra: la lámina cambió")
        return mejor[1:]
    L = {k: linea(*v) for k, v in LINEAS.items()}
    g, x = [], []
    for (e, ve), (p, q) in L.items():
        for (n, vn), (s, t) in L.items():
            if e == "E" and n == "N":
                k = np.linalg.solve(np.array([q - p, -(t - s)]).T, s - p)
                x.append(p + k[0] * (q - p))
                g.append((ve - CERO[0], vn - CERO[1], 1))
    g, x = np.array(g, float), np.array(x)
    M = np.linalg.lstsq(g, x, rcond=None)[0].T
    metros = 1 / np.hypot(*M[:, 0])
    return M, float(np.linalg.norm(g @ M.T - x, axis=1).max() * metros)


def corrimiento_calles(a: np.ndarray, M: np.ndarray) -> tuple[float, float]:
    """Metros entre los caminos dibujados en la lámina y los del fondo del visor, y cuánto mejor es ese calce que el segundo."""
    import geopandas as gpd
    import pyogrio
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter, median_filter
    from scipy.signal import fftconvolve
    caja = gpd.GeoSeries.from_xy([238500, 251500], [5928500, 5938500], crs=EPSG).to_crs(3857).total_bounds
    v = pyogrio.read_dataframe(next((WEB_DATA / "fondo").glob("detalle-*.pmtiles")), layer="roads", bbox=tuple(caja)).to_crs(EPSG)
    v = v[v["kind"].isin(["major_road", "highway", "medium_road"])].explode(index_parts=False)
    im = Image.new("L", (a.shape[1], a.shape[0]))
    d = ImageDraw.Draw(im)
    for g in v.geometry:
        if g.geom_type == "LineString":
            c = np.array(g.coords)[:, :2] - CERO
            d.line([tuple(q) for q in np.c_[c, np.ones(len(c))] @ M.T], fill=255, width=2)
    lum = a.mean(2)
    f = np.clip(median_filter(lum, 9) - lum - 15, 0, 40) * (lum < 110)
    r = np.asarray(im).astype(float) / 255
    s = 1 / np.hypot(*M[:, 0])
    q = int(250 / s)
    n = fftconvolve(np.pad(r - gaussian_filter(r, 9), q), (f - gaussian_filter(f, 9))[::-1, ::-1], mode="valid")
    j, i = np.unravel_index(n.argmax(), n.shape)
    otro = n.copy()
    otro[max(j - 9, 0):j + 10, max(i - 9, 0):i + 10] = 0
    return float(np.hypot(*np.linalg.solve(M[:, :2], [i - q, j - q]))), float(n.max() / otro.max())


def limite_urbano():
    """El límite urbano propuesto, desde los trazos del plano de zonificación y su grilla de 1 km."""
    import fitz
    from shapely.geometry import LineString, Point, Polygon
    from shapely.ops import polygonize, unary_union
    p = fitz.open(uno("01_PRCP-Z_1*.pdf"))[0]
    nums = {}
    for x0, y0, x1, y1, t, *_ in p.get_text("words"):
        if t.isdigit() and (len(t) == 6 and t.startswith("24") or len(t) == 7 and t.startswith("593")):
            nums.setdefault(int(t), []).append(((x0 + x1) / 2, (y0 + y1) / 2))
    ds = p.get_drawings()
    rejas = [q for d in ds if d.get("layer") == "Measured Grid" for it in d["items"] if it[0] == "l" for q in [(it[1], it[2])]]
    vert = sorted({round(a.x, 1) for a, b in rejas if abs(a.x - b.x) < .2 and abs(a.y - b.y) > 300})
    hori = sorted({round(a.y, 1) for a, b in rejas if abs(a.y - b.y) < .2 and abs(a.x - b.x) > 300})
    este = [(x, v) for v, ps in nums.items() if v < 1e6 for x in vert if min(abs(x - q[0]) for q in ps) < 6]
    norte = [(y, v) for v, ps in nums.items() if v > 1e6 for y in hori if min(abs(y - q[1]) for q in ps) < 6]
    if len({v for _, v in este}) < 3 or len({v for _, v in norte}) < 3:
        raise SystemExit(f"grilla del plano de Pinto incompleta: {este} {norte}")
    ax, bx = np.polyfit(*zip(*este), 1)
    ay, by = np.polyfit(*zip(*norte), 1)
    log(f"  plano de zonificación: {len(este)} y {len(norte)} líneas, {ax:.3f} y {-ay:.3f} m por punto")
    seg = [LineString([(ax * q.x + bx, ay * q.y + by) for q in it[1:3]]) for d in ds if d.get("layer") == "Límite Urbano"
           for it in d["items"] if it[0] == "l" and it[1] != it[2]]
    # el límite es una línea de trazos: se cierran los espacios y se toma el contorno que encierra la plaza
    u = unary_union([s.buffer(20) for s in seg])
    plaza = Point(241600, 5934140)
    caras = [Polygon(h) for g in getattr(u, "geoms", [u]) for h in g.interiors if Polygon(h).contains(plaza)]
    if not caras:
        raise SystemExit("el límite urbano de Pinto no cierra")
    return max(caras, key=lambda g: g.area).buffer(20)


def main() -> None:
    solo_para("nuble")
    import geopandas as gpd
    from rasterio.features import shapes
    from scipy.ndimage import binary_closing, binary_dilation, binary_opening, median_filter
    from shapely import set_precision
    from shapely.affinity import affine_transform
    from shapely.geometry import mapping, shape
    from shapely.ops import unary_union
    a, r = lamina()
    M, resid = ajuste(a, r)
    s = 1 / np.hypot(*M[:, 0])
    mov, razon = corrimiento_calles(a, M)
    log(f"  lámina: {s:.1f} m por píxel, cuadrícula ±{resid:.1f} m, calles a {mov:.1f} m (calce {razon:.1f} veces mejor que el segundo)")
    if razon < 1.5 or mov > 30:
        raise SystemExit("las calles no confirman la ubicación: no publicar")
    # cuadrícula, calles (con media celda: es lo que resuelve la medida) y un píxel de borde
    error = math.ceil(math.hypot(resid, mov + s / 2, s))
    R, B = (median_filter(a[..., i], 5) for i in (0, 2))
    # Sobre el relieve sombreado: azul, y más oscuro que la clase moderada. La apertura quita el
    # camino N-547, que cruza la franja moderada y la oscurece sin ser de otra clase.
    ancha = binary_opening((B - R > 38) & (R < 120), iterations=2)
    # Los esteros miden 2 o 3 píxeles y ese filtro los borra: se buscan aparte, lejos de la moderada.
    moderada = binary_dilation(binary_opening((B - R > 38) & (R >= 120), iterations=2), iterations=6)
    crudo = binary_closing((a[..., 2] - a[..., 0] > 30) & (a[..., 0] < 135), iterations=2)
    m = ancha | (crudo & ~moderada)
    inv = np.linalg.inv(M[:, :2])
    t = np.array(CERO) + inv @ (np.array([-.5, -.5]) - M[:, 2])
    g = unary_union([affine_transform(shape(q), [inv[0, 0], inv[0, 1], inv[1, 0], inv[1, 1], t[0], t[1]])
                     for q, v in shapes(m.astype("uint8"), mask=m) if v]).buffer(6).buffer(-6)
    # Sólo con el límite del plan: el comunal del INE sigue al río a grandes rasgos y muerde la mancha.
    g = g.intersection(limite_urbano()).simplify(3)
    partes = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1500]
    feats = []
    for p in partes:
        feats.append({"type": "Feature", "geometry": mapping(set_precision(gpd.GeoSeries([p], crs=EPSG).to_crs(4326).iloc[0], 1e-6)),
                      "properties": {
            "comuna": "Pinto", "localidad": "Pinto", "codigo": "AR1", "nombre": "Área de riesgo 1: zonas inundables o potencialmente inundables",
            "clase": "riesgo", "fenomeno": "inundación", "plan": "Plan regulador propuesto de Pinto",
            "situacion": "propuesta, todavía no rige", "estado_tramite": "Anteproyecto", "fecha": "diciembre de 2023",
            "informe": "estudio de riesgos del anteproyecto",
            "nota": "El plano del plan no la dibuja: la sacamos de la lámina de su estudio de riesgos, con las clases alta y muy alta. "
                    "El estudio marca además una franja de peligro moderado, más ancha, que el plan no propone como área de riesgo. "
                    "De los esteros van sólo los tramos que la lámina dibuja más anchos que su error.",
            "tramite": None, "error_m": error, "incertidumbre_borde_m": error, "corregido_m": None, "comprobado_con_calles": True,
            "trazado": TRAZADO, "hectareas": round(p.area / 1e4, 2), "vigente_pct": 0,
            "fuente": "PRC_PINTO_EST_ESP_RIESGOS_Y_PROTECCION_(2023_12_20)_(s).pdf", "pagina": PAGINA, "url": URL}})
    log(f"  {len(feats)} zonas, {sum(f['properties']['hectareas'] for f in feats):.0f} ha, error ±{error} m")
    destino = WEB_DATA / "propuestas/zonas-agua.geojson"
    d = json.loads(destino.read_text(encoding="utf-8"))
    antes = [f for f in d["features"] if f["properties"].get("trazado") != TRAZADO]
    d["features"] = antes + feats
    pr = d["procedencia"]
    if "Pinto" not in pr["fuente"]:
        pr["fuente"] += ". Pinto: lámina del estudio de riesgos de su plan en trámite (diciembre de 2023)"
        pr["metodo"] += " Pinto: clases alta y muy alta de la lámina impresa, ubicada por su cuadrícula, comprobada con calles y cortada con el límite urbano propuesto."
    if "--ensayo" in sys.argv:
        destino = Path(sys.argv[sys.argv.index("--ensayo") + 1])
    destino.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"  {destino}: {len(antes)} zonas de antes y {len(feats)} de Pinto")


if __name__ == "__main__":
    main()
