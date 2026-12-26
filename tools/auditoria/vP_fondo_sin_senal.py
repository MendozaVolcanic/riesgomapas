"""¿Se ve el fondo del mapa sin señal, donde la persona nunca navegó?

Qué mide: guarda por la pantalla la zona de una comuna, APAGA el servidor y corta
la red, abre el visor de nuevo y cuenta las calles y los nombres que el mapa
dibuja en esa comuna (que nunca se miró) y en otra que no se guardó.

Cómo sabría que se equivoca: `--control` hace lo mismo SIN guardar la zona. Si
aun así dijera que hay calles, estaría leyendo de la red o de otra caché y no
probaría nada. El control termina en 0 sólo si la medición denuncia la falta.

Uso: python tools/auditoria/vP_fondo_sin_senal.py [--control] [--capturas DIR]
     [--base URL]  contra un sitio publicado: corta la red, no el servidor.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import re
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]
GUARDADA, OTRA = "Curarrehue", "Lonquimay"
PUEBLO = {GUARDADA: (-71.585, -39.359), OTRA: (-71.366, -38.450)}


class ConRango(http.server.SimpleHTTPRequestHandler):
    """Responde 206 como GitHub Pages; el de la biblioteca estándar no sabe."""
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        r = re.match(r"bytes=(\d+)-(\d+)$", self.headers.get("Range", ""))
        ruta = Path(self.translate_path(self.path))
        if not r or not ruta.is_file():
            return super().do_GET()
        n = ruta.stat().st_size
        a, b = int(r[1]), min(int(r[2]), n - 1)
        with ruta.open("rb") as f:
            f.seek(a)
            datos = f.read(b - a + 1)
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {a}-{b}/{n}")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)


CONTAR = """async ([lon, lat]) => {
  const m = estado.mapa;
  m.jumpTo({center: [lon, lat], zoom: 14.5});
  await new Promise((ok) => { m.once('idle', ok); setTimeout(ok, 15000); });
  const n = (...c) => m.queryRenderedFeatures({layers: c}).length;
  const nombres = (c) => [...new Set(m.queryRenderedFeatures({layers: c}).map((f) => f.properties.name))];
  return {calles: n('fondo-detalle-via', 'fondo-detalle-ppal'),
          base: n('fondo-base-ppal', 'fondo-base-rios', 'fondo-base-tierra'),
          nombres: nombres(['fondo-detalle-n-via', 'fondo-detalle-n-lugar', 'fondo-detalle-n-ciudad']),
          lugaresBase: nombres(['fondo-base-n-lugar', 'fondo-base-n-ciudad'])};
}"""


def medir(control: bool, capturas: Path | None, base: str | None) -> list[str]:
    fallas: list[str] = []

    def ver(bien, que):
        print(f"  [{'OK' if bien else 'X'}] {que}")
        if not bien:
            fallas.append(que)

    srv = None
    if not base:
        srv = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(ConRango, directory=str(RAIZ / "web")))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}/"
    afuera: list[str] = []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        ctx = nav.new_context(viewport={"width": 390, "height": 844}, locale="es-CL")
        ctx.on("request", lambda r: afuera.append(r.url) if "tile.openstreetmap" in r.url else None)
        pg = ctx.new_page()
        errores: list[str] = []
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.goto(base.rstrip("/") + "/?region=araucania")
        pg.wait_for_function("() => navigator.serviceWorker.controller", timeout=60000)
        pg.wait_for_function("() => !document.querySelector('#sin-senal').hidden", timeout=30000)
        pg.click("#sin-senal summary")
        if control:
            print("  (control: NO se guarda ninguna zona)")
        else:
            pg.select_option("#zona-comuna", GUARDADA)
            pg.wait_for_function("() => !document.querySelector('#btn-zona-guardar').disabled",
                                 timeout=30000)
            peso = pg.inner_text("#zona-peso")
            ver(re.search(r"\d,\d MB", peso), f"dice el peso antes de bajar: «{peso}»")
            pg.click("#btn-zona-guardar")
            pg.wait_for_function("() => /quedó guardada|No se alcanzó|No queda/.test("
                                 "document.querySelector('#zona-peso').textContent)", timeout=60000)
            ver("quedó guardada" in pg.inner_text("#zona-peso"), pg.inner_text("#zona-peso"))
        pg.close()

        ctx.set_offline(True)
        if srv:
            srv.shutdown()
            srv.server_close()
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.goto(base.rstrip("/") + "/?region=araucania")
        pg.wait_for_function("() => typeof estado !== 'undefined' && estado.mapa"
                             " && estado.mapa.getLayer('pc-circ')", timeout=30000)
        pg.wait_for_timeout(300)
        g = pg.evaluate(CONTAR, PUEBLO[GUARDADA])
        ver(g["calles"] > 0 and len(g["nombres"]) > 3,
            f"{GUARDADA} sin señal y nunca vista: {g['calles']} tramos de calle, "
            f"{len(g['nombres'])} nombres {g['nombres'][:4]}")
        if capturas:
            capturas.mkdir(parents=True, exist_ok=True)
            pg.locator("#mapa").screenshot(path=str(capturas / "guardada.png"))
        o = pg.evaluate(CONTAR, PUEBLO[OTRA])
        ver(o["base"] > 0 and o["lugaresBase"], f"{OTRA} sin guardar: base ampliada con "
            f"{o['base']} rasgos y {o['lugaresBase'][:3]}")
        ver(o["calles"] == 0, f"{OTRA} sin guardar: {o['calles']} calles de detalle (debe ser 0)")
        if capturas:
            pg.locator("#mapa").screenshot(path=str(capturas / "no_guardada.png"))
        atr = pg.locator(".maplibregl-ctrl-attrib")
        ver("OpenStreetMap" in atr.inner_text() and atr.is_visible(), "atribución de OpenStreetMap visible")
        if not control:
            pg.click("#sin-senal summary")
            if capturas:
                pg.locator("#sin-senal").screenshot(path=str(capturas / "panel.png"))
            pg.click("#zonas-guardadas button:has-text('Borrar')")
            pg.wait_for_function("() => !document.querySelector('#zonas-guardadas li')", timeout=5000)
            quedan = pg.evaluate("async () => (await (await caches.open('riesgomapas-zonas')).keys()).length")
            ver(quedan == 0, "borrar la zona la saca del aparato")
        ver(not afuera, f"{len(afuera)} peticiones a tile.openstreetmap.org")
        ver(not errores, f"sin errores de JavaScript {errores[:2]}")
        nav.close()
    return fallas


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--capturas", type=Path)
    ap.add_argument("--base")
    a = ap.parse_args()
    f = medir(a.control, a.capturas, a.base)
    if a.control:
        denuncia = any("nunca vista" in x for x in f)
        print("CONTROL", "OK: denuncia que faltan las calles" if denuncia else "FALLA: no lo ve")
        sys.exit(0 if denuncia else 1)
    print(f"{len(f)} fallas")
    sys.exit(1 if f else 0)
