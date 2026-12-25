"""Cómo se verían en el visor los planos escaneados, SIN publicarlos.

Copia `web/` a una carpeta fuera del sitio, agrega los polígonos de
data/processed/planos_escaneados/ a la capa de láminas derivadas y saca capturas en
computador y celular. No escribe nada dentro de `web/`.

Las dos preguntas del instrumento:
  - Qué mide: qué responde el visor en un punto de cada plano, y si esa respuesta trae
    el nombre de la zona y su error en metros. Sale con 1 si falta algo.
  - Cómo sabría que se equivoca: con --control consulta la copia SIN los polígonos
    nuevos y exige que la respuesta falte.

Requiere: scripts/28_planos_escaneados.py; playwright para las capturas.
Uso:
    python tools/vista_previa_planos.py                  # Galvarino y Curarrehue
    python tools/vista_previa_planos.py --servir         # deja la copia abierta para mirarla
    python tools/vista_previa_planos.py --control
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import shutil
import sys
import threading
from pathlib import Path

from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ / "data/processed/planos_escaneados"
DESTINO = RAIZ / "data/processed/vista_previa_planos"
# Loncoche y Trovolhue no van: el MINVU ya publica esas zonas y el visor las muestra.
PLANOS = {
    "galvarino-limite-urbano-1995": {
        "instrumento": "límite urbano",
        "efecto_legal": "Límite urbano de Galvarino, Resolución 24 del Gobierno Regional, publicada en el "
                        "Diario Oficial el 13 de febrero de 1995, artículo 3, letra b.",
        "metodo_original": "cota 96 de un levantamiento topográfico propio; el plano no dice a qué nivel de "
                           "referencia está medida",
        "escala_original": "1:2.000", "punto": "Bajo la cota 96"},
    "curarrehue-inundacion-2022": {
        "metodo_original": "susceptibilidad por terrazas fluviales, pendiente y registros de desbordes; "
                           "sin modelación hidráulica propia",
        "escala_original": "no declarada", "punto": "Susceptibilidad media"},
}


def rasgos(pid: str) -> tuple[list[dict], tuple[float, float]]:
    """Los polígonos del plano con los campos que lee el visor, y un punto donde consultar."""
    extra = dict(PLANOS[pid])
    clase = extra.pop("punto")
    fc = json.loads((ORIGEN / f"{pid}.geojson").read_text(encoding="utf-8"))
    out, mayor = [], None
    for f in fc["features"]:
        p, g = f["properties"], shape(f["geometry"])
        out.append({"type": "Feature", "geometry": f["geometry"], "properties": {
            "clase": p["zona"], "descripcion": p["significado"], "comuna": p["comuna"].upper(),
            "amenaza": "inundación", "fuente": f"{fc['procedencia']['fuente']} ({p['estado_plan']})",
            "url": p["url"], "anio": str(p["anio"]), "hectareas": p["hectareas"],
            "estado_tramite": "derivado", "origen_lamina": pid,
            # Se suman, no se promedian: son dos errores distintos y el visor muestra uno.
            "incertidumbre_borde_m": round(p["error_ubicacion_m"] + p["error_borde_estimado_m"]),
            **extra}})
        if p["zona"] == clase and (mayor is None or g.area > mayor.area):
            mayor = g
    c = mayor.representative_point()
    return out, (c.x, c.y)


def preparar(sin_planos: bool) -> dict:
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    shutil.copytree(RAIZ / "web", DESTINO / "web")
    ruta = DESTINO / "web/data/laminas/vectorizadas.geojson"
    fc = json.loads(ruta.read_text(encoding="utf-8"))
    puntos = {}
    for pid in PLANOS:
        nuevos, puntos[pid] = rasgos(pid)
        if not sin_planos:
            fc["features"] += nuevos
    ruta.write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    return puntos


def servir() -> str:
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(DESTINO / "web")))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}"


def capturar(url: str, puntos: dict) -> list[str]:
    from playwright.sync_api import sync_playwright
    faltas = []
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for perfil, (ancho, alto) in {"computador": (1280, 900), "celular": (375, 812)}.items():
            pag = nav.new_context(viewport={"width": ancho, "height": alto}, service_workers="block",
                                  has_touch=perfil == "celular").new_page()
            pag.goto(url)
            pag.wait_for_function("() => estado.puntos && estado.laminas && estado.mapa && estado.mapa.isStyleLoaded()")
            for pid, p in puntos.items():
                pag.evaluate("([x, y]) => { consultar(x, y, 'Vista previa'); }", p)
                pag.evaluate("""(p) => { for (const c of ['lam-fill', 'lam-line'])
                    estado.mapa.setLayoutProperty(c, 'visibility', 'visible');
                    estado.mapa.jumpTo({center: p, zoom: 14}); }""", p)
                pag.wait_for_function("() => estado.mapa.loaded() && !estado.mapa.isMoving()")
                clase = PLANOS[pid]["punto"]
                texto = pag.evaluate("() => document.body.textContent")
                if clase not in texto:
                    faltas.append(f"{perfil} {pid}: la ficha no nombra «{clase}»")
                elif f"±{rasgos(pid)[0][0]['properties']['incertidumbre_borde_m']}" not in texto:
                    faltas.append(f"{perfil} {pid}: la ficha no declara el error")
                titulo = pag.evaluate("() => document.querySelector('#respuesta').innerText.slice(0, 260)")
                print(f"\n[{perfil}] {pid}\n{titulo}")
                pag.screenshot(path=str(DESTINO / f"{pid}_{perfil}.png"))
                pag.locator("#mapa").screenshot(path=str(DESTINO / f"{pid}_{perfil}_mapa.png"))
        nav.close()
    return faltas


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--servir", action="store_true")
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    puntos = preparar(a.control)
    url = servir()
    if a.servir:
        print(f"Vista previa, no publicada: {url}\nPuntos: {puntos}")
        input("Enter para cerrar\n")
        return 0
    faltas = capturar(url, puntos)
    print("\n" + ("\n".join(faltas) or "Sin faltas") + f"\nCapturas en {DESTINO}")
    if a.control:
        ok = len(faltas) == 2 * len(PLANOS)
        print("CONTROL: " + ("OK, sin los polígonos la respuesta falta" if ok else "FALLA, no nota la falta"))
        return 0 if ok else 2
    return 1 if faltas else 0


if __name__ == "__main__":
    sys.exit(main())
