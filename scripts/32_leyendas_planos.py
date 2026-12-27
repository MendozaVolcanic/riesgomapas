"""La leyenda de cada plano de plan regulador, y en qué zona cae cada punto.

Por qué existe. Los planos se ponen sobre el mapa como imagen y su leyenda queda
impresa al costado de la hoja, ilegible a esa escala: se ven polígonos de colores y
nadie dice qué son. Peor, un color fuerte sobre un visor de inundaciones se lee como
riesgo, y casi todos esos colores son usos de suelo.

Tres salidas, todas leídas del PDF original:

  1. La leyenda. Los nombres están en config/leyendas_planos.yaml y acá se comprueba que
     cada uno exista en el texto de la hoja. El cuadrito de color se recorta del PDF.
  2. La zona de cada punto. El PDF guarda sus capas con nombre: se dibuja sólo la
     zonificación, sin calles, letras ni achurados, y cada color se compara con la
     leyenda y con los códigos impresos en el mapa. Un color que sirve a dos zonas, o
     una celda en el borde, queda como «no se distingue».
  3. Las áreas de riesgo. Van achuradas y no tienen un color propio que comparar: se
     reconocen por el nombre de su capa. Donde el PDF no la separa, no se lee.

`--medir` compara lo leído con los códigos impresos (dejando afuera del aprendizaje el
código que se está probando) y escribe el resultado en el propio archivo de leyendas.

Requiere: 10_exportar_superposiciones.py; los PDF de data/raw/eae/ y los GeoTIFF del
08 (en un worktree, RIESGOMAPAS_TIF apunta a los de la carpeta principal)
Salida: web/data/<region>/planos/leyendas.json y web/data/<region>/planos/zonas/*.json
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import fitz
import numpy as np
import rasterio
import yaml
from affine import Affine
from rasterio.warp import reproject, transform as proyectar, transform_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_PROC, DATA_RAW, RAIZ, WEB_DATA, log, procedencia, solo_para  # noqa: E402

CONFIG = RAIZ / "config" / "leyendas_planos.yaml"
SALIDA = WEB_DATA / "planos"
TIFS = Path(os.environ.get("RIESGOMAPAS_TIF") or DATA_PROC / "georreferenciado")
COLUMNAS = 1000          # celdas a lo ancho de la hoja
TOLERANCIA = 8           # distancia máxima por canal entre el píxel y el color de la zona
NO_DISTINGUE = 31        # valor reservado: borde entre zonas o color de dos zonas
GRUPOS = ("agua", "riesgo", "uso", "proteccion", "base")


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


def capas(doc, encendida) -> None:
    """Deja encendidas sólo las capas del PDF que `encendida(nombre)` acepta."""
    for c in doc.layer_ui_configs():
        quiere = encendida(c["text"].strip("\x00"))
        if quiere != bool(c["on"]):
            doc.set_layer_ui_config(c["number"], 0 if quiere else 2)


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


def dominante(px: np.ndarray) -> tuple[int, int, int] | None:
    """El color más repetido que no es papel ni trazo negro."""
    v = px.reshape(-1, 3)
    v = v[(v.min(1) < 250) & (v.max(1) > 60)]
    if not len(v):
        return None
    u, n = np.unique(v, axis=0, return_counts=True)
    return tuple(int(x) for x in u[n.argmax()])


# ------------------------------------------------------------- cada plano

def trama(pag, doc, patron: str, escala: float) -> np.ndarray | None:
    """Dónde dibuja algo la capa `patron`: la hoja con ella menos la hoja sin ella."""
    lista = [(c["number"], c["text"].strip("\x00"), c["depth"]) for c in doc.layer_ui_configs()]
    suyas, padres = set(), set()
    for i, (num, t, prof) in enumerate(lista):
        if not re.search(patron, t):
            continue
        suyas.add(num)
        for n2, _, p2 in reversed(lista[:i]):   # los grupos que la contienen
            if p2 < prof:
                padres.add(n2)
                prof = p2
    if not suyas:
        return None

    def con(encendidas):
        for c in doc.layer_ui_configs():
            if bool(c["on"]) != (c["number"] in encendidas):
                doc.set_layer_ui_config(c["number"], 0 if c["number"] in encendidas else 2)
        return dibujar(pag, escala).astype(int)
    return np.abs(con(padres | suyas) - con(padres)).max(2) > 12


def rellenar(t: np.ndarray, paso: int) -> np.ndarray:
    """Un achurado son líneas separadas: se cierran los huecos entre ellas."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (paso, paso))
    m = cv2.copyMakeBorder(t.astype(np.uint8), paso, paso, paso, paso, cv2.BORDER_CONSTANT)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return m[paso:-paso, paso:-paso] > 0


def filas_rle(g: np.ndarray) -> list[list[int]]:
    out = []
    for fila in g:
        cortes = np.flatnonzero(np.diff(fila)) + 1
        ini = np.concatenate([[0], cortes])
        largo = np.diff(np.concatenate([ini, [len(fila)]]))
        out.append([int(x) for par in zip(fila[ini], largo) for x in par])
    return out


def tabla_colores(filas, muestras, vistos, sin=None) -> list[tuple]:
    """(color, zonas que lo usan). `vistos` son los colores que rodean a cada código
    impreso; el que se está probando (`sin`) no participa."""
    n: dict[int, dict[tuple, int]] = {}
    for i, (f, c) in enumerate(vistos):
        if i != sin and c is not None:
            n.setdefault(f, {})[c] = n.get(f, {}).get(c, 0) + 1
    usos: dict[tuple, set] = {c: {f} for f, c in muestras.items() if c is not None}
    for f, c in muestras.items():
        if c is not None:
            usos[c].add(f)
    # El rótulo de una franja angosta cae a veces sobre la zona vecina: un color cuenta
    # como propio sólo si rodea al menos a un tercio de los códigos de esa zona.
    for f, cs in n.items():
        for c, k in cs.items():
            if k * 3 >= sum(cs.values()):
                usos.setdefault(c, set()).add(f)
    return [(c, frozenset(fs)) for c, fs in usos.items()]


def clasificar(px: np.ndarray, tabla: list[tuple]) -> np.ndarray:
    """El número de la zona de cada píxel. 0: papel. NO_DISTINGUE: no es inequívoco."""
    forma = px.shape[:2]
    v = px.reshape(-1, 3)
    u, inv = np.unique(v, axis=0, return_inverse=True)
    val = np.zeros(len(u), np.uint8)
    if tabla:
        cs = np.array([c for c, _ in tabla], int)
        d = np.abs(u[:, None, :].astype(int) - cs[None]).max(2)
        for i in range(len(u)):
            if u[i].min() >= 250:
                continue
            cerca = {z for j in np.flatnonzero(d[i] <= TOLERANCIA) for z in tabla[j][1]}
            val[i] = next(iter(cerca)) if len(cerca) == 1 else NO_DISTINGUE
    return val[inv.ravel()].reshape(forma)


def limpiar(z: np.ndarray, radio: int) -> np.ndarray:
    """Quita motas y deja como «no se distingue» la franja del borde de cada zona."""
    out = np.zeros_like(z)
    k = np.ones((2 * radio + 1,) * 2, np.uint8)
    dudoso = np.zeros(z.shape, bool)
    for v in np.unique(z):
        if v in (0, NO_DISTINGUE):
            continue
        m = cv2.morphologyEx((z == v).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        dentro = cv2.erode(m, k, borderValue=0) > 0
        out[dentro] = v
        dudoso |= (m > 0) & ~dentro
    dudoso |= (cv2.morphologyEx((z == NO_DISTINGUE).astype(np.uint8), cv2.MORPH_OPEN,
                               np.ones((3, 3), np.uint8)) > 0)
    out[dudoso & (out == 0)] = NO_DISTINGUE
    return casas(out)


def casas(z: np.ndarray) -> np.ndarray:
    """Las casas van dibujadas encima de la zona. Una mancha chica sin color de leyenda
    toma la zona que la rodea, y sólo si alrededor hay una sola."""
    out = z.copy()
    _, et, st, _ = cv2.connectedComponentsWithStats((z == NO_DISTINGUE).astype(np.uint8))
    for i in range(1, len(st)):
        x, y, w, h, area = st[i]
        if area > 700 or max(w, h) > 60:
            continue
        a, b, c, d = max(0, y - 2), y + h + 2, max(0, x - 2), x + w + 2
        m = (et[a:b, c:d] == i).astype(np.uint8)
        ring = (cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0) & (m == 0)
        v = z[a:b, c:d][ring]
        zonas = v[(v != 0) & (v != NO_DISTINGUE)]
        if len(zonas) * 10 >= len(v) * 6 and len(np.unique(zonas)) == 1:
            out[a:b, c:d][m > 0] = zonas[0]
    return out


def procesar(hoja: dict) -> dict:
    fitz.TOOLS.set_aa_level(0)          # sin suavizado: el borde no inventa colores
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    ley = cfg["leyendas"][hoja["leyenda"]]
    doc, pag = abrir(hoja)
    # El texto se lee antes de apagar capas: lo de una capa apagada no aparece.
    ls, palabras = lineas(pag), pag.get_text("words")
    filas, cajas, muestras = [], [], {}
    for n, f in enumerate(ley["filas"], 1):
        r = buscar(f, ls, hoja)
        cajas.append(r)
        x0, x1 = f.get("muestra") or ley["muestra"]
        y = (r.y0 + r.y1) / 2
        cuadro = fitz.Rect(r.x0 + x0, y - 5, r.x0 + x1, y + 5)
        px = dibujar(pag, 3, cuadro)
        fitz.TOOLS.set_aa_level(8)       # para mirarlo, suavizado
        bonito = dibujar(pag, 3, cuadro)
        fitz.TOOLS.set_aa_level(0)
        if not f.get("capa"):            # sin la franja blanca de arriba o de abajo
            llenas = np.flatnonzero((bonito.min(2) < 250).mean(1) > .3)
            if len(llenas) > 8:
                bonito = bonito[llenas[0]:llenas[-1] + 1]
        _, png = cv2.imencode(".png", bonito[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        fila = {"id": n, "codigo": f["codigo"], "nombre": f["nombre"], "grupo": f["grupo"],
                "muestra": "data:image/png;base64," + base64.b64encode(png).decode()}
        filas.append(fila)
        if not f.get("capa") and f.get("leer", True):
            muestras[n] = dominante(px)
    marco = fitz.Rect(min(c.x0 for c in cajas) - 95, min(c.y0 for c in cajas) - 20,
                      max(c.x1 for c in cajas) + 5, max(c.y1 for c in cajas) + 20)

    # 1. Sólo la zonificación.
    apagar, encender = re.compile(cfg["apagar"], re.I), re.compile(cfg["encender"], re.I)
    escala = 3 * COLUMNAS / pag.rect.width
    capas(doc, lambda t: bool(encender.match(t)) or not apagar.search(t))
    px = dibujar(pag, escala)

    # 2. Los códigos impresos en el mapa, y el color que los rodea.
    por_codigo = {plano(f["codigo"]): i for i, f in enumerate(ley["filas"], 1)
                  if f["codigo"] and i in muestras and f.get("rotulo", True)}
    rotulos = []
    for x0, y0, x1, y1, t, *_ in palabras:
        r = fitz.Rect(x0, y0, x1, y1)
        if plano(t) in por_codigo and not marco.contains(r):
            rotulos.append((por_codigo[plano(t)], (x0 + x1) / 2, (y0 + y1) / 2))
    vistos = []
    for z, x, y in rotulos:
        a, b, s = int(x * escala), int(y * escala), 5
        vistos.append((z, dominante(px[max(0, b - s):b + s + 1, max(0, a - s):a + s + 1])))
    tabla = tabla_colores(filas, muestras, vistos)
    zona = limpiar(clasificar(px, tabla), 1)

    # 3. Las áreas achuradas, cada una por su capa.
    dentro = np.zeros(zona.shape, np.uint16)
    borde = np.zeros(zona.shape, np.uint16)
    con_capa = [i for i, f in enumerate(ley["filas"], 1) if f.get("capa")]
    sin_leer = []
    for bit, i in enumerate(con_capa):
        t = trama(pag, doc, ley["filas"][i - 1]["capa"], escala)
        if t is None:
            sin_leer.append(i)
            continue
        m = rellenar(t, 25)
        filas[i - 1]["en_el_plano"] = bool(m.sum() > 60)
        dentro |= (cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8), borderValue=0)
                   .astype(np.uint16) << bit)
        anillo = (cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & \
            ~(cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8), borderValue=0) > 0)
        borde |= anillo.astype(np.uint16) << bit
    for i in muestras:
        filas[i - 1]["en_el_plano"] = bool((zona == i).sum() > 60)
        propios = [c for c, fs in tabla if fs == {i}]
        if propios and muestras[i] and min(
                max(abs(a - b) for a, b in zip(c, muestras[i])) for c in propios) > 24:
            mas = max(propios, key=lambda c: sum(1 for v in vistos if v == (i, c)))
            filas[i - 1]["color_mapa"] = "#%02x%02x%02x" % mas

    # La leyenda no es territorio.
    total = zona.astype(np.int64) + 32 * dentro.astype(np.int64) + 1024 * borde.astype(np.int64)
    m = [int(v * escala) for v in (marco.x0, marco.y0, marco.x1, marco.y1)]
    total[max(0, m[1]):m[3], max(0, m[0]):m[2]] = 0

    # 4. A la misma grilla que la imagen publicada (Web Mercator, mismas esquinas).
    ind = json.loads((SALIDA / "indice.json").read_text(encoding="utf-8"))
    item = next(p for p in ind["planos"] + ind.get("repetidos", [])
                if p["archivo"] == hoja["archivo"])
    with rasterio.open(tif_de(hoja["archivo"])) as src:
        tf, crs, W, A = src.transform, src.crs, src.width, src.height
        mpp = src.res[0]
    w, s, e, n = transform_bounds("EPSG:4326", "EPSG:3857", *item["bounds_wgs84"])
    ancho = COLUMNAS
    alto = max(1, round(ancho * (n - s) / (e - w)))
    destino = np.zeros((alto, ancho), np.int32)
    a_utm = tf * Affine.scale(W / total.shape[1], A / total.shape[0])
    dst = Affine((e - w) / ancho, 0, w, 0, -(n - s) / alto, n)
    reproject(total.astype(np.int32), destino, src_transform=a_utm, src_crs=crs,
              dst_transform=dst, dst_crs="EPSG:3857", resampling=rasterio.enums.Resampling.nearest)

    # 5. Acierto: qué habría dicho el visor junto a cada código impreso.
    prueba = {"rotulos": len(rotulos), "aciertos": 0, "no_distingue": 0, "sin_zona": 0,
              "errores": 0, "detalle": []}
    for j, (z, x, y) in enumerate(rotulos):
        # Si ese código fue el que enseñó su color, no cuenta como prueba.
        t2 = tabla_colores(filas, muestras, vistos, sin=j)
        a, b, q = int(x * escala), int(y * escala), 70
        y0, x0 = max(0, b - q), max(0, a - q)
        if set(t2) == set(tabla):
            trozo = zona[y0:b + q + 1, x0:a + q + 1]
        else:
            trozo = limpiar(clasificar(px[y0:b + q + 1, x0:a + q + 1], t2), 1)
        for dx, dy in ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5)):
            fy, fx = b + dy - y0, a + dx - x0
            if not (0 <= fy < trozo.shape[0] and 0 <= fx < trozo.shape[1]):
                continue
            v = int(trozo[fy, fx])
            if v == z:
                prueba["aciertos"] += 1
            elif v == 0:
                prueba["sin_zona"] += 1
            elif v == NO_DISTINGUE:
                prueba["no_distingue"] += 1
            else:
                prueba["errores"] += 1
                prueba["detalle"].append(
                    f"{ley['filas'][z - 1]['codigo']}→{ley['filas'][v - 1]['codigo'] or ley['filas'][v - 1]['nombre']}")
    clave = hoja["archivo"].replace(".pdf", "").replace(".png", "")
    (SALIDA / "zonas").mkdir(exist_ok=True)
    (SALIDA / "zonas" / f"{clave}.json").write_text(json.dumps({
        "archivo": hoja["archivo"], "ancho": ancho, "alto": alto,
        "metros_por_celda": round(mpp * W / ancho, 1),
        "riesgos": con_capa, "filas": filas_rle(destino)}, separators=(",", ":")),
        encoding="utf-8")
    return {"archivo": hoja["archivo"], "zonas": f"zonas/{clave}.json",
            "leyenda": filas, "sin_leer": sin_leer, "metros_por_celda": round(mpp * W / ancho, 1),
            "prueba": prueba, "fuente_pdf": hoja["pdf"].split("/")[-1], "pagina": hoja["pagina"]}


def main() -> None:
    solo_para("araucania")
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    malos = [f["nombre"] for ley in cfg["leyendas"].values() for f in ley["filas"]
             if f["grupo"] not in GRUPOS]
    if malos:
        raise SystemExit(f"grupo desconocido en la leyenda: {malos}")
    solo = sys.argv[sys.argv.index("--solo") + 1] if "--solo" in sys.argv else ""
    hojas = [h for h in cfg["planos"] if solo.lower() in h["archivo"].lower()]
    with ProcessPoolExecutor(5) as ex:
        planos = list(ex.map(procesar, hojas))
    suma = {k: sum(p["prueba"][k] for p in planos)
            for k in ("rotulos", "aciertos", "no_distingue", "sin_zona", "errores")}
    for p in planos:
        q = p["prueba"]
        log(f"  {p['archivo'][16:60]:44s} códigos {q['rotulos']:3d}  acierta {q['aciertos']:3d}  "
            f"no distingue {q['no_distingue']:3d}  sin zona {q['sin_zona']:3d}  "
            f"ERRORES {q['errores']} {sorted(set(q.pop('detalle')))} sin capa {p['sin_leer']}")
    log(f"  total {suma}")
    if solo:                    # REGLAS §3: un filtro no puede achicar lo publicado
        log("  con --solo no se reescribe leyendas.json")
        return
    meta = procedencia(
        fuente="Leyenda impresa en los planos de anteproyecto de planes reguladores comunales",
        url="https://eae.mma.gob.cl/reporte-general",
        metodo="Texto y capas del PDF original. La zona de un punto sale de dibujar sólo la "
               "zonificación y comparar su color con la leyenda y con los códigos impresos; "
               "las áreas de riesgo, de la capa del PDF que las dibuja.",
        capa_evidencia="A_normativo",
        incertidumbre="Es una lectura automática de una propuesta que no rige. En el borde "
                      "entre zonas no responde. Medida junto a los códigos impresos: "
                      f"{suma['aciertos']} aciertos, {suma['errores']} errores y "
                      f"{suma['no_distingue'] + suma['sin_zona']} sin respuesta.",
    )
    (SALIDA / "leyendas.json").write_text(json.dumps(
        {"procedencia": meta, "prueba": suma, "planos": {p.pop("archivo"): p for p in planos}},
        ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
