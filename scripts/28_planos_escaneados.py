"""Capa A derivada: zonas inundables de planos y láminas que sólo existen como imagen.

El plano rige, pero es un JPG en blanco y negro. Trae la grilla UTM impresa, así que
se puede ubicar; sus zonas van achuradas, así que el borde se dibuja a mano.

Dos trampas. El plano no dice su datum: es PSAD56, y leerlo como WGS84 lo corre unos
400 m. Y la conversión general de PSAD56 a WGS84 deja un corrimiento parejo de unos
20 m, que se mide contra las calles y se descuenta.

El error que se declara suma por separado lo que se midió (ubicación) y lo que se
estima (borde a mano). No es el error de la zona: ésa la decidió quien hizo el plano.

Sin grilla impresa (Galvarino, Curarrehue) se ubica con `cruces`: puntos que se
reconocen en la imagen y en las calles de OpenStreetMap del fondo de mapa propio.

El plano de Chillán (Ñuble) trae `contornos`: su estudio de riesgos dibuja las mismas
zonas como líneas del PDF. Se usan esas líneas, y no el achurado del escaneo, sólo porque
se comprobó tramo a tramo que calzan con el plano firmado, que es el que manda
(tools/auditoria/prich_plano_vs_estudio.py).

Requiere: config/planos_escaneados.yaml; los JPG y PDF de data/raw/levantamiento_2026-12*/;
        con `contornos`, además 24 (límite de las comunas)
Salida: data/processed/<region>/planos_escaneados/<id>.geojson y <id>.png para revisar a ojo.
        data/processed/<region>/laminas/<id>.geojson de los que llevan `publicar` (uno por fenómeno si
        el plano trae `contornos`): el 19 los lleva al visor.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw
from pyproj import Geod, Transformer
from rasterio.features import shapes
from scipy import ndimage as nd
from shapely import make_valid, union_all
from shapely.geometry import LineString, Polygon, mapping, shape
from shapely.ops import polygonize, transform

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_PROC, DATA_RAW, RAIZ, REGION, WEB_DATA, log, procedencia, solo_para  # noqa: E402

BORDE_PX = 3          # estimación de cuánto se aparta el dibujo a mano del borde impreso
FUERA_MIN_M2 = 10_000 # un retazo menor fuera de la comuna es diferencia de dibujo entre límites
MAXIMO_M = 25         # sobre esto el plano sólo sirve de contexto (georref.UMBRAL_MANZANA)


def ajustar(grilla: list) -> tuple[np.ndarray, np.ndarray, float]:
    """Afín píxel a UTM, con su error dejando un punto fuera cada vez (m)."""
    g = np.array(grilla, float)
    o = g[0, 2:]
    A, M = np.c_[np.ones(len(g)), g[:, :2]], g[:, 2:] - o
    X = np.linalg.lstsq(A, M, rcond=None)[0]
    fuera = []
    for i in range(len(g)):
        k = np.arange(len(g)) != i
        fuera.append(M[i] - A[i] @ np.linalg.lstsq(A[k], M[k], rcond=None)[0])
    return X, o, float(np.sqrt((np.array(fuera) ** 2).sum(1).mean()))


def ajustar_norte_arriba(cruces: list) -> tuple[np.ndarray, np.ndarray, float]:
    """Una escala y dos traslados, para una lámina de SIG. Mismo error que `ajustar`."""
    g = np.array(cruces, float)
    o = g[0, 2:]

    def sistema(g):
        uno, cero = np.ones(len(g)), np.zeros(len(g))
        return (np.r_[np.c_[g[:, 0], uno, cero], np.c_[-g[:, 1], cero, uno]],
                np.r_[g[:, 2] - o[0], g[:, 3] - o[1]])

    def resolver(g):
        s, e, n = np.linalg.lstsq(*sistema(g), rcond=None)[0]
        return np.array([[e, n], [s, 0], [0, -s]])

    fuera = []
    for i in range(len(g)):
        X = resolver(g[np.arange(len(g)) != i])
        fuera.append(g[i, 2:] - o - np.r_[1, g[i, :2]] @ X)
    return resolver(g), o, float(np.sqrt((np.array(fuera) ** 2).sum(1).mean()))


def ubicar(p: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, str]:
    """Afín, origen, corrimiento, error de ubicación (m) y de dónde sale ese error."""
    if "grilla" in p:
        X, o, e_grilla = ajustar(p["grilla"])
        mover, e_calles = corrimiento(p, X, o)
        return X, o, mover, float(np.hypot(e_grilla, e_calles)), f"grilla {e_grilla:.1f}, calles {e_calles:.1f}"
    c = np.array(p["cruces"], float)
    c[:, 2:] = np.c_[Transformer.from_crs(4326, p["epsg"], always_xy=True).transform(c[:, 2], c[:, 3])]
    X, o, e = (ajustar_norte_arriba if p.get("norte_arriba") else ajustar)(c.tolist())
    return X, o, np.zeros(2), e, f"{len(c)} puntos, dejando uno fuera cada vez"


def imagen(p: dict) -> Image.Image:
    ruta = DATA_RAW / p.get("carpeta", "levantamiento_2026-12") / p["archivo"]
    if "pagina" not in p:
        return Image.open(ruta).convert("RGB")
    import fitz
    with fitz.open(ruta) as doc:
        mayor = max(doc[p["pagina"] - 1].get_images(), key=lambda i: i[2] * i[3])
        # El plano de Chillán tiene 64 millones de píxeles: pasa el aviso de Pillow, no es un ataque.
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(io.BytesIO(doc.extract_image(mayor[0])["image"])).convert("RGB")
        return im.rotate(p["rotar"], expand=True) if "rotar" in p else im


def zonas_por_color(im: Image.Image, colores: list) -> list[dict]:
    """Separa zonas azules por su nivel de rojo, tapando las líneas dibujadas encima."""
    a = np.asarray(im).astype(int)
    rojo, azul = a[..., 0], a[..., 2]
    mancha = (azul - rojo > 70) & (azul > 150)
    lab, _ = nd.label(nd.binary_dilation(mancha, iterations=4))
    tam = np.bincount(lab.ravel())
    tam[0] = 0
    zona = nd.binary_erosion(nd.binary_closing(lab == tam.argmax(), iterations=5), iterations=4)
    zona = nd.binary_fill_holes(zona) & nd.binary_dilation(mancha, iterations=5)
    # Cada píxel tapado por una línea toma la clase del píxel de zona más cercano.
    f, c = nd.distance_transform_edt(~mancha, return_distances=False, return_indices=True)
    r = rojo[f, c]
    libre, out = zona, []
    for k in colores:
        m = libre & (r >= k["rojo"][0]) & (r < k["rojo"][1])
        if k is not colores[-1]:
            m = nd.binary_opening(nd.binary_closing(m, iterations=4), iterations=3) & libre
        else:
            m = libre
        libre = libre & ~m
        anillos = [shape(g).simplify(1.0) for g, _ in shapes(m.astype("uint8"), mask=m, connectivity=4)]
        out.append({**k, "anillos": [list(g.exterior.coords)[:-1] for g in anillos if g.area > 150]})
    return out


def eje(lineas: list, rotulos: dict) -> np.ndarray:
    """Recta posición en la hoja a metros, desde las líneas de grilla y sus rótulos."""
    pares = [(min(lineas, key=lambda v: abs(v - x)), m) for m, x in rotulos.items()]
    r = np.polyfit(*zip(*pares), 1)
    malo = max(abs(np.polyval(r, x) - m) for x, m in pares)
    if len(pares) < 3 or malo > 5:
        raise SystemExit(f"la grilla de la figura no calza: {len(pares)} rótulos, {malo:.0f} m")
    return r


def contornos_del_pdf(c: dict) -> list[Polygon]:
    """Las zonas de una figura del estudio, en metros, desde las líneas del PDF.

    El contorno viene en trazos largos y el achurado en segmentos sueltos. La leyenda es
    una caja con el mismo color y el mismo achurado: mide 324 ha a esta escala, y se saca
    por ubicación (`sur_minimo`). Las caras sin achurado dentro de otra son huecos.
    """
    import fitz
    with fitz.open(DATA_RAW / c["carpeta"] / c["archivo"]) as doc:
        hoja = doc[c["pagina"] - 1]
        trazos, palabras = hoja.get_drawings(), hoja.get_text("words")
    trazos = [t for t in trazos if t["type"] == "s"]
    grilla = [i for t in trazos if np.allclose(t["color"], c["color_grilla"], atol=.01) for i in t["items"] if i[0] == "l"]
    rot = lambda i, d: {float(w[4]): (w[d] + w[d + 2]) / 2 for w in palabras  # noqa: E731
                        if w[4].isdigit() and len(w[4]) == i and w[4].endswith("0000")}
    ex = eje([(i[1].x + i[2].x) / 2 for i in grilla if abs(i[1].x - i[2].x) < .01], rot(6, 0))
    ey = eje([(i[1].y + i[2].y) / 2 for i in grilla if abs(i[1].y - i[2].y) < .01], rot(7, 1))
    m = lambda q: (np.polyval(ex, q.x), np.polyval(ey, q.y))  # noqa: E731
    borde, achurado = [], []
    for t in trazos:
        if not np.allclose(t["color"], c["color"], atol=.02):
            continue
        borde += [LineString([m(q) for q in (i[1].ul, i[1].ur, i[1].lr, i[1].ll, i[1].ul)])
                  for i in t["items"] if i[0] == "qu"]
        s = [i for i in t["items"] if i[0] == "l"]
        if len(s) > 1 and all(abs(a[2] - b[1]) < .01 for a, b in zip(s, s[1:])):
            borde.append(LineString([m(s[0][1]), *[m(i[2]) for i in s]]))
        else:
            achurado += [LineString([m(i[1]), m(i[2])]) for i in s]
    caras = [g for g in polygonize(union_all(borde))
             if g.area > c["area_minima_m2"] and g.representative_point().y > c["sur_minimo"]]
    hat = union_all(achurado)
    llenas = [g for g in caras if hat.intersection(g).length / g.area > .004]
    con_huecos = union_all([Polygon(g.exterior) for g in llenas])
    return llenas + [g for g in caras if not any(g is x for x in llenas)
                     and not g.representative_point().within(con_huecos)]


def por_comuna(g, comunas: dict) -> list[tuple[str, bool, Polygon]]:
    """Parte una zona entre las comunas del plan: (comuna, dentro del límite del INE, trozo).

    El límite de planificación del plano pasa del límite comunal del INE en los ríos. Ese
    trozo se conserva y se marca: botarlo sería callar algo que el plano sí dibuja.
    """
    fuera, out = g.difference(union_all(list(comunas.values()))), []
    trozos = {c: [g.intersection(l)] for c, l in comunas.items()}
    for x in partes(fuera):
        cerca = min(comunas, key=lambda c: x.representative_point().distance(comunas[c]))
        if x.area < FUERA_MIN_M2:
            trozos[cerca].append(x)
        else:
            out.append((cerca, False, x))
    for c, xs in trozos.items():
        out += [(c, True, x) for x in partes(union_all(xs)) if x.area > 100]
    return out


def partes(g) -> list[Polygon]:
    return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and not x.is_empty]


def rasgos_de_contornos(p: dict, ubicacion: float, geod: Geod) -> tuple[list, list]:
    """Rasgos de un plano con `contornos`, y sus líneas en UTM para dibujarlas encima."""
    com = json.loads((WEB_DATA / "territorio/comunas.geojson").read_text(encoding="utf-8"))["features"]
    a_m = Transformer.from_crs(4326, p["epsg"], always_xy=True).transform
    a_geo = Transformer.from_crs(p["epsg"], 4326, always_xy=True).transform
    com = {f["properties"]["comuna"]: make_valid(transform(a_m, shape(f["geometry"])))
           for f in com if f["properties"]["comuna"] in p["comunas"]}
    if set(com) != set(p["comunas"]):
        raise SystemExit(f"{p['id']}: faltan límites de {set(p['comunas']) - set(com)}")
    fs, dibujo = [], []
    for z in p["contornos"]:
        for g in contornos_del_pdf(p["figuras"] | z["figura"]):
            dibujo += [(z["clase"], np.array(r.coords)) for r in (g.exterior, *g.interiors)]
            for comuna, dentro, x in por_comuna(g, com):
                x = make_valid(transform(lambda a, b: np.round(a_geo(a, b), 6), x.simplify(4)))
                for y in partes(x):
                    fs.append({"type": "Feature", "geometry": mapping(y), "properties": {
                        "comuna": comuna, "zona": z["clase"], "significado": z["significado"],
                        "estado_plan": p["estado"], "anio": p["anio"], "url": p["url"],
                        "hectareas": round(abs(geod.geometry_area_perimeter(y)[0]) / 1e4, 2),
                        "error_ubicacion_m": round(ubicacion, 1), "error_borde_estimado_m": p["borde_m"],
                        "en_limite_ine": dentro, "tipo_hidrico": z["tipo_hidrico"],
                        "metodo_original": z["metodo_original"]}})
    return fs, dibujo


def a_utm(px, X, o) -> np.ndarray:
    px = np.atleast_2d(np.array(px, float))
    return np.c_[np.ones(len(px)), px] @ X + o


def corrimiento(p: dict, X, o, epsg: int | None = None) -> tuple[np.ndarray, float]:
    """(este, norte) que hay que sumar a lo leído en el plano, y el error que queda."""
    if "control_px" in p:
        c = np.array(p["control_px"], float)
        T = Transformer.from_crs(4326, epsg or p["epsg"], always_xy=True)
        d = np.c_[T.transform(c[:, 2], c[:, 3])] - a_utm(c[:, :2], X, o)
    else:                 # medido como cuánto mover las calles sobre el plano: signo contrario
        d = np.array(p["corrimientos_m"], float) * [-1, 1]
    n = len(d)
    r = (d - d.mean(0)) * n / (n - 1)          # dejar uno fuera, para una media
    return d.mean(0), float(np.sqrt((r ** 2).sum(1).mean()))


def para_visor(f: dict, p: dict) -> dict:
    """El mismo polígono, con los campos que lee la capa de láminas derivadas."""
    q = f["properties"]
    # «1:2.000» sin comillas en el YAML es un número en base 60: 62.0. Se publicó así un tiempo.
    numeros = [k for k, v in p["publicar"].items() if not isinstance(v, str)]
    if numeros:
        raise SystemExit(f"{p['id']}: en `publicar` faltan comillas en {numeros}")
    return {"type": "Feature", "geometry": f["geometry"], "properties": {
        "clase": q["zona"], "descripcion": q["significado"], "comuna": q["comuna"].upper(),
        "amenaza": "inundación", "fuente": f"{p['titulo']} ({p['estado']})", "url": q["url"],
        "anio": str(q["anio"]), "hectareas": q["hectareas"], "estado_tramite": "derivado",
        # Son dos errores distintos y el visor muestra uno: se suman, no se promedian.
        "incertidumbre_borde_m": round(q["error_ubicacion_m"] + q["error_borde_estimado_m"]),
        **{k: str(v) for k, v in p["publicar"].items()},
        **{k: q[k] for k in ("tipo_hidrico", "metodo_original") if k in q},
        **({"efecto_legal": f"{p['publicar']['efecto_legal']} {p['nota_fuera']}"}
           if q.get("en_limite_ine") is False else {})}}


def procesar(p: dict) -> dict:
    X, o, mover, ubicacion, detalle = ubicar(p)
    im = imagen(p)
    m_px = float(np.sqrt(abs(np.linalg.det(X[1:]))))
    borde = p.get("borde_m") or p.get("borde_px", BORDE_PX) * m_px
    if ubicacion > MAXIMO_M:
        raise SystemExit(f"{p['id']}: {ubicacion:.0f} m de error de ubicación, no se deriva")
    T, geod = Transformer.from_crs(p["epsg"], 4326, always_xy=True), Geod(ellps="WGS84")
    fs, dibujo = [], []
    if "contornos" in p:
        fs, dibujo = rasgos_de_contornos(p, ubicacion, geod)
        inv = np.linalg.inv(X[1:])
        dibujo = [(c, (q - o - X[0]) @ inv) for c, q in dibujo]
    for z in [] if "contornos" in p else p.get("zonas") or zonas_por_color(im, p["colores"]):
        for a in z["anillos"]:
            px = np.array(a, float) / z.get("factor", 1) + z.get("origen", [0, 0])
            dibujo.append((z["clase"], px))
            lon, lat = T.transform(*(a_utm(px, X, o) + mover).T)
            g = Polygon(zip(np.round(lon, 6), np.round(lat, 6)))
            if not g.is_valid:
                raise SystemExit(f"{p['id']} {z['clase']}: el anillo se cruza a sí mismo")
            fs.append({"type": "Feature", "geometry": mapping(g), "properties": {
                "comuna": p["comuna"], "zona": z["clase"], "significado": z["significado"],
                "estado_plan": p["estado"], "anio": p["anio"], "url": p["url"],
                "hectareas": round(abs(geod.geometry_area_perimeter(g)[0]) / 1e4, 1),
                "error_ubicacion_m": round(ubicacion, 1), "error_borde_estimado_m": round(borde, 1)}})
    sal = DATA_PROC / "planos_escaneados"
    sal.mkdir(parents=True, exist_ok=True)
    fc = {"type": "FeatureCollection", "procedencia": procedencia(
        fuente=p["titulo"], url=p["url"], capa_evidencia="A_derivado", fecha_dato=str(p["anio"]),
        metodo=p.get("metodo", "Grilla UTM impresa (PSAD56), corregida contra calles de OpenStreetMap. "
                               "Borde de cada zona dibujado a mano."),
        incertidumbre=f"Ubicación medida: {ubicacion:.0f} m ({detalle}). "
                      f"Borde{', medido' if 'contornos' in p else ', estimado' if 'colores' in p else ' a mano, estimado'}: {borde:.0f} m. El plano y la ordenanza mandan sobre este dibujo."),
        "features": fs}
    (sal / f"{p['id']}.geojson").write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    d = ImageDraw.Draw(im)
    for clase, px in dibujo:
        d.line([tuple(q) for q in [*px, px[0]]], fill="red" if clase == dibujo[0][0] else "blue", width=4)
    im.save(sal / f"{p['id']}.png")
    if "publicar" in p:
        lam = DATA_PROC / "laminas"
        lam.mkdir(parents=True, exist_ok=True)
        # Un archivo por fenómeno: aguas abajo cada archivo es una capa, y desborde y
        # anegamiento no se suman en una sola cifra de gente (REGLAS §1.4).
        por_archivo = ({f"{p['id']}-{z['clase'].lower()}": z["clase"] for z in p["contornos"]}
                       if "contornos" in p else {p["id"]: None})
        for nombre, clase in por_archivo.items():
            (lam / f"{nombre}.geojson").write_text(json.dumps(
                {"type": "FeatureCollection", "features": [
                    para_visor(f, p) for f in fs if clase in (None, f["properties"]["zona"])]},
                ensure_ascii=False), encoding="utf-8")
    por = {c: round(sum(f["properties"]["hectareas"] for f in fs if f["properties"]["zona"] == c), 1)
           for c in {f["properties"]["zona"] for f in fs}}
    log(f"  {p['id']}: {len(fs)} polígonos {por} ha; ubicación {ubicacion:.1f} m "
        f"(corrimiento {np.round(mover, 1).tolist()}), borde {borde:.1f} m")
    return fc


def main() -> None:
    solo_para("araucania", "nuble")
    for p in yaml.safe_load((RAIZ / "config/planos_escaneados.yaml").read_text(encoding="utf-8"))["planos"]:
        if p.get("region", "araucania") == REGION:
            procesar(p)


if __name__ == "__main__":
    main()
