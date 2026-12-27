"""Toda capa del visor: nombre en palabras, qué representa, leyenda y respuesta al tocarla.

Nació porque más de 300 comprobaciones pasaban en verde y nadie había visto que los planos
puestos sobre el mapa no tenían leyenda: miraban que las cosas cargaran.

Las dos preguntas del instrumento:
  1. Qué mide. Las capas salen del mapa, no de una lista escrita acá: una capa nueva entra
     sola a la revisión. A cada una le exige:
       control   que una casilla visible la encienda (si no, nadie sabe que existe);
       apagar    que encendida y apagada en seguida no quede a la vista;
       nombre    dos palabras o más, sin guiones bajos, extensiones ni códigos;
       qué es    una explicación de ocho palabras o más junto a la casilla;
       leyenda   que cada color de relleno o de punto que pinta el mapa tenga una muestra
                 parecida al lado de la casilla o en su nota. Una imagen (raster) no trae
                 colores que leer: se le exige un elemento con `data-leyenda="<casilla>"`;
       toque     que tocarla con la capa sola conteste algo legible.
     Avisa, sin reprobar: siglas en el nombre, respuestas que no nombran la capa tocada y
     colores casi iguales entre capas distintas.
  2. Cómo sabría que se equivoca. `--control` fabrica seis defectos, uno por exigencia, en
     capas que sin tocar pasan esa exigencia, y pide que cada uno sea denunciado. Si una capa
     no se logra dibujar para tocarla queda SIN DATO, que no es ni OK ni FALLA.

Lo que NO mide, y sólo lo sabe una persona: si la explicación se entiende, si la leyenda se
mira, si el color sugiere peligro o seguridad donde no corresponde, si la capa sirve para
decidir. Para eso está el guion de cinco tareas en docs/auditorias/2026-12-26-puntos-ciegos/.

    python tools/auditoria/pC_capas_se_entienden.py [--region nuble] [--control]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import threading
import unicodedata

from playwright.sync_api import sync_playwright

from pC_recorrido_capturas import DONDE, RAIZ, servir

REGIONES = ("araucania", "nuble", "biobio")
CERCA_LEYENDA = 26     # ΔE76 máximo entre el color del mapa y su muestra
CERCA_CAPAS = 12       # bajo esto, dos capas distintas se ven casi iguales
VACIAS = {"para", "que", "del", "los", "las", "con", "por", "una", "area", "zona", "riesgo", "mapa", "anos"}
LISTO = "() => typeof estado !== 'undefined' && estado.mapa && estado.mapa.getLayer('pc-circ') && estado.mapa.isStyleLoaded()"

LEER = r"""async (solo) => {
  const m = estado.mapa, base = /^(fondo|sat$)/;
  const fuentes = m.getStyle().sources;
  // Una fuente sin elementos no se ve: la región no tiene esa capa y su casilla va escondida.
  const capas = m.getStyle().layers.filter((c) => !base.test(c.id) && !base.test(c.source || '')
    && fuentes[c.source]?.data?.features?.length !== 0);
  const visible = () => capas.filter((c) => m.getLayoutProperty(c.id, 'visibility') !== 'none').map((c) => c.id);
  const hex = (v) => [...JSON.stringify(v ?? '').matchAll(/#[0-9a-f]{6}\b/gi)].map((x) => x[0].toLowerCase());
  const chips = [...document.querySelectorAll('.capas input[type=checkbox]')].filter((i) => !i.closest('.chip')?.hidden && !i.closest('[hidden]'));
  // Hay casillas que esperan el reposo del mapa ('idle') para pintar: leer al tiro da vacío.
  const calma = () => new Promise((ok) => { m.once('idle', () => setTimeout(ok, 60)); m.triggerRepaint(); setTimeout(ok, 6000); });
  const poner = async (i, v) => { if (i.checked !== v) { i.click(); await calma(); } };
  await calma();
  for (const i of chips) await poner(i, false);
  const usadas = new Set();
  const controles = [];
  for (const i of chips) {
    if (solo && !solo.includes(i.id)) continue;
    const siempre = visible();
    await poner(i, true);
    const suyas = visible().filter((c) => !siempre.includes(c));
    await poner(i, false);
    // Dos toques seguidos, como quien se arrepiente: apagada tiene que quedar apagada.
    i.click(); i.click(); await calma();
    const quedan = suyas.filter((c) => visible().includes(c));
    quedan.forEach((c) => m.setLayoutProperty(c, 'visibility', 'none'));
    suyas.forEach((c) => usadas.add(c));
    const chip = i.closest('.chip'), copia = chip.cloneNode(true);
    copia.querySelectorAll('.sello, .muestra, input, [data-leyenda]').forEach((e) => e.remove());
    const suf = i.id.replace(/^cap-/, '');
    // La nota propia, o las del mismo grupo. Una nota escondida no explica nada.
    const notas = [...new Set([document.getElementById('nota-' + suf), ...(chip.closest('.grupo-capas')?.querySelectorAll('.capas-nota') || [])])]
      .filter((n) => n && !n.hidden);
    const pinta = {};
    for (const c of suyas) {
      const t = m.getLayer(c).type;
      const v = t === 'fill' ? m.getPaintProperty(c, 'fill-color') : t === 'circle' ? m.getPaintProperty(c, 'circle-color') : null;
      if (v) pinta[c] = hex(v);
    }
    const muestras = [];
    for (const e of [chip, ...notas].flatMap((n) => [...n.querySelectorAll('.muestra, .tono, [data-leyenda] *')])) {
      const s = getComputedStyle(e);
      for (const x of [s.backgroundColor, s.backgroundImage, s.borderTopColor]) muestras.push(...(x.match(/rgba?\([^)]+\)|color\(srgb[^)]+\)/g) || []));
    }
    controles.push({ id: i.id, nombre: copia.textContent.replace(/\s+/g, ' ').trim(), notas: notas.map((n) => n.textContent.replace(/\s+/g, ' ').trim()),
             capas: suyas, quedan, pinta, muestras, raster: suyas.some((c) => m.getLayer(c).type === 'raster') || suf === 'planos',
             leyenda: !!document.querySelector(`[data-leyenda="${i.id}"]`) });
  }
  return { controles, huerfanas: solo && solo.length ? [] : capas.map((c) => c.id).filter((c) => !usadas.has(c)) };
}"""

# Va a un elemento de la capa que la contenga en pantalla. Devuelve cuántos hay.
IR = """([capa, i]) => { const m = estado.mapa, s = m.getStyle().sources[m.getLayer(capa).source];
  const fs = (s.data?.features || []).slice();
  if (!fs.length) return 0;
  const f = fs[Math.floor(i * fs.length / 6)];
  const xs = f.geometry.coordinates.flat(9).filter((_, k) => k % 2 === 0), ys = f.geometry.coordinates.flat(9).filter((_, k) => k % 2 === 1);
  const c = f.geometry.type === 'Point' ? f.geometry.coordinates : null;
  if (c) m.jumpTo({ center: c, zoom: 15 });
  else m.fitBounds([[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]], { padding: 60, maxZoom: 15, duration: 0 });
  return fs.length; }"""
LIMPIAR = """() => { document.querySelectorAll('.maplibregl-popup').forEach((e) => e.remove());
  document.querySelector('#respuesta').textContent = ''; document.querySelector('#respuesta').classList.add('oculto');
  document.querySelector('#estado') && (document.querySelector('#estado').textContent = ''); }"""
OIR = """() => [...document.querySelectorAll('.maplibregl-popup-content')].map((e) => e.innerText).join(' ')
  + ' ' + (document.querySelector('#respuesta').classList.contains('oculto') ? '' : document.querySelector('#respuesta').innerText)"""

DEFECTOS = {
    "leyenda": ("cap-areas", "() => document.querySelector('#cap-areas').closest('.chip').querySelector('.muestra').remove()"),
    "nombre": ("cap-puntos", """() => { const c = document.querySelector('#cap-puntos').closest('.chip');
        [...c.childNodes].filter((n) => n.nodeType === 3).forEach((n) => n.remove()); c.append('d_puntos_criticos.kml'); }"""),
    "qué es": ("cap-sar", "() => document.querySelector('#nota-sar').remove()"),
    "toque": ("cap-sar", "() => { window.consultar = () => {}; window.globoDelPunto = () => true; }"),
    "apagar": ("cap-gore", """() => document.querySelector('#cap-gore').addEventListener('change', () =>
        estado.mapa.setLayoutProperty('gore-fill', 'visibility', 'visible'))"""),
    "control": ("intrusa", """() => { estado.mapa.addSource('intrusa', {type: 'geojson', data: {type: 'FeatureCollection', features: [
        {type: 'Feature', properties: {}, geometry: {type: 'Point', coordinates: [-72.6, -38.7]}}]}});
        estado.mapa.addLayer({id: 'intrusa', type: 'fill', source: 'intrusa', paint: {'fill-color': '#00ff00'}}); }"""),
}


def lab(rgb):
    r = [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (v / 255 for v in rgb)]
    xyz = [sum(a * b for a, b in zip(f, r)) for f in ((.4124, .3576, .1805), (.2126, .7152, .0722), (.0193, .1192, .9505))]
    f = [(t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116) for t in (a / b for a, b in zip(xyz, (.95047, 1, 1.08883)))]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def delta(a, b):
    return sum((x - y) ** 2 for x, y in zip(lab(a), lab(b))) ** .5


def de_hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def de_css(s):
    n = [float(x) for x in re.findall(r"-?\d*\.?\d+", s.replace("srgb", ""))]
    if len(n) > 3 and n[3] < .15:      # transparente: no es una muestra
        return None
    return tuple(v * 255 for v in n[:3]) if s.startswith("color(") else tuple(n[:3])


def llano(t):
    return unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()


def revisar(pg, sin_toque=False, solo=None):
    """Devuelve [(capa, exigencia, estado, detalle)]."""
    d, filas = pg.evaluate(LEER, solo), []
    for c in d["huerfanas"]:
        filas.append((c, "control", "FALLA", "está en el mapa y ninguna casilla visible la enciende"))
    for k in d["controles"]:
        i, nom = k["id"], k["nombre"]
        if not k["capas"]:
            filas.append((i, "control", "FALLA", "la casilla no enciende ninguna capa"))
            continue
        filas.append((i, "control", "OK", ", ".join(k["capas"])))
        filas.append((i, "apagar", "FALLA" if k["quedan"] else "OK", f"apagada, siguen a la vista: {', '.join(k['quedan'])}" if k["quedan"] else "se apaga"))
        malo = len(re.findall(r"[^\W\d_]{2,}", nom)) < 2 or re.search(r"_|\.\w{3,4}\b|\b[A-Z]+-?\d+\b", nom)
        filas.append((i, "nombre", "FALLA" if malo else "OK", f"«{nom}»"))
        if sig := re.findall(r"\b[A-ZÁÉÍÓÚÑ]{3,}\b", nom):
            filas.append((i, "nombre", "AVISO", f"sigla sin explicar en el nombre: {', '.join(sig)}"))
        larga = max((len(n.split()) for n in k["notas"]), default=0)
        filas.append((i, "qué es", "OK" if larga >= 8 else "FALLA", f"nota de {larga} palabras" if larga else "sin explicación junto a la casilla"))
        if k["raster"]:
            filas.append((i, "leyenda", "OK" if k["leyenda"] else "FALLA", "imagen con leyenda propia" if k["leyenda"] else "muestra una imagen y no hay leyenda de sus colores"))
        else:
            m = [c for c in map(de_css, k["muestras"]) if c]
            sin = sorted({h for hs in k["pinta"].values() for h in hs if not m or min(delta(de_hex(h), c) for c in m) > CERCA_LEYENDA})
            filas.append((i, "leyenda", "FALLA" if sin else "OK", f"colores sin muestra: {', '.join(sin)}" if sin else "todos los colores tienen muestra"))
        if not sin_toque:
            filas += tocar(pg, k)
    cs = [(k["id"], h) for k in d["controles"] for hs in k["pinta"].values() for h in set(hs)]
    for a in range(len(cs)):
        for b in range(a + 1, len(cs)):
            if cs[a][0] != cs[b][0] and (e := delta(de_hex(cs[a][1]), de_hex(cs[b][1]))) < CERCA_CAPAS:
                filas.append((cs[a][0], "color", "AVISO", f"{cs[a][1]} casi igual a {cs[b][1]} de {cs[b][0]} (ΔE {e:.0f})"))
    return filas


def tocar(pg, k):
    i, capa = k["id"], next((c for c in k["capas"] if c.endswith(("fill", "circ"))), k["capas"][0])
    pg.evaluate("() => document.querySelectorAll('.capas input[type=checkbox]').forEach((x) => { if (x.checked) x.click(); })")
    pg.evaluate("(i) => document.getElementById(i).click()", i)
    pg.locator("#mapa").scroll_into_view_if_needed()
    try:
        for n in range(6):
            if not pg.evaluate(IR, [capa, n]):
                break
            pg.evaluate("() => new Promise((ok) => { estado.mapa.once('render', ok); estado.mapa.triggerRepaint(); setTimeout(ok, 1500); })")
            pg.wait_for_timeout(350)
            if xy := pg.evaluate(DONDE, capa):
                pg.evaluate(LIMPIAR)
                antes = pg.evaluate("() => estado.mapa.getZoom()")
                pg.locator("#mapa").click(position={"x": xy[0], "y": xy[1]}, force=True)
                pg.wait_for_timeout(900)
                t = " ".join(pg.evaluate(OIR).split())
                if not t and k["raster"] and abs(pg.evaluate("() => estado.mapa.getZoom()") - antes) > .2:
                    return [(i, "toque", "AVISO", "tocarla acerca el mapa y no dice nada")]
                if len(t.split()) < 5 or re.search(r"\bundefined\b|\bnull\b|\bNaN\b", t):
                    return [(i, "toque", "FALLA", f"respuesta: «{t[:80]}»")]
                r = [(i, "toque", "OK", f"«{t[:90]}»")]
                claves = {w[:5] for w in re.findall(r"[a-z]{4,}", llano(k["nombre"]))} - {v[:5] for v in VACIAS}
                if not any(w in llano(t) for w in claves):
                    r.append((i, "toque", "AVISO", "la respuesta no nombra la capa que se tocó"))
                return r
        return [(i, "toque", "SIN DATO", "no se logró dibujar para tocarla")]
    finally:
        pg.evaluate("(i) => { const e = document.getElementById(i); if (e.checked) e.click(); }", i)


def abrir(nav, base, region):
    pg = nav.new_context(viewport={"width": 900, "height": 800}, service_workers="block").new_page()
    pg.goto(base + f"?region={region}")
    pg.wait_for_function(LISTO, timeout=60000)
    pg.evaluate("() => { document.querySelector('.capas-plegable').open = true; }")
    return pg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", choices=REGIONES)
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--defecto", choices=DEFECTOS, help="con --control, prueba sólo este")
    ap.add_argument("--plazo", type=int, default=600, help="segundos antes de cortar una corrida colgada")
    a = ap.parse_args()
    reloj = threading.Timer(a.plazo, lambda: (print(f"SIN DATO: colgado, cortado a los {a.plazo} s", flush=True), os._exit(3)))
    reloj.daemon = True
    reloj.start()
    base, malos = servir(RAIZ / "web"), 0
    with sync_playwright() as p:
        nav = p.chromium.launch()
        if a.control:
            r = a.region or "araucania"
            # Sólo las capas del control: revisar las nueve en cada defecto tomaba casi una hora.
            capas = sorted({c for c, _ in DEFECTOS.values() if c.startswith("cap-")})
            pg = abrir(nav, base, r)
            limpio = {(c, e): s for c, e, s, _ in revisar(pg, solo=capas) if s != "AVISO"}
            pg.context.close()
            print("sin defecto: " + "; ".join(f"{c} {e} {s}" for (c, e), s in limpio.items() if s != "OK"), flush=True)
            for exige, (capa, js) in DEFECTOS.items():
                if a.defecto and exige != a.defecto:
                    continue
                if limpio.get((capa, exige), "OK") != "OK":
                    print(f"[X] {exige}: {capa} ya fallaba sin tocarla, el control no prueba nada")
                    malos += 1
                    continue
                pg = abrir(nav, base, r)
                pg.evaluate(js)
                filas = revisar(pg, sin_toque=exige != "toque", solo=[capa] if capa.startswith("cap-") else None)
                visto = [t for c, e, s, t in filas if (c, e, s) == (capa, exige, "FALLA")]
                otros = [(c, e) for c, e, s, _ in filas if s == "FALLA" and limpio.get((c, e), "OK") == "OK" and (c, e) != (capa, exige)]
                malos += not visto
                print(f"[{'OK' if visto else 'X'}] {exige}: defecto en {capa} {'denunciado: ' + visto[0] if visto else 'NO DENUNCIADO'}"
                      + (f"; además marcó {otros}" if otros else ""), flush=True)
                pg.context.close()
        else:
            for r in [a.region] if a.region else REGIONES:
                filas = revisar(abrir(nav, base, r))
                print(f"\n== {r}: " + ", ".join(f"{s} {sum(f[2] == s for f in filas)}" for s in ("OK", "FALLA", "AVISO", "SIN DATO")))
                for c, e, s, t in filas:
                    print(f"  [{s}] {c} · {e}: {t}", flush=True)
                malos += sum(f[2] in ("FALLA", "SIN DATO") for f in filas)
        nav.close()
    sys.exit(bool(malos))


if __name__ == "__main__":
    main()
