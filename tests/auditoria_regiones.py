"""Varias regiones en un navegador real: elegir, cambiar, actualizar y quedarse sin señal.

Las dos preguntas del instrumento:
  1. Qué mide. Que la primera vez se pregunte la región y sólo se baje ésa; que Ñuble
     responda con sus datos y no ofrezca lo que no tiene; que un punto de la otra región
     ofrezca cambiar y la consulta no se pierda; y que quien ya usaba la versión publicada
     conserve su zona y sus datos al actualizar, sin señal. Que Biobío responda con sus
     datos (río y tsunami juntos, zonas dudosas, cuatro crecidas) y que las tres regiones
     sirvan sin señal en el mismo aparato.
  2. Cómo sabría que se equivoca. Con `--control` se rompe a propósito la herencia de la
     caché vieja y la lista de Ñuble en una copia del sitio, y las dos fallas tienen que
     aparecer.

«Sin señal» es apagar el servidor de verdad, no el modo sin conexión del navegador: ese
modo no corta los pedidos que hace el service worker.

La versión publicada sale de git (`--antes`, por omisión 2760390, la v42). La tercera
región parte de la v43 (eb7c844), la primera que tuvo selector.

Uso:
    python tests/auditoria_regiones.py
    python tests/auditoria_regiones.py --control
"""
from __future__ import annotations

import argparse
import functools
import http.server
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
PUNTO_NUBLE = [-71.99970483870966, -36.2297677419355]      # agua vista en junio de 2023
PUNTO_PLAN = [-72.69091, -36.48924]      # zona S8 del plan de Coelemu
PUNTO_DESBORDE = [-72.19592, -36.56291]    # sólo en el plano intercomunal: ni MINVU ni satélite
PUNTO_ANEGA = [-72.15831, -36.62895]       # lo mismo, en un área de anegamiento
PUNTO_TEMUCO = [-72.5904, -38.7359]
PUNTO_LARAQUETE = [-73.26375697553101, -37.2374625]        # zona de cauce y de tsunami a la vez
PUNTO_SAN_PEDRO = [-73.07836917629145, -36.9107395]        # zona ZH-12: agua, incendio y ladera
V43 = "eb7c844"


def descargas(region: str) -> int:
    """Dos por capa (KML y GeoJSON) y el GeoPackage con todas, según el índice que lee la página."""
    f = RAIZ / "web/descargas" / region / "indice.json"
    return 2 * len(json.loads(f.read_text(encoding="utf-8"))["capas"]) + 1


class Sitio:
    """Un sitio cuya carpeta se cambia (publicar) y que se apaga (cortar la señal)."""

    def __init__(self, carpeta: Path):
        self.carpeta, self.puerto, self.httpd, self.pedidos = carpeta, 0, None, []
        self.prender()
        self.base = f"http://127.0.0.1:{self.puerto}/"

    def prender(self):
        yo = self

        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                yo.pedidos.append(self.path)
                rango = re.fullmatch(r"bytes=(\d+)-(\d+)", self.headers.get("Range") or "")
                f = Path(self.translate_path(self.path))
                if not rango or not f.is_file():
                    return super().do_GET()
                ini, fin = int(rango[1]), min(int(rango[2]), f.stat().st_size - 1)
                with f.open("rb") as h:
                    h.seek(ini)
                    b = h.read(fin - ini + 1)
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {ini}-{fin}/{f.stat().st_size}")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

        class S(http.server.ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, *a):
                pass

        self.httpd = S(("127.0.0.1", self.puerto), functools.partial(H, directory=str(self.carpeta)))
        self.puerto = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def publicar(self, carpeta: Path):
        self.apagar()
        self.carpeta = carpeta
        self.prender()

    def apagar(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class Libreta:
    def __init__(self, nombre):
        self.nombre, self.lineas, self.malos = nombre, [], 0

    def ver(self, que, bien, detalle=""):
        self.malos += not bien
        self.lineas.append(f"  [{'OK' if bien else 'X'}] {self.nombre}: {que}" + (f" ({detalle})" if detalle else ""))


LISTO = "() => typeof estado !== 'undefined' && !!estado.puntos"
CACHES = "async () => { const o = {}; for (const n of await caches.keys()) o[n] = (await (await caches.open(n)).keys()).length; return o; }"


def texto(pg, sel):
    """Lo que se lee, con la letra chica del detalle abierta: está plegada, pero tiene que estar."""
    pg.evaluate("() => document.querySelectorAll('#detalle-ficha .letra-chica').forEach((d) => { d.open = true; })")
    return pg.locator(sel).inner_text()


def esperar(pg, js, arg=None, plazo=60):
    """Espera una condición asíncrona. `wait_for_function` no sirve para eso: toma la
    promesa como verdadera y sigue de largo, así que la señal se cortaba a media
    instalación. `evaluate` sí espera la respuesta."""
    fin = time.time() + plazo
    while time.time() < fin:
        if pg.evaluate(js, arg):
            return
        pg.wait_for_timeout(250)
    raise TimeoutError(f"no se cumplió en {plazo} s: {js[:80]}")


# La versión nueva ya se instaló y la anterior ya se borró.
NUEVA = re.search(r"VERSION = '([^']+)'", (RAIZ / "web/sw.js").read_text(encoding="utf-8")).group(1)
ACTIVA = """async () => { const n = await caches.keys(); const r = await navigator.serviceWorker.getRegistration();
    return n.includes('riesgomapas-v43-app') && !n.includes('riesgomapas-v42-app') && !r.installing && !r.waiting; }""".replace('riesgomapas-v43', NUEVA)


def region_guardada(pg, r):
    """Espera a que la caché de la región tenga todos sus archivos."""
    esperar(pg, """async (r) => { const n = 'riesgomapas-region-' + r;
        if (!(await caches.has(n))) return false; const c = await caches.open(n);
        for (const a of REGIONES[r].archivos) if (!(await c.match(`data/${r}/${a}`))) return false;
        return true; }""", r)


def primera_visita(nav, web, L):
    s = Sitio(web)
    ctx = nav.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True,
                          geolocation={"longitude": PUNTO_NUBLE[0], "latitude": PUNTO_NUBLE[1]},
                          permissions=["geolocation"])
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(s.base)
    pg.wait_for_selector("#elige-region:not([hidden])", timeout=10000)
    L.ver("la primera vez pregunta la región", not pg.locator("#mapa").is_visible())
    L.ver("sin elegir no baja datos de ninguna", not [p for p in s.pedidos if p.startswith("/data/")])
    ancho = pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    L.ver("la pregunta cabe en el celular", ancho <= 1, f"{ancho} px de sobra")

    # Escribir la comuna basta para saber la región.
    pg.fill("#q", "Chillán")
    pg.click("#btn-buscar")
    pg.wait_for_function(LISTO, timeout=20000)
    pg.wait_for_function("() => /Chillán/.test(document.querySelector('#respuesta').innerText)", timeout=10000)
    L.ver("escribir la comuna elige la región y responde", pg.evaluate("() => Region.id") == "nuble",
          texto(pg, "#respuesta h2")[:60].replace("\n", " "))
    pg.wait_for_function("() => estado.mapa && estado.mapa.getLayer('pc-circ')", timeout=40000)
    region_guardada(pg, "nuble")
    L.ver("no pidió ni guardó La Araucanía", not [p for p in s.pedidos if "/araucania/" in p]
          and "riesgomapas-region-araucania" not in pg.evaluate(CACHES))
    faltan = [p for p in s.pedidos if p.startswith("/data/nuble/")
              and not (web / p.split("?")[0].lstrip("/")).exists()]
    L.ver("no pide archivos que Ñuble no tiene", not faltan, ", ".join(faltan[:3]))

    # Lo que Ñuble no tiene no se ofrece, y lo que tiene, sí.
    pg.evaluate("() => { document.querySelector('.capas-plegable').open = true; }")
    vis = {c: pg.locator(f"#{c}").is_visible() for c in
           ("cap-areas", "cap-derivadas", "cap-propuestas", "cap-sar", "cap-gore", "cap-jrc", "cap-puntos",
            "cap-calles", "cap-camp", "cap-doc", "cap-dga", "cap-estudio")}
    L.ver("ofrece sólo las capas que hay", {c for c, v in vis.items() if v}
          == {"cap-areas", "cap-derivadas", "cap-propuestas", "cap-sar", "cap-jrc", "cap-puntos", "cap-calles", "cap-estudio"}, str(sorted(c for c, v in vis.items() if v)))
    # Donde el plano en papel rige, parte encendido: apagado, el mapa muestra menos riesgo del que hay.
    # Las calles que se anegan se encienden solas porque la respuesta de la comuna las nombra.
    L.ver("Ñuble parte con lo que rige y los registros", pg.evaluate(
        "() => CASILLAS_CAPAS.filter((c) => document.getElementById(c).checked).join()")
          == "cap-areas,cap-derivadas,cap-puntos,cap-calles")
    nota = texto(pg, "#nota-sar")
    L.ver("la leyenda separa las dos crecidas", "junio de 2023" in nota and "agosto de 2023" in nota
          and pg.locator("#nota-sar .tono").count() == 2)

    tonos = pg.evaluate("""() => ['fill', 'line'].map((x) => {
        const c = estado.mapa.getPaintProperty('sar-' + x, x + '-color');
        return new Set(crecidas().map((k) => c[c.indexOf(k.evento.nombre) + 1])).size; })""")
    L.ver("en el mapa cada crecida lleva su tono, en relleno y borde", tonos == [2, 2], str(tonos))

    pg.evaluate("(p) => consultar(p[0], p[1], 'Prueba')", PUNTO_NUBLE)
    L.ver("la huella de Ñuble dice su fecha", "26 de junio de 2023" in texto(pg, "#respuesta"))
    pg.evaluate("() => irAPestana('detalle', false)")
    d = texto(pg, "#detalle-ficha")
    L.ver("dice en cuál crecida pasó y no vio", "durante otra crecida" in d and "agosto de 2023" in d)
    L.ver("dice que el modelo no está comprobado acá", "no sabemos cuánto acierta" in d)
    L.ver("dice qué no encontramos en Ñuble", "no encontramos un modelo de inundación de toda la región" in d)

    pg.evaluate("(p) => consultar(p[0], p[1], 'Prueba')", PUNTO_PLAN)
    pg.evaluate("() => irAPestana('detalle', false)")
    d = texto(pg, "#detalle-ficha")
    L.ver("la zona del plan dice su año y su instrumento",
          "Año: 2010" in d and "Plan Regulador Comunal de Coelemu, Resolución 163" in d
          and "El año del plan regulador no está declarado" not in d)
    todo = texto(pg, "main")
    L.ver("no menciona Angol ni textos rotos", "Angol" not in todo
          and not re.search(r"undefined|\bnull\b|NaN", todo))
    # Un plan intercomunal: rige, no es «de tu comuna» y no llama inundación al anegamiento.
    for p, fenomeno in ((PUNTO_DESBORDE, "inundación"), (PUNTO_ANEGA, "anegamiento")):
        pg.evaluate("(p) => { consultar(p[0], p[1], 'Prueba'); irAPestana('detalle', false); }", p)
        r, d = texto(pg, "#respuesta"), texto(pg, "#detalle-ficha")
        t = pg.evaluate("() => textoFicha(estado.ultimo)")
        L.ver(f"plano intercomunal, {fenomeno}: el titular lo nombra",
              f"plan regulador intercomunal marca este lugar como área de riesgo por {fenomeno}" in r, r[:90].replace("\n", " "))
        L.ver(f"plano intercomunal, {fenomeno}: la ficha da norma, error y método",
              not (faltan := [x for x in ("cartografía del plan intercomunal", "resolución 174 de 2023", "±24 m",
                                          "trazado derivado") if x not in d.lower()])
              and "documento comunal" not in d + r + t and "undefined" not in d + r + t, str(faltan))
        L.ver(f"plano intercomunal, {fenomeno}: el texto que se comparte también", "plan intercomunal" in t and "±24 m" in t)
    chicos = pg.evaluate("""() => [...document.querySelectorAll('button, select')].filter((b) => {
        const r = b.getBoundingClientRect(); return r.width && r.height < 43.5; }).map((b) => b.id || b.textContent.trim())""")
    L.ver("los botones se aciertan con el dedo", not chicos, str(chicos[:4]))

    # Documentos de Ñuble.
    pg.goto(s.base + "documentos.html")
    pg.wait_for_function("() => document.querySelectorAll('details.comuna').length > 0", timeout=10000)
    t = texto(pg, "main")
    L.ver("documentos lista las 21 comunas y dice que no se han abierto",
          pg.locator("details.comuna").count() == 21 and "todavía no los abrimos" in t and "0 láminas" not in t)
    pg.wait_for_selector("#descargas-lista a")
    enlaces = pg.eval_on_selector_all("#descargas-lista a", "xs => xs.map((a) => a.href)")
    L.ver("las descargas de Ñuble responden", len(enlaces) == descargas("nuble")
          and all(ctx.request.get(u).ok for u in enlaces), f"{len(enlaces)} enlaces")

    # Un punto de la otra región: ofrece cambiar y no se pierde la consulta.
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=20000)
    pg.evaluate("(p) => { consultar(p[0], p[1], 'Mi terreno'); }", PUNTO_TEMUCO)
    pg.wait_for_selector("#btn-otra-region", timeout=15000)
    L.ver("un punto de La Araucanía ofrece cambiar de región", "La Araucanía" in texto(pg, "#btn-otra-region"))
    L.ver("mirar la otra región no la deja guardada a medias",
          "riesgomapas-region-araucania" not in pg.evaluate(CACHES))
    pg.click("#btn-otra-region")
    pg.wait_for_function("() => typeof Region !== 'undefined' && typeof estado !== 'undefined' && Region.id === 'araucania' && estado.ultimo", timeout=30000)
    L.ver("al cambiar responde lo que se había preguntado", "Mi terreno" in texto(pg, "#respuesta"))
    L.ver("el punto no viaja en la dirección", "38.7" not in pg.url and not [p for p in s.pedidos if "38.7" in p], pg.url)

    # El selector, y el enlace compartido que no cambia lo elegido.
    region_guardada(pg, "araucania")
    pg.select_option("#region", "nuble")
    pg.wait_for_function("() => typeof Region !== 'undefined' && typeof estado !== 'undefined' && Region.id === 'nuble' && !!estado.puntos", timeout=30000)
    L.ver("el selector cambia de región", True)
    pg2 = ctx.new_page()
    pg2.goto(s.base + "?region=araucania")
    pg2.wait_for_function(LISTO, timeout=20000)
    L.ver("un enlace abre su región sin cambiar la elegida", pg2.evaluate(
        "() => [Region.id, localStorage.getItem('riesgomapas.region')].join()") == "araucania,nuble")
    pg2.close()

    # Sin señal, las dos.
    s.apagar()
    for r, p, busca in (("nuble", PUNTO_NUBLE, "26 de junio de 2023"), ("araucania", PUNTO_TEMUCO, "Prueba")):
        pg.goto(s.base + f"?region={r}")
        pg.wait_for_function(LISTO, timeout=20000)
        pg.evaluate("(p) => consultar(p[0], p[1], 'Prueba')", p)
        L.ver(f"sin señal responde en {r}", pg.evaluate("() => Region.id") == r and busca in texto(pg, "#respuesta"))
        pg.wait_for_function("() => estado.mapa && estado.mapa.getLayer('pc-circ')", timeout=40000)
    L.ver("sin errores de JavaScript", not errores, "; ".join(errores[:2]))
    ctx.close()

    # La ubicación también basta, sin preguntar.
    s.prender()
    ctx = nav.new_context(geolocation={"longitude": PUNTO_NUBLE[0], "latitude": PUNTO_NUBLE[1]},
                          permissions=["geolocation"])
    pg = ctx.new_page()
    pg.goto(s.base)
    pg.wait_for_selector("#elige-region:not([hidden])", timeout=10000)
    pg.click("#btn-ubicacion")
    pg.wait_for_function("() => typeof estado !== 'undefined' && estado.ultimo", timeout=30000)
    L.ver("con la ubicación se deduce la región", pg.evaluate("() => Region.id") == "nuble")
    ctx.close()
    s.apagar()


def tercera_region(nav, v43, web, L):
    """Quien usa Ñuble en la v43 actualiza, agrega Biobío y La Araucanía, y se corta la señal."""
    s = Sitio(v43)
    ctx = nav.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(s.base)
    pg.wait_for_selector("#elige-region:not([hidden])", timeout=10000)
    pg.fill("#q", "Chillán")
    pg.click("#btn-buscar")
    pg.wait_for_function(LISTO, timeout=30000)
    pg.evaluate("() => navigator.serviceWorker.ready.then(() => 1)")
    region_guardada(pg, "nuble")
    L.ver("parte en la v43, en Ñuble", "riesgomapas-v43-app" in pg.evaluate(CACHES))

    s.publicar(web)
    s.pedidos.clear()
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=30000)
    esperar(pg, ACTIVA)
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=30000)
    region_guardada(pg, "nuble")
    L.ver("al actualizar sigue en Ñuble y no baja Biobío", pg.evaluate("() => Region.id") == "nuble"
          and not [p for p in s.pedidos if "/data/biobio/" in p])
    opciones = pg.eval_on_selector_all("#region option", "xs => xs.map((o) => o.value)")
    L.ver("el selector ofrece las tres", opciones == ["araucania", "nuble", "biobio"], str(opciones))

    s.pedidos.clear()
    pg.select_option("#region", "biobio")
    pg.wait_for_function("() => typeof Region !== 'undefined' && typeof estado !== 'undefined' && Region.id === 'biobio' && !!estado.puntos", timeout=30000)
    pg.wait_for_function("() => estado.mapa && estado.mapa.getLayer('pc-circ')", timeout=40000)
    region_guardada(pg, "biobio")
    faltan = [p for p in s.pedidos if p.startswith("/data/biobio/")
              and not (web / p.split("?")[0].lstrip("/")).exists()]
    L.ver("no pide archivos que Biobío no tiene", not faltan, ", ".join(faltan[:3]))
    pg.evaluate("() => { document.querySelector('.capas-plegable').open = true; }")
    n = pg.evaluate("() => crecidas().length")
    L.ver("la leyenda separa cada crecida con un tono distinto", n == pg.locator("#nota-sar .tono").count()
          and pg.evaluate("() => new Set([...document.querySelectorAll('#nota-sar .tono')].map((x) => x.style.background)).size") == n,
          f"{n} crecidas")

    pg.evaluate("(p) => consultar(p[0], p[1], 'Laraquete')", PUNTO_LARAQUETE)
    t = texto(pg, "#respuesta")
    L.ver("un punto de río y de tsunami nombra los dos", pg.evaluate("(p) => evaluar(p[0], p[1]).sar.length > 0", PUNTO_LARAQUETE)
          or ("cauce" in t and "desde el mar" in t), t[:90].replace("\n", " "))
    pg.evaluate("() => irAPestana('detalle', false)")
    d = texto(pg, "#detalle-ficha")
    L.ver("el tsunami no se presenta como río ni sólo como marejada", "tsunami o marejada" in d.lower())
    pg.evaluate("(p) => { consultar(p[0], p[1], 'San Pedro'); irAPestana('detalle', false); }", PUNTO_SAN_PEDRO)
    d = texto(pg, "#detalle-ficha")
    L.ver("dice qué más nombra la zona y qué quedó dudoso", "incendio forestal y remoción en masa" in d
          and "sin decir de qué amenaza" in d)
    L.ver("dice qué no encontramos en Biobío", "En Biobío no encontramos un modelo" in d)
    todo = texto(pg, "main")
    L.ver("no menciona Angol ni textos rotos", "Angol" not in todo and not re.search(r"undefined|\bnull\b|NaN", todo))
    ancho = pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    L.ver("la ficha cabe en el celular", ancho <= 1, f"{ancho} px de sobra")

    pg.goto(s.base + "documentos.html")
    pg.wait_for_function("() => document.querySelectorAll('details.comuna').length > 0", timeout=10000)
    L.ver("documentos lista las 33 comunas", pg.locator("details.comuna").count() == 33)
    pg.wait_for_selector("#descargas-lista a")
    enlaces = pg.eval_on_selector_all("#descargas-lista a", "xs => xs.map((a) => a.href)")
    L.ver("las descargas de Biobío responden", len(enlaces) == descargas("biobio")
          and all(ctx.request.get(u).ok for u in enlaces), f"{len(enlaces)} enlaces")

    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=20000)
    pg.select_option("#region", "araucania")
    pg.wait_for_function("() => typeof Region !== 'undefined' && typeof estado !== 'undefined' && Region.id === 'araucania' && !!estado.puntos", timeout=30000)
    region_guardada(pg, "araucania")
    s.apagar()
    for r, p in (("biobio", PUNTO_LARAQUETE), ("nuble", PUNTO_NUBLE), ("araucania", PUNTO_TEMUCO)):
        pg.goto(s.base + f"?region={r}")
        pg.wait_for_function(LISTO, timeout=20000)
        pg.evaluate("(p) => consultar(p[0], p[1], 'Prueba')", p)
        pg.wait_for_function("() => estado.mapa && estado.mapa.getLayer('pc-circ')", timeout=40000)
        L.ver(f"sin señal responde en {r}", pg.evaluate("() => Region.id") == r and "Prueba" in texto(pg, "#respuesta"))
    L.ver("sin errores de JavaScript", not errores, "; ".join(errores[:2]))
    ctx.close()


def actualizar(nav, antes, web, L):
    """La que no puede faltar: quien ya lo usaba actualiza, se corta la señal y consulta."""
    s = Sitio(antes)
    ctx = nav.new_context()
    pg = ctx.new_page()
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=30000)
    pg.evaluate("() => navigator.serviceWorker.ready.then(() => 1)")
    pg.wait_for_function("() => !document.querySelector('#sin-senal').hidden", timeout=40000)
    pg.evaluate("() => { document.querySelector('#sin-senal').open = true; }")
    pg.select_option("#zona-comuna", "Toltén")
    pg.wait_for_function("() => !document.querySelector('#btn-zona-guardar').disabled", timeout=30000)
    pg.click("#btn-zona-guardar")
    pg.wait_for_function("() => /quedó guardada/.test(document.querySelector('#zona-peso').textContent)", timeout=60000)
    v = [n for n in pg.evaluate(CACHES) if n.endswith("-app")]
    L.ver("parte en la versión publicada, con una zona guardada", v == ["riesgomapas-v42-app"], str(v))

    # Se publica la nueva y la persona vuelve a entrar.
    s.publicar(web)
    s.pedidos.clear()
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=30000)
    L.ver("a quien ya lo usaba no se le pregunta: sigue en La Araucanía",
          pg.evaluate("() => Region.id") == "araucania" and not pg.locator("#elige-region").is_visible())
    esperar(pg, ACTIVA)
    region_guardada(pg, "araucania")
    L.ver("no baja la región que no usa", not [p for p in s.pedidos if "/nuble/" in p])

    # Contra la versión nueva con señal, no contra la v42: una versión puede cambiar la respuesta.
    con = pg.evaluate("(p) => { consultar(p[0], p[1], 'Prueba'); return estado.ultimo.res.titulo; }", PUNTO_TEMUCO)
    s.apagar()
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=30000)
    r = pg.evaluate("(p) => { consultar(p[0], p[1], 'Prueba'); return estado.ultimo.res.titulo; }", PUNTO_TEMUCO)
    L.ver("sin señal responde lo mismo que con señal", r == con, f"{r} / {con}")
    pg.wait_for_function("() => FONDO.zonas.length === 1 && estado.mapa.getLayer('pc-circ')", timeout=40000)
    L.ver("la zona guardada sigue y se puede dibujar", pg.evaluate("""async () => {
        const z = FONDO.zonas[0]; const id = Number(Object.keys(z.indice)[0]);
        const [a, b, c] = pmtiles.tileIdToZxy(id);
        const t = await teselaDetalle(a, b, c, new AbortController().signal);
        return regionDeZona(z) === 'araucania' && t && t.byteLength > 0; }"""))
    L.ver("las capas de La Araucanía siguen todas", pg.evaluate(
        "() => !!(estado.gore && estado.laminas && estado.planos.length && estado.propuestas && estado.documentadas && estado.pesos)"))
    pg.goto(s.base + "que-hacer.html")
    L.ver("la guía abre sin señal", "ahora qué hago" in texto(pg, "h1"))
    ctx.close()


def actualizar_con_mala_senal(nav, antes, web, copia, L):
    """Se publica, pero los datos no alcanzan a bajar: tienen que quedar los de antes."""
    s = Sitio(antes)
    ctx = nav.new_context()
    pg = ctx.new_page()
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=30000)
    pg.evaluate("() => navigator.serviceWorker.ready.then(() => 1)")
    pg.wait_for_timeout(500)
    # El mismo sitio nuevo, sin sus datos: cada pedido de datos falla.
    s.publicar(copia)
    pg.evaluate("() => navigator.serviceWorker.getRegistration().then((r) => r.update()).then(() => 1)")
    esperar(pg, ACTIVA)
    s.apagar()
    pg.goto(s.base)
    try:
        pg.wait_for_function(LISTO, timeout=45000)
        falta = pg.evaluate("""() => [Region.id === 'araucania' ? '' : 'region', ...['gore', 'limites', 'sar']
            .filter((k) => !estado[k])].filter(Boolean).join()""")
    except Exception as e:
        falta = " ".join(str(e).split())[:160] + " | " + pg.evaluate(
            "() => document.title + ' | ' + document.body.innerText.slice(0, 160)")
    L.ver("si los datos nuevos no llegan, quedan los de antes", not falta, falta)
    ctx.close()


def actualizar_cortado(nav, antes, web, L):
    """La señal se corta a media instalación: tiene que seguir la versión anterior, entera."""
    s = Sitio(antes)
    ctx = nav.new_context()
    pg = ctx.new_page()
    pg.goto(s.base)
    pg.wait_for_function(LISTO, timeout=30000)
    pg.evaluate("() => navigator.serviceWorker.ready.then(() => 1)")
    incompleto = Path(tempfile.mkdtemp())
    shutil.copytree(web, incompleto, ignore=shutil.ignore_patterns("data", "descargas"), dirs_exist_ok=True)
    (incompleto / "app.js").unlink()
    s.publicar(incompleto)
    s.pedidos.clear()
    pg.evaluate("() => navigator.serviceWorker.getRegistration().then((r) => r.update()).then(() => 1, () => 1)")
    esperar(pg, "() => navigator.serviceWorker.getRegistration().then((r) => !r.installing && !r.waiting)")
    pedido = "/app.js" in " ".join(s.pedidos)
    s.apagar()
    pg.goto(s.base)
    # La v42 avisa que está lista antes de cargar sus otras capas: se espera la regional.
    pg.wait_for_function("() => typeof estado !== 'undefined' && !!estado.puntos && !!estado.gore", timeout=60000)
    n = pg.evaluate("(p) => { consultar(p[0], p[1], 'Prueba'); return !!estado.ultimo; }", PUNTO_TEMUCO)
    v42 = "riesgomapas-v42-app" in pg.evaluate(CACHES)
    L.ver("si la instalación se corta, sigue la versión anterior completa", pedido and n and v42,
          f"pidió app.js: {pedido}, responde: {n}, conserva la v42: {v42}")
    ctx.close()
    shutil.rmtree(incompleto, ignore_errors=True)


def correr(caso, *args):
    """Cada caso con su propio navegador: van a la vez y no comparten caché."""
    L = Libreta(caso.__name__)
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        try:
            caso(nav, *args, L)
        except Exception as e:
            L.ver("el caso terminó", False, " ".join(str(e).split())[:300])
        nav.close()
    return L


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--antes", default="2760390", help="commit de la versión que tienen los usuarios")
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--caso", help="correr sólo el caso con este nombre")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for commit, donde in ((a.antes, "antes"), (V43, "v43")):
            crudo = subprocess.run(["git", "-C", str(RAIZ), "archive", commit, "web"], check=True, capture_output=True).stdout
            tarfile.open(fileobj=io.BytesIO(crudo)).extractall(d / donde, filter="data")
        web = RAIZ / "web"
        sin_datos = d / "sin_datos"
        shutil.copytree(web, sin_datos, ignore=shutil.ignore_patterns("data", "descargas"))
        casos = [(primera_visita, web), (tercera_region, d / "v43" / "web", web), (actualizar, d / "antes" / "web", web),
                 (actualizar_con_mala_senal, d / "antes" / "web", web, sin_datos),
                 (actualizar_cortado, d / "antes" / "web", web)]
        if a.control:
            sw = sin_datos / "sw.js"
            t = sw.read_text(encoding="utf-8")
            roto = t.replace("if (viejas.length) await heredar(viejas);", "")
            assert roto != t
            sw.write_text(roto, encoding="utf-8")
            mala = d / "mala"
            shutil.copytree(web, mala, ignore=shutil.ignore_patterns("descargas"))
            (mala / "data/nuble/sar/huella-observada.geojson").unlink()
            casos = [(primera_visita, mala), casos[3]]
        if a.caso:
            casos = [c for c in casos if c[0].__name__ == a.caso]
        with ThreadPoolExecutor(len(casos)) as ex:
            libretas = list(ex.map(lambda c: correr(*c), casos))
    for L in libretas:
        print("\n".join(L.lineas))
    n, malos = sum(len(L.lineas) for L in libretas), sum(L.malos for L in libretas)
    print(f"\n{n - malos} comprobaciones OK, {malos} hallazgos")
    if a.control:
        ok = all(L.malos for L in libretas)
        print("CONTROL:", "denuncia las dos fallas" if ok else "NO DENUNCIA: el instrumento no sirve")
        return 0 if ok else 1
    return 1 if malos else 0


if __name__ == "__main__":
    sys.exit(main())
