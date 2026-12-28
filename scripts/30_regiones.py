"""Qué regiones ofrece el visor, y qué archivos baja cada celular.

Por qué existe. El visor cubría una sola región y su nombre, su recuadro y su lista de
archivos estaban escritos a mano en tres partes. Con varias, una lista que se quede
atrás deja a esa región sin mapa cuando se corta la señal, y nadie se entera. Acá sale
todo de la configuración y de lo que hay en disco.

Es un .js y no un .json para que lo lean igual la página, antes de pedir ningún dato,
y el service worker.

Requiere: config/regiones/*.yaml y los datos ya publicados en web/data/<region>/
Salida: web/regiones.js
"""
from __future__ import annotations

import json

from comun import RAIZ, REGIONES, log

import yaml

SALIDA = RAIZ / "web" / "regiones.js"
# La primera es la que ya usan quienes tienen el visor guardado.
ORDEN = ("araucania", "nuble", "biobio")
# Lo que un celular guarda solo. Queda afuera lo que se pide cuando hace falta (la imagen
# de cada plano),
# lo que cada persona guarda por zona (detalle del fondo) y lo que el visor no lee.
GUARDAR = (
    "catalogo-documentos.json", "fuentes.json", "originales.json",
    "puntos-criticos-inundacion.geojson", "calles-anegadas.geojson", "zonas-dga.geojson",
    "estudio-andalien.geojson", "estudio-itata.geojson", "registros-vecinos.geojson", "tsunami-shoa.geojson",
    "areas-riesgo-inundacion.geojson", "mapas-de-otros.json",
    "campamentos-inundacion.geojson", "indice-comunas.json", "estado-comunas.json",
    "territorio/comunas.geojson", "territorio/localidades.json", "territorio/agua.geojson",
    "poblacion-expuesta.json", "inventario.json", "laminas/vectorizadas.geojson",
    "pesos-capas.json", "documentadas/inundaciones-documentadas.geojson",
    "jrc/rp100.geojson", "gore/amenaza-inundacion.geojson", "planos/indice.json",
    "propuestas/zonas-agua.geojson",
    "sar/huella-observada.geojson", "sar/cobertura-sar.geojson", "sar/indice.json",
    "fondo/indice.json",
)
# Sin esto una región no se ofrece: el visor no podría responder.
MINIMO = ("puntos-criticos-inundacion.geojson", "areas-riesgo-inundacion.geojson",
          "indice-comunas.json", "estado-comunas.json", "territorio/comunas.geojson",
          "fondo/indice.json")


def region(rid: str) -> dict | None:
    cfg = yaml.safe_load((REGIONES / f"{rid}.yaml").read_text(encoding="utf-8"))
    base = RAIZ / "web" / "data" / rid
    faltan = [a for a in MINIMO if not (base / a).exists()]
    if faltan:
        log(f"  {rid}: no se ofrece todavía, falta {', '.join(faltan)}")
        return None
    fondo = json.loads((base / "fondo/indice.json").read_text(encoding="utf-8"))
    limites = json.loads((base / "territorio/comunas.geojson").read_text(encoding="utf-8"))
    archivos = [a for a in GUARDAR if (base / a).exists()]
    archivos.append(f"fondo/{fondo['base']['archivo']}")
    return {
        "nombre": cfg["region"]["titulo"],
        "de": cfg["region"]["de"],
        "ejemplo": cfg["region"]["ejemplo"],
        "inicio": cfg["region"]["inicio"],   # [lon, lat, zoom]
        "bbox": cfg["region"]["bbox"],       # [oeste, sur, este, norte]
        "vista": cfg["vista"],
        "comunas": sorted(f["properties"]["comuna"] for f in limites["features"]),
        "descargas": "descargas/" if rid == "araucania" else f"descargas/{rid}/",
        "no_disponible": cfg.get("no_disponible") or [],
        "laminas_buscadas": cfg["laminas_buscadas"],
        "archivos": archivos,
    }


def main() -> None:
    regiones = {r: d for r in ORDEN if (REGIONES / f"{r}.yaml").exists()
                and (d := region(r))}
    texto = json.dumps(regiones, ensure_ascii=False, indent=1)
    SALIDA.write_text(
        "/* Lo escribe scripts/30_regiones.py. No se edita a mano. */\n"
        f"const REGIONES = {texto};\n", encoding="utf-8", newline="\n")
    for r, d in regiones.items():
        log(f"  {r}: {len(d['comunas'])} comunas, {len(d['archivos'])} archivos")


if __name__ == "__main__":
    main()
