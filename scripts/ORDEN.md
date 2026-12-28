# Orden real de ejecución

> ⚠️ **El número del script no es el orden.** Del 01 al 10 coincide; del 11 en
> adelante el número es la fecha en que se escribió, no su lugar en la cadena.
>
> Correr `01…20` en orden numérico **produce un catálogo vacío**: el 09 lee
> salidas del 07 y del 08, y el 07 lee las del 12.

| # | Script | Qué hace | Requiere |
|---|---|---|---|
| 12 | `12_cosechar_municipios.py` | los sitios municipales → data/raw/documentos/ | — |
| 03 | `03_descargar_documentos.py` | documentos del registro EAE → data/raw/ | — |
| 05 | `05_eae_documentos.py` | índice nacional EAE → processed/eae/region.json | 03 |
| 07 | `07_buscar_laminas_riesgo.py` | abre los PDF y localiza las láminas | 05 + los PDF de 03; 12 opcional |
| 08 | `08_georreferenciar_grilla.py` | planos con retícula vectorial → GeoTIFF | 07 |
| 10 | `10_exportar_superposiciones.py` | publica los planos al visor | 08 |
| 01 | `01_senapred_puntos_criticos.py` | capa D + índice de comunas | — |
| 34 | `34_calles_anegadas.py` | calles que se anegan con la lluvia según SENAPRED, aparte del desborde | 01. Después, 30 |
| 35 | `35_mapas_de_otros.py` | mapas que existen y no podemos dibujar (cartas del SHOA y otros), para enlazarlos por comuna | 24; config/mapas_de_otros.yaml. Después, 30 |
| 06 | `06_areas_riesgo_prc.py` | capa A: áreas de riesgo del MINVU (hídricas desde GeoIDE) | — (05 opcional: fecha EAE) |
| 13 | `13_campamentos_riesgo.py` | campamentos dentro de área de riesgo | — (MINVU entrega el cruce hecho) |
| 23 | `23_inundaciones_documentadas.py` | capa E: agua registrada por prensa o autoridad, círculo del error | nada (lee la copia del insumo en processed/documentadas/) |
| 02 | `02_jrc_amenaza_modelada.py` | capa C global | — |
| 15 | `15_gore_amenaza.py` | capa C regional a 35 m | — |
| 31 | `31_lagos_embalses.py` | contorno de lagos y embalses, para que la huella no los cuente. Usado en Biobío | conexión la primera vez |
| 14 | `14_sar_huella_observada.py` | capa B: huella por Sentinel-1, recortada a la región | 24 (límite); 01 (para verificar); 31 opcional |
| 43 | `43_huella_sin_lagos.py` | resta lagos y embalses a la huella ya publicada, sin repetir el radar. Usado en La Araucanía y Ñuble | 14, 31. Después, 22 y 29 |
| 16 | `16_censo_2024.py` | población por manzana y entidad | — |
| 17 | `17_arclim_desbordes.py` | sitios de desborde de ARClim | — |
| 18 | `18_vectorizar_laminas.py` | láminas impresas → polígonos | 07 |
| 09 | `09_exportar_catalogo.py` | catálogo público de documentos | 05, 07, 08 |
| 32 | `32_zonas_agua_planos.py` | zonas ligadas al agua de los planos propuestos → polígonos, desde los trazos del PDF | 10, 27, 06; config/zonas_agua_planos.yaml; PDF de data/raw/eae/ y GeoTIFF del 08. Con `--region nuble` ubica la hoja él mismo: 27, 06, 19 y config/zonas_agua_planos_nuble.yaml. Después, 19, 22, 29 y 30 |
| 11 | `11_verificar_superposicion.py` | control visual de los planos | 10 |
| 19 | `19_estado_comunas.py` | inventario del vacío + publica los derivados | 01,06,09,10,16,18 |
| 20 | `20_paquete_practicante.py` | paquete por provincia para QGIS | 19; opcionales 01,02,06,13,14,15,17,18 |
| 33 | `33_zonas_dga.py` | zonas de inundación del Biobío, Laja y Carampangue según el SIT 449 de la DGA (encuesta, no modelo). Sólo Biobío | 24, 31; SHP del anexo 8 en data/raw/ y tools/auditoria/dga_corrimiento.json. Después, 19, 22, 29 y 30 |
| 36 | `36_estudio_andalien.py` | crecida de 100 años del río Andalién según el estudio del INH de 2015, desde las figuras del PDF. Sólo Biobío | 24; PDF en data/raw/ y tools/auditoria/andalien_corrimiento.json. Después, 19, 22 y 30 |
| 37 | `37_registros_vecinos.py` | registros de SENAPRED de las otras regiones a menos de 1,5 km del límite | 01, 24 y 34 de todas las regiones. Después, 30 |
| 38 | `38_pinto_estudio.py` | área de riesgo que propone el plan de Pinto, desde la lámina de su estudio. Sólo Ñuble | 32, 27 y los PDF de Pinto en data/raw/. **Correrlo cada vez que se corra el 32 en Ñuble**, que reescribe el archivo. Después, 19, 22 y 29 |
| 39 | `39_tsunami_shoa.py` | zonas que inundaría un tsunami según las cartas CITSU del SHOA (modelo), por comuna y profundidad. Las tres regiones | 24; KMZ del SHOA en data/raw/ y tools/auditoria/shoa_corrimiento.json. Después, 30 |
| 40 | `40_agua.py` | mar, lagos y ríos anchos, para avisar que un punto cayó en el agua. No es evidencia ni se dibuja | 27. Después, 30 |
| 41 | `41_crecida_itata.py` | crecida de junio de 2015 en la desembocadura del Itata, recalculada por el MOP, desde las figuras del PDF. Sólo Ñuble | 24, 27 y 40; PDF en data/raw/. Después, 19, 22 y 30 |
| 42 | `42_abrir_documentos.py` | baja y abre los documentos de los planes de Biobío o Ñuble, y arma miniaturas de las páginas que pueden ser un mapa. Lo confirmado se anota en config/laminas_revisadas_<region>.yaml | 05; 7-Zip. Después, 09, 19, 22 y 30 |
| 21 | `21_poblacion_expuesta.py` | gente dentro de cada capa A, por comuna, con su rango | 06,16,18,19 |
| 26 | `26_fuentes_y_originales.py` | planes en trámite, dónde se busca y originales guardados | 09, 19; config/planes.yaml y config/fuentes.yaml |
| 25 | `25_areas_plan_lumaco.py` | áreas de riesgo del plan de Lumaco, desde su SIG | shapefiles del Drive del GORE; 06 las conserva |
| 24 | `24_territorio.py` | límite de cada comuna y nombres de localidad para el buscador | 16 |
| 27 | `27_fondo_mapa.py` | fondo de calles propio: base y detalle en PMTiles, desde Protomaps | 24; conexión. Al cambiar la fecha, correr el 30 |
| 28 | `28_planos_escaneados.py` | zonas inundables de planos escaneados (Loncoche, Trovolhue, Galvarino, Curarrehue y, con `--region nuble`, Chillán); las que llevan `publicar` van al visor por el 19 | config/planos_escaneados.yaml; JPG y PDF de data/raw/; 24 para Chillán |
| 29 | `29_descargas.py` | GeoPackage y KML para usar en otros programas | 01, 06, 14, 19, 34 |
| 22 | `22_inventario_visor.py` | qué tiene el visor: capas, comunas y peso legal | 19 |
| 30 | `30_regiones.py` | regiones y archivos que baja cada celular → web/regiones.js. Correrlo cada vez que aparezca, desaparezca o cambie de nombre un archivo: lo que no está en esa lista no existe sin señal | 01, 06, 19, 24, 27 de cada región |
| 04 | `04_georreferenciar.py` | planos a mano, con .points de QGIS | cuando 08 rechaza uno |

> La columna «Requiere» se verificó contra el código el 7-sep-2026 y cinco filas
> estaban mal: 13 no lee la salida de 06, 09 se cae sin 05, 07 también necesita
> los PDF de 03, y 20 usa más capas de las que decía. Cada script declara ahora
> lo mismo en su propio docstring (`Requiere:`), y una prueba lo exige — así esta
> tabla deja de ser la única fuente y se puede contrastar.

## Regiones

Cada script trabaja sobre una región: `--region nuble`. Sin eso, La Araucanía. Lee
`config/comun.yaml` más `config/regiones/<region>.yaml`, y escribe en
`data/processed/<region>/` y `web/data/<region>/`. Los hechos a mano para La Araucanía
(04, 07, 08, 10, 11, 12, 15, 18, 20, 23, 25 y 26) se detienen con otra región. El 28 y el 32
sirven también para Ñuble.

`data/raw/` es una sola. En un worktree, que no la trae, se apunta a la de la copia
principal con la variable `RIESGOMAPAS_RAW`.

## Camino corto

Para regenerar sólo lo que el visor consume, sin volver a descargar los 2,8 GB
de documentos:

```bash
python scripts/01_senapred_puntos_criticos.py
python scripts/06_areas_riesgo_prc.py
python scripts/13_campamentos_riesgo.py
python scripts/23_inundaciones_documentadas.py
python scripts/19_estado_comunas.py
python scripts/21_poblacion_expuesta.py
python scripts/22_inventario_visor.py
python scripts/29_descargas.py
python scripts/30_regiones.py
```

## Lo que se rompe al clonar limpio

`data/raw/` no está versionado, así que los scripts que lo leen no encuentran
nada. En particular **10_exportar_superposiciones.py corre sin error y deja el
índice de planos vacío**, borrando los 17 MB publicados: falla muda, la peor
clase. Antes de correrlo en un clon nuevo hay que correr 03, 12, 07 y 08.

El visor **sí funciona** en un clon limpio (`python -m http.server 8788
--directory web`): todo lo que consume está versionado.
