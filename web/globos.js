/* Qué es cada dibujo del mapa. Una mancha de color no lo dice sola: al tocarla se abre un
 * globo con lo que es, de quién y cuánto se equivoca. Todo sale del dato; lo único escrito
 * acá es qué clase de cosa es. */

const GLOBO_CAPA = {
  'prop-fill': (p) => `<strong>${p.codigo ? `${esc(p.codigo)} · ` : ''}${esc(p.nombre)}</strong><br>
    <span class="globo-chico"><strong>${p.clase === 'riesgo' ? `Área de riesgo por ${esc(p.fenomeno)}`
    : `Zona de ${esc(p.fenomeno === 'protección de cauce' ? 'protección de cauce' : 'protección')}`}</strong> del ${esc(p.plan.charAt(0).toLowerCase() + p.plan.slice(1))}
    (${esc(p.localidad)}): <strong>${esc(p.situacion)}</strong>.${p.nota ? ` ${esc(p.nota)}` : ''}<br>
    El borde tiene ±${esc(num(p.error_m))} m de error.${p.vigente_pct >= 50
    ? ' El plan vigente ya marca como inundable la mayor parte de esta zona.' : ''}<br>
    <a href="${esc(encodeURI(p.url))}" target="_blank" rel="noopener noreferrer">PDF oficial, página ${esc(p.pagina)}</a></span>`,
  'ar-fill': (p) => `<strong>${declaraAgua({ properties: p })
    ? `Área de riesgo por ${esc(fenomenosDe([{ properties: p }]))}`
    : p.el_plan_la_llama ? `Zona restringida por ${esc(p.el_plan_la_llama)}. El agua la nombra otra capa`
      : 'Zona restringida: el plan no dice de qué es el riesgo'}</strong><br>
    Plan regulador de ${esc(p.comuna || '')}${p.estado_plan ? `, ${esc(p.estado_plan)}` : ''}. ${p.no_deja_construir
    ? `<strong>El plan no deja construir aquí</strong>: «${esc(p.no_deja_construir)}».`
    : 'Un área de riesgo no prohíbe construir, pero exige un estudio.'} Pide el Certificado de Informaciones Previas en la
    Dirección de Obras.<br>
    <span class="globo-chico">En el plan se llama: ${esc(p.clasificacion || p.zona || 'sin nombre')}<br>
    ${esc(p.fuente || 'fuente no declarada')}<br>Año: ${esc(p.anio || 'no declarado')}</span>`,
  'est-fill': (p) => (p.caso ? `<strong>Hasta acá habría llegado el río ${esc(p.rio)} en ${esc(p.caso)}</strong><br>
    Es un cálculo de ${esc(p.anio)} para una crecida que sí ocurrió. No es agua medida.<br>
    <span class="globo-chico">Con la barra de arena poco abierta o más abierta: el agua llega en al menos uno de los dos casos.
    El borde tiene ±${esc(num(p.error_m))} m de error. No tiene efecto legal.<br>${esc(p.fuente)}<br>
    <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">Ver el estudio</a></span>` : `<strong>Hasta acá llegaría una crecida grande del río ${esc(p.rio)}</strong><br>
    La que ocurre en promedio una vez cada 100 años, según un cálculo de ${esc(p.anio)}. No es agua medida.<br>
    <span class="globo-chico">Con las defensas de 2015 o con todas las proyectadas: el agua llega en al menos uno de los dos casos.
    El borde tiene ±${esc(num(p.error_m))} m de error. No tiene efecto legal.<br>${esc(p.fuente)}<br>
    <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">Ver el estudio</a></span>`),
  'tsu-fill': (p) => `<strong>Un tsunami muy grande llegaría hasta acá</strong><br>
    Con ${esc(profundidad(p))} de agua, según el cálculo del SHOA.<br><span class="globo-chico">No dice cuándo ni que
    vaya a pasar.<br>${esc(p.carta)}, ${esc(p.anio)}.<br>
    <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">Ver las cartas originales</a></span>`,
  'dga-fill': (p) => `<strong>Zona de riesgo de inundación según la DGA</strong><br>
    Ríos: ${esc(p.rio)}. Comuna de ${esc(p.comuna)}. El borde tiene cerca de ±${esc(num(p.error_m))} m de error: habla del sector, no de
    una casa.<br><span class="globo-chico">No declara cómo se trazó ni cada cuántos años se inunda. Incluye el cauce.
    No tiene efecto legal.<br>${esc(p.fuente)}. Documento de ${esc(p.anio_documento)}.<br>
    <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">Ver el estudio</a></span>`,
  'calles-circ': (p) => `<strong>Esta calle o paso se anega con la lluvia</strong><br>
    ${esc(p.sector || '')}<br>${/^solucionado/i.test(p.nivel || '') ? 'SENAPRED lo da por solucionado.'
    : `Riesgo, según SENAPRED: <strong>${esc(String(p.nivel || 'no declarado').toLowerCase())}</strong>`}<br>
    <span class="globo-chico">${esc(p.causa)}. No es un río que se sale.<br>
    SENAPRED, puntos críticos, temporada ${esc(p.anio || 'no declarada')}</span>`,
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
    <span class="globo-chico">Es el cálculo de un estudio, no agua observada ni una norma. El borde es grueso,
    de cientos de metros: no sirve para mirar una cuadra.<br>
    ${esc(p.fuente || 'fuente no declarada')}<br>Año: ${esc(p.anio || 'no declarado')}</span>`,
  'jrc-fill': (p) => `<strong>Modelo mundial: crecida de ${esc(p.periodo_retorno_anios || 100)} años</strong><br>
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
  if (!partes.length) return false;
  const caja = document.createElement('div');
  caja.className = 'globo';
  caja.innerHTML = partes.map((h) => `<div class="globo-parte">${h}</div>`).join('')
    + '<button type="button" class="globo-consultar">¿Se inunda este punto?</button>';
  const globo = new maplibregl.Popup({ maxWidth: '300px' }).setLngLat(lngLat)
    .setDOMContent(caja).addTo(m);
  // En un celular el globo no cabe bajo el dedo y el borde del mapa le cortaba el botón:
  // se corre el mapa lo justo para que se vea entero.
  const g = globo.getElement().getBoundingClientRect();
  const marco = m.getContainer().getBoundingClientRect();
  const sobra = (ini, fin, a, b) => (fin > b - 8 ? fin - b + 8 : ini < a + 8 ? ini - a - 8 : 0);
  const dx = sobra(g.left, g.right, marco.left, marco.right);
  const dy = sobra(g.top, g.bottom, marco.top, marco.bottom);
  if (dx || dy) m.panBy([dx, dy], { duration: 250 });
  caja.querySelector('.globo-consultar').addEventListener('click', () => {
    globo.remove();
    consultarPunto();
  });
  return true;
}
