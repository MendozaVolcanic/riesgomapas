"""Mide en un navegador real (Chromium) la capa E de inundaciones documentadas.

Por qué existe: una casilla que se marca sin que la capa cambie, o un círculo que
al tocarlo abre la ficha del punto en vez de su fuente, pasan las pruebas de datos
y fallan frente a la persona. Esto se ve sólo con el mapa dibujado.

Preguntas del instrumento:
  (1) Qué mide. Con el visor servido localmente a 1280 x 900: que la capa parta
      apagada; que la casilla #cap-doc encienda y apague las tres capas del mapa
      (círculo, borde y punto central); que con la capa encendida se dibujen
      círculos sobre Angol; y que un clic en un evento abra un globo con fecha,
      lugar, fenómeno, enlace a la fuente, tipo de fuente, error en metros,
      confianza, segundo lector y la advertencia de que no es mapa de amenaza,
      sin disparar además la consulta del punto (que es `evaluar()`).
  (2) Cómo sabría que se equivoca. Con `--control` se sirve la capa vacía (cero
      eventos) y el instrumento tiene que denunciar que no dibuja nada ni abre
      globo. Si no lo denuncia, su verde no vale.

Uso:
    python tools/auditoria/vE_capa_documentadas.py --salida docs/auditorias/2026-12-06-capa-documentadas
    python tools/auditoria/vE_capa_documentadas.py --control

Sale 1 si hay hallazgos (o, con --control, si NO los hay). Escribe sólo en la
carpeta de salida.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import io
import json
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]
WEB = RAIZ / "web"
RUTA = "data/documentadas/inundaciones-documentadas.geojson"
CAPAS = ["doc-fill", "doc-line", "doc-punto"]
EVENTO = "2026-ANG-01"   # Villa La Arboleda, Angol: 500 m, con segundo lector


def servir(directorio: Path):
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store, must-revalidate")
            super().end_headers()

    httpd = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(H, directory=str(directorio)))
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}", httpd


def medir(salida: Path, control: bool) -> list[str]:
    fc = json.loads((WEB / RUTA).read_text(encoding="utf-8"))
    ev = next(f["properties"] for f in fc["features"] if f["properties"]["id"] == EVENTO)
    hallazgos: list[str] = []
    res: dict = {"evento": EVENTO, "control": control}
    base, httpd = servir(WEB)
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch()
            ctx = nav.new_context(viewport={"width": 1280, "height": 900},
                                  service_workers="block")
            page = ctx.new_page()
            errores: list[str] = []
            page.on("pageerror", lambda e: errores.append(str(e)))
            if control:
                vacia = json.dumps({"type": "FeatureCollection",
                                    "procedencia": fc["procedencia"], "features": []})
                page.route(f"**/{RUTA}", lambda r: r.fulfill(
                    status=200, content_type="application/geo+json", body=vacia))
            page.goto(f"{base}/index.html?region=araucania", wait_until="domcontentloaded")
            page.wait_for_function(
                "() => window.estado && estado.mapa && estado.mapa.getLayer('pc-circ')",
                timeout=40000)
            existen = page.evaluate(f"() => {json.dumps(CAPAS)}.filter(c => estado.mapa.getLayer(c))")
            res["capas_en_el_mapa"] = existen
            if existen != CAPAS:
                hallazgos.append(f"capas que faltan en el mapa: {sorted(set(CAPAS) - set(existen))}")

            vis = f"() => {json.dumps(CAPAS)}.map(c => estado.mapa.getLayer(c) ? estado.mapa.getLayoutProperty(c, 'visibility') : 'ausente')"
            res["al_abrir"] = page.evaluate(vis)
            if any(v != "none" for v in res["al_abrir"]):
                hallazgos.append(f"la capa no parte apagada: {res['al_abrir']}")

            page.evaluate("() => document.querySelector('details.capas-plegable').open = true")
            page.locator("#cap-doc").click(timeout=5000)
            page.wait_for_function(
                f"() => {json.dumps(CAPAS)}.every(c => !estado.mapa.getLayer(c) || "
                "estado.mapa.getLayoutProperty(c, 'visibility') === 'visible')", timeout=5000)
            res["encendida"] = page.evaluate(vis)
            res["rotulo_visible"] = page.locator(".nota-doc").is_visible()
            if any(v != "visible" for v in res["encendida"]):
                hallazgos.append(f"la casilla no enciende la capa: {res['encendida']}")
            if not res["rotulo_visible"]:
                hallazgos.append("el rótulo «no es mapa de amenaza» no se ve con la capa encendida")

            # El mapa queda bajo el panel de capas: se pliega el panel y se trae
            # el mapa a la pantalla, porque un clic fuera del viewport no llega.
            page.evaluate("() => document.querySelector('details.capas-plegable').open = false")
            page.locator("#mapa").scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            page.evaluate("() => estado.mapa.resize()")
            # Vista regional: se ven los puntos centrales.
            page.evaluate("() => estado.mapa.jumpTo({center: [-72.4, -38.4], zoom: 8})")
            page.wait_for_function("() => estado.mapa.loaded()", timeout=20000)
            page.wait_for_timeout(500)
            res["puntos_regionales"] = page.evaluate(
                "() => estado.mapa.queryRenderedFeatures({layers: ['doc-punto']}).length")
            salida.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(salida / f"{'control_' if control else ''}1_regional.png"))
            if not res["puntos_regionales"]:
                hallazgos.append("a zoom 8 no se dibuja ningún evento")

            # Acercar al evento y hacer clic en su centro.
            page.evaluate(f"() => estado.mapa.jumpTo({{center: [{ev['lon']}, {ev['lat']}], zoom: 14}})")
            page.wait_for_function("() => estado.mapa.loaded()", timeout=20000)
            page.wait_for_timeout(500)
            res["circulos_en_angol"] = page.evaluate(
                "() => estado.mapa.queryRenderedFeatures({layers: ['doc-fill']}).length")
            if not res["circulos_en_angol"]:
                hallazgos.append("a zoom 14 sobre Angol no se dibuja ningún círculo")
            antes = page.evaluate("() => JSON.stringify(estado.ultimo || null)")
            caja = page.locator("#mapa").bounding_box()
            xy = page.evaluate(f"() => estado.mapa.project([{ev['lon']}, {ev['lat']}])")
            page.mouse.click(caja["x"] + xy["x"], caja["y"] + xy["y"])
            try:
                page.wait_for_selector(".maplibregl-popup", timeout=4000)
                globos = page.locator(".maplibregl-popup").all_inner_texts()
                hrefs = [a.get_attribute("href")
                         for a in page.locator(".maplibregl-popup a").all()]
            except Exception:   # noqa: BLE001
                globos, hrefs = [], []
            res["globos_abiertos"] = len(globos)
            globo = globos[0] if len(globos) == 1 else ""
            href = ev["fuente_url"] if ev["fuente_url"] in hrefs else (hrefs or [None])[0]
            res["globo"] = globo
            res["href"] = href
            if len(globos) > 1:
                hallazgos.append(f"el clic abre {len(globos)} globos encimados")
            page.wait_for_timeout(400)
            res["disparo_consulta"] = page.evaluate("() => JSON.stringify(estado.ultimo || null)") != antes
            page.screenshot(path=str(salida / f"{'control_' if control else ''}2_popup_angol.png"))
            if not globos:
                hallazgos.append("el clic sobre el evento no abre globo")
            elif not globo:
                pass
            else:
                for cosa, texto in [("fecha", ev["fecha"].replace("/", " a ")),
                                    ("lugar", ev["lugar"]), ("fenómeno", ev["fenomeno"]),
                                    ("tipo de fuente", "prensa" if ev["fuente_tipo"] == "prensa" else "autoridad"),
                                    ("error", f"±{ev['error_m']} m"),
                                    ("confianza", f"Confianza: {ev['confianza']}"),
                                    ("segundo lector", "Segundo lector:"),
                                    ("advertencia", "no mapa de amenaza")]:
                    if texto not in globo:
                        hallazgos.append(f"el globo no muestra {cosa} («{texto}»)")
                if href != ev["fuente_url"]:
                    hallazgos.append(f"el enlace del globo no es la fuente: {href}")
            if res["disparo_consulta"]:
                hallazgos.append("el clic sobre el evento disparó además la consulta del punto")

            page.evaluate("() => document.querySelectorAll('.maplibregl-popup').forEach(p => p.remove())")
            page.evaluate("() => document.querySelector('details.capas-plegable').open = true")
            page.locator("#cap-doc").click(timeout=5000)
            page.wait_for_timeout(300)
            res["apagada"] = page.evaluate(vis)
            if any(v not in ("none", "ausente") for v in res["apagada"]):
                hallazgos.append(f"la casilla no apaga la capa: {res['apagada']}")
            res["errores_js"] = errores
            if errores:
                hallazgos.append(f"errores de JavaScript: {errores[:3]}")
            nav.close()
    finally:
        httpd.shutdown()
    res["hallazgos"] = hallazgos
    (salida / ("control.json" if control else "resultado.json")).write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return hallazgos


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="docs/auditorias/2026-12-06-capa-documentadas")
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    salida = (RAIZ / a.salida).resolve()
    h = medir(salida, a.control)
    for x in h:
        print(f"  [X] {x}")
    if a.control:
        print("CONTROL: " + ("el instrumento denunció la capa vacía" if h
                             else "NO denunció la capa vacía: el instrumento no sirve"))
        sys.exit(0 if h else 1)
    print(f"{'OK' if not h else 'FALLA'}: {len(h)} hallazgos")
    sys.exit(1 if h else 0)


if __name__ == "__main__":
    main()
