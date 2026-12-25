"""Capa A derivada: zonas inundables de planos reguladores antiguos, escaneados.

El plano rige, pero es un JPG en blanco y negro. Trae la grilla UTM impresa, así que
se puede ubicar; sus zonas van achuradas, así que el borde se dibuja a mano.

Dos trampas. El plano no dice su datum: es PSAD56, y leerlo como WGS84 lo corre unos
400 m. Y la conversión general de PSAD56 a WGS84 deja un corrimiento parejo de unos
20 m, que se mide contra las calles y se descuenta.

El error que se declara suma por separado lo que se midió (ubicación) y lo que se
estima (borde a mano). No es el error de la zona: ésa la decidió quien hizo el plano.

Requiere: config/planos_escaneados.yaml; los JPG de data/raw/levantamiento_2026-12/
Salida: data/processed/planos_escaneados/<id>.geojson y <id>.png para revisar a ojo.
        Todavía NO se publica en el visor: falta que una persona mire los PNG.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw
from pyproj import Geod, Transformer
from shapely.geometry import Polygon, mapping

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_PROC, DATA_RAW, RAIZ, log, procedencia  # noqa: E402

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


def procesar(p: dict) -> dict:
    X, o, e_grilla = ajustar(p["grilla"])
    mover, e_calles = corrimiento(p, X, o)
    m_px = float(np.sqrt(abs(np.linalg.det(X[1:]))))
    borde = BORDE_PX * m_px
    ubicacion = float(np.hypot(e_grilla, e_calles))
    if ubicacion > MAXIMO_M:
        raise SystemExit(f"{p['id']}: {ubicacion:.0f} m de error de ubicación, no se deriva")
    T, geod = Transformer.from_crs(p["epsg"], 4326, always_xy=True), Geod(ellps="WGS84")
    fs, dibujo = [], []
    for z in p["zonas"]:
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
        metodo="Grilla UTM impresa (PSAD56), corregida contra calles de OpenStreetMap. Borde de cada zona dibujado a mano.",
        incertidumbre=f"Ubicación medida: {ubicacion:.0f} m (grilla {e_grilla:.1f}, calles {e_calles:.1f}). "
                      f"Borde a mano, estimado: {borde:.0f} m. El plano y la ordenanza mandan sobre este dibujo."),
        "features": fs}
    (sal / f"{p['id']}.geojson").write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    im = Image.open(DATA_RAW / "levantamiento_2026-12" / p["archivo"]).convert("RGB")
    d = ImageDraw.Draw(im)
    for clase, px in dibujo:
        d.line([tuple(q) for q in [*px, px[0]]], fill="red" if clase.endswith(("A", "a")) else "blue", width=4)
    im.save(sal / f"{p['id']}.png")
    por = {c: round(sum(f["properties"]["hectareas"] for f in fs if f["properties"]["zona"] == c), 1)
           for c in {f["properties"]["zona"] for f in fs}}
    log(f"  {p['id']}: {len(fs)} polígonos {por} ha; ubicación {ubicacion:.1f} m "
        f"(corrimiento {np.round(mover, 1).tolist()}), borde {borde:.1f} m")
    return fc


def main() -> None:
    for p in yaml.safe_load((RAIZ / "config/planos_escaneados.yaml").read_text(encoding="utf-8"))["planos"]:
        procesar(p)


if __name__ == "__main__":
    main()
