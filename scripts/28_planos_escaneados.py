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

Requiere: config/planos_escaneados.yaml; los JPG y PDF de data/raw/levantamiento_2026-12/
Salida: data/processed/<region>/planos_escaneados/<id>.geojson y <id>.png para revisar a ojo.
        data/processed/<region>/laminas/<id>.geojson de los que llevan `publicar`: el 19 los lleva al visor.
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
from shapely.geometry import Polygon, mapping, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import solo_para, DATA_PROC, DATA_RAW, RAIZ, log, procedencia  # noqa: E402

BORDE_PX = 3          # estimación de cuánto se aparta el dibujo a mano del borde impreso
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
    ruta = DATA_RAW / "levantamiento_2026-12" / p["archivo"]
    if "pagina" not in p:
        return Image.open(ruta).convert("RGB")
    import fitz
    with fitz.open(ruta) as doc:
        mayor = max(doc[p["pagina"] - 1].get_images(), key=lambda i: i[2] * i[3])
        return Image.open(io.BytesIO(doc.extract_image(mayor[0])["image"])).convert("RGB")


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
    return {"type": "Feature", "geometry": f["geometry"], "properties": {
        "clase": q["zona"], "descripcion": q["significado"], "comuna": q["comuna"].upper(),
        "amenaza": "inundación", "fuente": f"{p['titulo']} ({p['estado']})", "url": q["url"],
        "anio": str(q["anio"]), "hectareas": q["hectareas"], "estado_tramite": "derivado",
        # Son dos errores distintos y el visor muestra uno: se suman, no se promedian.
        "incertidumbre_borde_m": round(q["error_ubicacion_m"] + q["error_borde_estimado_m"]),
        **{k: str(v) for k, v in p["publicar"].items()}}}


def procesar(p: dict) -> dict:
    X, o, mover, ubicacion, detalle = ubicar(p)
    im = imagen(p)
    m_px = float(np.sqrt(abs(np.linalg.det(X[1:]))))
    borde = p.get("borde_px", BORDE_PX) * m_px
    if ubicacion > MAXIMO_M:
        raise SystemExit(f"{p['id']}: {ubicacion:.0f} m de error de ubicación, no se deriva")
    T, geod = Transformer.from_crs(p["epsg"], 4326, always_xy=True), Geod(ellps="WGS84")
    fs, dibujo = [], []
    for z in p.get("zonas") or zonas_por_color(im, p["colores"]):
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
                      f"Borde{'' if 'colores' in p else ' a mano'}, estimado: {borde:.0f} m. El plano y la ordenanza mandan sobre este dibujo."),
        "features": fs}
    (sal / f"{p['id']}.geojson").write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    d = ImageDraw.Draw(im)
    for clase, px in dibujo:
        d.line([tuple(q) for q in [*px, px[0]]], fill="red" if clase == dibujo[0][0] else "blue", width=4)
    im.save(sal / f"{p['id']}.png")
    if "publicar" in p:
        lam = DATA_PROC / "laminas"
        lam.mkdir(parents=True, exist_ok=True)
        (lam / f"{p['id']}.geojson").write_text(json.dumps(
            {"type": "FeatureCollection", "features": [para_visor(f, p) for f in fs]},
            ensure_ascii=False), encoding="utf-8")
    por = {c: round(sum(f["properties"]["hectareas"] for f in fs if f["properties"]["zona"] == c), 1)
           for c in {f["properties"]["zona"] for f in fs}}
    log(f"  {p['id']}: {len(fs)} polígonos {por} ha; ubicación {ubicacion:.1f} m "
        f"(corrimiento {np.round(mover, 1).tolist()}), borde {borde:.1f} m")
    return fc


def main() -> None:
    solo_para("araucania")
    for p in yaml.safe_load((RAIZ / "config/planos_escaneados.yaml").read_text(encoding="utf-8"))["planos"]:
        procesar(p)


if __name__ == "__main__":
    main()
