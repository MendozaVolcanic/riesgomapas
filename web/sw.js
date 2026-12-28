/* Service worker: el sitio tiene que funcionar SIN SEÑAL.
 *
 * Es el requisito de diseño más importante del proyecto: durante una emergencia
 * por inundación se corta la energía y con ella la conexión. Un visor que
 * necesita internet justo en ese momento no sirve para nada.
 *
 * Estrategia:
 *   - El armazón (HTML, CSS, JS) se guarda en la instalación, en una caché con versión.
 *   - Los datos van en una caché por región, sin versión, y sólo de las regiones que
 *     la persona eligió. Al actualizar se vuelve a pedir cada archivo y se reemplaza
 *     sólo el que llegó bien.
 *   - Con señal se sirve lo fresco; sin señal, la última copia.
 *   - El fondo de calles es propio: la base regional va con los datos de la región, y
 *     el detalle lo guarda cada persona por zona (ver fondo.js).
 *   - Las imágenes satelitales se guardan a medida que se navegan.
 */
importScripts('regiones.js');

// Subir este número en cada publicación: al activarse, el service worker borra
// el armazón de las versiones anteriores.
const VERSION = 'riesgomapas-v52';
const CACHE_APP = `${VERSION}-app`;
// La caché de teselas NO lleva la versión en el nombre, a propósito: son imágenes
// que no cambian cuando cambia el sitio, y lo más caro de volver a bajar.
const CACHE_TILES = 'riesgomapas-tiles';
// Las zonas que la persona guardó (fondo.js). Tampoco lleva versión: borrarlas al
// publicar dejaría sin mapa a quien lo guardó para una emergencia.
const CACHE_ZONAS = 'riesgomapas-zonas';
const PREFIJO_REGION = 'riesgomapas-region-';
const cacheRegion = (id) => PREFIJO_REGION + id;

const ARMAZON = [
  './',
  'index.html',
  'documentos.html',
  'que-hacer.html',
  'style.css',
  'regiones.js',
  'region.js',
  'globos.js',
  'app.js',
  'fondo.js',
  'catalogo.js',
  'manifest.json',
  'vendor/maplibre-gl.js',
  'vendor/maplibre-gl.css',
  'vendor/pmtiles.js',
  'vendor/fuentes/Noto Sans Regular/0-255.pbf',
  'vendor/fuentes/Noto Sans Medium/0-255.pbf',
  // Sin dibujos adentro: una comilla tipográfica pedía un archivo que no existe y se perdían los rótulos.
  'vendor/fuentes/Noto Sans Regular/8192-8447.pbf',
  'vendor/fuentes/Noto Sans Medium/8192-8447.pbf',
];

const absoluta = (ruta) => new URL(ruta, self.registration.scope).href;

/** Pide un archivo y lo guarda sólo si llegó entero. Dice si quedó. */
async function bajar(c, ruta) {
  try {
    const r = await fetch(absoluta(ruta), { cache: 'no-cache' });
    if (!r.ok) return false;
    await c.put(absoluta(ruta), r);      // si se corta a la mitad, falla y no pisa
    return true;
  } catch { return false; }
}

/** De a seis: treinta pedidos a la vez ahogan una conexión lenta. */
async function deAPocos(lista, hacer) {
  const cola = [...lista];
  await Promise.all(Array.from({ length: 6 }, async () => {
    while (cola.length) await hacer(cola.shift());
  }));
}

/** Deja una región lista para usarse sin señal. Con `renovar` vuelve a pedir todo; si
 *  no, sólo lo que falta. Devuelve cuántos archivos no quedaron. */
async function guardarRegion(id, renovar) {
  const c = await caches.open(cacheRegion(id));
  const rutas = REGIONES[id].archivos.map((a) => `data/${id}/${a}`);
  const indice = `data/${id}/fondo/indice.json`;
  const falta = async (r) => !(await c.match(absoluta(r)));
  await deAPocos(rutas.filter((r) => r !== indice), async (r) => {
    if (renovar || await falta(r)) await bajar(c, r);
  });
  // El índice del fondo nombra el archivo del mapa. Va al final y sólo si ese archivo
  // está: al revés, el índice nuevo apuntaría a un mapa que no se alcanzó a bajar.
  const base = rutas.find((r) => r.includes('/fondo/base-'));
  if (!(await falta(base)) && (renovar || await falta(indice))) await bajar(c, indice);
  let faltan = 0;
  for (const r of rutas) if (await falta(r)) faltan += 1;
  if (!faltan) {
    for (const k of await c.keys()) {
      if (k.url.includes('/fondo/base-') && k.url !== absoluta(base)) await c.delete(k);
    }
  }
  return faltan;
}

/** Hasta la versión 42 los datos iban con el armazón y eran sólo de La Araucanía.
 *  Se copian a su caché propia ANTES de pedir nada, para que quien actualiza con mala
 *  señal no pierda lo que ya tenía. Las más viejas los guardaban sin la región. */
async function heredar(viejas) {
  const c = await caches.open(cacheRegion('araucania'));
  const raiz = absoluta('data/');
  // La más nueva primero: gana la primera copia que llega.
  for (const nombre of viejas) {
    const v = await caches.open(nombre);
    for (const k of await v.keys()) {
      if (!k.url.startsWith(raiz)) continue;
      const resto = k.url.slice(raiz.length).replace(/^araucania\//, '');
      const destino = `${raiz}araucania/${resto}`;
      if (!(await c.match(destino))) await c.put(destino, await v.match(k));
    }
  }
}

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    const c = await caches.open(CACHE_APP);
    // Si falta una pieza del armazón la instalación falla a propósito: sigue la versión
    // anterior, completa, y el navegador lo intenta de nuevo en la próxima visita.
    const llegaron = await Promise.all(ARMAZON.map((u) => bajar(c, u)));
    if (llegaron.includes(false)) throw new Error('armazón incompleto: sigue la versión anterior');
    const nombres = await caches.keys();
    const numero = (n) => Number((/^riesgomapas-v(\d+)-app$/.exec(n) || [])[1] || 0);
    const viejas = nombres.filter((n) => numero(n) && numero(n) <= 42)
      .sort((a, b) => numero(b) - numero(a));
    if (viejas.length) await heredar(viejas);
    for (const id of Object.keys(REGIONES)) {
      if (await caches.has(cacheRegion(id))) await guardarRegion(id, true);
    }
    self.skipWaiting();
  })());
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const nombres = await caches.keys();
    // Sólo las propias: este dominio aloja otros sitios, y sus cachés se ven desde acá.
    await Promise.all(nombres
      .filter((n) => n.startsWith('riesgomapas-') && !n.startsWith(`${VERSION}-`)
        && !n.startsWith(PREFIJO_REGION) && n !== CACHE_TILES && n !== CACHE_ZONAS)
      .map((n) => caches.delete(n)));
    // Las teselas de OpenStreetMap que guardaron las versiones anteriores ya no
    // las usa nadie y ocupan espacio en el celular.
    const c = await caches.open(CACHE_TILES);
    for (const r of await c.keys()) {
      if (new URL(r.url).hostname === 'tile.openstreetmap.org') await c.delete(r);
    }
    await self.clients.claim();
  })());
});

// La página avisa qué región eligió la persona (region.js) y acá se guarda.
self.addEventListener('message', (e) => {
  const { tipo, id } = e.data || {};
  if (tipo !== 'guardar-region' || !Object.prototype.hasOwnProperty.call(REGIONES, id)) return;
  e.waitUntil(guardarRegion(id, false).then((faltan) => {
    if (e.source) e.source.postMessage({ tipo: 'region-guardada', id, faltan });
  }));
});

/** De qué región es esta dirección, o null si no es un dato de región. */
function regionDeUrl(url) {
  const raiz = absoluta('data/');
  if (!url.href.startsWith(raiz)) return null;
  const id = url.href.slice(raiz.length).split('/')[0];
  return Object.prototype.hasOwnProperty.call(REGIONES, id) ? id : null;
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // Nunca cachear el geocodificador: una dirección buscada offline debe fallar
  // de forma visible, no devolver un resultado viejo de otra consulta.
  if (url.hostname.includes('nominatim')) return;

  // Los tramos del detalle van directo a la red. Una respuesta parcial (206) no
  // se puede guardar en caché, y lo que se guarda lo decide la persona por zona.
  if (req.headers.has('range')) return;

  // La satelital va a su propia caché. Quedaba fuera y caía en la rama de la app:
  // quien dejó elegida esa vista abría el visor durante un corte y recibía un
  // lienzo vacío.
  if (url.hostname.includes('arcgisonline.com')) {
    e.respondWith((async () => {
      const c = await caches.open(CACHE_TILES);
      const hit = await c.match(req);
      const red = fetch(req).then((r) => { if (r.ok) c.put(req, r.clone()); return r; })
                            .catch(() => hit);
      return hit || red;
    })());
    return;
  }

  e.respondWith((async () => {
    // Una región que la persona no eligió se lee de la red y no se guarda: mirar un
    // punto del borde no es elegirla, y guardarla a medias haría creer que está.
    const id = regionDeUrl(url);
    const c = !id ? await caches.open(CACHE_APP)
      : await caches.has(cacheRegion(id)) ? await caches.open(cacheRegion(id)) : null;
    // La página es la misma con o sin `?region=`.
    const clave = req.mode === 'navigate' ? url.origin + url.pathname : req;
    try {
      // `cache: 'no-cache'` fuerza a REVALIDAR contra el servidor en vez de
      // aceptar lo que tenga la caché HTTP del navegador. Sin esto, después de
      // publicar una corrección el usuario sigue viendo la versión anterior y no
      // hay forma de que se entere: nos pasó con una hoja de estilos que quedó
      // vieja y hacía parecer rotos controles que funcionaban.
      // No es caro: si el archivo no cambió, el servidor responde 304.
      const r = await fetch(req, { cache: 'no-cache' });
      if (r.ok && c) c.put(clave, r.clone()).catch(() => { /* cortada: queda la anterior */ });
      return r;
    } catch {
      const hit = c && await c.match(clave);
      if (hit) return hit;
      // Sin red y sin copia. El index.html sólo sirve como respaldo de una
      // NAVEGACIÓN; devolverlo para cualquier cosa hacía que un PNG de plano o
      // un GeoJSON volvieran con 200 OK y contenido HTML, y el visor los daba
      // por buenos: el botón llegaba a decir «Plano cargado sobre el mapa» sin
      // que hubiera plano ninguno. Un error visible es mejor que un éxito falso.
      if (req.mode === 'navigate') {
        const inicio = await c.match(absoluta('index.html'));
        if (inicio) return inicio;
      }
      return new Response('sin red y sin copia guardada de este archivo',
        { status: 504, statusText: 'sin red', headers: { 'Content-Type': 'text/plain' } });
    }
  })());
});
