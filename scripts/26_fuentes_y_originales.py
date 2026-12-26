"""Lo que la página de documentos necesita para que nadie dependa de nosotros:
en qué está cada plan, dónde se busca cada cosa y qué originales tenemos guardados.

Originales. El sitio enlazaba sólo al servidor oficial. El 25-dic-2026 el sitio de
Purén estaba caído entero y con él 33 documentos del catálogo. Para cada documento
con mapa se publica su huella SHA-256, y el enlace a la copia guardada si existe en
la release de GitHub: la huella permite comprobar que la copia es el original.

La copia NO se declara por suposición: se consulta qué archivos tiene la release.
Un documento con RUT o correo personal en su texto no se copia. Eso no basta: las
listas de asistencia van como imagen y el filtro no las lee. Por eso sólo se copia lo
que una persona miró y anotó en config/originales_revision.yaml.

Requiere: 09 (catálogo), config/planes.yaml, config/fuentes.yaml,
          config/originales_revision.yaml; los PDF de data/raw/
Salida: web/data/<region>/fuentes.json, web/data/<region>/originales.json
        (con --preparar CARPETA, además deja ahí las copias listas para subir)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import solo_para, DATA_RAW, RAIZ, WEB_DATA, log, procedencia, slug  # noqa: E402

REPO = "MendozaVolcanic/riesgomapas"
ETIQUETA = "originales"
RUT = re.compile(r"\b\d{1,2}\.\d{3}\.\d{3}\s?-\s?[\dkK]\b")
CORREO = re.compile(r"[\w.+-]+@(?:gmail|hotmail|yahoo|live|outlook)\.\w+", re.I)
TIPOS = {"plan", "limite"}


def validar_planes(planes: list[dict], comunas: set[str]) -> None:
    faltan = comunas - {slug(p["comuna"]) for p in planes}
    if faltan or len(planes) != len(comunas):
        raise SystemExit(f"planes.yaml no cubre las comunas una a una: faltan {sorted(faltan)}")
    for p in planes:
        partes = [p["vigente"], *([p["tramite"]] if p.get("tramite") else [])]
        if p["vigente"]["tipo"] not in TIPOS:
            raise SystemExit(f"{p['comuna']}: tipo desconocido")
        for x in partes:
            if not str(x.get("url") or "").startswith("http"):
                raise SystemExit(f"{p['comuna']}: una afirmación sin fuente: {x['texto']}")
            if re.search(r"detenid|paralizad|abandonad", x["texto"], re.I):
                raise SystemExit(f"{p['comuna']}: se da la fecha del último movimiento, no un juicio")


def datos_personales(texto: str) -> bool:
    return bool(RUT.search(texto) or CORREO.search(texto))


def se_puede_copiar(archivo: str, sha256: str, revision: dict) -> bool:
    """Sólo lo revisado a mano, y sólo la misma versión que se revisó. Ante la duda,
    no: una copia publicada no se puede recoger."""
    return (archivo not in revision["retenidos"]
            and revision["aptos"].get(archivo) == sha256[:8])


def leer(p: Path) -> dict:
    import pypdfium2 as pdfium
    crudo = p.read_bytes()
    if p.suffix.lower() != ".pdf":        # plano escaneado: no hay texto que revisar
        return {"sha256": hashlib.sha256(crudo).hexdigest(), "bytes": len(crudo),
                "paginas": 1, "paginas_con_texto": 0, "personales": False}
    doc = pdfium.PdfDocument(crudo)
    con_texto, personales = 0, False
    for i in range(len(doc)):
        t = doc[i].get_textpage().get_text_range()
        con_texto += len(t.strip()) > 50
        personales = personales or datos_personales(t)
    return {"sha256": hashlib.sha256(crudo).hexdigest(), "bytes": len(crudo),
            "paginas": len(doc), "paginas_con_texto": con_texto, "personales": personales}


def copias_publicadas() -> dict[str, str]:
    """Archivos que la release tiene de verdad. Sólo un 404 significa «no hay
    release»; un corte de red detiene el script, porque seguir borraría del sitio
    los enlaces a copias que sí existen (REGLAS §2). Sin cuenta, GitHub acepta 60
    consultas por hora y después responde 403: con GITHUB_TOKEN alcanza."""
    clave = os.environ.get("GITHUB_TOKEN")
    cab = {"Authorization": f"Bearer {clave}"} if clave else {}
    copias, pagina = {}, 1
    base = f"https://api.github.com/repos/{REPO}/releases"
    r = requests.get(f"{base}/tags/{ETIQUETA}", timeout=30, headers=cab)
    if r.status_code == 404:
        return {}
    r.raise_for_status()
    while True:                       # la API entrega los archivos de a 100
        lote = requests.get(f"{base}/{r.json()['id']}/assets", timeout=30, headers=cab,
                            params={"per_page": 100, "page": pagina})
        lote.raise_for_status()
        copias.update({x["name"]: x["browser_download_url"] for x in lote.json()})
        if len(lote.json()) < 100:
            return copias
        pagina += 1


def main() -> None:
    solo_para("araucania")
    ap = argparse.ArgumentParser()
    ap.add_argument("--preparar", type=Path)
    a = ap.parse_args()
    cat = json.loads((WEB_DATA / "catalogo-documentos.json").read_text(encoding="utf-8"))
    comunas = {slug(c["comuna"]) for c in json.loads(
        (WEB_DATA / "estado-comunas.json").read_text(encoding="utf-8"))["comunas"]}
    planes = yaml.safe_load((RAIZ / "config/planes.yaml").read_text(encoding="utf-8"))
    validar_planes(planes["planes"], comunas)
    fuentes = yaml.safe_load((RAIZ / "config/fuentes.yaml").read_text(encoding="utf-8"))["fuentes"]
    nuevos = RAIZ / "config/documentos_nuevos.yaml"
    docs = yaml.safe_load(nuevos.read_text(encoding="utf-8"))["documentos"] if nuevos.exists() else []

    revision = yaml.safe_load((RAIZ / "config/originales_revision.yaml").read_text(encoding="utf-8"))

    publicadas, orig, retenidos, sin_revisar = copias_publicadas(), {}, [], []
    en_disco: dict[str, Path] = {}
    copiar: dict[str, tuple[Path, str]] = {}
    for p in sorted([*DATA_RAW.rglob("*.pdf"),
                     *(DATA_RAW / "levantamiento_2026-12").glob("*.jpg")]):
        en_disco.setdefault(p.name.lower(), p)
    pedidos = [(c["comuna"], d["archivo"], d["url"]) for c in cat["comunas"]
               for d in c["documentos"] if d["laminas"]]
    pedidos += [(d["comuna"], d["archivo"], d["url"]) for d in docs if d.get("archivo")]
    pedidos = [x for x in pedidos if x[1].lower() in en_disco]
    rutas = [en_disco[x[1].lower()] for x in pedidos]
    with ProcessPoolExecutor(6) as ex:      # leer 700 MB de PDF en serie toma 2,5 min
        leidos = list(ex.map(leer, rutas))
    for (comuna, archivo, url), p, x in zip(pedidos, rutas, leidos):
        if x.pop("personales"):
            retenidos.append(archivo)
            continue
        copiable = se_puede_copiar(archivo, x["sha256"], revision)
        if not copiable:
            (retenidos if archivo in revision["retenidos"] else sin_revisar).append(archivo)
        nombre = f"{slug(comuna)}__{slug(re.sub(r'(?i)(.pdf)+$', '', archivo))[:90]}_{x['sha256'][:8]}{p.suffix.lower()}"
        orig[archivo] = {**x, "nombre": nombre, "url": url, "copia": publicadas.get(nombre) if copiable else None}
        if copiable:
            copiar[archivo] = (p, nombre)
    if a.preparar:       # al final: un documento de dos comunas se copia una sola vez
        a.preparar.mkdir(parents=True, exist_ok=True)
        for p, nombre in copiar.values():
            if not (a.preparar / nombre).exists():
                shutil.copyfile(p, a.preparar / nombre)

    meta = dict(capa_evidencia="inventario", url="https://github.com/" + REPO,
                fuente="Levantamiento propio sobre sitios públicos")
    (WEB_DATA / "fuentes.json").write_text(json.dumps({
        "procedencia": procedencia(**meta, fecha_dato=planes["revisado"],
            metodo="Revisión de cada fuente y lectura de los documentos citados.",
            incertidumbre="Es lo que encontramos, no todo lo que existe. Lo marcado sin confirmar "
                          "viene de un escaneo imperfecto o de una fuente secundaria."),
        "revisado": planes["revisado"], "planes": planes["planes"],
        "fuentes": fuentes, "documentos": docs}, ensure_ascii=False, indent=1), encoding="utf-8")
    (WEB_DATA / "originales.json").write_text(json.dumps({
        "procedencia": procedencia(**meta, metodo="SHA-256 del archivo bajado del sitio oficial.",
            incertidumbre="La copia es la versión que bajamos; el organismo pudo cambiarla después.",
            fecha_dato="según el documento"),
        "originales": orig}, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"  {len(orig)} originales con mapa, {sum(o['bytes'] for o in orig.values()) / 1e6:.0f} MB, "
        f"{sum(bool(o['copia']) for o in orig.values())} con copia publicada")
    log(f"  retenidos por datos personales: {sorted(set(retenidos))}")
    log(f"  sin copia porque nadie los ha revisado a mano: {sin_revisar}")


if __name__ == "__main__":
    main()
