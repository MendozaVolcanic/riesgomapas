"""Lo que los planos propuestos dicen sobre el agua, como polígonos.

Por qué existe. Los planos de plan regulador se ponían sobre el mapa como imagen: colores
de usos de suelo que en un visor de inundaciones se leen como riesgo. De todo eso, lo que
le sirve a quien decide sobre un terreno son las zonas ligadas al agua. Acá se sacan sólo
ésas, y del PDF original, no calcando la imagen.

Los PDF guardan sus capas con nombre. Se toman los trazos de la capa, se arman los
polígonos que encierran y se conservan los que el plano achura por dentro. Donde la zona
viene dentro de una imagen del PDF (la trama de puntos de Pitrufquén, el humedal de
Traiguén), el borde sale de esa imagen y su error es mayor.

Son anteproyectos: una propuesta no obliga a nadie. Van a su propio archivo y nunca se
unen con las áreas de riesgo vigentes.

El error de cada polígono suma tres cosas independientes: el ajuste de la grilla (script
08), cuánto se corren las calles del plano respecto de las de OpenStreetMap, que no
participaron en ubicarlo, y el grosor con que se dibuja un borde (0,5 mm en el papel).

Dos hojas, Teodoro Schmidt y Hualpín, están dibujadas unos 31 y 24 m corridas respecto de
su propia grilla: el ajuste de la grilla daba 0,2 m y las calles lo desmienten, parejo en
toda la hoja. Un corrimiento así se descuenta y queda escrito en el dato
(`corregido_m`). Uno chico no se corrige: entra en el error.

Requiere: 10_exportar_superposiciones.py; 27_fondo_mapa.py (calles); los PDF de
data/raw/eae/ y los GeoTIFF del 08 (en un worktree, RIESGOMAPAS_TIF apunta a los de la
carpeta principal); áreas vigentes del 06 y láminas del 19, para comparar
Salida: web/data/<region>/propuestas/zonas-agua.geojson
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import fitz
import numpy as np
import pyogrio
import rasterio
import shapely
import yaml
from affine import Affine
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, box, mapping, shape
from shapely.ops import polygonize, transform, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_PROC, DATA_RAW, RAIZ, WEB_DATA, log, procedencia, solo_para  # noqa: E402

CONFIG = RAIZ / "config" / "zonas_agua_planos.yaml"
SALIDA = WEB_DATA / "propuestas" / "zonas-agua.geojson"
TIFS = Path(os.environ.get("RIESGOMAPAS_TIF") or DATA_PROC / "georreferenciado")
PX = 2.0                 # píxeles por punto del PDF al dibujar para comprobar
MIN_M2 = 60              # bajo esto es una astilla del dibujo
MM_BORDE = 0.5           # grosor con que se reconoce un borde en el papel


def plano(t: str) -> str:
    """Sin tildes, mayúsculas, espacios ni signos: para comparar textos."""
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", t)


def nombre_web(stem: str) -> str:
    t = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
    return re.sub(r"_+", "_", re.sub(r"[^\w.-]+", "_", t)).strip("_")


def tif_de(archivo: str) -> Path:
    for t in TIFS.glob("*.tif"):
        if nombre_web(t.stem) + ".png" == archivo:
            return t
    raise SystemExit(f"falta el GeoTIFF de {archivo} en {TIFS} (ver RIESGOMAPAS_TIF)")


# ------------------------------------------------------------------ el PDF

def abrir(hoja: dict):
    doc = fitz.open(DATA_RAW / "eae" / hoja["pdf"])
    return doc, doc[hoja["pagina"] - 1]


def dibujar(pag, escala: float, recorte=None) -> np.ndarray:
    p = pag.get_pixmap(matrix=fitz.Matrix(escala, escala), clip=recorte, alpha=False)
    return np.frombuffer(p.samples, np.uint8).reshape(p.h, p.w, 3).copy()


def lineas(pag) -> list[tuple]:
    return [(fitz.Rect(l["bbox"]), " ".join(s["text"] for s in l["spans"]).strip())
            for b in pag.get_text("dict")["blocks"] for l in b.get("lines", [])
            if any(s["text"].strip() for s in l["spans"])]


def buscar(fila: dict, ls: list[tuple], hoja: dict) -> fitz.Rect:
    """El rectángulo del nombre en la leyenda. Se detiene si el texto no está."""
    meta, codigo = plano(fila["nombre"]), plano(fila["codigo"] or "")
    hallados = []
    for r, t in ls:
        p = plano(t)
        for pre in {"", codigo}:
            if not p.startswith(pre):
                continue
            resto, caja = p[len(pre):], fitz.Rect(r)
            if not resto or not meta.startswith(resto):
                continue
            while resto != meta:         # nombres de dos o tres líneas
                sig = [(r2, plano(t2)) for r2, t2 in ls
                       if 0 < r2.y0 - caja.y1 + r2.height < 1.6 * r2.height + 4
                       and r2.y0 > caja.y0 + 2 and abs(r2.x0 - r.x0) < 45
                       and plano(t2) and meta.startswith(resto + plano(t2))]
                if not sig:
                    break
                r2, p2 = min(sig, key=lambda s: s[0].y0)
                caja = fitz.Rect(caja.x0, caja.y0, max(caja.x1, r2.x1), r2.y1)
                resto += p2
            if resto == meta:
                # Con el código impreso al lado, «Área verde» no se confunde con
                # la «Área verde existente» del dibujo de fondo.
                cerca = not codigo or pre or any(
                    plano(t2) == codigo and abs(r2.y0 - r.y0) < 12 and 0 < r.x0 - r2.x0 < 75
                    for r2, t2 in ls)
                hallados.append((bool(cerca), caja))
    if not hallados:
        raise SystemExit(f"{hoja['archivo']}: la leyenda no dice «{fila['nombre']}»")
    return max(hallados, key=lambda h: h[0])[1]


def rellenar(t: np.ndarray, paso: int) -> np.ndarray:
    """Un achurado son líneas separadas: se cierran los huecos entre ellas."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (paso, paso))
    m = cv2.copyMakeBorder(t.astype(np.uint8), paso, paso, paso, paso, cv2.BORDER_CONSTANT)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return m[paso:-paso, paso:-paso] > 0


def grupos(doc, patron: str) -> tuple[set, set]:
    """Los números de las capas que calzan con `patron` y los de quienes las contienen."""
    lista = [(c["number"], c["text"].strip("\x00"), c["depth"]) for c in doc.layer_ui_configs()]
    suyas, padres = set(), set()
    for i, (num, t, prof) in enumerate(lista):
        if re.search(patron, t):
            suyas.add(num)
            for n2, _, p2 in reversed(lista[:i]):
                if p2 < prof:
                    padres.add(n2)
                    prof = p2
    if not suyas:
        raise SystemExit(f"el PDF no tiene ninguna capa «{patron}»")
    return suyas, padres


def encender(doc, numeros: set) -> None:
    for c in doc.layer_ui_configs():
        if bool(c["on"]) != (c["number"] in numeros):
            doc.set_layer_ui_config(c["number"], 0 if c["number"] in numeros else 2)


def puntos_de(item) -> list[tuple]:
    if item[0] == "l":
        return [(item[1].x, item[1].y), (item[2].x, item[2].y)]
    if item[0] == "re":
        r = item[1]
        return [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1), (r.x0, r.y0)]
    if item[0] == "qu":
        q = item[1]
        return [(p.x, p.y) for p in (q.ul, q.ur, q.lr, q.ll, q.ul)]
    return [(p.x, p.y) for p in item[1:]]       # curva: sus puntos de control


def trazos(doc, pag, patron: str) -> tuple[list, np.ndarray]:
    """Los trazos que dibuja esa capa, y dónde deja tinta: la hoja con ella menos sin ella."""
    suyas, padres = grupos(doc, patron)

    def clave(d):
        return (d["type"], str(d["rect"]), len(d["items"]), str(d["items"][:3]))
    encender(doc, padres)
    antes, sin = Counter(clave(d) for d in pag.get_drawings()), dibujar(pag, PX)
    encender(doc, padres | suyas)
    propios = []
    for d in pag.get_drawings():
        if antes[clave(d)]:
            antes[clave(d)] -= 1
        else:
            propios.append(d)
    return propios, cv2.absdiff(dibujar(pag, PX), sin).max(2) > 12


def de_mascara(m: np.ndarray) -> list[Polygon]:
    """Polígonos de una máscara, en puntos del PDF."""
    cs, jer = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    for i, c in enumerate(cs):
        if jer[0][i][3] != -1 or len(c) < 4:
            continue
        hoyos = [cs[j][:, 0, :] / PX for j in range(len(cs)) if jer[0][j][3] == i and len(cs[j]) >= 4]
        out.append(Polygon((c[:, 0, :] + .5) / PX, hoyos).buffer(0))
    return out


def por_contorno(doc, pag, fila) -> tuple[list, float]:
    """Encierra los trazos y se queda con las caras que el plano achura. Devuelve también
    cuánto calza con la tinta, medido sobre el dibujo y no sobre los trazos."""
    ds, tinta = trazos(doc, pag, fila["capa"])
    lineas_ = [LineString(p) for d in ds if len(d["items"]) > 1 for it in d["items"]
               if len(p := puntos_de(it)) > 1 and p[0] != p[-1] or it[0] in ("re", "qu")]
    lleno = rellenar(tinta, 25)
    # Una zona que sigue fuera de la hoja queda abierta en el marco: se cierra ahí.
    ys, xs = np.nonzero(lleno)
    marco = box(xs.min() / PX, ys.min() / PX, (xs.max() + 1) / PX, (ys.max() + 1) / PX)
    red = unary_union([shapely.set_precision(unary_union(lineas_), .01), marco.exterior])
    caras = []
    for c in polygonize(red):
        if c.area < 1:
            continue
        m = np.zeros(lleno.shape, np.uint8)
        cv2.fillPoly(m, [np.round(np.array(c.exterior.coords) * PX).astype(np.int32)], 1)
        for h in c.interiors:
            cv2.fillPoly(m, [np.round(np.array(h.coords) * PX).astype(np.int32)], 0)
        if m.sum() and lleno[m > 0].mean() > .5:
            caras.append(c)
    c = calce(caras, lleno)
    if c < .9:        # algún trazo no cierra y se escapa una cara: se completa con las rayas
        g = unary_union(caras + rayas_a_area(ds))
        caras = list(getattr(g, "geoms", [g]))
        c = calce(caras, lleno)
    if c < .9:
        raise SystemExit(f"«{fila['nombre'][:50]}» no calza con el dibujo ({c}): revisar antes de publicar")
    return caras, c


def rayas_a_area(ds: list) -> list:
    """Las rayas se ensanchan hasta tocarse y se vuelve atrás lo mismo."""
    r = 2.0
    rayas = [LineString(puntos_de(it)) for d in ds for it in d["items"] if it[0] == "l"]
    g = unary_union([x.buffer(r) for x in rayas if x.length > 0]).buffer(-r + .05)
    return list(getattr(g, "geoms", [g]))


def por_achurado(doc, pag, fila) -> tuple[list, float]:
    """Sin contorno: el borde se reconstruye con las rayas."""
    ds, tinta = trazos(doc, pag, fila["capa"])
    caras = rayas_a_area(ds)
    return caras, calce(caras, rellenar(tinta, 9))


def por_color(doc, pag, fila) -> tuple[list, float]:
    c = np.array(fila["color"])
    m = (cv2.inRange(dibujar(pag, PX), c - 10, c + 10) > 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))   # letras y puntos encima
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    return de_mascara(m), None


def por_puntos(doc, pag, fila) -> tuple[list, float]:
    """La trama de puntos de una imagen del PDF: cuadritos negros sueltos, muy juntos."""
    encender(doc, {c["number"] for c in doc.layer_ui_configs()
                   if c["text"].strip("\x00") in ("Layers", "Image") or c["text"].strip("\x00").endswith(".pdf")})
    e = 4.0
    px = dibujar(pag, e)
    n, _, st, cen = cv2.connectedComponentsWithStats((px.max(2) < 70).astype(np.uint8), connectivity=4)
    ok = (st[:, 4] >= 5) & (st[:, 4] <= 30) & (st[:, 2] <= 6) & (st[:, 3] <= 6)
    p = cen[ok]
    lienzo = np.zeros((px.shape[0] // 2 + 1, px.shape[1] // 2 + 1), np.uint8)
    for x, y in p / 2:
        lienzo[int(y), int(x)] = 1
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))
    m = cv2.erode(cv2.dilate(lienzo, k), k)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    return de_mascara(m), None


MODOS = {"contorno": por_contorno, "achurado": por_achurado, "color": por_color, "puntos": por_puntos}
# Lo que se corre el borde por la forma de leerlo, en puntos del PDF.
BORDE_PT = {"contorno": 0, "achurado": 2.0, "color": 1.0, "puntos": 4.0}


def calce(caras: list, lleno: np.ndarray) -> float:
    m = np.zeros(lleno.shape, np.uint8)
    for c in caras:
        cv2.fillPoly(m, [np.round(np.array(c.exterior.coords) * PX).astype(np.int32)], 1)
        for h in c.interiors:
            cv2.fillPoly(m, [np.round(np.array(h.coords) * PX).astype(np.int32)], 0)
    return round(float(((m > 0) & lleno).sum() / max(1, ((m > 0) | lleno).sum())), 3)


# ------------------------------------------------------------- las calles

# Lo que va dibujado encima de la zonificación: sin eso quedan las manzanas pintadas y,
# entre ellas, las calles en blanco.
ENCIMA = re.compile(
    r"riesgo|amenaza|PRCT_R\d|inundacion|remocion|antr|anno|texto|toponimia|cota|vial|vias|via_|calles|"
    r"limite|lim_|predio|deslinde|division|cerco|edifica|construc|curva|grid|grilla|ich|patrim|inmueble|pto|"
    r"puntos|lat$|\bLU|LO_|linea|ferrea|arb|canch|huella|puente|captacion|buffer|camino|canal|faja|tendido|"
    r"electric|puntp|zonas$|TextoZ| - default|etiquetas|agua|hidr|ejes?|topo_|zona no edificable", re.I)
ZONAS = re.compile(r"^(Zonificacion|Zonas_Proyecto\w*)$", re.I)

def corrimiento_calles(doc, pag, a_utm: Affine, crs) -> dict:
    """Cuánto hay que mover el plano para que sus calles calcen con las de OpenStreetMap.

    Las calles del plano son las franjas blancas entre zonas pintadas. No participaron en
    ubicarlo, que se hizo con la grilla impresa. Se busca el desplazamiento que deja más
    calle de OpenStreetMap sobre lo blanco, en la hoja entera y en sus cuatro cuartos."""
    celda = 2.0
    encender(doc, {c["number"] for c in doc.layer_ui_configs()
                   if ZONAS.match(t := c["text"].strip("\x00")) or not ENCIMA.search(t)})
    px = dibujar(pag, 1.0)
    # Una manzana es una mancha grande de un solo color; las letras y líneas no.
    planos_ = []
    for cierre in (1, 3):      # las zonas de Pucón son rayas: hay que juntarlas antes
        tinta = cv2.morphologyEx((px.min(2) < 245).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((cierre,) * 2, np.uint8))
        zona = cv2.morphologyEx(tinta, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        denso = cv2.morphologyEx(zona, cv2.MORPH_CLOSE, np.ones((17, 17), np.uint8))
        planos_.append(((denso > 0) & (zona == 0)).astype(np.uint8))
    esq = [a_utm * (x, y) for x, y in ((0, 0), (pag.rect.width, 0), (0, pag.rect.height), (pag.rect.width, pag.rect.height))]
    w, e = min(p[0] for p in esq), max(p[0] for p in esq)
    s, n = min(p[1] for p in esq), max(p[1] for p in esq)
    W, A = int((e - w) / celda), int((n - s) / celda)
    M = ~(Affine(celda, 0, w, 0, -celda, n)) * a_utm
    m = np.array([[M.a, M.b, M.c], [M.d, M.e, M.f]])
    a_merc = Transformer.from_crs(crs, 3857, always_xy=True)
    b = transform(a_merc.transform, box(w, s, e, n)).bounds
    det = next((WEB_DATA / "fondo").glob("detalle-*.pmtiles"))
    vias = pyogrio.read_dataframe(det, layer="roads", bbox=b)
    vias = vias[vias["kind"].isin(["minor_road", "major_road", "highway", "medium_road"])]
    de_merc = Transformer.from_crs(3857, crs, always_xy=True)
    osm = np.zeros((A, W), np.uint8)
    for g in vias.geometry.explode(index_parts=False):
        if g.geom_type == "LineString":
            c = np.array(transform(de_merc.transform, g).coords)
            cv2.polylines(osm, [np.round(np.c_[(c[:, 0] - w) / celda, (n - c[:, 1]) / celda]).astype(np.int32)], False, 1, 4)

    def mejor(plano_, rect):
        y0, y1, x0, x1 = rect
        R = 15
        p, o = plano_[y0:y1, x0:x1], osm[y0:y1, x0:x1].astype(np.float32)
        if o[R:-R, R:-R].sum() < 150 or p.sum() < 150:
            return None
        c = cv2.matchTemplate(cv2.GaussianBlur(p, (3, 3), 0), o[R:-R, R:-R], cv2.TM_CCOEFF_NORMED)
        iy, ix = np.unravel_index(c.argmax(), c.shape)
        # Una señal que no se separa del resto no dice nada.
        if c.max() < c.mean() + 3 * c.std():
            return None
        return (R - ix) * celda, (iy - R) * celda, float(c.max())
    def firme(q):       # una coincidencia débil, o en el tope de la búsqueda, no dice nada
        return bool(q) and q[2] >= .14 and max(abs(q[0]), abs(q[1])) < 28
    salida = {"hoja": None, "cuartos": []}
    for calle in planos_:
        q = cv2.warpAffine(calle * 255, m, (W, A), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
        todo = mejor(q, (0, A, 0, W))
        if firme(todo) and (not salida["hoja"] or todo[2] > salida["hoja"][2]):
            salida = {"hoja": todo, "cuartos": [c for r in (
                (0, A // 2, 0, W // 2), (0, A // 2, W // 2, W), (A // 2, A, 0, W // 2), (A // 2, A, W // 2, W))
                if firme(c := mejor(q, r))]}
    return salida


def procesar(hoja: dict) -> dict:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    filas = cfg["leyendas"][hoja["leyenda"]]
    fitz.TOOLS.set_aa_level(0)
    doc, pag = abrir(hoja)
    ls = lineas(pag)
    cajas = [buscar(f, ls, hoja) for f in filas]
    t = tif_de(hoja["archivo"])
    with rasterio.open(t) as src:
        a_utm = src.transform * Affine.scale(src.width / pag.rect.width, src.height / pag.rect.height)
        crs = src.crs
    calles = corrimiento_calles(doc, pag, a_utm, crs)
    q, corregido = calles["hoja"], 0.0
    if q and np.hypot(q[0], q[1]) > 10:
        pares = [c for c in calles["cuartos"] if np.hypot(c[0] - q[0], c[1] - q[1]) <= 4.5]
        if len(pares) < 2 or len(pares) < len(calles["cuartos"]):
            raise SystemExit(f"{hoja['archivo']}: las calles se corren {q} pero no parejo: {calles}")
        a_utm = Affine.translation(q[0], q[1]) * a_utm
        corregido = float(np.hypot(q[0], q[1]))
        calles = {"hoja": (0.0, 0.0, q[2]), "cuartos": [(c[0] - q[0], c[1] - q[1], c[2]) for c in pares]}
    m_pt = float(np.hypot(a_utm.a, a_utm.d))
    rmse = json.loads(t.with_suffix(".json").read_text(encoding="utf-8"))["ajuste"]["rmse_loo_m"]
    zonas = []
    for f, caja in zip(filas, cajas):
        encender(doc, {c["number"] for c in doc.layer_ui_configs()})
        caras, calza = MODOS[f["modo"]](doc, pag, f)
        # La muestra de la leyenda no es territorio.
        ley = fitz.Rect(caja.x0 - 110, caja.y0 - 25, caja.x1 + 10, caja.y1 + 25)
        fuera = box(*ley)
        g = [c for c in caras if not fuera.contains(c.representative_point())]
        utm = [transform(lambda x, y: (a_utm.a * x + a_utm.b * y + a_utm.c,
                                       a_utm.d * x + a_utm.e * y + a_utm.f), c) for c in g]
        zonas.append({"wkb": [u.wkb for u in utm], "calza": calza})
    return {"hoja": hoja, "filas": filas, "zonas": zonas, "crs": crs.to_string(), "m_pt": m_pt,
            "rmse": rmse, "calles": calles, "corregido": corregido}


def vigentes() -> list[tuple]:
    """Lo que ya rige y habla de agua: el vectorial del MINVU y nuestros trazados con
    efecto legal. Para decir qué parte de la propuesta ya está en el plan vigente."""
    out = []
    for rel, sirve in (("areas-riesgo-inundacion.geojson", lambda p: True),
                       ("laminas/vectorizadas.geojson", lambda p: bool(p.get("efecto_legal")))):
        for f in json.loads((WEB_DATA / rel).read_text(encoding="utf-8"))["features"]:
            if sirve(f["properties"]):
                out.append((plano(f["properties"]["comuna"]), shape(f["geometry"]).buffer(0)))
    return out


def main() -> None:
    solo_para("araucania")
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    solo = sys.argv[sys.argv.index("--solo") + 1] if "--solo" in sys.argv else ""
    hojas = [h for h in cfg["planos"] if solo.lower() in h["archivo"].lower()]
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(procesar, hojas))
    indice = {p["archivo"]: p for p in json.loads(
        (WEB_DATA / "planos" / "indice.json").read_text(encoding="utf-8"))["planos"]}
    rige = vigentes()
    # Las láminas de un mismo lugar se montan: la misma zona se junta y sale una vez.
    juntos: dict[tuple, dict] = {}
    for r in res:
        c = r["calles"]
        ds = [np.hypot(q[0], q[1]) for q in ([c["hoja"]] if c["hoja"] else []) + c["cuartos"]]
        # La búsqueda avanza de a 2 m: por debajo de eso no distingue.
        r["e_calles"] = max(2.0, float(np.median(ds))) if ds else None
    for r in res:
        # Una lámina sin calles que comparar toma lo medido en la otra del mismo lugar.
        c, hermana = r["calles"], [x["e_calles"] for x in res if x["hoja"]["leyenda"] == r["hoja"]["leyenda"]
                                   and x["e_calles"]]
        e_calles = r["e_calles"] or (max(hermana) if hermana else None)
        log(f"  {r['hoja']['archivo'][16:58]:42s} grilla {r['rmse']} m, corregido {r['corregido']:.0f} m, calles "
            f"{'sin señal' if e_calles is None else f'{e_calles:.1f} m'}")
        for f, z in zip(r["filas"], r["zonas"]):
            borde = MM_BORDE / 1000 * r["m_pt"] / (0.0254 / 72) + BORDE_PT[f["modo"]] * r["m_pt"]
            e = float(np.sqrt(r["rmse"] ** 2 + (e_calles or 0) ** 2 + borde ** 2))
            k = (r["hoja"]["leyenda"], f["nombre"])
            j = juntos.setdefault(k, {"fila": f, "hoja": r["hoja"], "geo": [], "error": 0, "paginas": [],
                                      "crs": r["crs"], "calles": e_calles, "corregido": r["corregido"]})
            j["geo"] += [shapely.from_wkb(w) for w in z["wkb"]]
            j["error"] = max(j["error"], e)
            j["paginas"].append(r["hoja"]["pagina"])
            log(f"      {str(f['codigo']):6s} {f['nombre'][:46]:46s} {len(z['wkb']):4d} caras  "
                f"calce con la tinta {z['calza']}  error {e:.1f} m")
    feats = []
    for j in juntos.values():
        f, h = j["fila"], j["hoja"]
        ind = indice[h["archivo"]]
        a_geo = Transformer.from_crs(j["crs"], 4326, always_xy=True)
        a_utm = Transformer.from_crs(4326, j["crs"], always_xy=True)
        g = unary_union([x.buffer(0) for x in j["geo"]]).buffer(.2).buffer(-.2)
        suyo = unary_union([transform(a_utm.transform, v) for c, v in rige if c == plano(h["comuna"])])
        for q in getattr(g, "geoms", [g]):
            if q.area < MIN_M2:
                continue
            ya = q.intersection(suyo).area / q.area if not suyo.is_empty else 0
            geo = shapely.set_precision(transform(a_geo.transform, q.simplify(2 if f['modo'] == 'puntos' else .5)), 1e-6)
            if geo.is_empty:
                continue
            feats.append({"type": "Feature", "geometry": mapping(geo), "properties": {
                "comuna": h["comuna"], "localidad": h["localidad"], "codigo": f["codigo"],
                "nombre": f["nombre"], "clase": f["clase"], "fenomeno": f["fenomeno"],
                "plan": f"Plan regulador propuesto de {h['comuna']}", "situacion": ind["situacion"],
                "estado_tramite": "Anteproyecto", "fecha": h["fecha"], "informe": h["informe"],
                "nota": f.get("nota"), "tramite": (ind["tramite"] or {}).get("texto"),
                "error_m": round(j["error"], 1), "incertidumbre_borde_m": round(j["error"], 1),
                "corregido_m": round(j["corregido"], 1) or None,
                "comprobado_con_calles": j["calles"] is not None,
                "trazado": f["modo"], "hectareas": round(q.area / 1e4, 2),
                "vigente_pct": round(100 * ya),
                "fuente": h["pdf"].split("/")[-1], "pagina": min(j["paginas"]), "url": ind["pdf_url"]}})
    por = Counter((x["properties"]["comuna"], x["properties"]["localidad"], x["properties"]["clase"]) for x in feats)
    for k, v in por.items():
        ha = sum(x["properties"]["hectareas"] for x in feats if (x["properties"]["comuna"], x["properties"]["localidad"], x["properties"]["clase"]) == k)
        ya = sum(x["properties"]["hectareas"] * x["properties"]["vigente_pct"] / 100 for x in feats if (x["properties"]["comuna"], x["properties"]["localidad"], x["properties"]["clase"]) == k)
        log(f"  {k}: {v} polígonos, {ha:.1f} ha, {ya:.1f} ha ya en lo vigente")
    if solo:                    # REGLAS §3: un filtro no puede achicar lo publicado
        log("  con --solo no se escribe nada")
        return
    sin_agua = [{"comuna": h["comuna"], "localidad": h["localidad"], "url": indice[h["archivo"]]["pdf_url"],
                 "pagina": h["pagina"]} for h in cfg["planos"] if not cfg["leyendas"][h["leyenda"]]]
    meta = procedencia(
        fuente="Planos de anteproyecto de planes reguladores comunales, del registro de Evaluación "
               "Ambiental Estratégica",
        url="https://eae.mma.gob.cl/reporte-general",
        metodo="Contornos tomados de los trazos del PDF original, capa por capa. En Pitrufquén y en el "
               "humedal de Traiguén, de la imagen que trae el PDF.",
        capa_evidencia="A_normativo",
        fecha_dato="según la hoja, entre 2014 y 2022; las de Pucón no traen fecha",
        incertidumbre="Son propuestas: no rigen y pueden cambiar. Cada polígono declara su error en "
                      "metros: ajuste de la grilla, corrimiento de las calles y grosor del borde.")
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps({"type": "FeatureCollection", "procedencia": meta, "sin_agua": sin_agua,
                                  "features": feats}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"{len(feats)} polígonos -> {SALIDA} ({SALIDA.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
