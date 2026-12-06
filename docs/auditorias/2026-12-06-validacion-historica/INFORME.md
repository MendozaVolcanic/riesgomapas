# Validación histórica: ¿acierta el visor donde el agua sí llegó?

Auditoría del 6-dic-2026, pedida por Nicolás. Rama `claude/validacion-historica-177d5c`.

Hasta hoy todas las auditorías medían si el visor es coherente consigo mismo: que el titular
no contradiga la ficha, que el borde no rebaje un registro. Ésta es la primera que lo pone frente
a inundaciones que ocurrieron. **Auditar no es arreglar**: lo que sigue son hallazgos, no cambios
al visor. El único código que se tocó es el de los instrumentos.

## 1. Resumen en una pantalla

| Qué | Resultado | Dónde se mide |
|---|---|---|
| Eventos reunidos | 48: 47 en La Araucanía y Licantén como referencia; 46 con coordenada | `eventos.json` |
| Núcleo de la validación | 23 eventos con agua en viviendas o calles según la fuente y confianza no baja | `resultados.txt` |
| Titular alto o medio en el punto | **9 de 23** (39 %). Débil (bajo): 8. Omite (sin dato): 6 | `resultados.txt` |
| Lo esperado si el visor sólo supiera la tasa base de cada comuna | 5,0 ± 1,9; P(9 o más) = 0,043, optimista porque hay eventos vecinos | `tasa_base_capas.txt` |
| Titular estable en todo el círculo de error | **2 de 23**: con la ubicación que da la prensa, casi ningún evento se puede juzgar punto a punto | `resultados.txt` |
| Capa con más evidencia | **C, modelo GORE 2016**: el punto cae dentro en 17 de 23 (74 %) contra 42,9 % de la población de esas comunas; clase máxima 12 de 23 (52 %) contra 24,9 % | `tasa_base_capas.txt` |
| Omisiones con el modelo en contra | De los 14 titulares débiles u omitidos, **10** tenían el punto dentro de GORE (7 en clase máxima) | `tasa_base_capas.txt` |
| Capa B (radar) | Comparable en 15 eventos (la ventana del 25-jul al 10-ago-2026). Ningún punto dentro de la huella; 7 a menos de su error (42 a 1.483 m). En Angol el radar miró y no vio agua donde hubo 1,5 m dentro de las casas | `resultados.txt` |
| Junio de 2023 | Casi no tocó La Araucanía: la región no entró en la zona de catástrofe. Hay 5 desbordes con agua en viviendas (Lonquimay 4, Angol 1) | `eventos.json` |
| Copernicus EMS | Ninguna activación por inundación en La Araucanía (1.071 activaciones revisadas) | informe del investigador |
| D1 de `fA_veredicto_censo.js` | Corregido con línea base roja: de 475 personas a 0, en el mismo insumo | §6 |

## 2. Por qué se midió así

**El fenómeno.** Una inundación documentada es un dato con tres incertidumbres que no se pueden
borrar: dónde (la prensa dice «Villa España», no una coordenada), cuándo (el radar pasó dos días
después del máximo en Angol) y qué (una orden de evacuación no prueba que el agua llegara). Un
instrumento que ignora cualquiera de las tres inventa aciertos u omisiones.

**El mecanismo.**
1. Cada evento lleva fuente abierta y leída, y `error_m` según lo que la fuente permite ubicar:
   calle 100 m, sector o villa 500 m, localidad 2.000 m (3.000 m si Nominatim dio dos lugares con
   el mismo nombre), comuna 10.000 m. Es una cota por categoría, no un error medido.
2. Se separan cuatro grupos que no se mezclan: agua confirmada por la fuente (el núcleo), agua
   confirmada con confianza baja, sólo evacuación o aislamiento, y lo que no es inundación (cortes
   de ruta, remociones, una alerta sin desborde).
3. Para cada evento, el instrumento pregunta a **cada capa por separado** qué dice: si el punto
   cae dentro, si el polígono más cercano está a menos del error de ubicación («en círculo»), o
   nada. Usa las funciones del visor (`poligonosQueContienen`, `bordeMasCercano`), no una copia.
4. Llama al `evaluar()` real, cargado desde `web/app.js` con el arnés `fA_harness_evaluar.js`, en
   el punto y en 16 puntos más, sobre dos anillos (la mitad del error y el error completo). Si el
   titular cambia dentro del círculo, el evento es inestable y se dice.
5. La capa B sólo es comparable si la fecha del evento cae en la ventana del radar (25-jul a
   10-ago-2026). Un evento de 2023 sin huella de radar no es una omisión de B: el radar no miraba.
6. **Tasa base.** Un visor que dijera «alto» en todas partes acertaría el 100 %. Por eso cada
   acierto se compara con la fracción de la población de la misma comuna (punto representativo
   de cada una de las 17.074 unidades censales del Censo 2024) a la que el visor da el mismo
   titular, y cada capa con la fracción de esa población que cae dentro de ella.

**Clases del titular.** «acierta» = nivel alto o medio; «débil» = nivel bajo (registros a cierta
distancia); «omite» = sin dato (con o sin modelo).

## 3. Resultados por capa (núcleo de 23 eventos, sin fusionar)

| Capa | Punto dentro | A menos del error | Población de esas comunas dentro | Lectura |
|---|---|---|---|---|
| A normativo (GeoIDE MINVU) | 2 (9 %) | 7 más | 5,2 % | Acierta en Angol (Arboleda, Santa Teresita); las otras tres villas de Angol quedan a 31, 72 y 228 m del polígono |
| A derivado (láminas) | 2 (9 %) | 3 más | 0,2 % | Las mismas dos villas de Angol; el AR-2a del plan replica lo normativo |
| B observado (Sentinel-1, 3 y 4-ago-2026) | 0 de 15 comparables | 7 | no se calculó | Nunca contiene el punto; queda cerca en Carahue, Lumaco, Purén y Nueva Imperial |
| C modelo GORE 2016 | 17 (74 %) | 5 más | 42,9 % | La única capa que acierta muy por encima de su cobertura |
| C modelo GORE, clase máxima | 12 (52 %) | | 24,9 % | El doble de su tasa base |
| C modelo JRC, T = 100 años | 5 (22 %) | 1 más | 2,7 % | Poca cobertura, pero ocho veces su tasa base; todos en el Imperial bajo (Carahue, Nueva Imperial) |
| D puntos críticos SENAPRED | (no es polígono) | 13 a menos del error | no se calculó | No es independiente de los eventos: ver H-06 |

## 4. Hallazgos

Cada uno con su estado: **CONFIRMADO** (medido con el instrumento), **SOSPECHA** (hipótesis con
mecanismo, sin medir).

**H-01. El titular acierta más que el azar, pero poco y sin estabilidad.** CONFIRMADO.
9 de 23 contra 5,0 esperados (P = 0,043). El valor es optimista: Lonquimay 2023 aporta tres eventos
con la misma coordenada y Angol 2026 cinco villas contiguas, así que el número efectivo de eventos
independientes es menor que 23. Y sólo 2 de 23 dan el mismo titular en todo su círculo de error:
con una ubicación de prensa (±500 m a ±2 km), el veredicto depende de qué punto del barrio se
consulte. **La validación punto a punto no es posible con estas fuentes**; lo que sí se puede decir
es qué capa tenía la evidencia.

**H-02. El modelo regional tenía razón donde el titular no la tuvo.** CONFIRMADO.
En 10 de los 14 eventos donde el titular dijo «bajo» o «sin dato», el punto estaba dentro del
modelo GORE 2016, 7 en clase máxima. Casos: Villa España y Las Rocas (Angol, 2026; agua dentro de
las casas), Villa Damas, Taife e Imperialito (Carahue, 2026), Tranamán (Purén, 2026), La Arcadia
(Angol, 2023). El titular no subió porque un modelo no levanta el nivel (REGLAS §1.3); la ficha sí
lo dice («el modelo regional de 2016 clasifica este punto como amenaza máxima. Un modelo no es un
registro»). La regla es deliberada y no se tocó. Pero la medición dice que, en esta muestra, el
modelo GORE fue mejor predictor que la combinación de norma y registros. **Es una decisión de
Nicolás**, ligada a F-104 (semáforo único): ¿el modelo sigue sin peso en el titular, o el titular
nombra al modelo cuando es la única evidencia? Ojo: con 23 eventos y 43 % de cobertura poblacional,
GORE también marca a mucha gente que no se inundó en esta muestra; esta auditoría no mide falsos
positivos.

**H-03. En Angol, el radar miró y no vio agua donde había 1,5 m dentro de las casas.** CONFIRMADO
el hecho; SOSPECHA el mecanismo. Las cinco villas de Angol 2026 están dentro de la cobertura de B
y ninguna tiene huella a menos de 500 m. Dos mecanismos posibles, sin medir: el agua entró el 1 y
2 de agosto y el radar pasó el 3 y 4, cuando pudo haber bajado; y en zona construida el radar ve el
rebote doble de los muros, no el espejo del agua. Consecuencia para el visor: la ausencia de B en
zona urbana no prueba que estuvo seco. El resumen de por qué (`porQue()`) de Villa España no
menciona el radar; la ficha completa no se pudo leer (ver H-11). Queda como advertencia para
cualquier texto sobre B.

**H-04. Las villas inundadas de Angol que el plan no cubre quedan a decenas de metros.** CONFIRMADO
como distancia; indeterminado como acierto. Villa Los Ríos a 31 m del polígono normativo, Villa
España a 72 m, Las Rocas a 228 m, todas con error de ±500 m. Con la coordenada de prensa no se puede
decir si el agua salió del área de riesgo del plan. Se puede resolver con el polígono de cada villa
(OpenStreetMap o el catastro municipal) en vez de su centroide: queda como seguimiento.

**H-05. JRC es preciso pero ciego fuera del Imperial bajo.** CONFIRMADO. Contiene 5 de 23 eventos
con sólo 2,7 % de la población dentro: la señal relativa más alta de todas las capas, pero su
resolución de 1 km lo limita a los ríos grandes.

**H-06. La capa D no es independiente de lo que se valida.** SOSPECHA. Los puntos críticos son del
Programa Invierno 2026 de SENAPRED, y el programa se arma con las emergencias de inviernos pasados.
Si un punto se agregó por el desborde de agosto de 2026, su «acierto» es circular. El conjunto
publicado no trae fecha de alta por punto, así que no se pudo separar.

**H-07. Las órdenes de evacuación no las ve casi ninguna capa.** CONFIRMADO. De 10 eventos que son
sólo evacuación o aislamiento, el titular acierta 1 (esperado 2,6) y omite 7. Los cuatro del
24-sep-2026 (Villa García en Cunco, Lastarria en Gorbea, Reigolil en Curarrehue, Menetúe en Pucón)
no tienen ninguna capa salvo GORE. No prueban que el agua llegara, así que no cuentan como omisión;
pero dicen dónde la autoridad esperaba agua y el visor dice «sin dato».

**H-08. La premisa de junio de 2023 no se sostiene para La Araucanía.** CONFIRMADO con fuentes
oficiales (reporte de monitoreo de SENAPRED, 20 actualizaciones del 22 al 29-jun-2023, leído en
Wayback). El sistema frontal golpeó de Valparaíso al Biobío; La Araucanía sumó unos 40
damnificados. No se encontró ninguna inundación documentada en el Cautín bajo, el Imperial ni el
Toltén. Lo que hubo fue cordillera (Lonquimay, por la isoterma alta) y Malleco (Angol, La Arcadia).
**Licantén** (Maule, río Mataquito) queda como referencia de lo que fue ese evento fuera de la
región; el visor no responde fuera de su recuadro, por diseño, y no se evaluó.

**H-09. Los fenómenos que no son inundación también caen fuera del visor.** CONFIRMADO. De 11
cortes de ruta, socavones y remociones, el titular omite 6. Es lo esperable: no son su objeto.

**H-10. El error de ubicación declarado es una cota por categoría, no una medida.** CONFIRMADO por
el verificador independiente. En 4 de los 10 eventos verificados, el lugar que encontró Nominatim
no es exactamente el de la fuente (Villa Estación por Bajada Estación en Carahue, Las Rocas I por
Las Rocas 2 en Angol, el humedal Las Obras por el sector con casas en Traiguén, población El Parque
ausente en Lumaco). Los errores de 500 m y 2.000 m los cubren, pero no son errores medidos.

**H-11. El arnés ya no puede leer la ficha completa.** CONFIRMADO. `renderDetalle()` de
`fA_harness_evaluar.js` se cae con `el.classList.contains is not a function` en
`traerRespuesta()` (`web/app.js:1053`), que llegó con el PR #1 del celular: el elemento falso del
arnés no tiene `contains`. Es un defecto del instrumento, no del visor; afecta a todo instrumento
que la use: `fA_detalle_sin_banda.js` y `vA_sondas.js`.
**Arreglado en esta rama, después del primer cierre** (pedido de la sesión que inició ésta, con el
OK de Nicolás): el elemento falso trae ahora `contains`, `closest`, `getBoundingClientRect` y
`scrollIntoView`, y el contexto `innerHeight`. Línea base roja en `h11_*_antes.txt` (los dos se
caían); después, `fA_detalle_sin_banda.js` da control OK, 552 puntos de borde y 0 detalles sin
explicación (`h11_fA_detalle_sin_banda_despues.txt`), y `vA_sondas.js` corre sus nueve sondas
(`h11_vA_sondas_despues.txt`). De paso apareció una trampa: `vA_sondas.js` no tiene `--control`;
lo tomaba como nombre de sonda, no corría ninguna y salía con 0. Ahora un nombre desconocido aborta.

## 5. Verificación de las fuentes

Dos investigadores reunieron los eventos (junio de 2023 por un lado; el resto por otro). Un
verificador con contexto limpio abrió de nuevo 10 fuentes elegidas y comprobó fecha, lugar, tipo
de agua y coordenada: **5 confirmadas y 5 parciales, ninguna refutada**. Las parciales cambiaron la
clasificación: Traiguén (Las Obras), Pucón (Menetúe), Pitrufquén (Comuy) y Carahue (Isla Lolocura,
2024) eran órdenes de evacuación o aislamiento, no agua en viviendas, y salieron del núcleo; en
Las Rocas la cifra de 40 viviendas no está en la nota citada. Detalle en
`verificacion_fuentes_muestra.json`. Los otros 38 eventos no se verificaron por segunda vez: su
clasificación sale de la paráfrasis del investigador.

Fuentes que fallaron: las notas antiguas de senapred.cl redirigen a la portada (se leyeron en
Wayback); los PDF del Diario Oficial no se leen por WebFetch (se extrajo el texto con pypdf); no se
encontró nada confirmable para 2025, 2019, 2014 ni 2008, ni marejadas en la costa.

## 6. Instrumento D1 corregido (`fA_veredicto_censo.js`)

`decisor()` deducía la regla que puso el titular a partir de los campos: si había `r.borde`,
devolvía «banda de borde». Desde F-105 (15-nov) un registro grave titula aunque haya borde cerca,
así que D1 contaba como «borde rebaja alto a medio» a gente cuyo titular ya decía «Tu sector tiene
registro de inundaciones», nivel alto. Ahora lee `r.decide` y aborta ante una regla desconocida.

| Paso | Resultado | Archivo |
|---|---|---|
| Línea base roja | caso nuevo «D1 ya no ocurre (F-105)»: FALLA con el decisor viejo | `d1_control_antes.txt` |
| Arreglo | 10 de 10 OK | `d1_control_despues.txt` |
| Censo, mismo insumo, antes | D1: 475 personas, 12 unidades; el ejemplo ya decía «Tu sector tiene registro», nivel alto | `d1_censo_antes.txt` |
| Censo, después | D1: 0. «D puntos (alto)» sube exactamente 475. Además, 124 personas en campamento que el decisor viejo contaba como «nada» pasan a «campamento MINVU» | `d1_censo_despues.txt` |

## 7. Los instrumentos

| Instrumento | Qué mide | Cómo sabría que se equivoca |
|---|---|---|
| `tools/auditoria/vH_validacion_historica.js` | Qué dice cada capa y qué titular da `evaluar()` real en cada evento y en su círculo de error | `--control`: 11 casos (Angol AR-2a acierta con A; el mar omite sin capas; un polígono de radar sintético sólo cuenta en su ventana; círculo de error; evento sin `error_m` rechazado). Cuatro mutaciones caen por aserción (`vH_mutaciones.txt`) |
| `tools/auditoria/vH_tasa_base_capas.js` | Cobertura poblacional de cada capa y probabilidad del número de aciertos bajo la tasa base | `--control`: una capa que cubre la región da 100 %; la cola Poisson binomial se comprueba en dos casos exactos; aborta sin unidades censales |
| `tools/auditoria/fA_veredicto_censo.js` | Defectos de la lógica del veredicto sobre el censo | `--control` con D1 en dos casos, como D2 y D3b |

**Reproducir** (desde la raíz del repo; en un worktree, copiar antes el censo y `terreno.tif` del
checkout principal, que no están en git):

```bash
python tools/auditoria/fA_veredicto_censo.py --geoide GEOIDE_CAPA29_WGS84.geojson --salida PUNTOS.json
node tools/auditoria/vH_validacion_historica.js --control
node tools/auditoria/vH_validacion_historica.js docs/auditorias/2026-12-06-validacion-historica/eventos.json --censo PUNTOS.json --salida RES.json
node tools/auditoria/vH_tasa_base_capas.js --control PUNTOS.json
node tools/auditoria/vH_tasa_base_capas.js PUNTOS.json RES.json
```

`GEOIDE_CAPA29_WGS84.geojson` es `data/raw/geoide_minvu_araucania/capa_29.json` (Esri JSON en
EPSG:32719) pasado a GeoJSON en WGS84. El script lo pide en GeoJSON con `properties` y la capa cruda
no lo es: con la capa sin reproyectar, D6 daba 0 sin avisar. **Ahora el script se cae antes de
leer el censo** si la capa no es GeoJSON con `properties` o si algún vértice queda fuera del
recuadro de la región de `config/araucania.yaml` (`geoide_guarda_despues_utm.txt`: 11.861 de
11.861 vértices fuera). `--control` agrega cuatro casos (WGS84 se acepta; UTM, Esri crudo y
feature sin `properties` se rechazan; `geoide_guarda_control.txt`), y con la guarda apagada caen
tres por aserción.

## 8. Límites

- 23 eventos en el núcleo, con vecinos que no son independientes. Las proporciones son indicios,
  no tasas.
- Sólo se mide sensibilidad (¿marcó donde se inundó?). No se mide especificidad: no hay registro
  de lugares que **no** se inundaron, y sin eso no se sabe cuánto de lo que GORE marca es falsa
  alarma.
- La tasa base usa el punto representativo de cada unidad censal y la población entera ahí.
- El visor que se evaluó es el de main al 6-dic-2026 (`3444b8d`), con sus datos de hoy. Un evento
  de 2018 se juzga con capas de 2016 a 2026.

## 9. Propuesta, sin publicar: capa «inundaciones documentadas»

**Espera la aprobación de Nicolás. No se agregó nada al visor.**

- **Qué sería.** Una capa nueva y separada, E, con los eventos del grupo «agua confirmada»: hoy 25
  en la región (23 de confianza no baja y 2 de confianza baja, rotulados así).
- **Cómo se dibuja.** Un círculo del radio de su error, no un alfiler: un alfiler en el centro de
  Villa España afirma una precisión que la prensa no da.
- **Procedencia por punto.** Fecha, fenómeno, fuente con enlace, tipo de fuente (oficial o prensa),
  si la verificó un segundo lector y el error de ubicación.
- **Qué no haría.** No entra en `evaluar()` ni en el nivel: sería otra línea de la ficha («la
  prensa registró agua en viviendas de este sector el 2 de agosto de 2026»). Las órdenes de
  evacuación no entran, porque no prueban agua.
- **Por qué sirve.** Es la única capa que dice dónde llegó el agua antes del radar, y responde a
  H-02 y H-03 sin tocar la regla del titular.
- **Antes de publicarla**: verificar las 38 fuentes que no tuvieron segundo lector, reemplazar
  centroides por polígonos de villa donde existan, y decidir si nombrar villas por su nombre en un
  mapa público es aceptable.

## 10. Tabla de eventos

Grupos: «agua» = agua en viviendas o calles según la fuente; «evacuación» = sólo orden de
evacuación o aislamiento. Círculo: cuántos de los 17 puntos del círculo de error dan alto o medio.
En las capas: «dentro», la distancia al polígono más cercano si está a menos del error, «·» si no
hay nada a menos del error, «n/c» si la capa B no es comparable por la fecha. D: distancia al punto
crítico más cercano. El evento 2023-06-CC-02 (alerta amarilla en Curacautín, sin desborde) no tiene
coordenada y no está en la tabla. Licantén está en `eventos.json` como referencia fuera de la
región.

| Evento | Fecha | Comuna, lugar | Fenómeno | Grupo | ± m | Fuente | Titular (regla) | Círculo | A norm. | A deriv. | B | C GORE | C JRC | D más cercano |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2023-06-LQ-01 | 2023-06-23/2023-06-24 | Lonquimay, Localidad de Liucura, desborde del río Tralilhue | desborde | agua | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2023/06/24/intensas-lluvias-provocan-desborde-de-rios-y-graves-inundaciones-en-lonquimay.shtml) | omite (sindato, modelo) | 0/17 | · | · | n/c | dentro MEDIA | · | ninguno a 1,5 km |
| 2023-06-LQ-02 | 2023-06-23/2023-06-24 | Lonquimay, Población Cayunco y parroquia San Sebastián, pueblo de Lo... | desborde | agua | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2023/06/24/intensas-lluvias-provocan-desborde-de-rios-y-graves-inundaciones-en-lonquimay.shtml) | acierta (medio, registros) | 3/17 | · | · | n/c | dentro MEDIA | · | 368 m |
| 2023-06-LQ-03 | 2023-06-23/2023-06-24 | Lonquimay, Población Avutardas, pueblo de Lonquimay, desborde del rí... | desborde | agua | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2023/06/24/intensas-lluvias-provocan-desborde-de-rios-y-graves-inundaciones-en-lonquimay.shtml) | acierta (medio, registros) | 3/17 | · | · | n/c | dentro MEDIA | · | 368 m |
| 2023-06-LQ-04 | 2023-06-23/2023-06-24 | Lonquimay, Sector Matadero, salida hacia el camino a Troyo | anegamiento (causa no precisada) | agua (conf. baja) | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2023/06/24/intensas-lluvias-provocan-desborde-de-rios-y-graves-inundaciones-en-lonquimay.shtml) | acierta (medio, registros) | 3/17 | · | · | n/c | dentro MEDIA | · | 368 m |
| 2023-06-LQ-05 | 2023-06-23/2023-06-25 | Lonquimay, Sector El Naranjo, río El Naranjo; alcantarillas sobrepas... | anegamiento + corte de ruta | no es inundación | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2023/06/24/intensas-lluvias-provocan-desborde-de-rios-y-graves-inundaciones-en-lonquimay.shtml) | omite (sindato, nada) | 0/17 | · | · | n/c | · | · | ninguno a 1,5 km |
| 2023-06-LQ-06 | 2023-06-24/2023-06-29 | Lonquimay, Puentes colapsados en sectores Llanquén (puente Llanquén ... | corte de ruta | no es inundación | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2023/06/25/balance-del-sistema-frontal-en-la-araucania-11-personas-damnificadas-y-150-aisladas.shtml) | omite (sindato, nada) | 0/17 | · | · | n/c | · | · | ninguno a 1,5 km |
| 2023-06-CC-01 | 2023-06-24 | Curacautín, Sector Corralco, colapso de puente, 10 familias aisladas | corte de ruta | no es inundación | 500 | [enlace](https://web.archive.org/web/20230629215040/https://senapred.cl/monitoreo-por-evento-meteorologico-entre-las-regiones-de-valparaiso-y-los-rios/) | omite (sindato, nada) | 0/17 | · | · | n/c | · | · | ninguno a 1,5 km |
| 2023-06-MP-01 | 2023-06-24/2023-06-26 | Melipeuco, Ruta S-575 cortada por desborde del río Carén; 46 persona... | desborde (sobre ruta) + corte de ruta | no es inundación | 2000 | [enlace](https://web.archive.org/web/20230629215040/https://senapred.cl/monitoreo-por-evento-meteorologico-entre-las-regiones-de-valparaiso-y-los-rios/) | omite (sindato, nada) | 1/17 | · | · | n/c | a 1974 m | · | ninguno a 1,5 km |
| 2023-06-AN-01 | 2023-06-26 | Angol, Sector La Arcadia, desborde del río Malleco, 3 viviendas ... | desborde | agua | 500 | [enlace](https://www.soychile.cl/temuco/sociedad/2023/06/26/817437/desborde-rio-malleco-anego-viviendas.html) | débil (bajo, lejanos) | 6/17 | · | · | n/c | dentro MAXIMA | · | 530 m |
| 2023-06-CL-01 | 2023-06-25/2023-06-29 | Collipulli, Ruta R-235, sectores Maica Bajo, Quilquilcura y Lolenco | corte de ruta | no es inundación | 500 | [enlace](https://web.archive.org/web/20230629215040/https://senapred.cl/monitoreo-por-evento-meteorologico-entre-las-regiones-de-valparaiso-y-los-rios/) | débil (bajo, lejanos) | 7/17 | · | · | n/c | · | · | 565 m |
| 2023-06-PU-01 | 2023-06-24/2023-06-29 | Purén, Ruta R-436 Puntún-Melinchique (luego restablecida) y ruta... | corte de ruta | no es inundación | 500 | [enlace](https://web.archive.org/web/20230629215040/https://senapred.cl/monitoreo-por-evento-meteorologico-entre-las-regiones-de-valparaiso-y-los-rios/) | omite (sindato, nada) | 0/17 | · | · | n/c | · | · | ninguno a 1,5 km |
| 2023-06-CU-01 | 2023-06-25/2023-06-29 | Curarrehue, Ruta S-965 por socavón; ruta Relicura y Correo Viejo | corte de ruta (socavón) | no es inundación | 2000 | [enlace](https://web.archive.org/web/20230629215040/https://senapred.cl/monitoreo-por-evento-meteorologico-entre-las-regiones-de-valparaiso-y-los-rios/) | débil (bajo, lejanos) | 2/17 | · | · | n/c | dentro MEDIA | · | 534 m |
| 2023-06-PC-01 | 2023-06-25/2023-06-29 | Pucón, Ruta S-989, sector Tres Esquinas | corte de ruta | no es inundación | 500 | [enlace](https://web.archive.org/web/20230629215040/https://senapred.cl/monitoreo-por-evento-meteorologico-entre-las-regiones-de-valparaiso-y-los-rios/) | omite (sindato, modelo) | 0/17 | · | · | n/c | dentro MEDIA | · | ninguno a 1,5 km |
| 2026-ANG-01 | 2026-08-01/2026-08-02 | Angol, Villa La Arboleda (Villa Arboleda), sector El Rosario | desborde | agua | 500 | [enlace](https://www.24horas.cl/regiones/zona-sur/araucania/desborde-rio-rehue-vecinos-equipos-emergencia-evacuan-botes-angol) | acierta (alto, normativa) | 16/17 | dentro | dentro | · | dentro MAXIMA | · | 52 m |
| 2026-ANG-02 | 2026-08-02/2026-08-05 | Angol, Villa Santa Teresita, sector El Rosario | desborde | agua | 500 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/03/inundaciones-perdidas-y-anegamientos-los-estragos-del-sistema-frontal-en-angol.shtml) | acierta (alto, normativa) | 15/17 | dentro | dentro | · | dentro MAXIMA | · | 97 m |
| 2026-ANG-03 | 2026-08-02/2026-08-03 | Angol, Villa España | desborde | agua | 500 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/03/inundaciones-perdidas-y-anegamientos-los-estragos-del-sistema-frontal-en-angol.shtml) | débil (bajo, lejanos) | 4/17 | a 72 m | a 69 m | · | dentro MAXIMA | · | 727 m |
| 2026-ANG-04 | 2026-08-02/2026-08-03 | Angol, Villa Los Ríos, sector El Rosario | desborde | agua | 500 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/03/inundaciones-perdidas-y-anegamientos-los-estragos-del-sistema-frontal-en-angol.shtml) | acierta (alto, registros) | 14/17 | a 31 m | a 24 m | · | dentro MAXIMA | · | 138 m |
| 2026-ANG-05 | 2026-08-02/2026-08-03 | Angol, Las Rocas 2 (Condominio Villa Las Rocas) | desborde | agua | 500 | [enlace](https://www.latercera.com/nacional/noticia/angol-bajo-el-agua-vecinos-denuncian-que-la-alerta-sae-llego-hasta-7-horas-despues-de-que-el-rio-inundo-sus-casas/) | débil (bajo, lejanos) | 3/17 | a 228 m | a 239 m | · | dentro MAXIMA | · | 1116 m |
| 2026-CAR-01 | 2026-08-03/2026-08-05 | Carahue, Villa Estación, sector más bajo de Carahue a orillas del ... | desborde | agua | 500 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/05/sistema-frontal-en-la-araucania-mantiene-mas-de-4-500-aislados-en-carahue-y-ruta-a-pitrufquen-cerrada.shtml) | acierta (medio, registros) | 13/17 | · | · | · | dentro MAXIMA | dentro | 234 m |
| 2026-CAR-02 | 2026-08-03/2026-08-05 | Carahue, Villa Damas | desborde | agua | 500 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/05/sistema-frontal-en-la-araucania-mantiene-mas-de-4-500-aislados-en-carahue-y-ruta-a-pitrufquen-cerrada.shtml) | omite (sindato, modelo) | 1/17 | · | · | a 242 m | dentro MAXIMA | dentro | ninguno a 1,5 km |
| 2026-CAR-03 | 2026-08-03 | Carahue, Villa Portales | desborde | evacuación | 500 | [enlace](https://www.cooperativa.cl/noticias/pais/tiempo/sistema-frontal-casas-bajo-el-agua-socavones-y-miles-de-afectados/2026-08-03/202321.html) | débil (bajo, lejanos) | 4/17 | · | · | · | dentro MEDIA | a 208 m | 623 m |
| 2026-CAR-04 | 2026-08-04/2026-08-05 | Carahue, Sector Taife, entre Nueva Imperial y la costa, antes de C... | desborde | agua | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/05/sistema-frontal-en-la-araucania-mantiene-mas-de-4-500-aislados-en-carahue-y-ruta-a-pitrufquen-cerrada.shtml) | débil (bajo, lejanos) | 4/17 | · | · | a 42 m | dentro MAXIMA | dentro | 1021 m |
| 2026-CAR-05 | 2026-08-05 | Carahue, Imperialito | desborde | agua | 2000 | [enlace](https://www.cooperativa.cl/noticias/pais/tiempo/sistema-frontal-casas-bajo-el-agua-socavones-y-miles-de-afectados/2026-08-03/202321.html) | débil (bajo, lejanos) | 4/17 | · | · | a 371 m | dentro MAXIMA | dentro | 1346 m |
| 2026-LUM-01 | 2026-08-03 | Lumaco, Sector Cancha Carrera y población El Parque, junto al río... | desborde | agua | 500 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/03/piden-evacuar-dos-sectores-de-lumaco-por-desborde-de-rio-en-la-araucania.shtml) | débil (bajo, lejanos) | 6/17 | · | · | a 119 m | dentro MEDIA | · | 651 m |
| 2026-PUR-01 | 2026-07-30/2026-07-31 | Purén, Sector Tranamán | desborde | agua | 2000 | [enlace](https://www.diariooficial.interior.gob.cl/publicaciones/2026/08/12/44523/01/2850488.pdf) | débil (bajo, lejanos) | 3/17 | · | · | · | dentro MAXIMA | · | 547 m |
| 2026-PUR-02 | 2026-07-30/2026-07-31 | Purén, Sector La Isla | desborde | agua | 2000 | [enlace](https://www.diariooficial.interior.gob.cl/publicaciones/2026/08/12/44523/01/2850488.pdf) | acierta (alto, registros) | 2/17 | · | · | a 1093 m | dentro MAXIMA | · | 283 m |
| 2026-PUR-03 | 2026-07-30/2026-07-31 | Purén, Sector El Valle | desborde | agua | 2000 | [enlace](https://www.diariooficial.interior.gob.cl/publicaciones/2026/08/12/44523/01/2850488.pdf) | omite (sindato, modelo) | 1/17 | · | · | a 265 m | dentro MEDIA | · | ninguno a 1,5 km |
| 2026-TRA-01 | 2026-07-31 | Traiguén, Sector Las Obras (humedal urbano Las Obras) | desborde | evacuación | 500 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/07/31/por-desborde-de-humedales-y-rio-ordenan-evacuar-sector-las-obras-en-traiguen-50-familias-afectadas.shtml) | acierta (alto, normativa) | 7/17 | dentro | · | · | dentro MEDIA | · | 535 m |
| 2026-TEM-01 | 2026-08-01 | Temuco, Villa Las Tranqueras | anegamiento | agua | 3000 | [enlace](https://cooperativa.cl/noticias/pais/tiempo/cuatro-dias-bajo-el-sistema-frontal-dos-fallecidos-mas-de-6-mil/2026-07-30/142152.html) | omite (sindato, nada) | 2/17 | a 141 m | · | · | a 212 m | · | ninguno a 1,5 km |
| 2026-PLC-01 | 2026-07-30/2026-08-04 | Padre Las Casas, Sectores Coipulafquén y Llamaico | desborde | agua (conf. baja) | 3000 | [enlace](https://cooperativa.cl/noticias/pais/tiempo/cuatro-dias-bajo-el-sistema-frontal-dos-fallecidos-mas-de-6-mil/2026-07-30/142152.html) | débil (bajo, lejanos) | 2/17 | · | · | · | dentro MAXIMA | · | 936 m |
| 2026-NIM-01 | 2026-07-30/2026-08-18 | Nueva Imperial, Distintos sectores de la comuna (no nombrados) | anegamiento | agua | 10000 | [enlace](https://www.diariooficial.interior.gob.cl/publicaciones/2026/08/28/44536/01/2861179.pdf) | acierta (medio, registros) | 3/17 | a 284 m | · | a 1483 m | a 359 m | dentro | 399 m |
| 2026-TOL-01 | 2026-08-04/2026-08-05 | Toltén, Ruta Toltén-Pitrufquén, sector Pocoyán aislado entre dos ... | corte de ruta | no es inundación | 3000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/08/05/sistema-frontal-en-la-araucania-mantiene-mas-de-4-500-aislados-en-carahue-y-ruta-a-pitrufquen-cerrada.shtml) | débil (bajo, lejanos) | 1/17 | · | · | · | dentro MAXIMA | dentro | 942 m |
| 2026-LUM-02 | 2026-08-03 | Lumaco, Población Las Encinas | remoción/aluvión | no es inundación | 500 | [enlace](https://cooperativa.cl/noticias/pais/tiempo/cuatro-dias-bajo-el-sistema-frontal-dos-fallecidos-mas-de-6-mil/2026-07-30/142152.html) | acierta (medio, registros) | 14/17 | · | · | · | dentro MEDIA | · | 301 m |
| 2026S-CUN-01 | 2026-09-24 | Cunco, Villa García (y sector Río Negro) | desborde | evacuación | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/09/24/piden-evacuar-dos-sectores-en-cunco-y-uno-en-gobea-por-desborde-de-rios.shtml) | omite (sindato, modelo) | 0/17 | · | · | n/c | dentro MEDIA | · | ninguno a 1,5 km |
| 2026S-GOR-01 | 2026-09-24 | Gorbea, Localidad de Lastarria | desborde | evacuación | 2000 | [enlace](https://www.biobiochile.cl/noticias/nacional/region-de-la-araucania/2026/09/24/piden-evacuar-dos-sectores-en-cunco-y-uno-en-gobea-por-desborde-de-rios.shtml) | omite (sindato, nada) | 0/17 | · | · | n/c | · | · | ninguno a 1,5 km |
| 2026S-CUR-01 | 2026-09-24 | Curarrehue, Sector Reigolil | desborde | evacuación | 2000 | [enlace](https://radio.uchile.cl/2026/09/24/sistema-frontal-provoca-desbordes-en-la-araucania-senapred-ordena-evacuaciones-en-curarrehue-y-pucon/) | omite (sindato, modelo) | 0/17 | · | · | n/c | dentro MEDIA | · | ninguno a 1,5 km |
| 2026S-PUC-01 | 2026-09-24 | Pucón, Sector Menetué (uno de seis sectores evacuados: La Fortun... | desborde | evacuación | 2000 | [enlace](https://radio.uchile.cl/2026/09/24/sistema-frontal-provoca-desbordes-en-la-araucania-senapred-ordena-evacuaciones-en-curarrehue-y-pucon/) | débil (bajo, lejanos) | 1/17 | · | · | n/c | a 266 m | · | 1229 m |
| 2024-CAR-01 | 2024-06-14 | Carahue, Isla Lolocura (con Taife Chico y Grande y Pozo de Pancul) | desborde | evacuación | 2000 | [enlace](https://www.cnnchile.com/pais/alerta-roja-pitrufquen-carahue-senapred/) | omite (sindato, modelo) | 3/17 | · | · | n/c | dentro MAXIMA | dentro | ninguno a 1,5 km |
| 2024-PIT-01 | 2024-06-14 | Pitrufquén, Sector Comuy | desborde | evacuación | 2000 | [enlace](https://www.cnnchile.com/pais/alerta-roja-pitrufquen-carahue-senapred/) | omite (sindato, modelo) | 1/17 | · | · | n/c | dentro MAXIMA | a 223 m | ninguno a 1,5 km |
| 2024-TSC-01 | 2024-06-28 | Teodoro Schmidt, Sector Isla Licán | desborde | evacuación | 2000 | [enlace](https://www.meganoticias.cl/nacional/451404-alerta-teodoro-schmidt-sector-region-araucania-desborde-rio-estero-comuna-teodoro-schmidt-brk-28-06-2024.html) | omite (sindato, modelo) | 2/17 | · | · | n/c | dentro MAXIMA | dentro | ninguno a 1,5 km |
| 2024-FRE-01 | 2024-06-27 | Freire, Sector Rucahue Quepe | desborde | agua | 3000 | [enlace](https://www.cooperativa.cl/noticias/site/artic/20240627/pags-amp/20240627113144.html) | acierta (alto, registros) | 2/17 | · | · | n/c | · | · | 213 m |
| 2024-PIT-02 | 2024-06-27 | Pitrufquén, Sector Filoco - Los Galpones | desborde | agua | 2000 | [enlace](https://www.cooperativa.cl/noticias/site/artic/20240627/pags-amp/20240627113144.html) | omite (sindato, nada) | 0/17 | · | · | n/c | a 18 m | · | ninguno a 1,5 km |
| 2024-GAL-01 | 2024-06-27 | Galvarino, Sector Rinconada de Quinahue | desborde | evacuación | 3000 | [enlace](https://www.cooperativa.cl/noticias/site/artic/20240627/pags-amp/20240627113144.html) | omite (sindato, modelo) | 1/17 | · | · | n/c | dentro MEDIA | · | ninguno a 1,5 km |
| 2024-LON-01 | 2024-06-27/2024-06-28 | Loncoche, Sectores urbanos de Loncoche (no nombrados) | desborde | agua | 2000 | [enlace](https://www.latercera.com/nacional/noticia/declaran-alerta-roja-para-la-comuna-de-loncoche-por-desborde-del-rio-las-cruces-que-inundo-viviendas/U6IRPOCJAVGQLGV7GZZ7DUHYG4/) | débil (bajo, lejanos) | 4/17 | a 412 m | · | n/c | a 269 m | · | 703 m |
| 2021-TOL-01 | 2021-06-02 | Toltén, Comuna de Toltén (sin sectores nombrados) | desborde | agua | 10000 | [enlace](https://www.emol.com/noticias/Nacional/2021/06/02/1022733/Alerta-Roja-Tolten-desbordes-damnificados.html) | omite (sindato, nada) | 0/17 | a 7539 m | · | n/c | a 5921 m | a 6475 m | ninguno a 1,5 km |
| 2018-TEM-01 | 2018-06-27/2018-06-28 | Temuco / Padre Las Casas, Puente ferroviario sobre el río Cautín | corte de ruta | no es inundación | 100 | [enlace](https://www.emol.com/noticias/Nacional/2018/06/28/911429/Lluvias-en-La-Araucania-dejan-8600-aislados-y-en-Temuco-colapsa-puente-sobre-rio-Cautin.html) | acierta (alto, normativa) | 17/17 | dentro | · | n/c | dentro MEDIA | · | 144 m |
