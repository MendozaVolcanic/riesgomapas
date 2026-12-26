/* Qué región se está mirando, y cómo se cambia.
 *
 * Por qué se pregunta la primera vez: abrir en otra región confunde a quien busca
 * un terreno, y bajar las dos gasta los datos de quien tiene mala señal.
 *
 * El orden en que se decide:
 *   1. el enlace (`?region=nuble`), que vale para esta pestaña y no cambia la
 *      región que la persona ya había elegido;
 *   2. lo elegido en esta pestaña, y después lo elegido en este aparato;
 *   3. si ya usaba el visor antes de que hubiera regiones, La Araucanía;
 *   4. si nada de eso, se pregunta.
 *
 * Lo usan index.html y documentos.html. La lista de regiones está en regiones.js,
 * que escribe scripts/30_regiones.py.
 */
'use strict';

const LLAVE_REGION = 'riesgomapas.region';
const LLAVE_PENDIENTE = 'riesgomapas.pendiente';

const Region = {
  id: null,
  pendiente: null,      // la consulta que quedó a medias al cambiar de región
  elegida: null,        // promesa: se cumple cuando hay región
  _cumplir: null,
  _limites: {},
};
Region.elegida = new Promise((ok) => { Region._cumplir = ok; });

/* En modo privado estricto el almacenamiento lanza en vez de devolver vacío. */
const guardado = (donde, llave) => { try { return window[donde].getItem(llave); } catch { return null; } };
const guardar = (donde, llave, v) => { try { window[donde].setItem(llave, v); } catch { /* sin memoria */ } };

const existeRegion = (id) => Boolean(id) && Object.prototype.hasOwnProperty.call(REGIONES, id);

const sinTildes = (t) => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
  .toLowerCase().trim();

/** ¿Esta persona ya usaba el visor cuando sólo existía La Araucanía? Se mira más
 *  de una señal porque el service worker nuevo borra la caché vieja mientras esta
 *  página carga: con una sola, según quién gane, se le preguntaría o no. */
async function yaUsabaElVisor() {
  if (guardado('localStorage', 'riesgomapas.base')) return true;
  if (!('caches' in window)) return false;
  try {
    return (await caches.keys()).some((n) => n === 'riesgomapas-region-araucania'
      || Number((/^riesgomapas-v(\d+)-app$/.exec(n) || [])[1] || Infinity) <= 42);
  } catch { return false; }
}

function fijarRegion(id, recordar) {
  Region.id = id;
  guardar('sessionStorage', LLAVE_REGION, id);
  if (recordar || !guardado('localStorage', LLAVE_REGION)) guardar('localStorage', LLAVE_REGION, id);
  document.body.classList.remove('sin-region');
  const panel = document.getElementById('elige-region');
  if (panel) panel.hidden = true;
  const sel = document.getElementById('region');
  if (sel) sel.value = id;
  avisarAlServiceWorker();
  Region._cumplir(id);
}

/** Elige o cambia la región. Cambiarla recarga la página: es la forma segura de que
 *  no quede en pantalla ni en memoria ningún dato de la anterior. Lo que se estaba
 *  consultando viaja por sessionStorage y nunca en la dirección: ahí quedaría en
 *  los registros del servidor (REGLAS §7.5). */
function cambiarRegion(id, pendiente = null) {
  if (!existeRegion(id)) return;
  if (!Region.id) {
    Region.pendiente = pendiente;
    fijarRegion(id, true);
    return;
  }
  guardar('sessionStorage', LLAVE_REGION, id);
  guardar('localStorage', LLAVE_REGION, id);
  if (pendiente) guardar('sessionStorage', LLAVE_PENDIENTE, JSON.stringify(pendiente));
  // Sin `?region=`, que mandaría sobre lo que se acaba de elegir, y sin el
  // `#comuna` de la región anterior.
  location.assign(location.pathname);
}

/** La región dueña de un nombre de comuna, o null. */
function regionDeComuna(nombre) {
  const n = sinTildes(nombre);
  return Object.keys(REGIONES).find((id) => REGIONES[id].comunas.some((c) => sinTildes(c) === n)) || null;
}

function dentroDePoligono(lon, lat, g) {
  const en = (anillo) => {
    let d = false;
    for (let i = 0, j = anillo.length - 1; i < anillo.length; j = i++) {
      const [xi, yi] = anillo[i], [xj, yj] = anillo[j];
      if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) d = !d;
    }
    return d;
  };
  return (g.type === 'Polygon' ? [g.coordinates] : g.coordinates)
    .some((p) => en(p[0]) && !p.slice(1).some(en));
}

/** En qué región cae un punto. Los recuadros se traslapan, así que decide el límite
 *  comunal del INE. Todo ocurre en el aparato: se baja el límite, no se envía el
 *  punto. Devuelve null si no cae en ninguna, y undefined si no se pudo saber
 *  porque no hay señal: no es lo mismo, y quien llama lo dice distinto. */
async function regionDePunto(lon, lat, saltar = null) {
  let falto = false;
  for (const [id, r] of Object.entries(REGIONES)) {
    const [o, s, e, n] = r.bbox;
    if (id === saltar || !(lon >= o && lon <= e && lat >= s && lat <= n)) continue;
    try {
      if (!Region._limites[id]) {
        const resp = await fetch(`data/${id}/territorio/comunas.geojson`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        Region._limites[id] = await resp.json();
      }
      if (Region._limites[id].features.some((f) => dentroDePoligono(lon, lat, f.geometry))) return id;
    } catch { falto = true; }
  }
  return falto ? undefined : null;
}

/** Le dice al service worker qué región guardar para cuando no haya señal. Se repite
 *  cuando cambia de versión: el anterior no entendía este mensaje. */
function avisarAlServiceWorker() {
  if (!('serviceWorker' in navigator) || location.protocol === 'file:') return;
  const avisar = () => navigator.serviceWorker.ready
    .then((r) => r.active && r.active.postMessage({ tipo: 'guardar-region', id: Region.id }))
    .catch(() => { /* sin copia sin señal, el visor funciona igual */ });
  if (!avisarAlServiceWorker.enlazado) {
    avisarAlServiceWorker.enlazado = true;
    navigator.serviceWorker.addEventListener('controllerchange', avisar);
    navigator.serviceWorker.addEventListener('message', (e) => {
      const d = e.data || {};
      const el = document.getElementById('region-guardada');
      if (!el || d.tipo !== 'region-guardada' || d.id !== Region.id) return;
      el.textContent = d.faltan
        ? `Todavía faltan ${d.faltan} archivos de ${REGIONES[d.id].nombre} para verla sin señal. Se completan solos la próxima vez que abras el sitio con señal.`
        : `Los datos de ${REGIONES[d.id].nombre} ya están guardados en este aparato.`;
    });
  }
  avisar();
}

function registrarServiceWorker() {
  if (!('serviceWorker' in navigator) || location.protocol === 'file:') return;
  // `updateViaCache`: sin esto el navegador puede tomar regiones.js de su caché y
  // guardar la lista de archivos de la versión anterior.
  navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' })
    .catch(() => { /* sin copia sin señal, el visor funciona igual */ });
}

function pintarSelector() {
  const sel = document.getElementById('region');
  if (sel) {
    for (const [id, r] of Object.entries(REGIONES)) sel.add(new Option(r.nombre, id));
    sel.value = '';
    sel.addEventListener('change', () => { if (sel.value !== Region.id) cambiarRegion(sel.value); });
  }
  const botones = document.getElementById('elige-region-botones');
  if (botones) {
    botones.replaceChildren(...Object.entries(REGIONES).map(([id, r]) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = r.nombre;
      // Si ya había escrito una dirección, se busca apenas haya región.
      b.addEventListener('click', () => {
        const q = document.getElementById('q');
        cambiarRegion(id, q && q.value.trim() ? { texto: q.value.trim() } : null);
      });
      return b;
    }));
  }
}

(async function decidirRegion() {
  pintarSelector();
  try {
    Region.pendiente = JSON.parse(guardado('sessionStorage', LLAVE_PENDIENTE) || 'null');
    sessionStorage.removeItem(LLAVE_PENDIENTE);
  } catch { Region.pendiente = null; }
  const pedida = new URLSearchParams(location.search).get('region');
  const id = [pedida, guardado('sessionStorage', LLAVE_REGION), guardado('localStorage', LLAVE_REGION)]
    .find(existeRegion);
  if (id) { fijarRegion(id, false); return; }
  if (await yaUsabaElVisor()) { if (!Region.id) fijarRegion('araucania', true); return; }
  if (Region.id) return;
  document.body.classList.add('sin-region');
  const panel = document.getElementById('elige-region');
  if (panel) panel.hidden = false;
})();
