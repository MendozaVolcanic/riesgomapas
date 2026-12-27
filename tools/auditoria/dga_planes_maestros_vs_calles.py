"""¿Las franjas de los planes maestros de aguas lluvias (SIT 449, DGA) calzan con las calles?

Qué mide. Cada franja larga es una calle que se anega. Se busca el traslado de hasta 100 m que
deja más franjas sobre una calle paralela del fondo de mapa propio, comuna por comuna.
Cómo sabría que se equivoca. Con --control se corren las franjas 40 m al este y 30 al sur: el
traslado pedido tiene que cambiar en (-40, +30). Donde no cambia así, la medida no vale:
las cuadras se repiten y con pocas franjas el calce salta a la calle vecina.

Resultado del 27-dic-2026: Concepción (52 franjas) pide (-70, -20) y pasa de 0,27 a 0,63.
Por eso el script 33 no publica esta parte.
Requiere: el SHP del anexo 8 (RIESGOMAPAS_RAW en un worktree) y web/data/biobio/fondo
Salida: por pantalla
"""
import glob
import os
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pyogrio
import shapely
from scipy.spatial import cKDTree

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
os.environ["RIESGOMAPAS_REGION"] = "biobio"
from comun import DATA_RAW, WEB_DATA  # noqa: E402

P = gpd.read_file(DATA_RAW / ("levantamiento_2026-12_puntos-ciegos/biobio/sit449/anexo8_sig/BD_INUNDACION_PROT/"
                              "INUNDACION_PLANESMAESTROS/INUNDACION_PLAN_MAESTRO.shp"))
P["geometry"] = P.make_valid()
VIAS = glob.glob(str(WEB_DATA / "fondo/detalle*"))[0]
S = np.arange(-100, 101, 10)


def ejes(gs):
    """Puntos y dirección del eje de cada franja: larga, angosta y maciza."""
    ps, ds = [], []
    for g in gs:
        r = shapely.minimum_rotated_rectangle(g)
        if g.area < 300 or r.geom_type != "Polygon":
            continue
        c = np.array(r.exterior.coords)
        a, b = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[1])
        if min(a, b) * 4 > max(a, b) or max(a, b) < 80 or g.area / r.area < .6:
            continue
        p, q = ((c[0] + c[3]) / 2, (c[1] + c[2]) / 2) if a > b else ((c[0] + c[1]) / 2, (c[2] + c[3]) / 2)
        n = int(max(a, b) // 10)
        ps.append(p + (q - p) * np.linspace(.1, .9, n)[:, None])
        ds.append(np.repeat([(q - p) / np.linalg.norm(q - p)], n, 0))
    return ps, ds


def doble(z):
    """Ángulo doble: así el árbol sólo calza con calles paralelas."""
    return 200 * np.c_[z[:, 0] ** 2 - z[:, 1] ** 2, 2 * z[:, 0] * z[:, 1]]


def calles(gs):
    ps, ds = [], []
    for linea in gs.explode():
        q = np.array(linea.coords)[:, :2]
        for x, y in zip(q[:-1], q[1:]):
            largo = np.linalg.norm(y - x)
            if largo >= 1:
                s = np.arange(0, largo, 5)[:, None] / largo
                ps.append(x + (y - x) * s)
                ds.append(np.repeat([(y - x) / largo], len(s), 0))
    return cKDTree(np.c_[np.vstack(ps), doble(np.vstack(ds))])


for comuna in sorted(set(P.COMUNA) - {"Chillán"}):
    k = P[P.COMUNA == comuna]
    ps, ds = ejes(k.geometry.explode())
    if len(ps) < 4:
        continue
    p, d = np.vstack(ps), doble(np.vstack(ds))
    v = pyogrio.read_dataframe(VIAS, layer="roads", bbox=tuple(k.to_crs(3857).total_bounds)).to_crs(32718)
    arbol = calles(v[v.geom_type.str.contains("Line")].geometry)

    def busca(p):
        q = np.array([[np.exp(-(arbol.query(np.c_[p + (x, y), d])[0] / 12) ** 2 / 2).mean() for y in S] for x in S])
        i = np.unravel_index(q.argmax(), q.shape)
        return S[i[0]], S[i[1]], q.max(), q[10, 10]
    a = busca(p)
    linea = f"{comuna:20s} franjas {len(ps):3d} mover ({a[0]:+d},{a[1]:+d}) puntaje {a[2]:.2f}, sin mover {a[3]:.2f}"
    if "--control" in sys.argv:
        b = busca(p + (40, -30))
        bien = max(abs(b[0] - a[0] + 40), abs(b[1] - a[1] - 30)) <= 10
        linea += f" | control pide ({b[0]:+d},{b[1]:+d}): {'vale' if bien else 'NO VALE en esta comuna'}"
    print(linea)
