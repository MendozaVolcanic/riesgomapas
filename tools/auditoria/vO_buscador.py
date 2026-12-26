"""Usa el buscador en un navegador real, como una persona, con señal y sin ella.

Las dos preguntas del instrumento:
 (1) Si el buscador fallara, ¿esto fallaría? Sí: sobre el visor anterior al
     24-dic-2026 (`git archive b29a25c web`) tiene que dar FALLA; esa salida es la
     línea base roja y está en docs/auditorias/2026-12-24-objetivos/.
 (2) Si el instrumento estuviera muerto, ¿se vería distinto? Sí: aborta con 2 si
     el visor no carga, y un control comprueba que una dirección exacta SÍ
     entrega veredicto (si nada lo entregara, «sin veredicto» no probaría nada).

Nominatim se intercepta con respuestas fijas, copiadas de las reales del 24-dic-2026.

Uso: python tools/auditoria/vO_buscador.py [--base URL] [--capturas CARPETA]
     Sin --base levanta web/ en un puerto libre.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]


def lugar(lon, lat, nombre, rango, tipo, caja):
    return [{"lon": str(lon), "lat": str(lat), "display_name": nombre, "place_rank": rango,
             "addresstype": tipo, "category": "place", "boundingbox": [str(x) for x in caja]}]


FIJAS = {
    "manuel montt 850, temuco": lugar(-72.5950, -38.7370, "850, Manuel Montt, Temuco", 30, "place",
                                      (-38.7371, -38.7369, -72.5951, -72.5949)),
    "balmaceda 500, temuco": lugar(-72.5870, -38.7330, "Avenida Balmaceda, Temuco", 26, "secondary",
                                   (-38.7335, -38.7325, -72.5880, -72.5860)),
    "pucón": lugar(-71.9545, -39.2723, "Pucón, Provincia de Cautín", 16, "town", (-39.31, -39.23, -72.0, -71.9)),
    "labranza": lugar(-72.7560, -38.7660, "Labranza, Temuco", 19, "village", (-38.78, -38.75, -72.78, -72.72)),
}


def servir():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(RAIZ / "web")))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}/"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--capturas")
    a = ap.parse_args()
    base = a.base or servir()
    fallas, pedidos = [], []

    def ver(ok, nombre, detalle=""):
        print(("OK    " if ok else "FALLA ") + nombre + (f": {detalle}" if detalle else ""))
        if not ok:
            fallas.append(nombre)

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 375, "height": 812}, locale="es-CL")
        errores = []

        def nominatim(r):
            q = parse_qs(urlparse(r.request.url).query)["q"][0]
            pedidos.append(q)
            r.fulfill(json=FIJAS.get(q.lower(), []), headers={"access-control-allow-origin": "*"})
        ctx.route("**/nominatim.openstreetmap.org/**", nominatim)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.goto(base.rstrip("/") + "/?region=araucania")
        try:
            pg.wait_for_function("() => estado.puntos && estado.sarIndice && estado.mapa", timeout=30000)
        except Exception:
            print("INSTRUMENTO MUERTO: el visor no cargó")
            return 2

        def limpiar():
            pg.evaluate("""() => { irAPestana('respuesta', false); cerrarSugerencias();
                estado.ultimo = null; document.querySelector('#estado').textContent = '';
                const r = document.querySelector('#respuesta'); r.innerHTML = ''; r.classList.add('oculto'); }""")

        def leer():
            return pg.evaluate("""() => ({ punto: !!estado.ultimo, nivel: estado.ultimo && estado.ultimo.res.nivel,
                estado: document.querySelector('#estado').textContent,
                resp: document.querySelector('#respuesta').innerText })""")

        def buscar(q):
            limpiar()
            pg.fill("#q", "")
            pg.type("#q", q, delay=25)
            pg.wait_for_timeout(600)
            pg.click("#btn-buscar")
            pg.wait_for_timeout(900)
            return leer()

        def foto(n):
            if a.capturas:
                Path(a.capturas).mkdir(parents=True, exist_ok=True)
                pg.screenshot(path=f"{a.capturas}/{n}.png")

        r = buscar("Manuel Montt 850, Temuco")
        ver(r["punto"], "control: una dirección exacta entrega veredicto", str(r["nivel"]))
        ver("número" not in r["estado"], "una dirección exacta no avisa que no se encontró", r["estado"])
        ver("Qué puedes hacer ahora" in r["resp"], "la respuesta dice qué hacer")
        ver("Temuco" in r["resp"].split("hacer ahora")[-1], "y nombra la municipalidad que corresponde")
        foto("direccion_exacta")
        ver(pg.evaluate("() => /https:/.test(textoFicha())"), "el texto que se comparte lleva el enlace al visor")

        for q in ("Pucón", "Labranza"):
            r = buscar(q)
            ver(not r["punto"] and len(r["resp"]) > 60, f"«{q}» responde sin inventar un veredicto", r["resp"][:70].replace("\n", " "))
        foto("localidad")
        r = buscar("Balmaceda 500, Temuco")
        ver(not r["punto"] and "número" in r["resp"], "un número que no existe pide marcar el lugar")
        ver(set(pedidos) <= {"Manuel Montt 850, Temuco", "Balmaceda 500, Temuco"} and len(pedidos) == 2,
            "a Nominatim sólo va la dirección que se pidió, una vez", json.dumps(pedidos, ensure_ascii=False))

        for q in ("Temuco", "Victoria"):
            limpiar()
            pg.fill("#q", q)
            pg.wait_for_timeout(300)
            pg.locator("#sugerencias li").first.dispatch_event("mousedown")
            pg.wait_for_timeout(700)
            ver(q in leer()["resp"], f"elegir la comuna {q} responde")

        limpiar()
        pg.evaluate("() => consultar(-72.5904, -38.7359, 'Plaza de Temuco')")
        t = pg.evaluate("() => { const c = comunaDe(estado.ultimo.res, -72.5904, -38.7359); return c && c.comuna; }")
        ver(t == "Temuco", "la Plaza de Temuco es de Temuco", str(t))
        limpiar()
        pg.evaluate("() => consultar(-72.35, -39.52, 'Lanco, Los Ríos')")
        ver(not leer()["punto"], "un punto de Los Ríos no recibe veredicto de La Araucanía")

        pg.wait_for_function("() => navigator.serviceWorker.controller", timeout=30000)
        pg.wait_for_timeout(2500)
        ctx.unroute("**/nominatim.openstreetmap.org/**")
        ctx.set_offline(True)
        pg.reload()
        pg.wait_for_function("() => estado.puntos && estado.sarIndice", timeout=20000)
        pg.wait_for_timeout(500)
        for q in ("Pucón", "Labranza", "Quepe"):
            r = buscar(q)
            ver(not r["punto"] and len(r["resp"]) > 60, f"sin señal, «{q}» se encuentra", (r["resp"] or r["estado"])[:70].replace("\n", " "))
        r = buscar("Calle Inventada 99")
        ver("señal" in r["estado"], "sin señal, una dirección dice qué sí funciona", r["estado"][:60])
        ver(not errores, "sin errores de JavaScript", "; ".join(errores)[:200])
        b.close()
    print(f"\n{len(fallas)} fallas")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
