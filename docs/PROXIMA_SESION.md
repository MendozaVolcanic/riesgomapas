# Continuar riesgomapas: prompt para la próxima sesión

## Estado al 28-dic-2026, sesión 9: v52 en `claude/s9-documentos-biobio`

La v52 está probada y en el [PR 33](https://github.com/MendozaVolcanic/riesgomapas/pull/33), a la espera del sí de Nicolás para unir. El sitio publicado sigue en v51 (`ef4d307`).

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Documentos del Biobío | hecho: 172 abiertos, 79 páginas con mapa, miradas una por una | `config/laminas_revisadas_biobio.yaml`, script 42, `tests/test_documentos_biobio.py` |
| Florida, Tucapel y Alto Biobío | vueltos a mirar: Florida (2007) y Ralco (1999) tienen plan, sin zona inundable dibujada | `docs/INVENTARIO_FUENTES.md` §1.2f; originales en `data/raw/levantamiento_2026-12_portal-biobio/` |
| Zonas sin año | de 130 quedan 7, todas del seccional El Venado (San Pedro de la Paz) | `INSTRUMENTO_DE_CAPA` e `INSTRUMENTO_LEIDO` en `scripts/geoide_*.py` |
| Loncoche dice cada cuánto se inunda cada zona | hecho | ordenanza en el Diario Oficial del 14-ene-1991 |
| Aviso y reintento si se corta la red al cargar | hecho | `Arranque` en `web/index.html` y `web/documentos.html` |
| Pruebas de la v52 | celular 153, computador 302, regiones 61, sin hallazgos; pytest 334 aprobadas; datos 172, sin hallazgos altos | `D:\claude\riesgomapas\s9\v52b-*.log` |
| Revisión de todos los mapas, capa por capa | hecha en las tres regiones, a la vista y con datos | capturas en `D:\claude\riesgomapas\s9\mapas\` y `mapas2\` |
| Huella del satélite sin los lagos | hecho: La Araucanía de 4.303 a 3.722 ha (eran Colico y Villarrica); Ñuble, 31 ha menos sumando órbitas | `scripts/43_huella_sin_lagos.py`, `tests/test_huella_sin_lagos.py` |
| Leyenda que no calzaba con el mapa | hecho: tonos, modelo mundial en oliva, crecidas con nombre, campamentos de lejos | `tests/auditoria_e2e.py` |
| Sesiones viejas de riesgomapas | 13 archivadas, con todas sus ramas subidas y unidas | pedido por Nicolás el 27-dic-2026 |

### b. Decisiones

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Unir la v52, que publica el sitio | Sí, si las pruebas están en verde | 28-dic |
| 2 | ¿Dónde se respalda `data/raw/`? | Un disco externo. Pesa 7,5 GB y está sólo en C:, que tiene 15 GB libres | 27-dic |
| 3 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos | 25-dic |
| 4 | ¿Quiénes son las 3 a 5 personas que prueban el visor? | Gente que esté por comprar o construir. Es lo que más falta | 26-dic |
| 5 | ¿Quién firma las solicitudes de información? | Alguien que no trabaje en un organismo público, partiendo por Freire | 25-dic |
| 6 | ¿Se muestra la capa de campamentos? | Dejarla apagada hasta probar con personas | 27-dic |
| 7 | Espacio en C: | Preguntado el 27-dic, sin respuesta: no se borró nada. Lo de este proyecto que se puede volver a generar son 3,7 GB de radar en `data/processed/*/sar` | 27-dic |

Las sesiones de otros proyectos no se archivan desde aquí: Nicolás eligió sólo riesgomapas. El SHOA sigue aprobado.

### c. Lo aprendido

- **El límite urbano no siempre es del plan que trae la zona.** Horcones habría salido de 1988 y es de 2014; Nacimiento, de 2015 y es de 2009. Hay que leer la publicación.
- El detector de láminas perdía 1 de cada 6 mapas: los que comparten página con mucho texto. Aparecieron buscando los títulos de figura.
- El portal de planes (`portalipt-api.minvu.cl`, región 08) resuelve en un minuto lo que se daba por perdido. Para Ñuble no se ha consultado entero.
- **El programa nuevo puede encontrarse con la página vieja guardada.** `app.js` no puede depender de algo escrito en `index.html` sin preguntar si existe.
- Lo que se arregla a mano en un dato publicado se pierde al volver a correr su script: pasó con Cobquecura. El arreglo va en el script.
- Mirar los mapas encontró lo que 300 comprobaciones no veían: una inundación dibujada dentro de un lago.
- **Qué trabó:** la fila de pruebas, ocupada por otros proyectos, y el tamaño de la sesión.

### d. Problemas abiertos, por valor

1. **Yungay, listo para hacer.** `x_VFAnteproyecto_Estudios_Técnicos_PRC_Yungay/Estudios Técnicos/ESTUDIO FUNDADO DE RIESGOS.pdf`, en `data/raw/levantamiento_2026-12_puntos-ciegos/nuble-araucania/eae/yungay/`. Página 50, desborde de cauce; página 52, anegamiento; página 60, barro. Una imagen por página, cuadrícula UTM 18S WGS84 cada 2 km con rótulos, y un recuadro aparte con Campanario. Modelo: `scripts/38_pinto_estudio.py`. Antes, leer qué clases toma el plan como área de riesgo, y comprobar con calles.
2. **Quilleco**: planos propuestos con «áreas de riesgo de inundación» y cuadrícula (`04_Anteproyecto-Planos_PRC_Quilleco_1.pdf.pdf`, páginas 1 y 2). Hoy la comuna no tiene nada en el mapa.
3. **Documentos de Ñuble**: 130, 1,6 GB, sin abrir. `python scripts/42_abrir_documentos.py --region nuble --bajar`, y seguir igual que en Biobío. Buscar también los títulos de figura.
4. Lebu, página 64 de su estudio: desborde del río para 10 a 200 años. Contulmo, página 114. Comparar con lo que ya publica el MINVU antes de dibujar.
5. El Venado: 7 zonas sin año. El sitio de la Municipalidad de Antuco no responde; ahí estaría su estudio de riesgo.
6. PRICH-R: unas 1.800 ha fuera de sus comunas, con aviso. Nacimiento, 114 ha sin nombre. El límite de Quirihue.
7. Después del script 32 en Ñuble hay que correr el 38. Después del 06 en La Araucanía, el 25: si no, Lumaco queda con el estado de otro trámite.
8. `test_fondo_mapa.py` falla si corre después de `test_tsunami_shoa.py`. `pC_capas_se_entienden.py` se cuelga a veces.
9. Safari en iPhone y Google Earth, sin probar.
10. **Capas encimadas en la costa.** En Vegas de Itata (-72.839, -36.393) se juntan seis y los colores ya no se parecen a la leyenda; también en Puerto Saavedra y Galvarino. Decidir cuáles se prenden solas.
11. Estudio del Itata: la mancha termina en recta al este y al sur (-36.411) sin avisar. Confirmar si es el límite del estudio y decirlo, como en el tsunami.
12. Modelo mundial: pinta ríos fuera de la región (23.000 a 28.000 ha en La Araucanía). Recortarlo al límite en el script 02.
13. Puerto Saavedra (-73.4005, -38.7946): la zona del plan tiene forma de U y deja parte de la costanera sin color. Comparar con el plano original.
14. Los pesos de las capas se calcularon con la huella que incluía los lagos. Volver a medir.
15. Sin mapa y sin nada que enlazar: Padre Las Casas, San Carlos, Victoria, Coihueco, Freire, San Ignacio, Florida, Tucapel y Alto Biobío.

### e. Cerrado, no rehacer

- Los documentos del Biobío, y los planes de Florida, Ralco y los límites urbanos de Tucapel.
- Lo cerrado en los bloques anteriores sigue cerrado.

### f. Prompt para la próxima sesión

```
Título: 10 Riesgomapas: coordinadora
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas) como sesión principal y coordinadora.
1. Verifica: git status -sb; git fetch; gh pr list; qué versión responde https://mendozavolcanic.github.io/riesgomapas/sw.js.
2. Lee CLAUDE.md, REGLAS.md y el primer bloque de docs/PROXIMA_SESION.md.
3. Si el pull request de la v52 sigue abierto, pregunta por él. Si ya se unió, trabaja en una rama nueva desde main.
4. Pregunta por las decisiones de b que sigan sin respuesta.
5. Sigue con d, en orden, partiendo por Yungay.
Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se modifica; sin guiones largos; español de Chile con tú;
git add por archivo; navegador por la fila de CPU, sin tocar web/ mientras corre. No enviar solicitudes ni mensajes a terceros.
```

---

## Histórico. Estado al 27-dic-2026, cierre de la sesión 8: v51 publicada

Main en `ef4d307` y el sitio en **v51**, comprobado archivo por archivo contra main y en un navegador. Las v49, v50 y v51 se unieron con los PR 30, 31 y 32, aprobadas por
Nicolás el 27-dic-2026. Este párrafo está en `claude/s9-documentos-biobio`, un paso por delante de main: súbelo con el próximo pull request.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Los seis arreglos vistos en capturas | publicado | `auditar_lo_que_se_vio_en_capturas()` en `tests/auditoria_e2e.py`, una comprobación por arreglo |
| Nombres que sugiere el buscador, en blanco sobre blanco | publicado | lo vieron dos revisores sin contexto. |
| «No sabemos» cuando un mapa no se pudo cargar | publicado | `avisoIncompleto()` en `web/app.js`. |
| Zonas de riesgo y desbordes que están al lado y no se nombraban | publicado | `planCerca`, `tsunamiCerca` en `evaluar()` |
| Advertencia del satélite en ciudad, ladera y bajo árboles | publicado | fila «Satélite» de la respuesta |
| Dónde se corta cada carta del SHOA | publicado | `donde_termina_la_carta` en `tsunami-shoa.geojson`, línea magenta en el mapa |
| Pruebas de la v49 | celular 141, computador 278, regiones 61, pytest 316, sin fallas; datos sin hallazgos altos | `D:\claude\riesgomapas\s8\*.log` |
| Crecida del Itata de junio de 2015 | publicada, v50 | `scripts/41_crecida_itata.py`: Coelemu 457 ha, Trehuaco 367 ha, ±30 m |
| Pruebas de la v50 | celular 142, computador 280, regiones 61, sin hallazgos. pytest completo aprobado; la prueba que pide el censo se repitió con él y pasó | `D:\claude\riesgomapas\s8\v50-*.log` |
| Pasos cortos si el agua sube, y si tiembla en la costa | publicado, v51 | `web/que-hacer.html`, con el texto de senapred.cl leído el 27-dic-2026 |
| Portada, documentos y cifras de gente, con palabras más claras | publicado, v51 | |
| Pruebas de la v51 | celular 142, computador 280, regiones 61, sin hallazgos; pytest 318 aprobadas | `D:\claude\riesgomapas\s8\v51-*.log` |

Capturas: `D:\claude\riesgomapas\s8\despues\` (v49) y `D:\claude\riesgomapas\s8\v50\`.

### b. Decisiones

| # | Pregunta | Estado o recomendación | Desde |
|---|---|---|---|
| 1 | Publicar la v49, la v50 y la v51 | **Aprobado por Nicolás el 27-dic-2026 y hecho** | 27-dic |
| 3 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos | 25-dic |
| 4 | ¿Quiénes son las 3 a 5 personas que prueban el visor? | Gente que esté por comprar o construir. Es lo que más falta | 26-dic |
| 5 | ¿Quién firma las solicitudes de información? | Alguien que no trabaje en un organismo público, partiendo por Freire | 25-dic |
| 6 | Archivar cinco sesiones que la app no dejó archivar sola | A mano: la 3, la 4, «Volcanología riesgomapas documentación», «arreglos de la auditoría del 15-nov» y «Fondo de mapa propio (PMTiles)» | 27-dic |
| 7 | ¿Se muestra la capa de campamentos? | Dejarla apagada y decidirlo con las pruebas con personas | 27-dic |
| 8 | ¿Dónde se respalda `data/raw/`? | Un disco externo. No está en GitHub ni en otro disco: los originales existen sólo en C: | 27-dic |

El uso de los datos del SHOA está aprobado por Nicolás el 27-dic-2026. No volver a preguntarlo.

### c. Lo aprendido

- **Una falla intermitente se entiende antes de repetir.** Un 504 de la prueba mostró que el visor callaba los mapas que no cargaban.
- Un `evaluate` que devuelve el mapa cuelga la prueba sin avisar. `typeof estado` es cierto antes de que cargue el programa: hay un elemento con ese id.
- Regenerar el script 19 en una copia sin `data/processed/<región>/censo` borra la población y no da error.
- Una figura sin grilla se ubica con las calles, y el error se mide dejando fuera un sector a la vez.
- **Qué trabó:** otras sesiones usando el procesador, y el permiso para unir.

### d. Problemas abiertos

- `documentos.html` en Biobío: falta abrir los 248 documentos y anotar cuáles traen mapa.
- En la primera visita, si la red se corta justo al bajar `app.js`, la página queda muda. No hay aviso ni reintento.
- CONFIRMADO: 128 de las 614 zonas de Biobío y 2 de las 171 de La Araucanía no traen año. PRICH-R: unas 1.800 ha fuera de sus comunas, con aviso.
- CONFIRMADO: después del script 32 en Ñuble hay que correr el 38, o Pinto desaparece. Del Andalién no sabemos qué se construyó después de 2015.
- CONFIRMADO: `test_fondo_mapa.py` falla si corre después de `test_tsunami_shoa.py`: la región queda en la memoria del proceso. En el orden normal pasa.
- CONFIRMADO: `pC_capas_se_entienden.py` se cuelga a veces. No usarlo como aprobación.
- SOSPECHA: Nacimiento, 114 ha sin nombre. El límite de Quirihue.
- Sin hacer: Yungay. Su AR1 mezcla inundación y barro; las láminas separadas están en su estudio, páginas 50 y 52 (`data/raw/levantamiento_2026-12_puntos-ciegos/nuble-araucania/eae/yungay/`). Safari en iPhone y Google Earth, sin probar.
- En `.claude/worktrees/` quedan carpetas de copias ya quitadas, sin archivos. Windows no dejó borrarlas.
- Sin mapa y sin nada que enlazar: Padre Las Casas, San Carlos, Victoria, Coihueco, Freire, San Ignacio, Florida, Tucapel y Alto Biobío.

### e. Cerrado, no rehacer

- La carta de Concepción y San Vicente no se corta en línea recta por el sur: su borde es curvo. Por eso ahí sólo se marca el corte de San Pedro de la Paz.
- El GeoIDE de tsunami de La Araucanía sigue fuera: no dice quién lo calculó ni para qué terremoto.
- Lo cerrado en los bloques anteriores sigue cerrado.

### f. Prompt para la próxima sesión

```
Título: 9 Riesgomapas: coordinadora
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas) como sesión principal y coordinadora.
1. Verifica: git status -sb; git fetch; gh pr list; qué versión responde https://mendozavolcanic.github.io/riesgomapas/sw.js.
2. Lee CLAUDE.md, REGLAS.md y el primer bloque de docs/PROXIMA_SESION.md.
3. Sigue en la rama claude/s9-documentos-biobio, que parte de main.
4. Pregunta por las decisiones de b que sigan sin respuesta.
5. Sigue con d, en orden.
Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se modifica; sin guiones largos; español de Chile con tú;
git add por archivo; navegador por la fila de CPU, sin tocar web/ mientras corre. No enviar solicitudes ni mensajes a terceros.
```

---

## Histórico. Estado al 27-dic-2026, 18:15, cierre de la octava jornada: v49 en rama, sin publicar

Main en `47211b6` y el sitio en v48. La v49 está en `claude/s8-facil-de-usar`. Se hizo en la sesión que lleva el título 6, reabierta; no trabaja más.
Sigue la 8. Pedido de Nicolás del 27-dic-2026: revisar todo de nuevo, asegurar que se entienda y facilitar el uso.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Lenguaje común en titulares, razones, pasos y filas | en la rama | 22 problemas de un revisor sin contexto, casi todos aplicados |
| Frase simple bajo el titular, y lo demás en lista | en la rama | `enSimple()` y `razonHtml()` en `web/app.js` |
| Cada fuente dice con palabras si lo marca, no lo marca, no lo sabe o no es claro | en la rama | antes sólo lo oía un lector de pantalla |
| Ejemplos para empezar, preguntas para copiar, significado de las palabras, escuchar la respuesta | en la rama | la lectura en voz alta usa sólo voces instaladas en el aparato |
| Enlace a un lugar exacto | en la rama | `#punto=lon,lat`: esa parte no llega a ningún servidor |
| El mapa enciende todo lo que la respuesta nombra | en la rama | era el primer pendiente de la 7; se prueba en Pinto |
| Tsunami del SHOA en las tres regiones | en la rama | 13 cartas, `scripts/39_tsunami_shoa.py`; error de orilla de 15 a 90 m. Nivel medio. Sin descarga |
| pytest | 311 bien; 1 falló en conjunto y pasó sola, 7 de 7 | `test_plantilla_se_escribe_y_es_json_valido` |
| `auditoria_datos.py` | sin hallazgos altos | tres regiones |
| `auditoria_e2e.py` | celular 127 bien y computador 250 bien, sin hallazgos | `D:\claude\riesgomapas\s8\*.log` |
| `auditoria_regiones.py` | 61 bien, sin hallazgos | `D:\claude\riesgomapas\s8\regiones.log` |

Capturas de recorridos completos: `D:\claude\riesgomapas\s8\despues\`. Se repiten con `tools/auditoria/vT_recorridos_persona.py`.

### b. Decisiones

| # | Pregunta | Estado o recomendación | Desde |
|---|---|---|---|
| 1 | Zonas de tsunami del SHOA | **Uso aprobado por Nicolás el 27-dic-2026.** Las cartas dicen que no se publican sin autorización escrita (Ley 17.336): se le informó. Se citan y no se descargan | 27-dic |
| 2 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos | 25-dic |
| 3 | ¿Quiénes son las 3 a 5 personas que prueban el visor? | Gente que esté por comprar o construir. Es lo que más falta | 26-dic |
| 4 | ¿Quién firma las solicitudes de información? | Alguien que no trabaje en un organismo público, partiendo por Freire | 25-dic |
| 5 | Archivar cinco sesiones que la app no dejó archivar sola | A mano: la 3, la 4, «Volcanología riesgomapas documentación», «arreglos de la auditoría del 15-nov» y «Fondo de mapa propio (PMTiles)» | 27-dic |
| 6 | ¿Se muestra la capa de campamentos? | Dejarla apagada y decidirlo con las pruebas con personas | 27-dic |
| 7 | Nivel medio cuando todo está «solucionado», para el estudio del Andalién y para el tsunami | De acuerdo con los tres | 27-dic |

### c. Lo aprendido

- **«No es seguro» se lee «es peligroso».** Y «sin registros» se lee «está limpio». Un revisor que no conoce el proyecto ve en minutos lo que nosotros ya no.
- Lo que sólo oye un lector de pantalla puede ser justo lo que le falta a quien mira.
- Juntar las comprobaciones de navegador en un solo trabajo de la fila funcionó: `D:\claude\riesgomapas\s8\todo.sh`, unos 8 minutos.
- **Qué trabó:** el contexto de esta sesión, demasiado larga.

### d. Problemas abiertos

Vistos en las capturas de la v49, en orden de daño. Ninguna prueba los denuncia:
- CONFIRMADO: al elegir **Talcahuano**, el titular es «sin puntos de desborde de ríos o esteros reportados», y el tsunami, que cubre buena parte de la
  comuna, queda en un enlace más abajo. En las comunas con carta, el titular tiene que nombrarlo.
- CONFIRMADO: la leyenda muestra «Área de riesgo del plan regulador» donde en la vista sólo hay zona restringida, porque las dos filas dependen de la misma capa.
- CONFIRMADO: tocar el mar responde «No sabemos si acá se inunda». Tiene que decir que el punto cayó en el agua.
- CONFIRMADO: el ejemplo «Quillón, donde un plan nuevo marca riesgo» responde por registros a menos de 500 metros. Elegir otro punto u otro nombre.
- CONFIRMADO: el detalle tiene unas 2.460 palabras con todo abierto, y repite la tabla de fuentes que ya está en la respuesta.
- CONFIRMADO: donde termina el marco de una carta del SHOA no hay dato (cerca de 1,3 km en Hualpén). La fila lo dice; el mapa no.

De antes:
- CONFIRMADO: 128 de las 614 zonas de Biobío y 2 de las 171 de La Araucanía no traen año. PRICH-R: unas 1.800 ha fuera de sus comunas, con aviso.
- CONFIRMADO: después del script 32 en Ñuble hay que correr el 38, o Pinto desaparece. Del Andalién no sabemos qué se construyó después de 2015.
- CONFIRMADO: `pC_capas_se_entienden.py` se cuelga a veces. No usarlo como aprobación.
- SOSPECHA: el satélite no ve en ciudad densa ni en ladera, y la tabla de fuentes no lo advierte. Nacimiento, 114 ha sin nombre. El límite de Quirihue.
- Sin hacer: desembocadura del Itata para Trehuaco; Yungay (mezcla inundación y barro). Safari en iPhone y Google Earth, sin probar.
- Sin mapa y sin nada que enlazar: Padre Las Casas, San Carlos, Victoria, Coihueco, Freire, San Ignacio, Florida, Tucapel y Alto Biobío.
- `docs/INVENTARIO_FUENTES.md` todavía dice que el tsunami queda fuera por decisión del 15-nov-2026. Actualizarlo.

### e. Cerrado, no rehacer

- Las cartas del SHOA no se solapan: se tocan borde con borde. Mehuín queda fuera porque es de Los Ríos.
- Lo cerrado en los bloques anteriores sigue cerrado.

### f. Prompt para la próxima sesión

```
Título: 8 Riesgomapas: coordinadora
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas) como sesión principal y coordinadora.
1. Verifica: git status -sb; git fetch; gh pr list; que https://mendozavolcanic.github.io/riesgomapas/sw.js responda en v48.
2. Lee CLAUDE.md, REGLAS.md y el primer bloque de docs/PROXIMA_SESION.md, en la rama claude/s8-facil-de-usar. Sigue en ella.
3. Corrige los seis primeros puntos de d. Mientras, uno o dos revisores sin contexto miran D:\claude\riesgomapas\s8\despues\ como
   quien va a comprar un terreno. Comprueba cada hallazgo.
4. Repite las pruebas en un solo trabajo de la fila (todo.sh), mira las capturas, abre el pull request, únelo y comprueba la v49.
5. Después: Itata para Trehuaco, la advertencia del satélite y lo demás de d.
Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se modifica; sin guiones largos; español de Chile con tú;
git add por archivo; navegador por la fila de CPU, sin tocar web/ mientras corre. No enviar solicitudes ni mensajes a terceros.
```

---

## Histórico. Estado al 27-dic-2026, cierre de la sesión 7: v48 publicada

Main en `a1428ee` y el sitio en v48, comprobado: los 55 archivos cambiados son iguales a main. El PR #27 reúne los #24, #25 y #26, que quedaron
unidos. La sesión 7 no trabaja más; sigue la 8. La autorización para trabajar sin consultas venció a las 10:00 del 27-dic-2026.

### a. Todo en una pantalla

| Ítem | Estado | Evidencia |
|---|---|---|
| Auditoría de lo publicado, con dos agentes nuevos | 17 hallazgos confirmados y corregidos | [`HALLAZGOS.md`](auditorias/2026-12-27-datos-publicados/HALLAZGOS.md), `tests/test_auditoria_27dic.py` |
| 36 zonas donde el plan no deja construir | lo dicen el globo, la respuesta y los pasos | antes decían «no prohíbe construir» |
| Respuestas que se contradecían | corregidas | 176 de 4.588 puntos de prueba |
| Registros al otro lado del límite regional | se miran, hasta 1,5 km | `scripts/37_registros_vecinos.py` |
| Río Andalién: Concepción, Penco y Talcahuano | crecida de 100 años, ±15 m contra calles | `scripts/36_estudio_andalien.py`, `tools/auditoria/andalien_corrimiento.py` |
| Pinto | 8 zonas propuestas, 39 ha, ±7 m, no rigen | `scripts/38_pinto_estudio.py` |
| Caída de la línea 255 de la auditoría | era el equipo cargado | la prueba ya no depende de que el navegador dibuje un cuadro |
| Pruebas | pytest 283 de 284 y la restante corregida y pasada aparte; datos sin hallazgos altos en las tres regiones; computador 236 bien, celular 120 bien, regiones 54 bien más el caso «actualizar» repetido, 7 de 7 | |

### b. Decisiones que espera Nicolás

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | ¿Quién firma las solicitudes de información? | Alguien que no trabaje en un organismo público, partiendo por Freire. Sumar a la DOH: los planos 1:2.000 del Andalién | 25-dic |
| 2 | Token de GitHub en `settings.json` y seis copias | Revocarlo él en GitHub, y después sacarlo de los archivos | 25-dic |
| 3 | ¿Quiénes son las 3 a 5 personas que prueban el visor? | Gente que esté por comprar o construir. Guion: `docs/auditorias/2026-12-26-puntos-ciegos/GUION_PRUEBA_CON_PERSONAS.md` | 26-dic |
| 4 | Archivar cinco sesiones terminadas que la app no dejó archivar sola | Sí, a mano: la 3, la 4, «Volcanología riesgomapas documentación», «arreglos de la auditoría del 15-nov» y «Fondo de mapa propio (PMTiles)» | 27-dic |
| 5 | ¿Se muestra la capa de campamentos? | Dejarla apagada, como está, y decidirlo con las pruebas con personas | 27-dic |
| 6 | Pedir permiso al SHOA para publicar sus zonas de tsunami | Sí. Mientras tanto, enlazadas | 27-dic |
| 7 | Si todo lo cercano está «solucionado» según SENAPRED, el nivel baja de alto a medio | De acuerdo: se inundó, pero no es lo mismo que uno pendiente | 27-dic |
| 8 | El estudio del Andalién pone el punto en «Hay señales, pero no es seguro» (nivel medio). ¿De acuerdo? | Sí: es más que un modelo a grandes rasgos y menos que agua medida. Igual que un estudio de riesgo de clase media | 27-dic |

### c. Lo aprendido

- **Una cuadrícula sin números se puede ubicar.** Se deja libre la posición, se busca el calce con las calles y se mira si las líneas caen
  solas en coordenadas redondas. Si caen, datum y lugar quedan demostrados a la vez.
- **Una frase fija miente donde el dato dice otra cosa.** «No prohíbe construir» era cierto en general y falso en 36 zonas cuyo texto lo prohibía.
- **«No» y «no miramos» se confunden fila por fila**, no sólo en el titular.
- Regenerar un script sin sus insumos opcionales borra atributos sin avisar: comparar atributo por atributo contra lo publicado antes de guardar.
- El orden de las reglas en `evaluar()` es una decisión de comunicación: un registro lejano tapaba a un modelo que marcaba el mismo punto.
- **Qué trabó:** la fila de CPU otra vez, y el servidor del MINVU, que cortó conexiones.

### d. Problemas abiertos

- **CONFIRMADO, primero para la 8:** el mapa sólo enciende la capa que puso el titular. En Pinto (-71.88367,-36.69656) la respuesta dice que un plan
  propuesto marca el punto y el mapa no muestra esa zona. Arreglo: que `casillasDeLaRespuesta()` en `web/app.js` sume también las propuestas, el
  estudio del río, la DGA y el modelo cuando la respuesta los nombra. Subir a v49 y repetir las auditorías.
- CONFIRMADO: del Andalién no sabemos qué defensas se construyeron después de 2015. La ficha lo dice. Los paneles 1 y 2, rurales, sólo se
  comprobaron a la vista contra la línea del tren.
- CONFIRMADO: el barrio nuevo de Palomares está dentro de la mancha, y es posterior al estudio: el relleno del terreno pudo cambiarla.
- CONFIRMADO: el 32 reescribe las zonas propuestas de Ñuble. Después hay que correr el 38, o Pinto desaparece. Lo caza `tests/test_auditoria_27dic.py`.
- CONFIRMADO: 128 de las 614 zonas de Biobío y 2 de las 171 de La Araucanía no traen año. PRICH-R: unas 1.800 ha fuera de sus comunas, con aviso.
- CONFIRMADO: `pC_capas_se_entienden.py` se cuelga a veces. No usarlo como aprobación.
- SOSPECHA: Nacimiento, 114 ha sin nombre que no calzan con la ZPR-1. El límite dibujado de Quirihue no calza con los vértices de su ordenanza.
- SOSPECHA: el satélite no ve en ciudad densa ni en ladera, y la tabla de fuentes no lo advierte.
- Sin hacer: Yungay (AR1 mezcla inundación y barro); desembocadura del Itata para Trehuaco (candidato 10 de `MAPAS_ENCONTRADOS.md`).
- Recinto y Las Trancas: las zonas del estudio son más angostas que el error. No publicar.
- Safari en iPhone y Google Earth con los KML nuevos: sin probar.
- Sin mapa y sin nada que enlazar: Padre Las Casas, San Carlos, Victoria, Coihueco, Freire, San Ignacio, Florida, Tucapel y Alto Biobío.

### e. Cerrado, no rehacer

- Los planos firmados de Pinto traen sólo zonificación: el área de riesgo no está dibujada en ellos.
- Los planos del Andalién (anexo III) no están en el repositorio de la DIRPLAN: el registro trae un solo archivo.
- El mapa recortado en las capturas de página completa es de la captura, no del visor.
- Lo cerrado en los bloques anteriores sigue cerrado.

### f. Prompt para la próxima sesión

```
Título: 8 Riesgomapas: coordinadora
Retoma riesgomapas (C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\riesgomapas) como sesión principal y coordinadora.
1. Verifica: git status -sb; git fetch; gh pr list; que https://mendozavolcanic.github.io/riesgomapas/sw.js responda en v48.
2. Lee CLAUDE.md, REGLAS.md y el primer bloque de docs/PROXIMA_SESION.md, que está en main.
3. Pregunta por las decisiones del punto b antes de abrir trabajo nuevo.
4. Parte por el primer punto de d (el mapa no enciende todo lo que la respuesta nombra). Después, por valor: desembocadura del Itata para Trehuaco, la advertencia del satélite en ciudad y ladera, y Yungay si se separan sus láminas.
Reglas: capas nunca se fusionan; ningún número sin su error; data/raw no se modifica; sin guiones largos; español de Chile con tú;
git add por archivo; subir VERSION en web/sw.js; navegador por la fila de CPU. No enviar solicitudes ni mensajes a terceros.
```

---

Los anteriores están en [`PROXIMA_SESION_HISTORICO.md`](PROXIMA_SESION_HISTORICO.md).
