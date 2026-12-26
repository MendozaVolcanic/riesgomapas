"""Fondo de mapa propio: recorta una región del mapa libre de Protomaps.

Por qué: el visor existe para funcionar SIN SEÑAL, y las teselas de
tile.openstreetmap.org prohíben el uso sin conexión y la descarga anticipada.
Un archivo propio se puede guardar entero en el celular.

Protomaps publica cada día el mapa de OpenStreetMap del planeta en un solo
archivo PMTiles (más de 100 GB). No se baja: el formato trae un índice que dice
en qué byte está cada tesela, así que se piden sólo los tramos de la región.

Salen dos archivos, porque cumplen papeles distintos sin señal:
  - base: hasta ZOOM_AMPLIO, todo el recuadro que el visor deja recorrer. Es
    liviana y el service worker la guarda sola;
  - detalle: desde ahí hasta ZOOM_MAX, sólo las teselas que tocan la región más
    BORDE_GRADOS. De éste cada persona guarda la zona que elija. Donde no hay
    detalle el visor muestra la base ampliada.

Zoom 14 y no 15: ya trae las calles con nombre, y el 15 agrega edificios y más
que duplica el peso (medido el 24-dic-2026: 16,5 contra 35,5 MB). Las capas de
FUERA no ayudan a ubicarse y uso de suelo era casi la mitad del peso.

Requiere: conexión; web/data/<region>/territorio/comunas.geojson (script 24).
Salida: web/data/<region>/fondo/*.pmtiles y web/data/<region>/fondo/indice.json

Uso:
  python scripts/27_fondo_mapa.py --build 20261224 --medir   # pesos, sin bajar teselas
  python scripts/27_fondo_mapa.py --build 20261224

Protomaps borra los archivos diarios viejos: para actualizar, usa la fecha de
ayer. La salida lleva la fecha en el nombre, así nunca se mezclan dos versiones.
"""
from __future__ import annotations

import argparse
import gzip
import json
import struct
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from math import asinh, atan, degrees, pi, radians, sinh, tan
from pathlib import Path

from comun import WEB_DATA, cargar_config, procedencia
from shapely.geometry import box, shape
from shapely.ops import unary_union
from shapely.prepared import prep

CFG = cargar_config()
COMUNAS = WEB_DATA / "territorio/comunas.geojson"
SALIDA = WEB_DATA / "fondo"
ORIGEN = "https://build.protomaps.com/{}.pmtiles"

# El mismo recuadro que `limitesMapa()` en web/app.js, desde config/regiones/.
RECUADRO = tuple(CFG["vista"])
ZOOM_AMPLIO = 11
ZOOM_MAX = 14
FUERA = {b"landuse", b"landcover", b"pois"}
BORDE_GRADOS = 0.01          # del orden de 1 km: que el borde no quede cortado


# ------------------------------------------------------------ formato PMTiles 3

def leer_rango(url: str, ini: int, largo: int) -> bytes:
    if largo == 0:
        return b""
    for intento in range(5):
        try:
            req = urllib.request.Request(url, headers={
                "Range": f"bytes={ini}-{ini + largo - 1}",
                "User-Agent": "recorte-pmtiles/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                if r.status != 206:
                    raise SystemExit(f"{url}: el servidor ignoró Range ({r.status})")
                datos = r.read()
            if len(datos) == largo:
                return datos
        except OSError:
            if intento == 4:
                raise
        time.sleep(1 + intento)
    raise SystemExit(f"{url}: rango incompleto en {ini}")


def leer_cabecera(b: bytes) -> dict:
    if b[:7] != b"PMTiles" or b[7] != 3:
        raise SystemExit("no es un PMTiles versión 3")
    n = ("raiz", "raiz_n", "meta", "meta_n", "hojas", "hojas_n", "datos",
         "datos_n", "dirigidas", "entradas", "contenidos")
    c = dict(zip(n, struct.unpack_from("<11Q", b, 8)))
    c.update(zip(("agrupado", "comp_int", "comp_tes", "tipo", "zmin", "zmax"),
                 b[96:102]))
    return c


def varints(b: bytes):
    v = s = 0
    for x in b:
        v |= (x & 127) << s
        if x & 128:
            s += 7
        else:
            yield v
            v = s = 0


def leer_directorio(b: bytes) -> list[tuple[int, int, int, int]]:
    """[(id, repeticiones, largo, posición)]; repeticiones 0 = apunta a una hoja."""
    v = list(varints(gzip.decompress(b)))
    n = v[0]
    if len(v) != 1 + 4 * n:
        raise SystemExit("directorio PMTiles ilegible")
    ids, acc = [], 0
    for d in v[1:1 + n]:
        acc += d
        ids.append(acc)
    rep, lar, pos = v[1 + n:1 + 2 * n], v[1 + 2 * n:1 + 3 * n], v[1 + 3 * n:]
    out, fin = [], 0
    for i in range(n):
        p = fin if (pos[i] == 0 and i) else pos[i] - 1
        fin = p + lar[i]
        out.append((ids[i], rep[i], lar[i], p))
    return out


def varint(n: int) -> bytes:
    o = bytearray()
    while n > 127:
        o.append(n & 127 | 128)
        n >>= 7
    o.append(n)
    return bytes(o)


def escribir_directorio(e: list[tuple[int, int, int, int]]) -> bytes:
    o = bytearray(varint(len(e)))
    ant = 0
    for x in e:
        o += varint(x[0] - ant)
        ant = x[0]
    for k in (1, 2):
        for x in e:
            o += varint(x[k])
    for i, x in enumerate(e):
        sigue = i and x[3] == e[i - 1][3] + e[i - 1][2]
        o += varint(0 if sigue else x[3] + 1)
    return gzip.compress(bytes(o), 9, mtime=0)


def id_tesela(z: int, x: int, y: int) -> int:
    """Número de la tesela en la curva de Hilbert, como lo define PMTiles."""
    d, n = 0, 1 << z
    s = n >> 1
    while s:
        rx, ry = int(x & s > 0), int(y & s > 0)
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx:
                x, y = n - 1 - x, n - 1 - y
            x, y = y, x
        s >>= 1
    return (4 ** z - 1) // 3 + d


# --------------------------------------------------------------- qué teselas van

def tesela(lon: float, lat: float, z: int) -> tuple[int, int]:
    n = 1 << z
    return (int((lon + 180) / 360 * n),
            int((1 - asinh(tan(radians(lat))) / pi) / 2 * n))


def caja(z: int, x: int, y: int):
    n = 1 << z
    lat = lambda t: degrees(atan(sinh(pi * (1 - 2 * t / n))))
    return box(x / n * 360 - 180, lat(y + 1), (x + 1) / n * 360 - 180, lat(y))


def teselas_de(geom, z: int) -> dict[int, tuple[int, int, int]]:
    o, s, e, n = geom.bounds
    x0, y0 = tesela(o, n, z)
    x1, y1 = tesela(e, s, z)
    p = prep(geom)
    return {id_tesela(z, x, y): (z, x, y)
            for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
            if p.intersects(caja(z, x, y))}


def comunas() -> dict:
    d = json.loads(COMUNAS.read_text(encoding="utf-8"))
    g = {f["properties"]["comuna"]: shape(f["geometry"]).buffer(BORDE_GRADOS)
         for f in d["features"]}
    n = sum(len(p) for p in CFG["provincias"].values())
    if len(g) != n:
        raise SystemExit(f"se esperaban {n} comunas y hay {len(g)}")
    return g


def ubicar(url: str, ids: list[int]) -> tuple[dict, dict[int, tuple[int, int]]]:
    """Posición y largo de cada tesela pedida, leyendo sólo los directorios."""
    c = leer_cabecera(leer_rango(url, 0, 127))
    if c["comp_int"] != 2 or c["comp_tes"] != 2:
        raise SystemExit("compresión distinta de gzip: revisar el lector")
    hallado: dict[int, tuple[int, int]] = {}

    def repartir(entradas, pedidos):
        hojas, i = {}, 0
        for t in pedidos:
            while i + 1 < len(entradas) and entradas[i + 1][0] <= t:
                i += 1
            e = entradas[i]
            if e[0] > t:
                continue
            if e[1] == 0:
                hojas.setdefault((e[3], e[2]), []).append(t)
            elif t < e[0] + e[1]:
                hallado[t] = (e[3], e[2])
        return hojas

    hojas = repartir(leer_directorio(leer_rango(url, c["raiz"], c["raiz_n"])), sorted(ids))
    while hojas:
        with ThreadPoolExecutor(12) as ex:
            leidas = ex.map(lambda h: leer_directorio(leer_rango(url, c["hojas"] + h[0], h[1])),
                            list(hojas))
            nuevas: dict = {}
            for ent, ped in zip(leidas, list(hojas.values())):
                for k, v in repartir(ent, ped).items():
                    nuevas.setdefault(k, []).extend(v)
        hojas = nuevas
    return c, hallado


def pedir_ids(zmax: int, detalle) -> dict[int, tuple[int, int, int]]:
    ids: dict = {}
    for z in range(0, zmax + 1):
        ids.update(teselas_de(box(*RECUADRO) if z <= ZOOM_AMPLIO else detalle, z))
    return ids


def medir(url: str) -> None:
    com = comunas()
    ids = pedir_ids(15, unary_union(list(com.values())))
    _, pos = ubicar(url, list(ids))
    mb = lambda b: b / 1e6
    unico = lambda sel: sum({pos[t] for t in sel if t in pos} and
                            {p: p[1] for p in (pos[t] for t in sel if t in pos)}.values())
    print("zoom  teselas  MB      acumulado")
    acum = 0
    for z in range(16):
        sel = [t for t, k in ids.items() if k[0] == z]
        b = unico(sel)
        acum += b
        print(f"{z:>4}  {len(sel):>7}  {mb(b):6.2f}  {mb(acum):6.2f}")
    print("\npor comuna, sólo el detalle sobre zoom", ZOOM_AMPLIO)
    filas = []
    for nombre, g in com.items():
        por_z = [unico(teselas_de(g, z)) for z in range(ZOOM_AMPLIO + 1, 16)]
        filas.append((nombre, sum(por_z[:-2]), sum(por_z[:-1]), sum(por_z)))
    print(f"{'comuna':<18}{'z13':>7}{'z14':>7}{'z15':>7}")
    for f in sorted(filas, key=lambda f: -f[2]):
        print(f"{f[0]:<18}" + "".join(f"{mb(v):7.2f}" for v in f[1:]))


# --------------------------------------------------------------------- recorte

def campos(b: bytes):
    """Campos de un mensaje protobuf: (número, contenido, bytes completos)."""
    i = 0

    def entero():
        nonlocal i
        v = s = 0
        while True:
            x = b[i]
            i += 1
            v |= (x & 127) << s
            s += 7
            if x < 128:
                return v

    while i < len(b):
        ini, k = i, entero()
        tipo, dato = k & 7, None
        if tipo == 2:
            n = entero()
            dato = b[i:i + n]
            i += n
        elif tipo == 0:
            entero()
        elif tipo in (1, 5):
            i += 8 if tipo == 1 else 4
        else:
            raise SystemExit(f"tesela ilegible: tipo protobuf {tipo}")
        yield k >> 3, dato, b[ini:i]


def aligerar(b: bytes) -> tuple[bytes, set[str]]:
    """La tesela sin las capas de FUERA, y las letras que usan sus nombres."""
    partes, letras = [], set()
    for n, dato, todo in campos(gzip.decompress(b)):
        if n == 3:
            capa = list(campos(dato))
            if next(d for k, d, _ in capa if k == 1) in FUERA:
                continue
            # Sólo los valores de texto (campo 4, subcampo 1).
            for k, d, _ in capa:
                if k == 4:
                    for kk, s, _ in campos(d):
                        if kk == 1:
                            letras.update(s.decode("utf-8"))
        partes.append(todo)
    return gzip.compress(b"".join(partes), 9, mtime=0), letras


def bajar(url: str, inicio: int, tramos: list[tuple[int, int]]) -> dict:
    """Baja las teselas juntando las vecinas, para no hacer miles de peticiones."""
    grupos: list[list[int]] = []
    for p, n in sorted(tramos):
        if grupos and p - sum(grupos[-1]) < 65536 and grupos[-1][1] < 1_000_000:
            grupos[-1][1] = max(grupos[-1][1], p + n - grupos[-1][0])
        else:
            grupos.append([p, n])
    with ThreadPoolExecutor(12) as ex:
        blo = list(ex.map(lambda g: leer_rango(url, inicio + g[0], g[1]), grupos))
    out, i = {}, 0
    for p, n in sorted(tramos):
        while p + n > sum(grupos[i]):
            i += 1
        out[(p, n)] = blo[i][p - grupos[i][0]:p - grupos[i][0] + n]
    return out


def armar(teselas: dict[int, bytes], zmin: int, zmax: int, meta: dict) -> bytes:
    """Escribe un PMTiles 3 agrupado, con las teselas repetidas una sola vez."""
    ent, datos, visto = [], bytearray(), {}
    for t in sorted(teselas):
        b = teselas[t]
        if b not in visto:
            visto[b] = len(datos)
            datos += b
        u = ent[-1] if ent else None
        if u and u[0] + u[1] == t and u[3] == visto[b] and u[2] == len(b):
            ent[-1] = (u[0], u[1] + 1, u[2], u[3])
        else:
            ent.append((t, 1, len(b), visto[b]))
    raiz, hojas = escribir_directorio(ent), b""
    # La raíz tiene que caber en los primeros 16 KB, que es lo que se pide primero.
    if len(raiz) > 16384 - 127:
        indice = []
        for i in range(0, len(ent), 2048):
            h = escribir_directorio(ent[i:i + 2048])
            indice.append((ent[i][0], 0, len(h), len(hojas)))
            hojas += h
        raiz = escribir_directorio(indice)
    m = gzip.compress(json.dumps(meta, ensure_ascii=False).encode(), 9, mtime=0)
    p_meta = 127 + len(raiz)
    p_hojas = p_meta + len(m)
    p_datos = p_hojas + len(hojas)
    g = lambda v: round(v * 1e7)
    o, s, e, n = RECUADRO
    cab = (b"PMTiles\x03"
           + struct.pack("<11Q", 127, len(raiz), p_meta, len(m), p_hojas, len(hojas),
                         p_datos, len(datos), len(teselas), len(ent), len(visto))
           + bytes([1, 2, 2, 1, zmin, zmax])
           + struct.pack("<4iB2i", g(o), g(s), g(e), g(n), zmin,
                         g((o + e) / 2), g((s + n) / 2)))
    assert len(cab) == 127
    return cab + raiz + m + hojas + bytes(datos)


def recortar(build: str) -> None:
    url = ORIGEN.format(build)
    ids = pedir_ids(ZOOM_MAX, unary_union(list(comunas().values())))
    c, pos = ubicar(url, list(ids))
    if len(pos) != len(ids):
        raise SystemExit(f"el origen no trae {len(ids) - len(pos)} teselas pedidas")
    crudo = bajar(url, c["datos"], list(set(pos.values())))
    claves = list(crudo)
    with ProcessPoolExecutor(6) as ex:
        res = dict(zip(claves, ex.map(aligerar, (crudo[k] for k in claves), chunksize=200)))
    letras = set().union(*(r[1] for r in res.values()))
    original = json.loads(gzip.decompress(leer_rango(url, c["meta"], c["meta_n"])))
    SALIDA.mkdir(parents=True, exist_ok=True)
    indice = {"procedencia": procedencia(
        fuente="OpenStreetMap, vía Protomaps (ODbL)",
        url=url,
        metodo=f"Recorte de {CFG['region']['titulo']} sin las capas landuse, landcover ni pois.",
        capa_evidencia="inventario",
        incertidumbre="Fondo para ubicarse, levantado por voluntarios: puede "
                      "faltar una calle o un nombre. No dice nada sobre inundación.",
        fecha_dato=f"{build[:4]}-{build[4:6]}-{build[6:]}")}
    for nombre, z0, z1 in (("base", 0, ZOOM_AMPLIO), ("detalle", ZOOM_AMPLIO + 1, ZOOM_MAX)):
        tes = {t: res[pos[t]][0] for t, k in ids.items() if z0 <= k[0] <= z1}
        meta = {"name": f"riesgomapas {nombre}", "type": "baselayer",
                "attribution": "© OpenStreetMap",
                "vector_layers": [v for v in original["vector_layers"]
                                  if v["id"].encode() not in FUERA]}
        b = armar(tes, z0, z1, meta)
        arch = f"{nombre}-{build}.pmtiles"
        (SALIDA / arch).write_bytes(b)
        indice[nombre] = {"archivo": arch, "bytes": len(b), "zmin": z0, "zmax": z1,
                          "teselas": len(tes)}
        print(f"{arch}: {len(tes)} teselas, {len(b) / 1e6:.2f} MB")
    (SALIDA / "indice.json").write_text(
        json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    # Cada bloque de 256 letras es un archivo de tipografía aparte.
    print("bloques de letras:", sorted({ord(x) // 256 for x in letras}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fondo de mapa propio en PMTiles")
    ap.add_argument("--build", required=True, help="fecha del archivo de Protomaps, AAAAMMDD")
    ap.add_argument("--medir", action="store_true", help="sólo pesos, sin bajar teselas")
    a = ap.parse_args()
    if a.medir:
        medir(ORIGEN.format(a.build))
    else:
        recortar(a.build)
