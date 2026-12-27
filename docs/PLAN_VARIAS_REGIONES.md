# Plan: de una región a varias, partiendo por Ñuble

Escrito el 25-dic-2026. **Aprobado por Nicolás el 25-dic-2026.** Etapas 1 a 4 hechas (la 3 y la 4 el 26-dic-2026); la 5, Biobío, está en el PR 18.

## 1. Qué cambia para quien decide sobre un terreno

Hoy, quien consulta un terreno en Chillán recibe «fuera del alcance». Con este plan escribe el lugar o usa su ubicación, el
visor reconoce la región y baja sólo los datos de esa. Las capas siguen separadas y cada región dice qué le falta: Ñuble no
tendrá el modelo a 35 m que tiene La Araucanía, y eso va escrito en la ficha.

## 2. Qué hay en cada región (medido hoy en los servicios)

| | La Araucanía | Ñuble | Biobío |
|---|---:|---:|---:|
| Comunas (INE) | 32 | 21 | 33 |
| Personas, Censo 2024 | 1.003.546 | 508.206 | 1.606.060 |
| Puntos SENAPRED 2026, desborde y quebradas | en el visor | 379 | 532 |
| Polígonos del MINVU, todas las amenazas (capa nacional) | 122 | 193 | 1.199 |
| De esos, los que nombran inundación, anegamiento, quebradas o napas | | **111** | **531** |
| Modelo regional a 35 m | sí | no | no |

Las personas son manzanas más entidades, sin sumar las aldeas, que ya vienen en las manzanas.

- **Ñuble es más chico de lo que parecía.** De sus 193 polígonos, 78 son de incendio forestal, 4 de pendientes o de incendio
  con remoción y 111 de agua: 73 de anegamiento, 1 de anegamiento con remoción y 37 de inundación. El anegamiento es otro
  fenómeno y va con su etiqueta.
- En Biobío, 82 de los 531 son de inundación litoral (mar, no río) y 134 mezclan inundación con otra amenaza.
- GeoIDE, la fuente que manda desde noviembre, tiene servicio propio para las dos regiones. En Ñuble, una búsqueda por texto
  da cerca de 112 zonas de agua en 6 comunas: Bulnes, Chillán, Chillán Viejo, Cobquecura, Coelemu y Pemuco. Chillán Viejo
  aparece en dos capas y puede haber repetidas. El número final sale de revisar zona por zona, como se hizo en La Araucanía.
- El plan intercomunal de Chillán y Chillán Viejo está en vectorial, pero ninguna de sus 100 zonas nombra inundación.
- Sentinel-1 pasó sobre **el 100 % de Ñuble el 26-jun-2023 y el 25-ago-2023** (órbita 91), con referencias de la misma
  órbita antes de cada fecha. Falta confirmar con reportes cuántos días después del máximo fueron esas pasadas.

## 3. Cuánto baja cada celular

| | Medido o estimado | La Araucanía | Ñuble | Biobío |
|---|---|---:|---:|---:|
| Programa y tipografías, comunes a todas | medido | 0,4 MB | 0,4 MB | 0,4 MB |
| Mapa de calles base, se baja solo | La Araucanía medido, el resto estimado | 2,6 MB | 1,8 MB | 2,3 MB |
| Datos de la región | La Araucanía medido, el resto estimado | 1,3 MB | 0,5 a 1 MB | 1 a 2 MB |
| **Primera visita** | | **4,3 MB** | **cerca de 3 MB** | **4 a 5 MB** |
| Detalle de calles completo (en el servidor; cada persona guarda su zona) | igual | 13,9 MB | 8,7 MB | 17,6 MB |

Cómo se estimó: se midió el peso de las teselas en Protomaps para cada región y se aplicó la reducción real de La Araucanía al
quitar capas que no usamos (queda 27 % de la base y 68 % del detalle). El error puede ser de 20 a 30 %: Biobío es más urbano.
El número exacto sale al generar el archivo.
**Ya generado: Ñuble, 1,6 MB de base y 7,0 MB de detalle; Biobío, 2,2 MB y 13,2 MB.**

La carpeta publicada pasa de 49 MB a unos 90 MB con las tres regiones. GitHub Pages admite 1 GB.

**Por qué no un solo mapa para las tres:** cada persona bajaría 6,7 MB de mapa base en vez de unos 2 MB, justo quien puede tener
mala señal.

## 4. Cómo se ordena

### Configuración

- `config/regiones/araucania.yaml`, `nuble.yaml` y `biobio.yaml`: nombre, código, recuadro, husos UTM, provincias, crecidas,
  años de los planes, correcciones de nombres y las tablas de zonas de GeoIDE (hoy están dentro del script 06).
- `config/comun.yaml`: lo que no depende de la región, como las causas de SENAPRED y los umbrales del radar.
- `comun.py` entrega las rutas de cada región. Los scripts reciben `--region`; sin ella, La Araucanía, para que los comandos
  que ya están documentados sigan sirviendo. La primera línea de cada corrida dice qué región es.

### Archivos

| Hoy | Después |
|---|---|
| `data/processed/..._araucania.geojson` y carpetas sin región | `data/processed/<region>/...` |
| `data/processed/sar/<evento>/` | `data/processed/<region>/sar/<evento>/` |
| `web/data/...` | `web/data/<region>/...`, más `web/data/regiones.json` |

La carpeta por región evita el peor error posible: que una corrida de Ñuble pise un archivo de La Araucanía sin avisar. También
resuelve la caché del radar, que se invalida al cambiar el recuadro.

Se adaptan los scripts que Ñuble usa: 01, 02, 05, 06, 14, 16, 19, 21, 22, 24, 27 y 29. Los hechos a mano para La Araucanía
(04, 08, 10, 11, 15, 18, 20, 23, 25 y 28) sólo cambian de ruta y rechazan otra región con un mensaje.

### Visor

- **Selector con texto** en la cabecera: «Región: La Araucanía / Ñuble». También entra por enlace (`?region=nuble`), para
  compartir una ficha.
- **La primera vez** pregunta la región, o la deduce del lugar escrito o de la ubicación, sin enviar nada afuera.
- **Una comuna de otra región** no da «fuera del alcance»: ofrece cambiar de región. En el borde manda el límite del INE.
- **Quien ya usa el visor** sigue en La Araucanía, con sus zonas guardadas intactas. El programa sin señal recuerda qué
  regiones bajó cada persona y, al actualizar, renueva sólo esas. Si una descarga falla, conserva la copia anterior.
- **Cada crecida va aparte, con su fecha.** Las de junio y agosto de 2023 no se unen en una mancha.
- **Los modelos no suben el nivel en Ñuble.** Los pesos por capa se midieron con inundaciones de La Araucanía y no se
  trasladan. Se muestran, y la ficha dice que ahí no están comprobados.
- `que-hacer.html` tiene párrafos propios de La Araucanía (catástrofe declarada, subsidios): se marcan por región.

## 5. Etapas

| # | Etapa | Toca el visor publicado | Cómo se comprueba |
|---|---|---|---|
| 1 | Separar configuración y rutas; La Araucanía se muda sin cambiar ningún dato | sí, sólo rutas | huella (sha256) de cada archivo de datos igual antes y después; suite completa |
| 2 | Datos de Ñuble: 16, 24, 01, 05, 06, 27, y después 14 | no | suite de datos por región; cada conteo contra el servicio; zonas de GeoIDE leídas una por una |
| 3 | Selector y descarga sin señal por región | sí | navegador en computador y celular; actualizar desde la v41 y seguir sin señal |
| 4 | Pull request sin unir, con lo que falta en Ñuble por escrito | no | revisión de Nicolás |
| 5 | Biobío, en otro pull request, con el mismo camino | sí | lo mismo |

Si hay que cortar, se corta entre etapas: cada una deja el sitio funcionando.

## 6. Riesgos

| Riesgo | Qué se hace |
|---|---|
| Quien tiene el visor guardado se queda sin datos al actualizar | Prueba propia: instalar la v41, actualizar, cortar la señal y consultar |
| Un nombre de comuna escrito distinto deja a la comuna muda. El INE y SENAPRED escriben «Trehuaco»; otras fuentes, «Treguaco» | El script se detiene si un nombre no está en la lista del INE; la corrección queda anotada |
| 34 puntos de SENAPRED en Ñuble traen código en vez de nombre | Ya lo resuelve el script 01; se cuenta que no se pierda ninguno |
| Ñuble queda con más «sin dato» y se lee como «no se inunda» | La ficha dice qué capa falta en esa región y a quién pedirla |
| Enlaces a archivos viejos de `web/data/` | Los enlaces de descarga conservan su dirección |

## 7. Decisiones

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | ¿Se aprueba este orden de etapas? | Sí |
| 2 | ¿Un visor con selector, bajando sólo la región elegida? | Sí: unos 3 MB en Ñuble en vez de cerca de 11 MB por las tres |
| 3 | La primera vez, ¿preguntar la región o abrir en La Araucanía? | Preguntar: abrir en otra región confunde a quien busca un terreno en Ñuble |

## 8. Etapa 3: diseño, ya escrito

Escrito el 26-dic-2026 en `web/region.js`, `web/sw.js` y `web/app.js`; lo prueba `tests/auditoria_regiones.py`. En qué se
apartó del diseño, y por qué:
- **La herencia va primero.** Al actualizar se copian los datos de la caché vieja antes de pedir los nuevos, y no sólo los que
  no se puedan bajar: así, si la descarga se corta, no se pierde nada.
- **Si falta una pieza del programa, la instalación falla a propósito** y sigue la versión anterior completa. Antes se instalaba
  igual y borraba la anterior.
- **Sólo se borran cachés propias.** El dominio aloja otros sitios, y hasta la v42 el visor borraba también las de ellos.
- Una segunda señal de que alguien ya usaba el visor: la preferencia de mapa base guardada. La caché vieja sola no basta, porque
  puede borrarse mientras la página carga.
- Un enlace con `?region=` vale para esa pestaña y no cambia la región que la persona había elegido.

**`web/region.js`**, nuevo, cargado antes de `fondo.js`, `app.js` y `catalogo.js`:
- Región elegida: `?region=` primero, después `localStorage` (`riesgomapas.region`). Define `REGION`, `REGION_ID` y `DATOS`
  (`data/<region>/`), que hoy están fijos en `app.js`, `fondo.js` y `catalogo.js`.
- Sin región elegida, mirar `caches.keys()`: si hay `riesgomapas-v<42 o menos>-app`, esa persona ya usaba el visor y sigue en
  La Araucanía. Si no hay nada, preguntar: botones, campo de comuna o ubicación.
- Cambiar de región recarga la página: evita que queden datos de la anterior. Lo que se estaba consultando viaja en
  `sessionStorage` y se borra al leerlo. **Nunca en la dirección**: quedaría en los registros del servidor (REGLAS §7.5).

**`web/sw.js`**:
- El armazón va en la caché con versión. Los datos, en `riesgomapas-region-<id>`, sin versión en el nombre: al actualizar se
  vuelve a pedir cada archivo y sólo se reemplaza el que llegó bien.
- Al instalar: renovar las regiones que ya tienen caché. Si hay una caché de la versión 42 o anterior, crear la de La Araucanía
  y copiar de la vieja (`data/X` a `data/araucania/X`) lo que no se pueda bajar.
- La página avisa su región con `postMessage` y el service worker baja lo que falte. Al leer datos de una región sin caché
  propia, no crearla: mirar un borde no es elegirla.
- Las navegaciones se guardan y se buscan sin `?region=`.

**`web/app.js`**:
- `renderFuera`: probar el punto contra los límites de las otras regiones y ofrecer «Ver este punto en Ñuble». Los recuadros se
  traslapan, así que decide el límite del INE.
- `buscar` y las sugerencias: reconocer las comunas de otras regiones antes de preguntar al geocodificador.
- Capas que la región no tiene: esconder su casilla (planos, láminas, modelo regional, documentadas, campamentos), y que
  «Encender todo» las salte.
- Satélite: `sar/indice.json` trae `eventos` cuando hay más de una crecida. Una cifra, una nota y un tono por crecida; en la
  ficha, decir en cuál vio agua y en cuál pasó y no vio. El caso de Angol sólo se cuenta en La Araucanía.
- `laminas_buscadas: false`: decir «falta abrir los documentos», nunca «no encontramos láminas».
- Agregar a la configuración cómo se nombra la región en una frase: «de La Araucanía», «de Ñuble», «del Biobío».

**Otros**: `documentos.html` sin planes ni originales en Ñuble; `que-hacer.html` es una página sin JavaScript a propósito, así que
sus párrafos de La Araucanía se rotulan con texto; `29_descargas.py --region nuble` escribe en `web/descargas/nuble/`; las zonas
guardadas llevan su región, y las antiguas son de La Araucanía; el arnés `tools/auditoria/fA_harness_evaluar.js` tiene que
cargar también `regiones.js` y `region.js`.

**Prueba que no puede faltar**: instalar la versión publicada, guardar una zona, actualizar, cortar la señal y consultar.

## 9. Después de la etapa 3

- Digitalizar el plano PRICH-R de Chillán y Chillán Viejo (INVENTARIO §1.2f): es norma vigente y el MINVU no la publica.
- Año de cada plan de Ñuble: hecho el 26-dic-2026, por capa y con su documento (`INSTRUMENTO_DE_CAPA` en
  `scripts/geoide_nuble.py`; INVENTARIO §1.2f). El nombre de las capas de `PRC_NUBLE` no basta: el de Coelemu lleva la fecha
  de una modificación.
