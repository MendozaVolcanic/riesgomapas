/* Catálogo de documentos de planificación con cartografía de riesgo.
 *
 * Criterio de presentación: primero las comunas con más láminas encontradas, y
 * dentro de cada comuna primero los documentos que efectivamente traen mapas.
 * Un listado ordenado alfabéticamente escondería el hallazgo útil bajo decenas
 * de documentos de trámite.
 */
'use strict';

let CATALOGO = null;
let FUENTES = { planes: [], fuentes: [], documentos: [] };
let ORIGINALES = {};
let REGION = null;      // la fija region.js antes de que parta inicio()

const $ = (s) => document.querySelector(s);

function esc(t) {
  return String(t ?? '').replace(/[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function normaliza(t) {
  return (t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}

function nombreLegible(archivo) {
  // Los nombres vienen del expediente: "04_Anteproyecto-Planos_PRC_Vilcún.pdf.pdf"
  return archivo
    .replace(/(\.(pdf|zip|rar))+$/i, '')
    .replace(/^\d+_/, '')
    .replace(/_/g, ' ')
    .trim();
}

function tarjetaLamina(l, urlDoc) {
  const g = l.georreferenciada;
  const medida = l.cm ? `${l.cm[0]}×${l.cm[1]} cm` : '';
  const tipo = l.tipo === 'plano' ? `plano de plóter ${medida}` : 'figura en el informe';
  // Un mapa que una persona miró: se dice qué muestra. Si viene dentro de un ZIP o RAR, el enlace
  // baja el archivo entero y hay que decir qué PDF abrir.
  if (l.muestra) {
    return `<li class="lamina">${l.dentro || !urlDoc
      ? `<span class="pag">pág. ${l.pagina}</span>`
      : `<a class="pag" href="${esc(urlDoc)}#page=${l.pagina}" rel="noopener" title="Abre el PDF oficial en esa página">pág. ${l.pagina} →</a>`}
      <span class="tipo">${esc(l.muestra)}${l.dentro ? `, en «${esc(l.dentro)}»` : ''}</span></li>`;
  }
  // El fragmento #page=N lo entienden los visores de PDF (navegador incluido):
  // abre el documento directamente en la página del mapa. Es la diferencia entre
  // "está en este PDF de 300 páginas" y "está acá".
  let html = `<li class="lamina">
    ${urlDoc ? `<a class="pag" href="${esc(urlDoc)}#page=${l.pagina}" rel="noopener"
       title="Abre el PDF oficial en esa página">pág. ${l.pagina} →</a>`
             : `<span class="pag" title="El documento no tiene copia en línea">pág. ${l.pagina}</span>`}
    <span class="tipo">${esc(tipo)}</span>
    <span class="terminos">${esc((l.terminos || []).slice(0, 3).join(' · '))}</span>`;
  if (g) {
    html += `<span class="geo" title="Georreferenciada automáticamente desde la grilla UTM impresa">
      ✓ ubicado en el mapa, con ${g.rmse_loo_m} m de error</span>`;
  }
  return html + `</li>`;
}

function tarjetaDocumento(d) {
  const conMapa = d.laminas.length > 0;
  // Los documentos bajados de sitios municipales no pasaron por Evaluación
  // Ambiental Estratégica, así que no tienen fecha de ingreso. Si se arma la
  // frase igual, queda "ingresó a evaluación ambiental el · estado: ..." —
  // cortada a la mitad. Cada dato se agrega sólo si existe.
  const meta = [esc(d.procedimiento), esc(d.instrumento)];
  if (d.fecha_ingreso_eae) {
    meta.push(`ingresó a evaluación ambiental el ${esc(d.fecha_ingreso_eae)}`);
  }
  if (d.estado_eae) meta.push(esc(d.estado_eae));

  // 38 de los documentos del catálogo no traen URL: el enlace quedaba con
  // href="" y recargaba la página, que se lee como «el sitio está roto» y no
  // como «este documento no tiene copia en línea».
  const titulo = esc(nombreLegible(d.archivo));
  let html = `<div class="doc ${conMapa ? 'con-mapa' : ''}">
    ${d.url ? `<a class="doc-titulo" href="${esc(d.url)}" rel="noopener">${titulo}</a>`
            : `<span class="doc-titulo">${titulo}</span>
               <span class="incert">(sin copia en línea: pídelo en el municipio)</span>`}
    <p class="doc-meta">${meta.filter(Boolean).join(' · ')}</p>${copia(d.archivo)}`;
  if (conMapa) {
    html += `<p class="doc-hallazgo"><strong>${d.laminas.length}</strong>
             ${d.laminas.length === 1 ? 'mapa de inundación' :
                                        'mapas de inundación'}. ${
               d.laminas.some((l) => l.dentro) ? 'El archivo viene comprimido: bájalo y abre el PDF que se indica' :
                                                 'Toca el número de página para abrir el PDF ahí mismo'}:</p>
             <ul class="laminas">${d.laminas.map((l) => tarjetaLamina(l, d.url)).join('')}</ul>`;
  } else {
    // No es lo mismo haber buscado y no encontrar que no haber abierto el documento.
    html += `<p class="doc-meta incert">${REGION.laminas_buscadas
      ? 'No le encontramos un mapa de inundación.'
      : 'Todavía no abrimos este documento para buscar mapas de inundación.'}</p>`;
  }
  return html + `</div>`;
}

/** La copia guardada, sólo si existe de verdad en la release (script 26). */
function copia(archivo) {
  const o = ORIGINALES[archivo];
  if (!o || !o.copia) return '';
  return `<p class="doc-meta"><a href="${esc(o.copia)}" rel="noopener">Copia guardada</a>
    (${(o.bytes / 1e6).toLocaleString('es-CL', { maximumFractionDigits: 1 })} MB) ·
    <span class="huella" title="SHA-256: ${esc(o.sha256)}">huella ${esc(o.sha256.slice(0, 12))}…</span></p>`;
}

const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
  'septiembre', 'octubre', 'noviembre', 'diciembre'];

function fecha(t) {
  const [a, m, d] = String(t || '').split('-').map(Number);
  if (!a) return '';
  return [d, m && MESES[m - 1], a].filter(Boolean).join(' de ');
}

/** Años completos desde una fecha, o '' si pasó menos de uno. */
function hace(t, hoy = new Date()) {
  const [a, m = 1, d = 1] = String(t).split('-').map(Number);
  let n = hoy.getFullYear() - a;
  if (hoy.getMonth() + 1 < m || (hoy.getMonth() + 1 === m && hoy.getDate() < d)) n -= 1;
  return n < 1 ? '' : `, hace ${n} ${n === 1 ? 'año' : 'años'}`;
}

/** En qué está el plan: lo que rige y lo que se tramita, cada uno con su fuente. */
function tarjetaPlan(p) {
  if (!p) return '';
  const linea = (x) => `${esc(x.texto)} <a href="${esc(x.url)}" rel="noopener">Ver la fuente</a>${
    x.confirmado ? '' : ' <span class="incert">(por confirmar)</span>'}`;
  const t = p.tramite;
  return `<div class="plan">
    <p><strong>Lo que hay hoy:</strong> ${linea(p.vigente)}</p>
    ${t ? `<p><strong>En trámite:</strong> ${linea(t)}<br>
      <span class="doc-meta">${t.inicio ? `Empezó el ${fecha(t.inicio)}. ` : ''}Último movimiento que
      encontramos: ${fecha(t.ultimo_movimiento)}${hace(t.ultimo_movimiento)}.</span></p>`
    : '<p class="doc-meta">No encontramos un plan nuevo en trámite.</p>'}
  </div>`;
}

/** Documentos encontrados fuera del registro ambiental, con su página. */
function tarjetaNuevo(d) {
  const pags = (d.paginas || []).slice(0, 12);
  return `<div class="doc con-mapa">
    <a class="doc-titulo" href="${esc(d.url)}" rel="noopener">${esc(d.titulo)}</a>
    <p class="doc-meta">${[d.organismo, d.anio].filter(Boolean).map(esc).join(' · ')}</p>
    ${copia(d.archivo)}<p class="doc-hallazgo">${esc(d.que_muestra)}</p>
    ${pags.length ? `<p class="doc-meta">Mapas en ${pags.length === 1 ? 'la página' : 'las páginas'} ${
      pags.join(', ')}${d.paginas.length > pags.length ? ' y otras' : ''}.</p>` : ''}</div>`;
}

function renderFuentes() {
  const sin = FUENTES.planes.filter((p) => p.vigente.tipo === 'limite').length;
  if (sin) {
    $('#resumen-planes').innerHTML = `<strong>${sin} de las ${FUENTES.planes.length} comunas
      no tienen plan regulador</strong>: sólo un límite urbano, que no dice dónde se inunda.`;
  }
  const grupos = [...new Set(FUENTES.fuentes.map((f) => f.grupo))];
  $('#fuentes').innerHTML = grupos.map((g) => `<h3>${esc(g)}</h3>${
    FUENTES.fuentes.filter((f) => f.grupo === g).map((f) => `<div class="doc">
      <a class="doc-titulo" href="${esc(f.url)}" rel="noopener">${esc(f.nombre)}</a>
      <p class="doc-hallazgo">${esc(f.que_hay)}</p>
      <p class="doc-meta">${esc(f.como)}</p></div>`).join('')}`).join('');
}

/** Todas las comunas de la región, no sólo las que tienen documentos: la que no tiene nada es la
 *  que más necesita ver en qué está su plan. */
function todas() {
  const k = normaliza;
  const doc = CATALOGO.comunas;
  const vacia = { documentos: [], n_laminas: 0, n_documentos: 0, n_georreferenciadas: 0 };
  const base = REGION.comunas.map((n) => ({ ...vacia,
    ...(doc.find((c) => k(c.comuna) === k(n)) || {}), comuna: n,
    plan: FUENTES.planes.find((p) => k(p.comuna) === k(n)) }));
  const sueltas = doc.filter((c) => !base.some((b) => k(b.comuna) === k(c.comuna)));
  return [...base, ...sueltas].map((c) => ({ ...c,
    nuevos: FUENTES.documentos.filter((d) => k(d.comuna) === k(c.comuna)) }));
}

function render(filtro = '') {
  const f = normaliza(filtro);
  const comunas = todas().filter((c) => !f || normaliza(c.comuna).includes(f));
  const cont = $('#lista');

  const totLam = comunas.reduce((a, c) => a + c.n_laminas, 0);
  const totDoc = comunas.reduce((a, c) => a + c.n_documentos + c.nuevos.length, 0);
  $('#resumen').textContent =
    `${comunas.length} ${comunas.length === 1 ? 'comuna' : 'comunas'} · ${totDoc} documentos · ${
      REGION.laminas_buscadas ? `${totLam} mapas de inundación` : 'todavía no los abrimos: no sabemos cuáles traen un mapa de inundación'}`;

  if (!comunas.length) {
    cont.innerHTML = `<p class="nota">No hay documentos indexados para esa comuna.
      Prueba con otra, o revisa la advertencia al final de la página.</p>`;
    return;
  }

  cont.innerHTML = comunas.map((c) => `
    <details class="comuna" ${comunas.length <= 3 ? 'open' : ''}>
      <summary>
        <span class="c-nombre">${esc(c.comuna)}</span>
        <span class="c-cifras">${c.n_documentos + c.nuevos.length
          ? `${REGION.laminas_buscadas ? `${c.n_laminas} mapas · ` : ''}${c.n_documentos + c.nuevos.length} documentos`
          : 'sin documentos encontrados'}${
          c.n_georreferenciadas ? ` · ${c.n_georreferenciadas} ubicados en el mapa` : ''}</span>
      </summary>
      ${tarjetaPlan(c.plan)}
      ${c.nuevos.map(tarjetaNuevo).join('')}
      ${c.documentos.map(tarjetaDocumento).join('')}
    </details>`).join('');
}

/** Los archivos los escribe scripts/29_descargas.py, con su peso medido. */
function renderDescargas(d) {
  const peso = (kb) => kb < 1000 ? `${kb} KB` : `${(kb / 1000).toLocaleString('es-CL', { maximumFractionDigits: 1 })} MB`;
  $('#descargas-lista').innerHTML =
    `<p><a href="${esc(d.gpkg)}" download>Todas las capas, GeoPackage</a> (${peso(d.gpkg_kb)})</p><ul>${
      d.capas.map((c) => `<li><strong>${esc(c.titulo)}</strong> (evidencia ${esc(c.evidencia)};
        ${c.elementos} elementos): <a href="${esc(c.kml)}" download>KML</a> (${peso(c.kml_kb)}) o
        <a href="${esc(c.geojson)}" download>GeoJSON</a></li>`).join('')}</ul>`;
}

async function inicio() {
  // Con una copia vieja de la página y el programa nuevo, Arranque no existe: no puede botar todo.
  if (typeof Arranque !== 'undefined' && !Arranque.sigue()) return;
  // Se registra antes de saber la región: quien duda y se va igual queda con la página.
  registrarServiceWorker();
  const id = await Region.elegida;
  REGION = REGIONES[id];
  const DATOS = `data/${id}/`;
  document.title = `Plan regulador, mapas y documentos de tu comuna: ${REGION.nombre}`;
  try {
    const r = await fetch(`${DATOS}catalogo-documentos.json`);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    CATALOGO = await r.json();
  } catch (e) {
    $('#lista').innerHTML = `<p class="nota">No se pudo cargar el catálogo (${esc(e.message)}).</p>`;
    return;
  }
  // Opcionales: si faltan, el índice de documentos funciona igual.
  if (REGION.archivos.includes('fuentes.json')) {
    try { FUENTES = await (await fetch(`${DATOS}fuentes.json`)).json(); } catch { /* sin planes */ }
    try { ORIGINALES = (await (await fetch(`${DATOS}originales.json`)).json()).originales; } catch { /* sin copias */ }
    renderFuentes();
  } else {
    $('#seccion-fuentes').hidden = true;
    $('#resumen-planes').textContent = `De ${REGION.nombre} están los documentos del registro ambiental de planes. `
      + 'Todavía no revisamos en qué está el plan regulador de cada comuna.';
  }
  try { renderDescargas(await (await fetch(`${REGION.descargas}indice.json`)).json()); } catch { /* sin archivos */ }
  if (CATALOGO.comunas.some((c) => c.documentos.some((d) => d.laminas.some((l) => l.muestra)))) {
    $('#nota-paginas').innerHTML = `<strong>Las páginas marcadas las miramos una por una.</strong> Un programa buscó en cada
      documento y una persona revisó lo que encontró. Se nos puede haber pasado algún mapa.`;
  } else if (!REGION.laminas_buscadas) {
    $('#nota-paginas').hidden = true;
  }
  const p = CATALOGO.procedencia || {};
  $('#sello-datos').textContent =
    `${p.fuente || ''} · índice generado ${(p.generado || '').slice(0, 10)}`;
  // documentos.html#angol abre directo en esa comuna: así enlaza la ficha del visor.
  const pedida = decodeURIComponent(location.hash.slice(1)).replace(/-/g, ' ') || $('#q').value;
  if (pedida) $('#q').value = pedida;
  render(pedida);
  $('#q').addEventListener('input', (e) => render(e.target.value));
}

inicio();
