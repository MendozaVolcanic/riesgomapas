"""Capa A: abrir los documentos de los planes de Biobío o Ñuble y ubicar sus mapas de inundación.

Lo mismo que hizo el 07 en La Araucanía, con tres diferencias que salieron de mirar estos
expedientes: hay documentos comprimidos (ZIP y RAR), que se abren también; hay láminas
escaneadas, sin una letra que se pueda leer, que el 07 pasaba por alto en silencio; y lo que
se publica no es lo que el programa detecta, sino lo que una persona confirmó mirando la
página (config/laminas_revisadas_<region>.json).

Tres pasos:
    python 42_abrir_documentos.py --region biobio --bajar      baja lo que falta
    python 42_abrir_documentos.py --region biobio --escanear   páginas candidatas
    python 42_abrir_documentos.py --region biobio --hojas DIR  miniaturas para mirarlas

Requiere: 05 (data/processed/<region>/eae/region.json). Para los comprimidos, 7-Zip.
Salida: data/raw/eae/<region>/<archivo> y data/raw/eae/<region>/_abiertos/<archivo>/
        data/processed/<region>/eae/candidatas.json. Después de revisarlas, 09.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import pypdfium2 as pdfium

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import DATA_PROC, DATA_RAW, REGION, descargar, log, solo_para  # noqa: E402


def _modulo(nombre: str):
    spec = importlib.util.spec_from_file_location("m" + nombre[:2],
                                                  Path(__file__).resolve().parent / nombre)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


g7, g9 = _modulo("07_buscar_laminas_riesgo.py"), _modulo("09_exportar_catalogo.py")
CARPETA = DATA_RAW / "eae" / REGION
CANDIDATAS = DATA_PROC / "eae" / "candidatas.json"
SIETE_ZIP = Path("C:/Program Files/7-Zip/7z.exe")
# Bajo esto la página no trae texto: es un escaneo, o un plano con las letras hechas dibujo.
TEXTO_MIN = 60


def documentos() -> list[dict]:
    """Uno por archivo, aunque el plan intercomunal salga en once comunas."""
    procs = json.loads((DATA_PROC / "eae" / "region.json").read_text(encoding="utf-8"))
    out = {}
    for p in procs:
        for d in p["documentos"]:
            if g9.util(d["archivo"]):
                out.setdefault(d["archivo"], {"archivo": d["archivo"], "url": d["url"],
                                              "comunas": p["comunas"], "plan": p["nombre"]})
    return list(out.values())


def bajar_uno(d: dict) -> str | None:
    destino = CARPETA / d["archivo"]
    try:
        descargar(d["url"], destino)
        cabeza = destino.read_bytes()[:6]
        if not cabeza.startswith((b"%PDF-", b"PK\x03\x04", b"Rar!")):
            return f"{d['archivo']}: no es PDF, ZIP ni RAR ({cabeza!r})"
    except Exception as exc:  # noqa: BLE001
        return f"{d['archivo']}: {str(exc)[:90]}"
    if not cabeza.startswith(b"%PDF-"):
        dentro = CARPETA / "_abiertos" / d["archivo"]
        if not dentro.exists():
            r = subprocess.run([str(SIETE_ZIP), "x", "-y", f"-o{dentro}", str(destino)],
                               capture_output=True)
            if r.returncode:
                return f"{d['archivo']}: 7-Zip terminó con {r.returncode}"
    return None


def pdfs_de(archivo: str) -> list[Path]:
    dentro = CARPETA / "_abiertos" / archivo
    if dentro.exists():
        return sorted(p for p in dentro.rglob("*") if p.suffix.lower() == ".pdf")
    return [CARPETA / archivo]


def escanear(ruta: str) -> dict:
    """Páginas que parecen mapa: con palabras de agua, o sin ningún texto que leer."""
    try:
        doc = pdfium.PdfDocument(ruta)
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)[:90], "paginas": 0, "hits": []}
    hits, sin_leer, menciona = [], 0, 0
    for i in range(len(doc)):
        try:
            pag = doc[i]
            tp = pag.get_textpage()
            txt = tp.get_text_bounded() or ""
            tp.close()
            n = g7.norm(txt)
            terminos = [t for t in g7.TERMINOS if t in n]
            largo = len(txt.strip())
            menciona += bool(terminos)
            if not terminos and largo >= TEXTO_MIN:
                pag.close()
                continue
            ancho, alto = pag.get_size()
            area = ancho * alto
            cuenta, frac, fallo = {1: 0, 2: 0, 3: 0}, 0.0, False
            for o in pag.get_objects():
                cuenta[o.type] = cuenta.get(o.type, 0) + 1
                if o.type == 3:
                    caja = g7._caja(o)
                    if caja is None:
                        fallo = True
                    else:
                        frac = max(frac, abs((caja[2] - caja[0]) * (caja[3] - caja[1])) / area)
            tipo = g7.clasificar_lamina(area, largo, cuenta[3], cuenta[2], cuenta[1], frac, fallo)
            # Un mapa hecho de trazos en una hoja carta no lo ve el clasificador del 07.
            if tipo is None and cuenta[2] >= 400 and largo < g7.TEXTO_MAX_RASTER:
                tipo = "trazos"
            # Un plano entero escaneado en una sola imagen, sin objetos que contar.
            if tipo is None and frac >= 0.5 and largo < TEXTO_MIN:
                tipo = "escaneo"
            if tipo:
                hits.append({"pagina": i + 1, "tipo": tipo, "terminos": terminos,
                             "caracteres": largo, "fraccion_imagen": round(frac, 2),
                             "trazos": cuenta[2], "cm": [round(ancho / 28.35), round(alto / 28.35)]})
            pag.close()
        except Exception:  # noqa: BLE001
            sin_leer += 1
    n = len(doc)
    doc.close()
    return {"paginas": n, "paginas_que_mencionan": menciona, "paginas_sin_leer": sin_leer, "hits": hits}


def hojas(destino: Path, por_hoja: int = 20) -> None:
    """Miniaturas numeradas de las candidatas, para que una persona diga cuáles son."""
    from PIL import Image, ImageDraw
    destino.mkdir(parents=True, exist_ok=True)
    datos = json.loads(CANDIDATAS.read_text(encoding="utf-8"))
    fichas = [(d, h) for d in datos for h in d["hits"]]
    indice = []
    for k in range(0, len(fichas), por_hoja):
        lienzo = Image.new("RGB", (5 * 400, 4 * 330), "white")
        dib = ImageDraw.Draw(lienzo)
        for j, (d, h) in enumerate(fichas[k:k + por_hoja]):
            doc = pdfium.PdfDocument(str(DATA_RAW / d["ruta"]))
            pag = doc[h["pagina"] - 1]
            im = pag.render(scale=min(390 / pag.get_width(), 300 / pag.get_height()) * 1.0).to_pil()
            x, y = (j % 5) * 400, (j // 5) * 330
            lienzo.paste(im.convert("RGB"), (x + 5, y + 24))
            dib.text((x + 5, y + 6), f"#{k + j}  p{h['pagina']} {d['archivo'][:46]}", fill="red")
            doc.close()
            indice.append({"n": k + j, "ruta": d["ruta"], "archivo": d["archivo"],
                           "pagina": h["pagina"], "tipo": h["tipo"], "terminos": h["terminos"]})
        lienzo.save(destino / f"hoja_{k // por_hoja:03d}.png")
    (destino / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=0), encoding="utf-8")
    log(f"{len(fichas)} candidatas en {len(fichas) // por_hoja + 1} hojas: {destino}")


def main() -> None:
    solo_para("biobio", "nuble")
    ap = argparse.ArgumentParser()
    ap.add_argument("--bajar", action="store_true")
    ap.add_argument("--escanear", action="store_true")
    ap.add_argument("--hojas", type=Path)
    a = ap.parse_args()
    docs = documentos()
    log(f"{REGION}: {len(docs)} documentos distintos")
    if a.bajar:
        with ThreadPoolExecutor(4) as ex:
            fallas = [f for f in ex.map(bajar_uno, docs) if f]
        for f in fallas:
            log(f"  FALLA {f}")
        log(f"  {len(docs) - len(fallas)} en disco, {len(fallas)} con falla")
    if a.escanear:
        lista = [(d, p) for d in docs for p in pdfs_de(d["archivo"]) if p.exists()]
        t = time.time()
        with ProcessPoolExecutor(4) as ex:
            res = list(ex.map(escanear, [str(p) for _, p in lista]))
        salida = [{**d, "ruta": p.relative_to(DATA_RAW).as_posix(), **r}
                  for (d, p), r in zip(lista, res)]
        CANDIDATAS.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
        leidos = {s["archivo"] for s in salida}
        log(f"  {len(leidos)} documentos abiertos, {len(salida)} PDF, "
            f"{sum(s['paginas'] for s in salida)} páginas, {sum(len(s['hits']) for s in salida)} "
            f"candidatas en {time.time() - t:.0f} s")
        for s in salida:
            if s.get("error") or s.get("paginas_sin_leer"):
                log(f"  OJO {s['ruta']}: {s.get('error') or str(s['paginas_sin_leer']) + ' páginas sin leer'}")
        for d in docs:
            if d["archivo"] not in leidos:
                log(f"  SIN PDF {d['archivo']}")
    if a.hojas:
        hojas(a.hojas)


if __name__ == "__main__":
    main()
