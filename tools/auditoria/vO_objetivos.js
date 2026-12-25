/* vO_objetivos.js : mide, con el app.js REAL, tres cosas que el proyecto promete.
 *
 *  O1. Respuesta: qué nivel y qué regla recibe cada persona de la región.
 *  O2. Comuna: cuánta gente recibe el inventario y la solicitud por Ley 20.285 a
 *      nombre de una comuna que no es la suya (comunaDe() contra el censo).
 *  O3. Localidad: cuánta gente vive en una localidad cuyo punto central recibe
 *      otro nivel que su propia manzana. Es lo que se equivoca quien busca el
 *      nombre del pueblo y recibe un veredicto como si fuera su casa.
 *
 * LAS DOS PREGUNTAS DEL INSTRUMENTO
 *  1. Si lo medido estuviera roto, ¿fallaría? --control corre comparar() sobre un
 *     acierto, un error y un nulo fabricados y exige que los separe.
 *  2. Si el instrumento estuviera muerto, ¿se vería distinto? El arnés aborta con
 *     capas vacías y acá se aborta si comunaDe() no responde nunca.
 *
 * Reparte los puntos en 8 procesos: evaluar() tarda unos 56 ms por punto.
 *
 * Uso: node tools/auditoria/vO_objetivos.js PUNTOS.json   (de vO_puntos_censo.py)
 *      node tools/auditoria/vO_objetivos.js --control
 */
'use strict';
const fs = require('fs');
const { fork } = require('child_process');
const { cargar } = require('./fA_harness_evaluar.js');

const k = (t) => String(t || '').normalize('NFD').replace(/[^a-z]/gi, '').toLowerCase();
const pct = (a, b) => `${(100 * a / b).toFixed(1)} %`;

function comparar(oficial, atribuida) {
  if (!atribuida) return 'nula';
  return k(oficial) === k(atribuida) ? 'acierto' : 'error';
}

if (process.argv[2] === '--control') {
  const casos = [['TEMUCO', 'Temuco', 'acierto'], ['PITRUFQUÉN', 'Pitrufquen', 'acierto'],
    ['TEMUCO', 'Padre Las Casas', 'error'], ['TEMUCO', null, 'nula']];
  const mal = casos.filter(([a, b, e]) => comparar(a, b) !== e);
  console.log(mal.length ? 'CONTROL FALLA ' + JSON.stringify(mal) : `control OK (${casos.length} casos)`);
  process.exit(mal.length ? 1 : 0);
}

/** Evalúa una lista de puntos repartida en procesos hijos; devuelve en orden. */
function enParalelo(pts, partes = 8) {
  const lotes = Array.from({ length: partes }, (_, i) => pts.filter((_p, j) => j % partes === i));
  return Promise.all(lotes.map((lote) => new Promise((ok, mal) => {
    const hijo = fork(__filename, ['--hijo']);
    let salida = null;
    hijo.on('message', (m) => { salida = m; hijo.disconnect(); });
    hijo.on('exit', (c) => (salida && salida.length === lote.length ? ok(salida)
      : mal(new Error(`INSTRUMENTO MUERTO: un hijo terminó con ${c} sin responder`))));
    hijo.send(lote);
  }))).then((r) => pts.map((_p, j) => r[j % partes][Math.floor(j / partes)]));
}

if (process.argv[2] === '--hijo') {
  process.on('message', async (lote) => {
    const h = await cargar();
    process.send(lote.map(({ lon, lat }) => {
      const r = h.evaluar(lon, lat, null);
      h.ctx.__r = r; h.ctx.__ll = [lon, lat];
      const comuna = h.run('(comunaDe(__r, __ll[0], __ll[1]) || {}).comuna || null');
      return { nivel: r.nivel, decide: r.decide, comuna };
    }));
  });
} else (async () => {
  const pts = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const res = await enParalelo(pts);
  let total = 0;
  const nivel = {}, regla = {}, com = { acierto: 0, error: 0, nula: 0 }, porCom = {}, loc = {};
  pts.forEach((p, i) => {
    const r = res[i];
    total += p.n;
    nivel[r.nivel] = (nivel[r.nivel] || 0) + p.n;
    regla[r.decide] = (regla[r.decide] || 0) + p.n;
    const v = comparar(p.comuna, r.comuna);
    com[v] += p.n;
    const q = porCom[p.comuna] = porCom[p.comuna] || { n: 0, mal: 0 };
    q.n += p.n; if (v !== 'acierto') q.mal += p.n;
    if (p.localidad && p.localidad !== 'INDETERMINADA') {
      const l = loc[p.comuna + '|' + p.localidad] = loc[p.comuna + '|' + p.localidad] || [];
      l.push({ ...p, nivel: r.nivel });
    }
  });
  if (!com.acierto) throw new Error('INSTRUMENTO MUERTO: ninguna comuna acertada');
  console.log(`O1 ${total} personas, ${pts.length} puntos`);
  for (const [n, v] of Object.entries(nivel)) console.log(`   nivel ${n}: ${v} (${pct(v, total)})`);
  for (const [n, v] of Object.entries(regla).sort((a, b) => b[1] - a[1])) console.log(`   regla ${n}: ${v} (${pct(v, total)})`);
  console.log(`O2 comuna correcta ${pct(com.acierto, total)}; equivocada ${com.error} (${pct(com.error, total)}); sin comuna ${com.nula}`);
  for (const [c, v] of Object.entries(porCom).sort((a, b) => b[1].mal - a[1].mal).slice(0, 8)) console.log(`   ${c}: ${v.mal} de ${v.n} (${pct(v.mal, v.n)})`);
  const grupos = Object.entries(loc).filter(([, u]) => u.length > 1).map(([nom, u]) => {
    const N = u.reduce((s, x) => s + x.n, 0);
    return { nom, u, N, lon: u.reduce((s, x) => s + x.lon * x.n, 0) / N, lat: u.reduce((s, x) => s + x.lat * x.n, 0) / N };
  });
  const centros = await enParalelo(grupos.map(({ lon, lat }) => ({ lon, lat })));
  let en = 0, dist = 0, peor = 0; const lista = [];
  grupos.forEach(({ nom, u, N }, i) => {
    const c = centros[i].nivel;
    const d = u.filter((x) => x.nivel !== c).reduce((s, x) => s + x.n, 0);
    const a = u.filter((x) => x.nivel === 'alto' && c !== 'alto').reduce((s, x) => s + x.n, 0);
    en += N; dist += d; peor += a; lista.push([nom, N, d, a, c]);
  });
  console.log(`O3 en ${lista.length} localidades (${en} personas), ${dist} (${pct(dist, en)}) tienen otro nivel que el centro; ${peor} están en alto y el centro no`);
  for (const l of lista.sort((a, b) => b[2] - a[2]).slice(0, 8)) console.log(`   ${l[0]}: ${l[2]} de ${l[1]} distinto, ${l[3]} en alto, centro=${l[4]}`);
})();
