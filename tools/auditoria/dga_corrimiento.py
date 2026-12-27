"""¿Está en su lugar la mancha de inundación del corredor del Biobío (DGA, SIT 449)?

Qué mide. Cuánto habría que mover la mancha para que su borde calce con las riberas de
OpenStreetMap, que no participaron en ubicarla. Donde la mancha sigue la ribera, el
desajuste a lo largo de la normal dice el corrimiento; con el río girando, sale en las
dos direcciones. Se mide junto y por tramos separados.

Cómo sabría que se equivoca. Con --control se corre la mancha a propósito (incluido el
salto de PSAD56 a WGS 84, el error clásico de los planos chilenos) y tiene que
devolver ese corrimiento. Si no lo devuelve, su «está en su lugar» no vale.

Límite. Sólo sirve donde el borde sigue la ribera. Donde la mancha se abre hacia la vega
no hay contra qué comparar, y ese borde no queda comprobado.

Uso: python tools/auditoria/dga_corrimiento.py [--control]
Requiere: el SHP del anexo 8 y data/raw/osm/biobio_agua_*.json (RIESGOMAPAS_RAW en un worktree)
Salida: tools/auditoria/dga_corrimiento.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
from scipy.spatial import cKDTree

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "scripts"))
os.environ["RIESGOMAPAS_REGION"] = "biobio"
from comun import DATA_RAW  # noqa: E402
from riberas_osm import rios  # noqa: E402

BASE = DATA_RAW / "levantamiento_2026-12_puntos-ciegos/biobio/sit449/anexo8_sig/BD_INUNDACION_PROT"
EPSG = 32718
PASO, ALCANCE, RIO_MIN_HA = 20, 250, 20
CONTROLES = {"sin mover": (0, 0), "PSAD56 leído como WGS 84": (190, 375), "120 m al este": (120, 0),
             "60 m al sur": (0, -60)}


def puntos(gs):
    """Puntos cada PASO metros del contorno exterior, con la dirección del borde."""
    p, d = [], []
    for g in gs:
        for h in getattr(g, "geoms", [g]):
            c = np.asarray(h.exterior.coords)[:, :2]
            c = c[np.r_[True, np.linalg.norm(np.diff(c, axis=0), axis=1) > 0]]
            largo = np.r_[0, np.linalg.norm(np.diff(c, axis=0), axis=1).cumsum()]
            en = lambda x: np.c_[np.interp(x % largo[-1], largo, c[:, 0]), np.interp(x % largo[-1], largo, c[:, 1])]  # noqa: E731,B023
            s = np.arange(0, largo[-1], PASO)
            q, t = en(s), en(s + 60) - en(s - 60)
            p.append(q)
            d.append(t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9))
    return np.vstack(p), np.vstack(d)


def ajustar(zp, zd, rp, rd, arbol, t0=(0, 0)):
    """Traslado (este, norte) que lleva la mancha a la ribera, por la normal, con recorte."""
    t = np.array(t0, float)
    for alcance in (ALCANCE, 200, 150, 120, 120, 120):
        dist, j = arbol.query(zp + t, distance_upper_bound=alcance)
        ok = np.isfinite(dist)
        ok[ok] &= np.abs((zd[ok] * rd[j[ok]]).sum(1)) > .94        # hasta 20 grados
        if ok.sum() < 100:
            return None
        n = np.c_[-rd[j[ok]][:, 1], rd[j[ok]][:, 0]]
        e = ((rp[j[ok]] - zp[ok]) * n).sum(1)
        w = np.ones(len(e))
        for _ in range(15):                                         # mínimos cuadrados robustos
            s = np.linalg.lstsq(n * w[:, None], e * w, rcond=None)[0]
            r = e - n @ s
            w = np.sqrt(1 / (1 + (r / 25) ** 2))
        t = s
    _, sv, v = np.linalg.svd(n * w[:, None], full_matrices=False)
    # Donde el río va derecho sólo se conoce el corrimiento a lo ancho: ésa es la dirección v[0].
    return t, r, abs(float(t @ v[0])), int(ok.sum()), float(sv[0] / sv[1])


def mejor(zp, zd, rp, rd, arbol):
    """Parte de varios puntos y se queda con el que deja el borde más pegado a la ribera."""
    c = [a for x, y in ((0, 0), (-200, -400), (200, 400), (-150, 100), (150, -100))
         if (a := ajustar(zp, zd, rp, rd, arbol, (x, y)))]
    return max(c, key=lambda a: np.sum(1 / (1 + (a[1] / 25) ** 2)), default=None)


def main() -> None:
    a = gpd.read_file(BASE / "AREA_INUNDACION/AREA_INUNDACION.shp")
    a = a[(a.FUENTE == "SUAZO") & a.VINCULO.isin(["Rio Biobio", "Rio Laja", "Rio Carampangue"])].copy()
    a["geometry"] = a.make_valid()
    rp, rd = puntos(rios(EPSG, minimo_ha=RIO_MIN_HA))
    arbol = cKDTree(rp)
    zp, zd = puntos(a.explode(index_parts=False).geometry)
    if "--control" in sys.argv:
        base = mejor(zp, zd, rp, rd, arbol)[0]
        malo = 0
        for nombre, m in CONTROLES.items():
            t = mejor(zp + m, zd, rp, rd, arbol)[0]
            falta = float(np.hypot(*(t + m - base)))
            print(f"{nombre:26s} corrido {m}: el instrumento pide mover {np.round(t).tolist()}, error {falta:.0f} m")
            malo |= falta > 15
        raise SystemExit("CONTROL FALLIDO" if malo else 0)
    todo = mejor(zp, zd, rp, rd, arbol)
    s = {"puntos_de_borde": len(zp), "comparados": todo[3], "mover_m": np.round(todo[0], 1).tolist(),
         "residuo_abs_m": dict(zip(("p50", "p68", "p90"), np.percentile(abs(todo[1]), (50, 68, 90)).round().tolist())),
         "tramos": []}
    # Sin mover nada: es la distancia que se declara, porque la capa se publica como viene.
    celda = np.floor(zp / 12000).astype(int)
    for c in np.unique(celda, axis=0):
        k = (celda == c).all(1)
        if k.sum() < 150 or not (r := ajustar(zp[k], zd[k], rp, rd, arbol)) or r[3] < 200:
            continue
        s["tramos"].append({"centro_utm18": (c * 12000 + 6000).tolist(), "comparados": r[3], "a_lo_ancho_m": round(r[2]),
                            "mover_m": np.round(r[0]).tolist() if r[4] < 1.7 else None,
                            "residuo_p68_m": round(float(np.percentile(abs(r[1]), 68)))})
    s["a_lo_ancho_por_tramo_m"] = {"p50": round(float(np.median([x["a_lo_ancho_m"] for x in s["tramos"]]))),
                                   "maximo": max(x["a_lo_ancho_m"] for x in s["tramos"])}
    dist, j = arbol.query(zp, distance_upper_bound=ALCANCE)
    ok = np.isfinite(dist)
    ok[ok] &= np.abs((zd[ok] * rd[j[ok]]).sum(1)) > .94
    s["distancia_sin_mover_m"] = dict(zip(("p50", "p68", "p90"), np.percentile(dist[ok], (50, 68, 90)).round().tolist()))
    s["fraccion_del_borde_comparada"] = round(float(ok.mean()), 2)
    (AQUI / "dga_corrimiento.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
