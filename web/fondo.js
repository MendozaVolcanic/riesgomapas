/* Fondo de mapa propio, y zonas que cada persona guarda para verlas sin señal.
 *
 * Por qué no OpenStreetMap directo: sus teselas prohíben la descarga anticipada
 * y el uso sin conexión, que es para lo que existe este sitio. El dato es el
 * mismo (OpenStreetMap), servido desde acá en dos archivos PMTiles que genera
 * scripts/27_fondo_mapa.py:
 *
 *   base     toda la región a grandes rasgos. La guarda sola el service worker.
 *   detalle  calles y nombres. Con señal se piden sólo los tramos que se miran;
 *            sin señal existe donde la persona guardó una zona.
 *
 * Una zona guardada es un trozo de `detalle`: sus teselas en un solo bloque y un
 * índice que dice dónde está cada una. Vive en la Cache API, en una caché sin
 * versión que sw.js no borra al publicar.
 */
'use strict';

const CACHE_ZONAS = 'riesgomapas-zonas';
const fondoDir = () => `data/${Region.id}/fondo/`;
// Las zonas guardadas antes de que hubiera regiones no la traen: eran de ésta.
const regionDeZona = (q) => q.region || 'araucania';
const FONDO = { indice: null, base: null, detalle: null, zonas: [] };

const fondoIndice = () => {
  FONDO.indice = FONDO.indice || fetch(`${fondoDir()}indice.json`).then((r) => {
    if (!r.ok) throw new Error(`fondo: HTTP ${r.status}`);
    return r.json();
  }).catch((e) => { FONDO.indice = null; throw e; });
  return FONDO.indice;
};

/** Trozo [ini, ini+largo) de un archivo. Si el servidor no entiende Range y
 *  manda el archivo entero, se corta acá: pasa en servidores locales. */
function fuentePorRango(url) {
  let entero = null;
  return {
    getKey: () => url,
    async getBytes(ini, largo, signal) {
      if (entero) return { data: (await entero).slice(ini, ini + largo) };
      const r = await fetch(url, { signal, headers: { Range: `bytes=${ini}-${ini + largo - 1}` } });
      if (r.status === 206) return { data: await r.arrayBuffer() };
      if (r.status !== 200) throw new Error(`fondo: HTTP ${r.status}`);
      entero = entero || r.arrayBuffer().catch((e) => { entero = null; throw e; });
      return { data: (await entero).slice(ini, ini + largo) };
    },
  };
}

/** La base va entera en memoria (menos de 3 MB): así sin señal no depende de
 *  que nadie sepa responder rangos desde una caché. */
function abrirBase() {
  FONDO.base = FONDO.base || (async () => {
    const url = fondoDir() + (await fondoIndice()).base.archivo;
    const r = await fetch(url);
    if (!r.ok) throw new Error(`fondo: HTTP ${r.status}`);
    const b = await r.arrayBuffer();
    return new pmtiles.PMTiles({
      getKey: () => url,
      getBytes: async (ini, largo) => ({ data: b.slice(ini, ini + largo) }),
    });
  })().catch((e) => { FONDO.base = null; throw e; });
  return FONDO.base;
}

async function abrirDetalle() {
  const url = fondoDir() + (await fondoIndice()).detalle.archivo;
  FONDO.detalle = FONDO.detalle || new pmtiles.PMTiles(fuentePorRango(url));
  return FONDO.detalle;
}

/* ------------------------------------------------------ teselas al mapa */

async function teselaDeZonas(id, z, x, y, zonas) {
  for (const zona of zonas) {
    const e = zona.indice[id];
    if (!e) continue;
    const bruto = await zona.blob.slice(e[0], e[0] + e[1]).arrayBuffer();
    return (await abrirBase()).decompress(bruto, 2);   // 2 = gzip
  }
  return null;
}

async function teselaDetalle(z, x, y, signal) {
  const id = pmtiles.zxyToTileId(z, x, y);
  const archivo = (await fondoIndice()).detalle.archivo;
  const alDia = FONDO.zonas.filter((q) => regionDeZona(q) === Region.id && q.archivo === archivo);
  const guardada = await teselaDeZonas(id, z, x, y, alDia);
  if (guardada) return guardada;
  try {
    const t = await (await abrirDetalle()).getZxy(z, x, y, signal);
    return t ? t.data : null;
  } catch (e) {
    if (signal.aborted) throw e;
    // La biblioteca recuerda el fallo de la cabecera: sin esto, al volver la
    // señal el detalle seguiría vacío hasta recargar la página.
    FONDO.detalle = null;
    return teselaDeZonas(id, z, x, y, FONDO.zonas);   // una zona vieja sirve igual
  }
}

function registrarFondo() {
  maplibregl.addProtocol('fondo', async (p, ctrl) => {
    const [z, x, y] = p.url.slice('fondo://'.length).split('/').slice(1).map(Number);
    let data;
    if (p.url.startsWith('fondo://base/')) {
      const t = await (await abrirBase()).getZxy(z, x, y);
      data = t && t.data;
    } else {
      data = await teselaDetalle(z, x, y, ctrl.signal);
    }
    // Una tesela vacía deja ver la base ampliada que va debajo.
    return { data: data || new ArrayBuffer(0) };
  });
}

/** Vuelve a pedir el detalle: al recuperar la señal o al guardar una zona. */
function refrescarFondo(m) {
  const s = m && m.getSource('fondo-detalle');
  if (s) s.setTiles(['fondo://detalle/{z}/{x}/{y}']);
}

/* ---------------------------------------------------------------- estilo */

const PALETA = {
  claro: { fondo: '#d9e6ec', tierra: '#f4f2ec', agua: '#a9cfe0', rio: '#86bdd4', edificio: '#e2ddd2',
           via: '#ffffff', borde: '#cfc8ba', ppal: '#fbe3a6', bordePpal: '#d9b45c', tren: '#a8a39a',
           limite: '#9a8f9f', texto: '#33414a', textoRio: '#2b6f8c', halo: '#ffffff' },
  oscuro: { fondo: '#13252d', tierra: '#1d2a30', agua: '#17404f', rio: '#28657a', edificio: '#28363d',
            via: '#3d4d55', borde: '#131d22', ppal: '#6b6142', bordePpal: '#2c2919', tren: '#55626a',
            limite: '#75707f', texto: '#d5e0e5', textoRio: '#8cc7dd', halo: '#131d22' },
};

const ancho = (...p) => ['interpolate', ['exponential', 1.6], ['zoom'], ...p];

/** Capas de un origen. `s` es 'base' o 'detalle'; los dos dibujan lo mismo, uno
 *  sobre otro, y la tierra del detalle tapa la base donde hay detalle. */
function capasFondo(s, c) {
  const capa = (id, tipo, de, filtro, paint, extra = {}) => ({
    id: `fondo-${s}-${id}`, type: tipo, source: `fondo-${s}`, 'source-layer': de,
    ...(filtro ? { filter: filtro } : {}), paint, ...extra,
  });
  const linea = { layout: { 'line-cap': 'round', 'line-join': 'round' } };
  const clase = (...k) => ['match', ['get', 'kind'], k, true, false];
  const poli = ['==', ['geometry-type'], 'Polygon'];
  const lin = ['==', ['geometry-type'], 'LineString'];
  const anchoVia = ancho(12, 0.6, 14, 2, 16, 7, 19, 30);
  const anchoPpal = ancho(6, 0.6, 10, 1.6, 14, 4, 16, 11, 19, 40);
  const mas = (e) => e.map((v, i) => (i > 3 && i % 2 === 0 ? v + 1.4 : v));
  return [
    capa('tierra', 'fill', 'earth', poli, { 'fill-color': c.tierra }),
    capa('agua', 'fill', 'water', poli, { 'fill-color': c.agua }),
    capa('rios', 'line', 'water', lin,
      { 'line-color': c.rio, 'line-width': ancho(8, 0.5, 12, 1.2, 15, 3, 18, 8) }, linea),
    capa('edificios', 'fill', 'buildings', poli, { 'fill-color': c.edificio }),
    capa('limites', 'line', 'boundaries', null,
      { 'line-color': c.limite, 'line-width': 1, 'line-dasharray': [4, 3] }),
    capa('sendas', 'line', 'roads', clase('path', 'other'),
      { 'line-color': c.borde, 'line-width': ancho(13, 0.6, 16, 1.6, 19, 6), 'line-dasharray': [3, 2] }),
    capa('tren', 'line', 'roads', clase('rail'),
      { 'line-color': c.tren, 'line-width': ancho(8, 0.6, 16, 2.5), 'line-dasharray': [5, 2] }),
    capa('via-borde', 'line', 'roads', clase('minor_road'),
      { 'line-color': c.borde, 'line-width': mas(anchoVia) }, linea),
    capa('ppal-borde', 'line', 'roads', clase('major_road', 'highway'),
      { 'line-color': c.bordePpal, 'line-width': mas(anchoPpal) }, linea),
    capa('via', 'line', 'roads', clase('minor_road'),
      { 'line-color': c.via, 'line-width': anchoVia }, linea),
    capa('ppal', 'line', 'roads', clase('major_road', 'highway'),
      { 'line-color': c.ppal, 'line-width': anchoPpal }, linea),
  ];
}

function rotulosFondo(s, c) {
  const texto = (id, de, filtro, layout, color, extra = {}) => ({
    id: `fondo-${s}-${id}`, type: 'symbol', source: `fondo-${s}`, 'source-layer': de,
    filter: ['all', ['has', 'name'], ...filtro], ...extra,
    layout: { 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Regular'], ...layout },
    paint: { 'text-color': color, 'text-halo-color': c.halo, 'text-halo-width': 1.4 },
  });
  const enLinea = { 'symbol-placement': 'line', 'text-size': 12 };
  const ciudad = ['match', ['get', 'kind_detail'], ['city', 'town'], true, false];
  return [
    texto('n-rio', 'water', [['==', ['geometry-type'], 'LineString']], enLinea, c.textoRio),
    texto('n-lago', 'water', [['==', ['geometry-type'], 'Point']],
      { 'text-size': 12, 'text-max-width': 7 }, c.textoRio),
    texto('n-via', 'roads', [['match', ['get', 'kind'],
      ['minor_road', 'major_road', 'highway', 'path'], true, false]], enLinea, c.texto,
    // En la base sólo hay caminos principales: más cerca repetiría rótulos.
    s === 'base' ? { maxzoom: 12 } : {}),
    texto('n-lugar', 'places', [['match', ['get', 'kind'],
      ['locality', 'neighbourhood', 'macrohood'], true, false], ['!', ciudad]],
    { 'text-size': ancho(10, 11, 16, 14), 'text-max-width': 8 }, c.texto),
    texto('n-ciudad', 'places', [ciudad],
      { 'text-font': ['Noto Sans Medium'], 'text-size': ancho(7, 12, 14, 19), 'text-max-width': 8 },
      c.texto),
  ];
}

const FONDO_OSCURO = Boolean(window.matchMedia
  && matchMedia('(prefers-color-scheme: dark)').matches);
const ESTILO_FONDO = (() => {
  const c = PALETA[FONDO_OSCURO ? 'oscuro' : 'claro'];
  const origen = (s, minzoom, maxzoom) => ({
    type: 'vector', tiles: [`fondo://${s}/{z}/{x}/{y}`], minzoom, maxzoom,
    attribution: '<a href="https://www.openstreetmap.org/copyright" target="_blank" '
      + 'rel="noopener">© OpenStreetMap</a>',
  });
  return {
    // Con la ruta completa: el hilo que pide las letras no conoce la página.
    glyphs: `${new URL('vendor/fuentes/', location.href).href}{fontstack}/{range}.pbf`,
    sources: { 'fondo-base': origen('base', 0, 11), 'fondo-detalle': origen('detalle', 12, 14) },
    layers: [
      { id: 'fondo-lienzo', type: 'background', paint: { 'background-color': c.fondo } },
      ...capasFondo('base', c), ...capasFondo('detalle', c),
      ...rotulosFondo('base', c), ...rotulosFondo('detalle', c),
    ],
  };
})();

/* ------------------------------------------------------- qué teselas van */

const teselaX = (lon, z) => (lon + 180) / 360 * 2 ** z;
const teselaY = (lat, z) =>
  (1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * 2 ** z;

/** Teselas de una caja [oeste, sur, este, norte] en los zoom del detalle. */
function teselasDeCaja([o, s, e, n], zmin, zmax) {
  const out = [];
  for (let z = zmin; z <= zmax; z++) {
    for (let x = Math.floor(teselaX(o, z)); x <= Math.floor(teselaX(e, z)); x++) {
      for (let y = Math.floor(teselaY(n, z)); y <= Math.floor(teselaY(s, z)); y++) out.push([z, x, y]);
    }
  }
  return out;
}

/** Teselas que toca un polígono: las que cruza su borde más las de adentro. */
function teselasDePoligono(geom, zmin, zmax) {
  const polis = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
  const out = [];
  for (let z = zmin; z <= zmax; z++) {
    const hay = new Set();
    for (const anillos of polis) {
      const pts = anillos.map((a) => a.map(([lo, la]) => [teselaX(lo, z), teselaY(la, z)]));
      for (const a of pts) {
        for (let i = 1; i < a.length; i++) {
          const [x0, y0] = a[i - 1], [x1, y1] = a[i];
          const n = Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) * 8) || 1;
          for (let k = 0; k <= n; k++) {
            hay.add(`${Math.floor(x0 + (x1 - x0) * k / n)}/${Math.floor(y0 + (y1 - y0) * k / n)}`);
          }
        }
      }
      // Adentro: por fila, entre los cruces del centro de la fila con el borde.
      const ys = pts[0].map((p) => p[1]);
      for (let y = Math.floor(Math.min(...ys)); y <= Math.floor(Math.max(...ys)); y++) {
        const cruces = [];
        for (const a of pts) {
          for (let i = 1; i < a.length; i++) {
            const [x0, y0] = a[i - 1], [x1, y1] = a[i];
            if ((y0 > y + 0.5) !== (y1 > y + 0.5)) {
              cruces.push(x0 + (y + 0.5 - y0) / (y1 - y0) * (x1 - x0));
            }
          }
        }
        cruces.sort((p, q) => p - q);
        for (let i = 0; i + 1 < cruces.length; i += 2) {
          for (let x = Math.floor(cruces[i]); x <= Math.floor(cruces[i + 1]); x++) hay.add(`${x}/${y}`);
        }
      }
    }
    for (const k of hay) out.push([z, ...k.split('/').map(Number)]);
  }
  return out;
}

/* ------------------------------------------------------- guardar y borrar */

/** Qué bytes hay que bajar para esas teselas, sin bajarlas: de ahí sale el peso
 *  que se muestra ANTES de que la persona decida gastar sus datos. */
async function planearZona(teselas) {
  const d = await abrirDetalle();
  try {
    const cab = await d.getHeader();
    const entradas = [];
    for (const [z, x, y] of teselas) {
      const id = pmtiles.zxyToTileId(z, x, y);
      let ini = cab.rootDirectoryOffset, largo = cab.rootDirectoryLength;
      for (let nivel = 0; nivel < 4; nivel++) {
        const e = pmtiles.findTile(await d.cache.getDirectory(d.source, ini, largo, cab), id);
        if (!e) break;
        if (e.runLength > 0) {
          entradas.push({ id, ini: cab.tileDataOffset + e.offset, largo: e.length });
          break;
        }
        ini = cab.leafDirectoryOffset + e.offset;
        largo = e.length;
      }
    }
    entradas.sort((a, b) => a.ini - b.ini);
    // Se juntan las vecinas aunque sobren unos KB: cada petición cuesta más que eso.
    const tramos = [], indice = {};
    let bytes = 0;
    for (const e of entradas) {
      let t = tramos[tramos.length - 1];
      if (!t || e.ini > t.ini + t.largo + 4096 || t.largo > 262144) {
        t = { ini: e.ini, largo: 0, en: bytes };
        tramos.push(t);
      }
      const crece = Math.max(0, e.ini + e.largo - t.ini - t.largo);
      t.largo += crece;
      bytes += crece;
      indice[e.id] = [t.en + e.ini - t.ini, e.largo];
    }
    return { archivo: (await fondoIndice()).detalle.archivo, tramos, indice, bytes,
             teselas: entradas.length };
  } catch (e) { FONDO.detalle = null; throw e; }
}

/** Baja la zona y la guarda. El índice se escribe al final: si se corta la
 *  señal a la mitad no queda una zona que dice estar completa y no lo está. */
async function guardarZona({ id, nombre, caja }, plan, avance) {
  const d = await abrirDetalle();
  const partes = new Array(plan.tramos.length);
  let sigue = 0, listos = 0;
  const obrero = async () => {
    while (sigue < plan.tramos.length) {
      const i = sigue++, t = plan.tramos[i];
      const { data } = await d.source.getBytes(t.ini, t.largo);
      if (data.byteLength !== t.largo) throw new Error('descarga incompleta');
      partes[i] = data;
      listos += t.largo;
      avance(listos / plan.bytes);
    }
  };
  await Promise.all([obrero(), obrero(), obrero(), obrero()]);
  const c = await caches.open(CACHE_ZONAS);
  const meta = { id, nombre, caja, region: Region.id, archivo: plan.archivo, bytes: plan.bytes, indice: plan.indice,
                 fecha: new Date().toISOString().slice(0, 10) };
  await c.put(`zona/${id}.bin`, new Response(new Blob(partes)));
  await c.put(`zona/${id}.json`, new Response(JSON.stringify(meta)));
  // Le pide al navegador que no la borre solo cuando le falte espacio.
  try { await navigator.storage.persist(); } catch { /* no todos lo tienen */ }
  await leerZonas();
}

async function leerZonas() {
  const c = await caches.open(CACHE_ZONAS);
  const out = [];
  for (const k of await c.keys()) {
    if (!k.url.endsWith('.json')) continue;
    const bin = await c.match(k.url.replace(/json$/, 'bin'));
    const meta = await (await c.match(k)).json();
    const blob = bin && await bin.blob();
    if (blob && blob.size === meta.bytes) out.push({ ...meta, blob });
  }
  FONDO.zonas = out.sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'));
}

async function borrarZona(id) {
  const c = await caches.open(CACHE_ZONAS);
  await c.delete(`zona/${id}.json`);
  await c.delete(`zona/${id}.bin`);
  await leerZonas();
}

/* ----------------------------------------------------------------- panel */

const enMB = (b) => `${(b / 1e6).toLocaleString('es-CL',
  { minimumFractionDigits: 1, maximumFractionDigits: 1 })} MB`;

/** Enlaza el panel «Guardar el mapa para verlo sin señal». Recibe el estado de
 *  app.js en vez de leerlo, para que este archivo se pueda probar solo. */
async function iniciarZonas({ mapa, limites, localidades, region }) {
  const el = (id) => document.getElementById(id);
  const panel = el('sin-senal');
  if (!panel || !mapa || !limites || !('caches' in window)) return;
  const [selC, selL] = [el('zona-comuna'), el('zona-localidad')];
  const [peso, boton] = [el('zona-peso'), el('btn-zona-guardar')];
  let elegida = null, turno = 0, guardando = false;

  const opcion = (sel, valor, texto) => sel.add(new Option(texto, valor));
  limites.features.map((f) => f.properties.comuna).sort((a, b) => a.localeCompare(b, 'es'))
    .forEach((n) => opcion(selC, n, n));

  const elegir = async (zona, teselas) => {
    const mio = ++turno;
    elegida = null;
    boton.disabled = true;
    peso.textContent = 'Calculando cuánto pesa…';
    try {
      const plan = await planearZona(teselas);
      if (mio !== turno) return;
      if (!plan.teselas) { peso.textContent = `Esa zona queda fuera de ${region.nombre}.`; return; }
      elegida = { zona, plan };
      peso.textContent = `${zona.nombre}: ${enMB(plan.bytes)}.`;
      boton.disabled = guardando;
    } catch {
      if (mio === turno) peso.textContent = 'Para guardar una zona necesitas señal. Intenta más tarde.';
    }
  };

  const zooms = async () => { const i = (await fondoIndice()).detalle; return [i.zmin, i.zmax]; };
  const desdeSelectores = async () => {
    const n = selC.value;
    if (!n) { turno++; elegida = null; boton.disabled = true; peso.textContent = ''; return; }
    const z = await zooms().catch(() => [12, 14]);
    const loc = localidades.filter((l) => l.c === n)[selL.value];
    if (loc) {
      // Un margen de más o menos 1 km: el camino para salir también importa.
      const [o, s, e, t] = loc.b;
      const caja = [o - 0.012, s - 0.009, e + 0.012, t + 0.009];
      await elegir({ id: `l-${n}-${loc.n}`, nombre: `${loc.n} (${n})`, caja }, teselasDeCaja(caja, ...z));
      return;
    }
    const g = limites.features.find((f) => f.properties.comuna === n).geometry;
    const pts = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).flat(2);
    const [xs, ys] = [pts.map((p) => p[0]), pts.map((p) => p[1])];
    const caja = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    await elegir({ id: `c-${n}`, nombre: `Comuna de ${n}`, caja }, teselasDePoligono(g, ...z));
  };
  selC.addEventListener('change', () => {
    selL.length = 1;
    localidades.filter((l) => l.c === selC.value).forEach((l, i) => opcion(selL, i, l.n));
    selL.disabled = !selC.value;
    desdeSelectores();
  });
  selL.addEventListener('change', desdeSelectores);

  el('btn-zona-vista').addEventListener('click', async () => {
    const b = mapa.getBounds();
    const [o, s, e, n] = region.bbox;
    const caja = [Math.max(o, b.getWest()), Math.max(s, b.getSouth()),
                  Math.min(e, b.getEast()), Math.min(n, b.getNorth())];
    selC.value = '';
    selL.length = 1;
    selL.disabled = true;
    const c = [(caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2];
    const lugar = `${Math.abs(c[1]).toFixed(2)}° S, ${Math.abs(c[0]).toFixed(2)}° O`;
    await elegir({ id: `v-${caja.map((v) => v.toFixed(3)).join('_')}`,
                   nombre: `Vista del mapa (${lugar})`, caja },
    teselasDeCaja(caja, ...await zooms().catch(() => [12, 14])));
  });

  boton.addEventListener('click', async () => {
    if (!elegida || guardando) return;
    const { zona, plan } = elegida;
    guardando = true;
    boton.disabled = true;
    try {
      await guardarZona(zona, plan, (f) => {
        peso.textContent = `Guardando ${zona.nombre}: ${Math.round(f * 100)} %`;
      });
      peso.textContent = `${zona.nombre} quedó guardada. Ya puedes verla sin señal.`;
      elegida = null;
      refrescarFondo(mapa);
    } catch (e) {
      peso.textContent = e && e.name === 'QuotaExceededError'
        ? 'No queda espacio en este aparato. Borra una zona e intenta de nuevo.'
        : 'No se alcanzó a guardar: se cortó la señal. Intenta de nuevo.';
    } finally {
      guardando = false;
      boton.disabled = !elegida;
      pintar();
    }
  });

  const pintar = async () => {
    const lista = el('zonas-guardadas');
    const actual = await fondoIndice().then((i) => i.detalle.archivo).catch(() => null);
    lista.replaceChildren(...FONDO.zonas.map((q) => {
      const li = document.createElement('li');
      const t = document.createElement('span');
      // Las zonas de todas las regiones se listan juntas: quien cambia de región
      // tiene que ver que las otras siguen guardadas.
      const otra = regionDeZona(q) !== Region.id && REGIONES[regionDeZona(q)];
      t.textContent = `${q.nombre}${otra ? ` (${otra.nombre})` : ''}: ${enMB(q.bytes)}, guardada el ${q.fecha.split('-').reverse().join('-')}`
        + (!otra && actual && q.archivo !== actual ? '. Hay un mapa más nuevo: guárdala otra vez.' : '');
      const hacer = (texto, fn) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'secundario';
        b.textContent = texto;
        b.setAttribute('aria-label', `${texto} ${q.nombre}`);
        b.addEventListener('click', fn);
        return b;
      };
      const [o, s, e, n] = q.caja;
      li.append(t,
        hacer('Ver', () => (otra ? cambiarRegion(regionDeZona(q), { caja: q.caja })
          : mapa.fitBounds([[o, s], [e, n]], { padding: 20 }))),
        hacer('Borrar', async () => {
          await borrarZona(q.id);
          peso.textContent = `${q.nombre} se borró de este aparato.`;
          pintar();
        }));
      return li;
    }));
    el('zonas-titulo').hidden = !FONDO.zonas.length;
  };

  window.addEventListener('online', () => refrescarFondo(mapa));
  panel.hidden = false;
  await leerZonas().catch(() => { FONDO.zonas = []; });
  if (FONDO.zonas.length) refrescarFondo(mapa);
  pintar();
}
