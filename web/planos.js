/* Los planos de plan regulador puestos sobre el mapa: qué dicen sus colores.
 *
 * Un plano son polígonos de colores fuertes sobre un visor de inundaciones, y sin
 * leyenda se leen como riesgo. Casi todos son usos de suelo. Acá va la leyenda que cada
 * hoja trae impresa al costado, donde no se alcanza a leer, y la zona de cada punto.
 *
 * Los textos, los colores y las zonas salen de los PDF originales por el script 32. Acá
 * no se deduce nada: lo que ese script no pudo leer, se dice que no se pudo leer. */

const GRUPO_PLANO = {
  agua: 'Lo que tiene que ver con agua',
  riesgo: 'Otros riesgos',
  uso: 'Usos de suelo',
  proteccion: 'Patrimonio y zonas donde no se edifica',
  base: 'Otros dibujos del plano',
};
const NO_DISTINGUE = 31;     // el mismo valor que escribe el script 32
const MAX_ZONAS_ABIERTAS = 8;

const zonasPlano = new Map();   // archivo → promesa de su grilla
let leyendas = null;            // promesa de leyendas.json
let planoElegido = null;        // el que la persona eligió cuando hay varios a la vista

const idPlano = (p) => `plano-${p.archivo.replace(/[^\w]/g, '')}`;

function cargarLeyendas() {
  leyendas = leyendas || cargarJSON(`${DATOS}planos/leyendas.json`)
    .catch(() => { leyendas = null; return null; });
  return leyendas;
}

/** La grilla de zonas de un plano. Se pide junto con su imagen, para que quede guardada
 *  y el toque responda también sin señal. */
function cargarZonas(p) {
  if (!p.zonas) return Promise.resolve(null);
  if (!zonasPlano.has(p.archivo)) {
    if (zonasPlano.size >= MAX_ZONAS_ABIERTAS) zonasPlano.delete(zonasPlano.keys().next().value);
    zonasPlano.set(p.archivo, cargarJSON(`${DATOS}planos/${p.zonas}`)
      .catch(() => { zonasPlano.delete(p.archivo); return null; }));
  }
  return zonasPlano.get(p.archivo);
}

/** Qué hay en un punto según la grilla: { zona, dentro: [ids], borde: [ids] }. La imagen
 *  está en Web Mercator, así que la fila no es lineal con la latitud. */
function leerZona(g, bounds, lon, lat) {
  const [w, s, e, n] = bounds;
  const y = (x) => Math.log(Math.tan(Math.PI / 4 + x * Math.PI / 360));
  const c = Math.floor((lon - w) / (e - w) * g.ancho);
  const f = Math.floor((y(n) - y(lat)) / (y(n) - y(s)) * g.alto);
  if (c < 0 || f < 0 || c >= g.ancho || f >= g.alto) return null;
  const fila = g.filas[f];
  let v = 0;
  for (let i = 0, hasta = 0; i < fila.length; i += 2) {
    hasta += fila[i + 1];
    if (c < hasta) { v = fila[i]; break; }
  }
  const bits = (m) => g.riesgos.filter((_, i) => (m >> i) & 1);
  return { zona: v % 32, dentro: bits((v >> 5) & 31), borde: bits(v >> 10) };
}

const nombreFila = (f) => `${f.codigo ? `<strong>${esc(f.codigo)}</strong> · ` : ''}${
  f.nombre ? esc(f.nombre) : 'no se pudo leer en el plano'}`;

const muestraFila = (f) => `<img class="lp-muestra" src="${esc(f.muestra)}" alt="">`;

const enlacePdf = (p) => (p.pdf_url
  ? `<a href="${esc(encodeURI(p.pdf_url))}" target="_blank" rel="noopener noreferrer">PDF oficial, página ${
    esc(p.pagina)}</a>` : '');

/** Lo que el plano dice de un punto, para el globo. */
function htmlZona(p, info, lectura) {
  const cab = `<strong>${esc(p.titulo)}</strong><br>`
    + `<span class="globo-chico">${esc(p.situacion)}.</span>`;
  const pie = `<p class="globo-chico">Los colores de las zonas son usos de suelo, no riesgo de inundación. `
    + `Es una lectura automática del plano: confírmala en el ${enlacePdf(p) || 'documento oficial'}.</p>`;
  if (!info || !lectura) {
    return `${cab}<p>No se pudo cargar la lectura de este plano.
      Mira la leyenda bajo el mapa.</p>${pie}`;
  }
  const fila = (id) => info.leyenda.find((f) => f.id === id);
  const lista = (ids) => ids.map((i) => `<li>${muestraFila(fila(i))} <span>${nombreFila(fila(i))}</span></li>`).join('');
  let h = cab;
  if (lectura.dentro.length) {
    h += `<p>El plano marca este punto como:</p><ul class="lp-lista">${lista(lectura.dentro)}</ul>`;
  }
  const orilla = lectura.borde.filter((i) => !lectura.dentro.includes(i));
  if (orilla.length) {
    h += `<p>Estás en el borde de esta área, y no se distingue si queda adentro:</p>
      <ul class="lp-lista">${lista(orilla)}</ul>`;
  }
  if (lectura.zona === NO_DISTINGUE) {
    h += `<p>No se distingue en qué zona cae este punto: está en un borde, sobre una línea
      o en un color que no está en la leyenda.</p>`;
  } else if (lectura.zona) {
    h += `<p>Zona del plano:</p><ul class="lp-lista">${lista([lectura.zona])}</ul>`;
  } else {
    h += `<p>El plano no pinta ninguna zona aquí: puede ser una calle o quedar fuera de
      lo que ordena.</p>`;
  }
  if (info.sin_leer.length) {
    h += `<p class="globo-chico">Ojo: este plano también marca con puntos o rayas
      ${info.sin_leer.map((i) => `«${esc(fila(i).nombre)}»`).join(' y ')}, y eso no lo
      podemos leer. Míralo en el dibujo.</p>`;
  } else if (!info.leyenda.some((f) => f.grupo === 'agua')) {
    h += `<p class="globo-chico">Este plano no trae áreas inundables. Eso no significa que
      acá no se inunde.</p>`;
  } else if (!lectura.dentro.length && !orilla.length) {
    h += `<p class="globo-chico">El plano no marca un área de riesgo en este punto. Eso no
      significa que no se inunde.</p>`;
  }
  return h + pie;
}

async function globoPlano(p, lon, lat) {
  const [ley, g] = await Promise.all([cargarLeyendas(), cargarZonas(p)]);
  const info = ley && ley.planos[p.archivo];
  return htmlZona(p, info, g && leerZona(g, p.bounds_wgs84, lon, lat));
}

/** Los planos que están dibujados ahora, el que ocupa más pantalla primero. */
function planosDibujados() {
  const m = estado.mapa;
  if (!m) return [];
  const b = m.getBounds();
  const area = ([w, s, e, n]) => Math.max(0, Math.min(e, b.getEast()) - Math.max(w, b.getWest()))
    * Math.max(0, Math.min(n, b.getNorth()) - Math.max(s, b.getSouth()));
  return (estado.planos || []).filter((p) => m.getLayer(idPlano(p)) && area(p.bounds_wgs84) > 0)
    .sort((a, c) => area(c.bounds_wgs84) - area(a.bounds_wgs84));
}

function htmlLeyenda(p, info) {
  const filas = info ? info.leyenda : [];
  const dibujada = (f) => f.en_el_plano !== false;
  const li = (f) => `<li>${muestraFila(f)}${f.color_mapa
    ? `<span class="lp-muestra" style="background:${esc(f.color_mapa)}" title="Así se ve en el mapa"></span>` : ''}
    <span>${nombreFila(f)}${dibujada(f) ? '' : ' <em>(está en la leyenda, pero no la encontramos dibujada en esta hoja)</em>'}</span></li>`;
  const grupo = (g) => {
    const l = filas.filter((f) => f.grupo === g).sort((a, b) => dibujada(b) - dibujada(a));
    return l.length ? `<h4>${GRUPO_PLANO[g]}</h4><ul class="lp-lista">${l.map(li).join('')}</ul>` : '';
  };
  const agua = grupo('agua');
  const dosColores = filas.some((f) => f.color_mapa);
  return `
    <h3 id="lp-titulo">${esc(p.titulo)}
      <span class="sello sello-anteproyecto">${esc(p.situacion)}</span></h3>
    <p class="lp-aviso">Los colores son <strong>usos de suelo</strong> (vivienda, industria,
      áreas verdes). <strong>No son riesgo de inundación.</strong>${agua
    ? ' Lo que el plano marca por agua está en el recuadro azul.' : ''}</p>
    ${info ? `<div class="lp-agua">${agua || `<h4>${GRUPO_PLANO.agua}</h4>
      <p>Este plano no trae áreas inundables ni de protección de cauces.
         <strong>Eso no significa que acá no se inunde.</strong></p>`}</div>
      <div class="lp-grupos">${['riesgo', 'uso', 'proteccion', 'base'].map((g) => {
    const h = grupo(g); return h && `<div>${h}</div>`;
  }).join('')}</div>`
    : '<p>La leyenda no se pudo cargar. Si estás sin señal, vuelve a intentarlo con conexión.</p>'}
    ${dosColores ? `<p class="incert">Donde hay dos cuadros, el primero es el de la leyenda
      impresa y el segundo el que se ve en el mapa: el plano los pinta distinto.</p>` : ''}
    <p class="incert">Toca el plano para saber en qué zona cae un punto.
      ${p.tramite ? `En qué está: ${esc(p.tramite.texto)}` : ''}</p>
    <p class="incert">${p.fecha ? `Hoja de ${esc(p.fecha)}` : 'La hoja no trae fecha'}, del
      ${esc(p.informe)}. ${p.repetidas_nota ? esc(p.repetidas_nota) : ''}
      ${p.nota ? esc(p.nota) : ''} Fuente: ${enlacePdf(p)}. La leyenda es la que trae impresa.</p>`;
}

/** Pone al día el panel que va junto al mapa. Sin ningún plano dibujado, se esconde. */
async function actualizarLeyendaPlano() {
  const caja = $('#leyenda-plano');
  if (!caja) return;
  const lista = planosDibujados();
  if (!lista.length) { caja.hidden = true; planoElegido = null; return; }
  const p = lista.find((q) => q.archivo === planoElegido) || lista[0];
  const ley = await cargarLeyendas();
  // Mientras bajaba la leyenda el plano se pudo apagar.
  if (!planosDibujados().includes(p)) return;
  const clave = `${p.archivo}|${!!ley}|${lista.map((q) => q.archivo).join()}`;
  caja.hidden = false;
  if (caja.dataset.clave === clave) return;
  caja.dataset.clave = clave;
  caja.innerHTML = (lista.length > 1
    ? `<div class="capas-fila" role="group" aria-label="Planos a la vista">${lista.map((q) => `
        <button type="button" class="secundario lp-otro" data-plano="${esc(q.archivo)}"
          aria-pressed="${q === p}">${esc(q.corto)}</button>`).join('')}</div>` : '')
    + htmlLeyenda(p, ley && ley.planos[p.archivo]);
  for (const b of caja.querySelectorAll('.lp-otro')) {
    b.addEventListener('click', () => { planoElegido = b.dataset.plano; actualizarLeyendaPlano(); });
  }
}

/* ------------------------------------------- qué es cada dibujo del mapa */

/* Lo que dice cada capa al tocarla. Todo sale del dato; lo único escrito acá es qué clase
 * de cosa es, porque una mancha de color no lo dice sola. */
const GLOBO_CAPA = {
  'ar-fill': (p) => `<strong>${esc(p.clasificacion || 'Área de riesgo')}</strong><br>
    <span class="globo-chico">Área de riesgo del Plan Regulador de ${esc(p.comuna || '')}${
    p.zona ? ` · zona ${esc(p.zona)}` : ''}${
    p.usos_prohibidos ? `<br>Prohibido: ${esc(p.usos_prohibidos)}` : ''}<br>
    ${esc(p.fuente || 'fuente no declarada')}<br>Año: ${esc(p.anio || 'no declarado')}</span>`,
  'camp-fill': (p) => `<strong>${esc(p.nombre)}</strong><br>
    <span class="globo-chico">Campamento, ${esc(p.hogares)} hogares · ${esc(p.comuna)}<br>
    Área de riesgo: ${esc(p.tipo_riesgo || 'no declarada')}<br>
    ${esc(p.fuente)}<br>Catastro: ${esc(p.anio)}</span>`,
  'lam-fill': (p) => `<strong>${p.efecto_legal ? 'Área de riesgo de un plano oficial'
    : 'Zona de un estudio de riesgo'}: ${esc(p.clase)}</strong><br>
    <span class="globo-chico">Por ${esc(fenomenoDe([{ properties: p }]))}. La dibujamos nosotros desde
    una lámina impresa, con ±${esc(num(incertidumbreBorde({ properties: p })))} m de error en el borde.<br>
    ${esc(p.fuente || 'fuente no declarada')}<br>Año: ${esc(p.anio || 'no declarado')}</span>`,
  'sar-fill': (p) => `<strong>Agua que vio un satélite</strong><br>
    <span class="globo-chico">${esc(p.evento || '')}${fechaLarga(p.fecha_observacion)
    ? `, imagen del ${fechaLarga(p.fecha_observacion)}` : ''}. Es una medición, no un pronóstico.<br>
    ${esc(p.fuente || 'fuente no declarada')}</span>`,
  'gore-fill': (p) => `<strong>Modelo regional: amenaza ${esc(claseGore(p.clase))}</strong><br>
    <span class="globo-chico">Es el cálculo de un estudio, no agua observada ni una norma.<br>
    ${esc(p.fuente || 'fuente no declarada')}<br>Año: ${esc(p.anio || 'no declarado')}</span>`,
  'jrc-fill': (p) => `<strong>Modelo global: crecida de ${esc(p.periodo_retorno_anios || 100)} años</strong><br>
    <span class="globo-chico">Es un cálculo a grandes rasgos (celdas de 1 km), no agua observada ni
    una norma.<br>${esc(p.fuente || 'fuente no declarada')}<br>Año: ${esc(p.anio || 'no declarado')}</span>`,
};

/** Un globo con todo lo que hay dibujado bajo el toque, cada fuente por separado, y un
 *  botón para consultar el punto. Devuelve false si no hay nada dibujado ahí. */
function globoDelPunto(m, punto, lngLat, consultarPunto) {
  const capas = Object.keys(GLOBO_CAPA).filter((c) => m.getLayer(c));
  const partes = [];
  for (const f of m.queryRenderedFeatures(punto, { layers: capas })) {
    const h = GLOBO_CAPA[f.layer.id](f.properties);
    if (!partes.includes(h)) partes.push(h);
  }
  const planos = planosDibujados().filter(({ bounds_wgs84: [w, s, e, n] }) =>
    lngLat.lng >= w && lngLat.lng <= e && lngLat.lat >= s && lngLat.lat <= n);
  // Dos láminas de un mismo lugar se montan: manda la que está elegida en la leyenda.
  const p = planos.find((q) => q.archivo === planoElegido) || planos[0];
  if (!partes.length && !p) return false;
  const caja = document.createElement('div');
  caja.className = 'globo';
  const poner = (plano) => {
    caja.innerHTML = [...partes, ...(plano ? [plano] : [])].map((h) => `<div class="globo-parte">${h}</div>`).join('')
      + '<button type="button" class="globo-consultar">¿Se inunda este punto?</button>';
  };
  poner(p && 'Leyendo el plano…');
  const globo = new maplibregl.Popup({ maxWidth: '300px' }).setLngLat(lngLat)
    .setDOMContent(caja).addTo(m);
  caja.addEventListener('click', (e) => {
    if (!e.target.closest('.globo-consultar')) return;
    globo.remove();
    consultarPunto();
  });
  if (p) {
    // Al crecer, el globo tiene que volver a elegir de qué lado abrirse.
    leerPunto(planos, p, lngLat).then((h) => { poner(h); globo.setLngLat(lngLat); });
  }
  return true;
}

/** Si la hoja elegida no pinta nada en el punto y la vecina sí, responde la vecina. */
async function leerPunto(planos, elegido, { lng, lat }) {
  for (const q of [elegido, ...planos.filter((x) => x !== elegido)]) {
    const g = await cargarZonas(q);
    const v = g && leerZona(g, q.bounds_wgs84, lng, lat);
    if (v && (v.zona || v.dentro.length)) return globoPlano(q, lng, lat);
  }
  return globoPlano(elegido, lng, lat);
}
