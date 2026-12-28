# Inventario de fuentes — mapas de inundación en Chile

> Levantamiento: 6-ago-2026. Estado de verificación indicado por fuente.
> `✅ verificado` = se consultó el endpoint/archivo directamente en esta sesión.
> `🔎 referencia` = proviene de búsqueda web, falta confirmar contra la fuente.

## 0. Conclusión del levantamiento

**No existe una capa nacional de amenaza de inundación en Chile.** Existe un
mosaico de siete familias de información con coberturas, formatos y estatus
legal distintos. El diagnóstico inicial del proyecto era correcto en lo esencial
(la mayoría está en PDF de planes reguladores), pero incompleto en dos puntos
que cambian el diseño del producto:

1. **Sí hay un dataset nacional, público y machine-readable de dónde se inunda**:
   los *Puntos Críticos* del Programa Invierno de SENAPRED (15.799 puntos, ArcGIS
   REST abierto). Nadie lo está usando como capa de riesgo ciudadana.
2. **Sí hay un raster global de amenaza con períodos de retorno** que cubre Chile
   completo con licencia libre (JRC GloFAS v2.1, ~90 m). No reemplaza un estudio
   local, pero da línea base continua donde no hay nada.

Lo que falta y hay que construir es la **capa observada**: dónde llegó el agua de
verdad, derivada de SAR. Eso no lo tiene ningún visor chileno.

---

## 1. Amenaza normativa (tiene efecto legal)

### 1.1 DGA — Mapas de Amenaza de Inundación (MAI) ✅ verificado

- URL: https://dga.mop.gob.cl/mapas-de-amenaza-de-inundacion/
- Es el instrumento formal, aprobado por resolución, con modelación hidráulica.
- **Cobertura al 6-ago-2026: una sola cuenca.** Río Mataquito, Región del Maule
  (Res. DGA Exenta N°5199 de 2025).
- Formatos publicados: PDF (6 láminas por sector), **GDB, SHP y KMZ**, más metadatos,
  todo en un ZIP.
- **La Araucanía no aparece** — ni Cautín, ni Imperial, ni Toltén, ni Temuco.

> Implicancia: el estándar de oro existe y es descargable, pero cubre <1% del país.
> Sirve como *plantilla de esquema de atributos* para lo que construyamos.

### 1.2 Áreas de riesgo de Planes Reguladores — SÍ existen en vectorial ✅ verificado

> ⚠️ **Corrección al levantamiento inicial.** La primera pasada concluyó que no
> había capa nacional de áreas de riesgo. Era falso, y el motivo del error vale
> más que el dato: el registro de `datos.gob.cl` apunta a
> `geoportal.cl/ArcGIS/rest/services/MinisteriodeViviendayUrbanismo/...`, que
> **está caído (404)**. MINVU migró a otra organización ArcGIS y nadie actualizó
> el catálogo. Un catálogo oficial obsoleto es la razón habitual de concluir que
> "el dato no existe".

**Organización viva de MINVU**: `services3.arcgis.com/cTnMkBRk4HWkUCRo`
(1.310 servicios publicados; se llega a ella desde el `orgId` embebido en
https://ide.minvu.cl/).

| Servicio | Contenido | Registros |
|---|---|---|
| `prc_riesgo_nacional_visor_P/0` | **Área Riesgo PRC — nacional** | **3.765 polígonos** |
| `prc_riesgo_nacional_visor_P/1` | Área Riesgo PRI — nacional | 21.392 polígonos |
| `Riesgos_IPT/1` | Misma capa PRC, versión 22-03-2022 | 4.624 |
| `09_PRC_La_Araucania` | 42 capas: PRC comuna por comuna de la región | — |

**La Araucanía: 212 polígonos de área de riesgo, 63 de ellos por amenaza hídrica**
(tras deduplicar entre la capa nacional y la regional, que publican los mismos
polígonos para Collipulli y Carahue).

Distribución de los polígonos de inundación: Collipulli 36, Carahue 9,
Pitrufquén 4, Toltén 4, Loncoche 2, Villarrica 2, y 1 cada uno en Temuco,
Nueva Imperial, Puerto Saavedra, Renaico, Traiguén y Gorbea.

Clasificaciones presentes: `INUNDACION`, `ANEGAMIENTO`, `INUNDACION LITORAL`,
`AFLORAMIENTO NAPAS FREATICAS`, `ZR-2 Área de Riesgo por Inundación`,
`ZR-5 Área y/o Franja de Restricción por Quebradas`, `ZR-1 Área de Riesgo por
Anegamiento`.

Campo clave para el ciudadano: **`UPROH`/`UPROM` (usos prohibidos)**, que dice
textualmente qué no se puede construir en ese terreno, más `URL` con enlace a la
ordenanza en observatoriourbano.cl.

**Límite honesto de esta capa**: sólo cubre comunas con PRC que haya zonificado el
riesgo, y sólo dentro del límite urbano. 12 comunas de 32 en la región. La
ausencia de polígono no significa ausencia de riesgo.

⚠️ **Trampa de consulta**: pedir `outFields` con un campo que esa capa no tiene
(p. ej. `UPROH` donde el campo es `UPROM`) devuelve **HTTP 200 con un objeto
`error`**, no un fallo. Leer `features` con default `[]` convierte eso en "capa
vacía" y hace desaparecer 89 polígonos sin que nadie se entere.

Portales relacionados (menos útiles de lo que aparentan):
- https://instrumentosdeplanificacion.minvu.cl/ — publica ordenanzas (PDF) y
  planos (JPG), no los estudios de riesgo. El filtro por comuna no cambia el
  resultado servidor-side.
- https://ide.minvu.cl/ — ArcGIS Hub, útil sólo para descubrir el `orgId`.

### 1.2c Carpeta de Drive del Gobierno Regional: recorrida entera el 25-dic-2026 ✅ verificado

`drive.google.com/drive/folders/1eVpc0vrpnMFJjbgHbzgvC-4_V5yrry2Q`: 649 entradas, las 32 comunas. Se lista
sin cuenta en `https://drive.google.com/embeddedfolderview?id=<id>#list` y se baja con
`https://drive.google.com/uc?export=download&id=<id>`. La red corta seguido: reintentar.

- **Lumaco trae el SIG completo del plan**, con sus áreas de inundación en shapefile (68,7 ha en Lumaco y 5,7 en
  Capitán Pastene). Es la fuente de `scripts/25_areas_plan_lumaco.py`. Resolución 62 del 2-sep-2025, toma de razón
  del 20-nov-2025; publicación en el Diario Oficial **no encontrada**. El plano rotula los mismos vértices del SIG.
- Loncoche (1991): ZR-2A, inundación anual o cada dos años; ZR-2B, cada diez. Plano PR-08 escaneado, georreferenciable.
- Carahue: Trovolhue tiene zona inundable del estero Centinela (plano PR-2). Nueva Imperial: estudio de riesgos y plano.
- Ercilla, Los Sauces, Melipeuco y Perquenco: sólo límite urbano, sin zonas de riesgo dibujadas.
- La carpeta de Toltén trae un `.exe` ajeno al expediente. No abrirlo.

Diez comunas no tienen plan regulador, sólo límite urbano. El estado de las 32 está en `config/planes.yaml`.

### 1.2d Lo que quedó sin revisar del levantamiento del 25-dic-2026

- **SEIA**: los anexos en `/archivos/` responden con una verificación contra robots. Hay que abrirlos a mano en el
  navegador. Los dos que más prometen: expediente 2132782863 (defensas del Cautín en Temuco y Padre Las Casas) y
  `seia.sea.gob.cl/archivos/2019/12/11/01_Hidraulica.rar` (Piedras Negras, Renaico).
- **portalipt.minvu.cl**: resuelto, ver §1.2e.
- Repositorios de tesis (UFRO, UCT, UdeC, U. de Chile, UACh), CIGIDEN, CR2, SciELO, BIP, fichas de Mercado Público,
  Wayback, y memorias escaneadas de Cholchol, Melipeuco, Galvarino, Curacautín y Padre Las Casas (necesitan OCR).
- Ribera Norte Villarrica y Pucón (DIRPLAN, 2016) sin abrir.
- **Pedir por Ley 20.285**: el estudio de deslindes y zonas de alto riesgo de la cuenca del Imperial (1995, sólo se
  hallaron sus términos de referencia); los diseños de defensas de 1995 en Lautaro, Galvarino y Nueva Imperial (**ya no: están
  publicados en el repositorio de la DGA, ver §1.2h**); el
  proyecto de defensas del Cautín urbano (DOH, 2016); los KMZ del plan de emergencia de Teodoro Schmidt.
- Negativos: `riesgo_inundacion_IPTs_completo` del MINVU tiene 410 polígonos y ninguno en la región; la capa nueva
  `amenaza_desborde_caudal_dga` de SENAPRED sólo cubre Magallanes.

### 1.2f Biobío y Ñuble: qué hay, medido el 25-dic-2026

Conteos leídos en el servicio, no en el catálogo. Ñuble ya está en `data/processed/nuble/` y `web/data/nuble/`.

| Fuente | La Araucanía | Biobío | Ñuble |
|---|---:|---:|---:|
| Polígonos de riesgo de planes comunales (capa nacional del MINVU, todas las amenazas) | 122 | 1.199 | 193 |
| De esos, los que nombran agua | | 531 | 111 |
| Zonas de agua en GeoIDE, revisadas una por una | 136 | **614** en 22 comunas | **116** en 7 comunas |
| Puntos de SENAPRED 2026, desborde y quebradas | 440 | 532 | 379 |
| Instrumentos en el portal oficial de planes | 146 | 165 | 79 |

- Lo que no se repite solo: el modelo regional a 35 m, que es del Gobierno Regional de La Araucanía, y los planos a mano.
- En Ñuble, 74 de las 116 zonas son de anegamiento y 42 de desborde. Las «zonas de protección de drenajes» de nueve planes
  **no** se cuentan: cuidan el cauce, no declaran riesgo de inundación.

**Las cuatro fuentes que estaban sin abrir**, abiertas el 25-dic-2026. Los archivos están en
`data/raw/levantamiento_2026-12_nuble-biobio/`; las láminas se miraron como imagen.

| Fuente | Veredicto | Por qué |
|---|---|---|
| Plan Regulador Intercomunal de Chillán y Chillán Viejo, Gobierno Regional de Ñuble | **rinde: la mejor** | [Plano oficial PRICH-R](https://goredenuble.cl/wp-content/uploads/2024/05/06_Plano_de_Areas_Restringidas_PRICH-R_Firma.pdf), 1:30.000, escaneado con grilla. Separa desborde de anegamiento. Vigente desde el 14-feb-2024 (Resolución 174 de 2023). El vectorial del MINVU de ese plan no trae ninguna zona de inundación, así que dibujarlo agrega algo nuevo. [Estudio de riesgos](https://goredenuble.cl/wp-content/uploads/2024/02/02_Estudio_Fundado_de_Riesgos.pdf), páginas 91, 108 y 113 |
| Carta Internacional, activación 826 (CIREN, jun-2023) | rinde en parte | [Sólo imágenes](https://disasterscharter.org/activations/flood-large-in-chile-activation-826-). Sirven Ñiquén (1:50.000) y Treguaco (1:10.000): contorno del agua y marcas UTM |
| [Tesis UCSC, río Laja en Antuco](https://tesis.ucsc.cl/handle/25022009/3765) (Monroy, 2023) | rinde en parte | Página 23: mancha de 100 años, sólo como imagen. Usa relieve de satélite, sin batimetría |
| MOP, afectaciones 2015-2025 | **no rinde** | Una lámina por región: conteos y mapa de calor que mezcla todos los eventos, sin coordenadas |

Cuidados, para no tropezar:
- **PRICH-R**: publicado el 26-dic-2026 como capa derivada (script 28, `config/planos_escaneados.yaml`).
  - **Datum: WGS 84**, medido. La viñeta dice a la vez «elipsoide 1924» y «WGS 84». Contra las calles de OpenStreetMap, 33
    bloques quedan a 5 m leyéndolo como WGS 84, y 31 bloques a 431 m, siempre hacia el mismo lado, como PSAD56.
  - **El estudio de riesgos trae las zonas como líneas**, en las páginas 113 y 114: no hizo falta leer el achurado. Calzan con el
    plano firmado (15 m de media cuadrática, 95 % bajo 24 m). Antes de digitalizar una imagen, mirar si el estudio la trae así.
  - **El MINVU publica otro plan**: sus 100 zonas son de la versión de 2007 (Resolución 14), ya reemplazada.
  - La Resolución 1151 de 2025 cumple un fallo sobre el relleno sanitario Las Cruces. Deja sin efecto las zonas ARN4 y AVI9 en
    esos predios y no nombra ARD ni ARA. Hay manchas de anegamiento en ese sector: no se revisó si el plano corregido las cambia.
  - Contra datos que no participaron: el 88 % del agua que vio el satélite en junio de 2023 (121 ha) cae en el desborde, y por
    azar sería 13 %. Los 30 puntos de SENAPRED no muestran relación: 27 % a menos de 100 m, y por azar 22 %. Los planes
    comunales calzan (85 % y 71 % de su desborde), pero el estudio los consultó, así que no son independientes.
  - No es una mancha de 100 años pura: los esteros van por la forma del cauce. El plano llega a la otra orilla de los ríos y el
    límite del INE corta por el medio: esos trozos (1.787 ha) van publicados con un aviso.
  - Se rehace con `tools/auditoria/prich_plano_vs_estudio.py`.
- **Carta 826**: las láminas dicen huso 19 y las coordenadas son de huso 18. El contorno incluye el cauce normal. Pide citar
  al autor y a la Carta, y permiso para uso comercial.
- **MOP**: el informe de La Araucanía sí existe, [con otro nombre](https://planeamiento.mop.gob.cl/uploads/sites/12/2026/01/La-Araucania_-Analisis-Historico-de-afectaciones-2015-2025.pdf).
  Los puntos están en el SIEMOP y se podrían pedir por transparencia.
- Ninguna de estas fuentes chilenas declara licencia.

**De qué instrumento es cada plan de Ñuble**, medido el 26-dic-2026:
- `PRC_NUBLE` (services3) trae `DOC`, `N_DOC` y `DO` en cada polígono, y `Limite_urbano` de GeoIDE los mismos datos por límite.
  Dos trampas: la capa `PRC_Coelemu_20160121` lleva en el nombre la fecha de una modificación (Resolución 189, sólo la zona S2A)
  y en el campo la del plan (3-feb-2010); Yungay trae `DO` vacío. En Ránquil los dos servicios dan números distintos (66 y 113).
- Los PDF de `instrumentosdeplanificacion.minvu.cl` **sí se bajan**, con la publicación completa del Diario Oficial. El
  servidor no manda su certificado intermedio: Python lo rechaza y el `curl.exe` de Windows completa la cadena y lo verifica.
  No hace falta desactivar la verificación.
- El portal describe mal la modificación de Coelemu («deja sin efecto declaratoria»): manda el Diario Oficial.

**Otras vías para buscar**, sin probar: los originales de los estudios PRISMA 2001 y 2008 (100 años, ríos Ñuble, Cato y
Chillán); las tesis de la UdeC; los estudios de cauce que Vialidad exige para cada puente; las declaraciones de impacto de
centrales, loteos y extracción de áridos, que traen eje hidráulico; las sentencias por inundaciones, con peritajes; los planes
de emergencia de las 33 y 21 comunas; y las fotos aéreas del SAF antes y después de una crecida.

### 1.2g Biobío: qué se publicó y qué quedó dudoso, 26-dic-2026

Las 614 zonas son 435 de desborde de cauce, 90 de anegamiento, 84 desde el mar (28 nombran tsunami; las otras 56 no dicen qué) y 5 de napa.
Reemplazan a los 531 polígonos de la capa nacional. La diferencia es el plan de Contulmo de 2022 (78 zonas nuevas), el plan
nuevo de Hualpén, y Tirúa, donde la nacional pone 5 zonas de río como remoción en masa. La tabla, con el motivo de cada
decisión, está en `scripts/geoide_biobio.py`.

**Dudosas que se publican, con la duda escrita en la ficha:**

| Zona | Qué pasa |
|---|---|
| San Pedro de la Paz, 13 zonas (nueve son residenciales y suman 1.439 ha) | La [ordenanza](https://www.bcn.cl/leychile/navegar?idNorma=1023949) las nombra áreas de riesgo sin decir de qué amenaza (leída en [Modulor](https://modulor.cl/planes-reguladores/san-pedro-de-la-paz/titulo-4-disposiciones-generales-y-especificas/), un tercero). El fenómeno lo pone la capa nacional: 106 polígonos juntan inundación con incendio forestal, y 96 de ellos también remoción en masa |
| Talcahuano, 8 zonas; Mulchén ZR; Cabrero y Cañete ZR-2 | El nombre no dice por qué se restringe: el fenómeno es el de la capa nacional |
| Tomé ZRES 2 | GeoIDE dice deslizamiento y la capa nacional, inundación |
| Penco ZEC-3, ZEC-4 y ZEC-6 | «Inundaciones» junto a la costa, sin decir si son del mar |
| Santa Bárbara R2 | El plan la llama protección de laderas y quebradas |
| Lago Lanalhue ZR-2 | Seccional de 1996, se monta con el plan de Contulmo de 2022 |

**Leídas y dejadas afuera:** Cabrero ZR-1 (su norma habla de derrumbes, aunque la nacional ponga inundación a 3 de 12);
Chiguayante ZR4 y ZR5 (la [ordenanza de 2018](https://chiguayante.cl/transparencia/2018/7_ACTOS%20Y%20RESOLUCIONES%20CON%20EFECTOS%20SOBRE%20TERCEROS/ORDENANZAS/ORDENANZA%20PLAN%20REGULADOR%202018.pdf)
las define como el cauce más una faja de resguardo); Santa Juana ZRBE, Yumbel ZEH-2(c) y Alto Biobío R2 y R3 (no nombran
inundación); los diez polígonos sin nombre de Nacimiento, y las «protecciones de drenaje».

**Once comunas sin zona de inundación.** Siete tienen plan en GeoIDE, pero ninguna zona de agua que lo sea: Concepción,
Chiguayante, Lota, Curanilahue, Florida, Santa Juana y Alto Biobío. Las cuatro primeras suman 385.444 personas. Quilaco,
Quilleco, San Rosendo y Tucapel no tienen plan en GeoIDE.

**Satélite (Sentinel-1), cuatro crecidas, cada una por separado:**

| Crecida | Pasadas | Hectáreas | Respaldo de la fecha |
|---|---|---:|---|
| jul y ago de 2026 | 3 y 4-ago (órbitas 156, 164 y 83) | 1.185 | [alerta roja regional del 1-ago](https://www.biobiochile.cl/noticias/nacional/region-del-bio-bio/2026/08/01/declaran-alerta-roja-en-la-region-del-bio-bio-por-peligro-de-desbordes.shtml) |
| jun de 2024 | 13-jun (156) | 1.771 | [desborde del Vergara, 12-jun](https://www.cnnchile.com/pais/senapred-alerta-roja-nacimiento-desborde-rio-vergara_20240612/) |
| ago de 2023 | 25-ago (91 y 83) | 365 | [alerta roja regional del 20-ago](https://www.eldinamo.cl/pais/2023/08/21/senapred-declara-alerta-roja-en-el-biobio-por-desbordes-de-rio-laja-y-rio-andalien/) |
| jun de 2023 | 26-jun (91 y 83) | 450 | [alerta roja regional del 25-jun](https://www.biobiochile.cl/noticias/nacional/region-del-bio-bio/2023/06/25/amplian-alerta-roja-para-toda-la-region-del-bio-bio-por-desborde-de-rios.shtml) |

- **Los embalses engañan.** Antes de sacarlos, junio de 2023 daba 914 ha y 495 eran el embalse Ralco subiendo. Ahora se
  excluyen lagos y embalses con los contornos de OpenStreetMap (`scripts/31_lagos_embalses.py`).
- Los puntos de SENAPRED tienen agua a menos de 300 m entre 2,4 y 2,6 veces más que puntos al azar; en agosto de 2023, sólo
  1,5 veces: la pasada fue cinco días después de la alerta.
- Lo que sigue en duda va en la incertidumbre de la capa: bancos de arena en el cauce, la costa entre Laraquete y Arauco, y la
  cola del embalse Ralco. Curanilahue, muy dañada en 2024, no aparece en
  ninguna de las cuatro: el radar subestima en ciudad y sólo ve el día de la pasada.

**Sin abrir, de más a menos prometedor:**
- [Álbum SIT 449 de la DGA](https://repositoriodirplan.mop.gob.cl/biblioteca/items/067efa9d-01d0-4060-abaf-78308fbd20c8): la
  lámina que se descartó para Malleco dibuja sus zonas de riesgo entre Nacimiento y Negrete. **Abierto el 26-dic-2026: sirve,
  ver §1.2h.**
- El estudio de riesgos de la modificación 3 del plan de Lebu, único documento del registro ambiental de la región cuyo
  nombre anuncia cartografía de riesgo. **Abierto el 26-dic-2026: ver §1.2h.**
- El Plan Regulador Metropolitano de Concepción está en vectorial (`08_PRI_Biobio`, 594 polígonos) sólo como
  zonificación: ninguna de sus 26 zonas nombra inundación (leídas el 26-dic-2026). No rinde.

### 1.2h Mapas nuevos en las tres regiones, 26-dic-2026 (auditoría de puntos ciegos)

Todos bajados y mirados como imagen. **Ninguno está en el visor ni se comparó con otra fuente.** Archivos en
`data/raw/levantamiento_2026-12_puntos-ciegos/`. La tabla ordenada por valor y esfuerzo, con enlaces, está en
[`docs/auditorias/2026-12-26-puntos-ciegos/MAPAS_ENCONTRADOS.md`](auditorias/2026-12-26-puntos-ciegos/MAPAS_ENCONTRADOS.md).

| Fuente | Comunas que gana | Lo que hay que saber |
|---|---|---|
| Álbum SIT 449, láminas 7 a 12 (DGA, 2019) | Santa Juana, Quilaco, San Rosendo, Quilleco, y completa Los Ángeles, Mulchén, Hualqui, Nacimiento, Negrete | Grilla UTM 19S, WGS 84. No declara período de retorno ni método. La mancha incluye el cauce normal. En Concepción, menos de 5 ha |
| Informe del SIT 449, capítulo 17 | Concepción, Chiguayante, San Pedro de la Paz y otras | Crecida de julio de 2006 sobre foto, sin grilla. Nombra a funcionarios y vecinos: revisar antes de dejar copia |
| Diagnóstico río Andalién (INH para la DOH, 2015) | Concepción | Iber 2D, 2 a 100 años. Grilla sin rótulos; se ubicó con las calles, ±15 m (`scripts/36_estudio_andalien.py`). Desde v48 está dibujado en el visor. Los planos 1:2.000 existen (anexo III) y no están publicados |
| Cartas CITSU del SHOA | Lota, Trehuaco, y completa Talcahuano, Penco, Tomé, Arauco, Coronel y otras | Tsunami, polígonos KMZ con profundidad. **Desde la v49 están dibujadas en las tres regiones** (13 cartas, `scripts/39_tsunami_shoa.py`), con uso aprobado por Nicolás el 27-dic-2026. La carta prohíbe reproducirla sin autorización escrita (Ley 17.336): se cita y no se ofrece como descarga. La orilla calza con la costa a entre 15 y 90 m según la carta; el borde tierra adentro no se pudo comprobar. Donde la carta se corta en línea recta el visor lo marca |
| Defensas fluviales del Imperial (DGA, 1995) | Lautaro; Galvarino y Nueva Imperial ganan período de retorno | Líneas de 5 a 100 años, 1:2.000. Coordenadas locales. Situación sin obras |
| Planes en trámite: Quillón (2025), Quirihue (2022), Pinto (2023), Yungay (2023) | Quillón, Quirihue, Pinto | **Sin efecto legal.** Quillón y Quirihue traen el riesgo en capas vectoriales del PDF |
| Desembocadura del Itata (DOP, 2019) | Trehuaco y Coelemu | HEC-RAS 2D, crecidas de 2015 y 2019. Sin grilla: la de junio de 2015 se ubicó con las calles, ±30 m (`scripts/41_crecida_itata.py`), y está en el visor desde la v50. Va la unión de sus dos casos, con la barra de arena poco abierta y más abierta. La de mayo de 2019 casi no sale del cauce |
| Plan maestro de aguas lluvias de Los Ángeles (DOH, 2003) | Los Ángeles urbano | Anegamientos fechados, 2002 y 2003. Grilla UTM, datum no declarado |
| Tesis UdeC y UBB | Curanilahue, Chiguayante, Concepción, Arauco | Las comprobadas son CC BY-NC-ND: enlazar; dibujarlas exige permiso |

**No rinde (abierto y mirado):** planes vigentes de San Carlos y San Ignacio, sin zona de inundación; Perquenco, franja fija de
50 m a cada cauce; plano de Victoria de 1992; el resumen del plan maestro de Temuco y Padre Las Casas (2002) nombra zonas de inundación en
la leyenda y no dibuja ninguna visible; plan maestro de Villarrica (2016), sólo colectores; «Catastro de obras en cauces» de la
DGA (2006), es de Santiago. El plan maestro de Talcahuano, San Pedro y Chiguayante (2002) tiene ficha en la DGA, sin archivo.

**Siguen sin ningún mapa:** Padre Las Casas (80.384 personas), San Carlos (55.482), Victoria (33.991), Coihueco (29.605), Freire,
San Ignacio, Florida, Tucapel y Alto Biobío. En las tres últimas del Biobío no se hizo búsqueda propia.

**Sin abrir, de más a menos prometedor:**
- [Anexo SIG del SIT 449](https://snia.mop.gob.cl/PIA/items/c1d14625-1b52-4ff3-85d9-a43694e5ab19), 7,1 GB en diez partes. SOSPECHA: trae
  en vectorial las zonas que en el álbum son imagen. Bajarlo antes de dibujar nada a mano.
- Alerta de crecidas de la VIII Región (DGA, 1986), 265 MB.
- Expedientes ambientales de Arauco, Nacimiento, Negrete, Hualqui, Tomé y Talcahuano; primer informe ambiental de Lota.
- CIGIDEN, catálogo de SERNAGEOMIN (el informe IR-10-43 de 2010 dice tener 21 mapas), SEIA y los ArcGIS regionales.
- Sitios municipales que no respondieron: El Carmen, Ñiquén, San Fabián, Ninhue, Portezuelo, Ránquil, Cholchol, Melipeuco,
  Ercilla, Los Sauces, Curacautín, Vilcún, Padre Las Casas. No es ausencia.

**Trampa de la DOH:** la ruta `productosyservicios/Documents/PM/` responde 200 con una página de error. La viva es
`doh.mop.gob.cl/uploads/sites/8/2024/11/PM-NN-RESUMEN-EJECUTIVO.pdf`.

### 1.2f Biobío, 27-dic-2026: documentos abiertos y portal de planes

**Registro ambiental.** Se abrieron los 172 documentos distintos del Biobío (10.721 páginas; 3 RAR del estudio de una
línea eléctrica no se dejan abrir, y no son de una comuna). Traen mapa de inundación 79 páginas: Arauco (Horcones),
Contulmo, Coronel, Hualpén, Hualqui, Lebu, Nacimiento, Quilleco y el plan metropolitano. La lista, con lo que muestra
cada página, está en `config/laminas_revisadas_biobio.yaml`.

**Portal de planes** (`region=08`, 165 registros). Dio la fecha de las zonas que no traían año y tres comunas que se
daban por perdidas:

- **Florida** sí tiene plan regulador: Resolución 53, Diario Oficial del 17-nov-2007. Sus dos planos no dibujan zonas de
  inundación: el artículo 14 exige un estudio de riesgo «en zonas afectadas», sin decir cuáles.
- **Alto Biobío**: Ralco está en el plan de Santa Bárbara de 1999. El plano dibuja pendientes y protección de cauces, no
  una zona inundable.
- **Tucapel**: sólo límites urbanos de 1979 y 1987. El plan nuevo está en desarrollo.
- **Quilleco** tiene planos propuestos con «áreas de riesgo de inundación» y cuadrícula: se pueden ubicar.
- No está el seccional El Venado, de San Pedro de la Paz: sus 7 zonas siguen sin año.
- No responde el sitio de la Municipalidad de Antuco, que tendría el estudio de riesgo de 2013.

### 1.2e Búsqueda del 25-dic-2026 (segunda parte)

**Portal oficial de planes, `portalipt.minvu.cl`: funciona.** La página es una aplicación; los datos salen de una API
pública sin clave: `https://portalipt-api.minvu.cl/instrumentos?paginated=true&page=1&perPage=10&region=09` (146
registros de la región, 145 distintos). Con `perPage` alto o sin región da 504: pedir de a 10 y reintentar. Resumen en
`docs/auditorias/2026-12-25-levantamiento/portalipt_araucania.json`. Cambió esto en `config/planes.yaml`:

- **Freire**: figura una promulgación del 29-may-2025, pero el plan sigue «En Desarrollo» y no se encontró su
  publicación. El respaldo pide cuenta del Ministerio: hay que pedirlo por transparencia.
- **Teodoro Schmidt**: desistido el 11-jul-2024, porque el concejo rechazó el anteproyecto. **Saavedra**: desistido el
  4-feb-2023. **Lonquimay**: actualización desistida, sin fecha. **Angol**: acto de inicio del 13-may-2026, comprobado
  en el decreto.
- **El portal también se equivoca.** El «acto de inicio 2026» de Saavedra enlaza un decreto que cita normas de 2010; a
  Victoria le pone la misma fecha que a Traiguén y no calza con su Diario Oficial (3-oct-1992); a Toltén le pone el
  29-may-2026 y la publicación es del 8. En esos casos se dejó la fecha leída en el Diario Oficial.
- No reintentado: los PDF de `instrumentosdeplanificacion.minvu.cl` (la red cortó). Es la segunda copia oficial de los
  planos que hoy enlazamos a Drive.

**Memorias escaneadas, leídas con OCR (377 páginas).**

- **Galvarino tiene zona inundable vigente y dibujada.** Su límite urbano (Diario Oficial del 13-feb-1995, artículo 3)
  declara «zona potencialmente inundable» lo que está bajo la cota 96, y el plano a 1:2.000 la achura sobre calles con
  nombre. No trae grilla UTM: se ubicó con cruces de calles (abajo). La cota es la del plano: no
  se sabe su referencia, así que no se puede cruzar con un modelo de elevación sin comprobarla.
- Cholchol, Cunco, Curarrehue y Melipeuco: su límite urbano prohíbe construir en zonas inundables sin decir dónde están.
- Los Laureles (Cunco): la memoria nombra zonas inundables con restricción, sin dibujarlas.
- Curacautín: el decreto nombra áreas inundables en general. Padre Las Casas (ordenanza de Temuco de 1983): protege las
  riberas del Cautín graficadas en el plano, sin hablar de inundación.
- El OCR usó el modelo de inglés, que es el instalado: puede haberse saltado palabras.

**Tesis.** Ninguna trae una mancha de inundación ubicada. Jaramillo (UACh, 2013) modela el Cautín en el Tercer Puente
de Temuco para 200 y 300 años, sin coordenadas (comprobado). Soto (UdeC, 2022) reúne cotas históricas y una tabla de
defensas con UTM entre Cajón y Labranza (informado, sin volver a comprobar). Repositorios que no se pudieron consultar:
U. de Chile, UC, UC Temuco, UFRO, USACH y U. Mayor (`sin_resultado_E.json`). No es ausencia.

**Obras, Banco Integrado de Proyectos.** 221 registros de la región en `hallazgos_F.json`, con código, etapa y montos.
Cotejados en la consulta pública los 14 que citan las solicitudes
(`cotejo_bip.json`): existen y el nombre calza, pero 40002799 es de la Seremi de Vivienda y 40043587 y 50001079 de la
Comisión Nacional de Riego. Los demás, sin cotejar. Las que más importan para un terreno: defensas en Loncoche (30101997), Cautín urbano
(30106352), Cholchol en Nueva Imperial (30078294), Lumaco (30099413) y enrocado en Comuy (40073569). Una obra registrada
no es una obra hecha: la etapa y el año son los de la última solicitud de fondos.

**Planos escaneados**, `scripts/28_planos_escaneados.py`. Galvarino y Curarrehue se publican
desde el 25-dic-2026, como trazado derivado; los otros dos quedan de comprobación.

| Plano | Hectáreas | Error de ubicación | Error del borde, estimado | ¿Aporta? |
|---|---|---:|---:|---|
| Galvarino, 1:2.000 | 20,6 bajo la cota 96; 12,3 achuradas | 1,7 m | 1,9 m | Sí: no hay otro polígono |
| Curarrehue, estudio de 2022, p. 30 | 100 alta; 306 media | 23 m | 10 m | Sí: el visor sólo tiene Catripulli |
| Loncoche PR-08 | 19,6 | 3,4 m | 6,0 m | No: el MINVU ya publica esas zonas |
| Trovolhue PR-2 | 66,5 | 9,0 m | 4,7 m | No: ya publicado, coincide en 94 % |

El error de ubicación es contra las calles de OpenStreetMap, que tienen el suyo y no lo declaran. Loncoche y Trovolhue
están en **PSAD56** y no lo dicen. En Galvarino la norma habla de la cota 96 y el achurado cubre menos: van las dos.
La figura de Curarrehue mide 100 ha de clase alta y el texto dice 146,3: no se sabe por qué. Catripulli (página 33) ya está en el
visor desde otra lámina.

### 1.2b Evaluación Ambiental Estratégica — la llave del expediente completo ✅ verificado

**Todo Plan Regulador Comunal de Chile debe pasar por Evaluación Ambiental
Estratégica**, y el Ministerio del Medio Ambiente publica cada procedimiento con
sus documentos adjuntos, sin autenticación. Es un único portal que da acceso a
los expedientes de planificación territorial de todo el país.

- Tabla nacional: https://eae.mma.gob.cl/reporte-general — **524 procedimientos**
- Ficha con adjuntos: `https://eae.mma.gob.cl/file/<id>` (ids 1–536)
- Los PDF viven en `https://eae.mma.gob.cl/storage/documents/<nombre>.pdf`

No hay buscador de texto ni índice de documentos: por eso
`scripts/05_eae_documentos.py` construye el índice que falta.

**Resultado del rastreo (6-ago-2026): 5.991 documentos públicos a nivel nacional.
La Araucanía: 30 procedimientos, 411 documentos, 25 comunas cubiertas.**

Tipología de los adjuntos, y qué sirve para cartografía:

| Patrón de nombre | Qué es | Valor cartográfico |
|---|---|---|
| `04_Anteproyecto-Planos_*` | **Láminas del anteproyecto** | Alto — es cartografía pura |
| `04_Anteproyecto_*` | Memoria explicativa | Medio — figuras de riesgo |
| `02_*_IA_*` | Informe Ambiental | Medio — capítulo de riesgos |
| `01_Ingreso_*`, `03_Rpt_*` | Trámite administrativo | Nulo |

⚠️ **Sólo 1 de los 411 documentos tiene "riesgo" en el nombre del archivo**
(`04_Anteproyecto-Estrudio-Riesgos_PRC_Purén_VF.pdf`, con la errata incluida).
Filtrar por nombre de archivo hace perder casi todo: la cartografía de inundación
está *adentro* de documentos que se llaman "Anteproyecto". Por eso
`scripts/07_buscar_laminas_riesgo.py` abre los PDF y busca página por página.

**Resultado del escaneo de los 34 documentos `*Planos*` de La Araucanía:
31 láminas cartográficas con contenido de amenaza hídrica, en 15 documentos.**

| Comuna | Láminas | Documento |
|---|---:|---|
| Vilcún | 6 | `04_Anteproyecto-Planos_PRC_Vilcún.pdf` |
| Collipulli | 3 | `04_Anteproyecto-Completo-Planos_PRC_Collipulli` |
| Teodoro Schmidt | 3 + 3 | dos versiones del anteproyecto |
| Pitrufquén | 2 + 2 | dos versiones |
| Pucón | 2 + 2 | versiones v3 y v4 |
| Purén | 2 | `04_Anteproyecto-Planos_PRC_Purén_VF` |
| Galvarino | 1 ×3 | tres versiones |
| Villarrica–Pucón (PRI) | 1 ×2 | |
| Traiguén | 1 | |

⚠️ **Dos tipos de lámina, y un detector que sólo veía una.** El primer intento
buscó "página con imagen y poco texto" y encontró **cero**. El motivo: los planos
de anteproyecto son **hojas de plóter vectoriales** (Vilcún: 150×60 cm, 5.018
trazos vectoriales, 6.000 caracteres de rótulos). Tienen *mucho* texto, que es
justo lo contrario del criterio. Hay que distinguir:

- **Plano de plóter**: superficie > 1.000.000 pt² (A4 son ~501.000) y ≥200
  objetos (trazos + rótulos + imágenes). El texto no discrimina.
- **Lámina rasterizada** dentro de un informe carta: ≤1.000.000 pt², <1.500
  caracteres y una **imagen que cubra ≥18% de la hoja**. Es el caso del catastro
  de anegamientos de Temuco (54% de la hoja).

⚠️ **El falso positivo que hay que evitar**: pedir sólo "hay una imagen" marca como
lámina cualquier página de texto, porque **el logo de la consultora está en el pie
de todas las hojas**. Exigir fracción de superficie lo elimina. Verificado: sin ese
filtro, la p86 del Estudio Fundado de Riesgos de Temuco —prosa sobre obras en el
canal Gibbs— se publicaba como si fuera un mapa.

✅ **Hallazgo que abarata la georreferenciación**: los planos de plóter traen la
**grilla de coordenadas UTM rotulada en los márgenes**, y en muchos casos esos
rótulos son **texto vectorial con posición exacta** dentro del PDF, no una imagen.
Cada cruce de grilla es entonces un punto de control de coordenada exacta.

**Resultado: 24 planos georreferenciados automáticamente** (`scripts/08_…`), con
RMSE leave-one-out mayoritariamente bajo 0,20 m (20 se publican; 4 resultaron ser
copias exactas del mismo plano):

| Comuna | Planos | RMSE | Resolución |
|---|---:|---|---|
| Vilcún | 5 | 0,02 – 0,09 m | 0,21 m/px |
| Teodoro Schmidt | 6 | 0,15 – 0,20 m | 0,42 m/px |
| Pitrufquén | 4 | 0,03 – 0,04 m | 0,42 m/px |
| Pucón | 4 | 1,31 – 1,81 m | 0,77 m/px |
| Galvarino | 3 | 0,11 m | 0,42 m/px |
| Traiguén | 2 | 0,19 m | 0,42 – 0,51 m/px |

Verificación independiente sobre Vilcún: la hoja aterriza en −38,667 / −72,216
(la localidad), 4,00 × 1,50 km, y los puntos críticos de SENAPRED —dataset que no
participó en la georreferenciación— caen sobre las calles y el cauce dibujados.

⚠️ **Dónde falla, y por qué el rechazo es correcto.** 8 de 31 láminas se
descartaron. La causa verificada en el PRC de Purén: **los rótulos de la grilla
están vectorizados**, no son texto. El PDF trae 490 objetos de texto y 50.177
trazos, y en su capa de texto los únicos números son `1976`, `1992` y `2026`
(referencias legales). El plano sí muestra la grilla al renderizarlo —se leen
5791000, 5790500, 5790000— pero es dibujo, no texto.
→ Camino pendiente para recuperarlos: **OCR sobre los márgenes renderizados**.

⚠️ **Tipos de objeto de pdfium**: `1 = TEXTO`, `2 = TRAZO`, `3 = IMAGEN`. Es fácil
invertir 1 y 2 y sacar conclusiones equivocadas sobre la composición de una página.

### 1.3 Estudios Fundados de Riesgo (anexos de los PRC)

Documento clave para Temuco, verificado descargable ✅:

- `Cap9-5-Estudio-Fundado-Riesgos.pdf` — https://www.temuco.cl/wp-content/uploads/2022/04/Cap9-5-Estudio-Fundado-Riesgos.pdf
- `Cap9-2-Estudio-Aguas-Lluvias.pdf` — https://www.temuco.cl/wp-content/uploads/2022/04/Cap9-2-Estudio-Aguas-Lluvias.pdf

Son PDF con cartografía rasterizada. **Este es el caso típico** que hay que
georreferenciar. En el de Temuco, la **página 13 del Estudio de Aguas Lluvias** es
la *"Figura N°1: Catastro de Anegamientos Estacionales, año 2015"* — el plano de
la ciudad con los tramos de calle anegados marcados en rojo. Exactamente el tipo
de información que existe, es pública y no llega a nadie.

Otros estudios de riesgo hallados directamente en sitios municipales, todos
verificados descargables y ya incorporados al pipeline (`scripts/03_…`) ✅:

| Comuna | Documento | URL |
|---|---|---|
| Pucón | Estudio Fundado de Riesgos y Protección Ambiental | https://www.sustentapucon.cl/wp-content/uploads/2022/02/Estudio_Fundado_Riesgos_Proteccion_Ambiental-3.pdf |
| Teodoro Schmidt | Estudio de Riesgos PRC (E5) | https://muniteodoro.cl/portal/wp-content/uploads/2023/05/Estudio-Riesgos-PRCTS-E5.pdf |
| Purén | Anteproyecto — Estudio de Riesgos | vía EAE (`04_Anteproyecto-Estrudio-Riesgos_PRC_Purén_VF.pdf`) |
| Collipulli | PRC completo | https://municipalidadcollipulli.cl/wp-content/uploads/2022/07/PRC-1.pdf |

### 1.3b Barrido automático de los 32 sitios municipales ✅ verificado

`scripts/12_cosechar_municipios.py` automatiza esta vía. Dos hallazgos que la
hacen viable:

**1. Los dominios se adivinan.** Las municipalidades chilenas usan un puñado de
patrones (`municipalidad<comuna>.cl`, `muni<comuna>.cl`, `<comuna>.cl`,
`m<comuna>.cl`…). Probándolos y verificando cuál responde HTML se descubrieron
**31 de 32** dominios sin buscar a mano. El único que falló fue Lonquimay
(`mlonquimay.cl`, patrón que quedó agregado).

**2. Son WordPress y exponen su biblioteca de medios.**
`/wp-json/wp/v2/media?search=<término>` permite **buscar directamente entre los
archivos subidos**. Es mucho más efectivo que rastrear enlaces y más considerado
con el sitio: una docena de consultas a la API en vez de sesenta descargas de
páginas.

> ⚠️ El rastreo por enlaces a profundidad 2 devolvía **cero en Temuco**, que sí
> publica sus estudios. Con la API pasó a 12 documentos. Si un municipio parece no
> publicar nada, probar la API antes de concluirlo.
>
> ⚠️ **No usar `media_type=application`** en esa consulta: descarta resultados
> válidos porque no todos los sitios clasifican así los PDF. Filtrar por la
> extensión de la URL.

**Resultado: 92 documentos de 7 comunas** (Purén 36, Angol 24, Temuco 10,
Curarrehue 9, Villarrica 5, Collipulli 4, Saavedra 4).

**Las otras 25 comunas genuinamente no publican estos documentos.** Verificado
consultando su biblioteca de medios: en Galvarino los únicos aciertos de "riesgo"
son afiches de prevención de riesgos laborales; en Cunco no hay ninguno. Para
ellas el registro EAE es la única vía.

⚠️ **Ruido a filtrar**: buscar "ordenanza" a secas trae la de tenencia de mascotas
y la de medio ambiente (50 MB). Palabras como *ordenanza*, *memoria*, *decreto* y
*plano* sólo cuentan acompañadas de algo que las ate a planificación territorial.

Patrón replicable si se hace a mano: buscar `<municipio>.cl` + "estudio fundado de
riesgos" / "actualización PRC". Pero el camino sistemático para el resto del país
es EAE (§1.2b), porque no depende de que cada municipio mantenga su sitio.

**Las dos vías son complementarias, no redundantes**: el municipio publica el
*Estudio Fundado de Riesgos* —el estudio que fundamenta la zonificación, con el
análisis de amenaza detallado— mientras que el registro EAE publica el expediente
del procedimiento (anteproyecto, planos, informes ambientales). Láminas de
inundación encontradas por la vía municipal: Teodoro Schmidt 7, Temuco 7 (5 en el
Estudio de Aguas Lluvias + 2 en el Estudio Fundado de Riesgos), Pucón 2.

Contenido de riesgo de inundación ya identificado en los anteproyectos 🔎:
- **Angol**: zona de riesgo asociada al río Malleco en su confluencia con el
  Vergara, y en el puente N°1 donde se unen el Picoiquén y el Rehue.
- **Traiguén**: el río pasó de ser límite de la ciudad original a cauce inmerso
  en ella; amenaza caracterizada como mediana-alta.

---

## 2. Estudios de ingeniería (sin efecto normativo, alta calidad técnica)

### 2.1 DOH — Planes Maestros de Evacuación y Drenaje de Aguas Lluvias

- Repositorio: https://doh.mop.gob.cl/ y https://repositoriodirplan.mop.gob.cl/
- Plan Maestro Temuco–Padre Las Casas aprobado por **D.S. MOP N°1941, 31-oct-2002** 🔎
  (norma en BCN: https://www.bcn.cl/leychile/Navegar?idNorma=206896)
- Existe actualización posterior del Plan Maestro de Temuco 🔎
  (https://adaptaclima.org/wp-content/uploads/2024/01/Digital_LIBRO-PLAN-MAESTRO-1.pdf)
- Formato: PDF. Definen red primaria, zonas de anegamiento y obras. Cubren ~50 ciudades.

### 2.2 SERNAGEOMIN — Geología para el Ordenamiento Territorial

- `Geología para el ordenamiento territorial: área de Temuco, Región de La Araucanía`,
  2007, Serie Geología Ambiental, esc. 1:100.000 🔎
  (tienda digital: https://tiendadigital.sernageomin.cl/es/ — ítem 2852)
- Incluye lámina de *peligros geológicos y problemas de obras civiles*.
- **Confirmado por inspección del org ArcGIS de SERNAGEOMIN** ✅: 208 servicios
  publicados, ninguno es una capa nacional de inundación. Lo temático disponible es
  remociones en masa (`Catálogo_de_eventos_de_RM_nacional`, `REMOCIONES_EN_MASA_SNGM_2005`,
  `Peligros_Geológicos_de_Flujos_Cuencas_Alta_Cordillera`), peligro volcánico y minería.
  → El supuesto inicial "SERNAGEOMIN solo tiene remociones" es **correcto**.


## 2b. Los dos repositorios del MOP que faltaban (30-ago-2026) ✅ verificado

**Corrección a §6b.** Ahí se anotó «DOH publica casi nada» tras mirar
`doh.mop.gob.cl`. Era cierto de ese CMS y **falso del MOP**: el acervo vive en
dos repositorios DSpace con API abierta que nadie había interrogado. Es el mismo
error de razonamiento que con Sentinel-1 — se anotó una propiedad del *sitio*
como si fuera del *organismo*.

| Repositorio | API | Acceso |
|---|---|---|
| **«Kimen», DIRPLAN** | `repositoriodirplan.mop.gob.cl/biblioteca/server/api` | abierta, sin credenciales |
| **Catálogo Documental DGA** (SNIA/PIA) | `snia.mop.gob.cl/PIA/server/api` | **403 a curl pelado; 200 con User-Agent de navegador + `Referer: https://snia.mop.gob.cl/PIA/`** |

> **Regla que queda, y ya van tres veces**: un 403 o un 500 no significa
> «cerrado». Antes de anotar una fuente como caída hay que reintentar con
> encabezados de navegador real. Pasó con el GORE, con el SEIA y ahora con la
> DGA.

### El hallazgo que más rinde: SIT N°449 (DGA, 2019)

**Álbum de planos del Sistema de Alerta Temprana de crecidas del Biobío**,
febrero 2019. Ficha:
`repositoriodirplan.mop.gob.cl/biblioteca/items/067efa9d-01d0-4060-abaf-78308fbd20c8`
· PDF de 23,8 MB, verificado leyendo bytes.

La lámina **5432-PLA-012, «Mapa Inundación Subcuenca Ríos Malleco y Vergara»**
(página 13) trae **retícula UTM impresa y rotulada** —150000/175000/200000 E,
5775000–5825000 N—, declara **UTM 19S WGS84** y su leyenda distingue «Zonas de
Riesgo de Inundación» de «Zonas de Riesgo de Inundación Plan Maestro».

### ❌ …y NO sirve. Verificado el 30-ago-2026.

Prometía ser la única cartografía que alcanzara a Ercilla y Los Sauces. Se
vectorizó y **se descartó**. Vale la pena contar cómo se descubrió, porque el
error era convincente:

Se georreferenció **bien**: escala verificada en ambos ejes con 0,09 % de
diferencia, y al superponer los puntos críticos de SENAPRED caen **exactos**
sobre Renaico, Angol, Los Sauces, Collipulli y Ercilla. La posición no era el
problema.

El problema es qué mapea. Las «Zonas de Riesgo de Inundación» que dibuja están
**todas en el corredor del Biobío**, entre Nacimiento y Negrete, fuera de La
Araucanía. Dentro de la subcuenca Malleco–Vergara —el polígono rosado, donde
están todas nuestras comunas— **no hay ni un solo polígono de riesgo**: la
subcuenca aparece como marco de contexto, no como área mapeada.

Las tres comprobaciones, por si alguien quiere rehacerlas:

| Prueba | Resultado |
|---|---|
| Puntos SENAPRED de Malleco a ≤300 m | **0 de 77**; el más cercano a 504 m, la mayoría entre 4 y 16 km |
| Intersección con el modelo GORE 2016 en el mismo marco | **11 ha de 10.887 = 0,1 %** |
| ¿Es un corrimiento? | No: desplazarla hasta 3 km en cualquier dirección no mejora la coincidencia |

> **La lección, y es reutilizable**: el título de una lámina nombra su **marco**,
> no necesariamente lo que mapea. «Mapa Inundación Subcuenca Ríos Malleco y
> Vergara» describe la hoja, no su contenido. Antes de invertir en
> georreferenciar hay que mirar **dónde caen las clases de la leyenda**, no hasta
> dónde llega la hoja.

Queda en `config/laminas.yaml` como bloque comentado con el detalle, para que
nadie la reintente.

⚠️ Otras dos salvedades verificadas: la página **no tiene capa de texto** (0
caracteres, 1.490 trazos vectoriales), así que hubo que rasterizarla —para eso se
agregó el modo `renderizar:` al script 18—; y la leyenda declara como fuente al
**Gobierno Regional del Biobío**, o sea es recopilación, no modelación nueva.

### Plan Maestro de Aguas Lluvias de Angol (2018) — con hidráulica de verdad

`repositoriodirplan.mop.gob.cl/biblioteca/items/ae38d1ec-…` · 14 MB. Es sólo el
**Resumen Ejecutivo**, pero trae caudales de crecida T=2…100 para el Picoiquén y
el Rehue, 92 puntos de inundación, y modelación **SWMM + Iber 2D**.

Eso importa mucho: **es más reciente y con hidráulica** que el Estudio de Riesgo
de 2013 que el proyecto ya vectorizó, que era álgebra de mapas sin caudales. Las
manchas están en el informe final, que **no está publicado** — candidato directo
a solicitud por Ley 20.285.

En La Araucanía sólo existen plan maestro de Angol y el diagnóstico de Villarrica
(2016). **Victoria, Traiguén y Collipulli no tienen.**

### Los PEGH existen y NO sirven para esto

Planes Estratégicos de Gestión Hídrica en Cuencas, descargables sin
credenciales: **Imperial 2021-07** (309 pp) y **Biobío 2021-08** (284 pp). Se
contaron sus figuras: 120 y 187 respectivamente, y **ninguna** lleva
«inundación», «crecida», «amenaza» ni «riesgo» en el título. Queda anotado para
no volver a mirarlos.

### El GORE reparte los expedientes de PRC por Google Drive

Ya **no responde 403** con encabezados de navegador. No publica el PROT ni el
informe metodológico del modelo 2016 —que sigue siendo el pendiente—, pero
reparte los **expedientes completos de Plan Regulador en una carpeta pública de
Google Drive** que incluye las 11 comunas de Malleco:
`drive.google.com/…/1eVpc0vrpnMFJjbgHbzgvC-4_V5yrry2Q`. Verificado bajando el
`Estudio_Riesgo.pdf` de Angol.

**Es la vía para Ercilla y Los Sauces**, que hoy no tienen ningún documento.

### SEIA: se automatiza, y responde

`POST seia.sea.gob.cl/busqueda/buscarProyectoResumenAction.php` con
`selectRegion=9` devuelve **214 expedientes** en las 11 comunas de Malleco. Los
anexos se bajan sin login: por ejemplo el «Anexo 01 Hidráulica» de la extracción
de áridos Piedras Negras, Renaico (expediente 2145188301),
`seia.sea.gob.cl/archivos/2019/12/11/01_Hidraulica.rar`, responde 200.
🔎 Que ese anexo traiga mancha de inundación **no está verificado**: no se abrió.

### Sin hallazgo

- **Tesis**: no hay modelación hidráulica 2D en Malleco. La UdeC tiene hidrología
  del Vergara (2024, 2025) — caudales, no manchas.
  ⚠️ `repositoriodigital.ufro.cl` **ya no existe**; el vivo es `repositorio.ufro.cl`.
- **Servicios OGC**: `ide.mop.gob.cl`, `geoportal.dga.mop.gob.cl` e `ide.cl` no
  exponen GeoServer (404).
- **CDA47 de la DGA** (1986): narra desbordes en Victoria, Traiguén y el camino
  Lumaco–Purén, pero sus planos son de Carahue y Nueva Imperial.

---

## 3. Capa operacional — el hallazgo principal ✅ verificado

### SENAPRED — Puntos Críticos, Programa Invierno

- Endpoint abierto, sin autenticación:
  `https://services5.arcgis.com/i7S5PSnIJAUcWvSE/arcgis/rest/services/compilado_INV_2026/FeatureServer/0`
- **15.799 puntos a nivel nacional**, temporada 2026.
- Series anteriores disponibles: `Registro_Puntos_Críticos` (2020, 2021, 2022),
  `compilado_invierno`, `compilado_estival`.

Esquema de atributos:

| Campo | Contenido |
|---|---|
| `Región` / `Provincia` / `Comuna` / `Sector` | localización administrativa |
| `Causa_del_` | tipología del evento (11 categorías) |
| `Nivel_de_R` | Muy Alto / Alto / Medio / Bajo / Solucionado |
| `Acciones_P`, `Acciones_S` | acciones preventivas y de solución |
| `La_soluci`, `Si_la_resp` | quién es responsable (DOH, Vialidad, municipio…) |
| `Tipo_de_So` | tipo de solución |
| `Longitud`, `Latitud` | WGS84 |

**La Araucanía: 1.374 puntos críticos** (6ª región del país). Desglose por causa:

| n | Causa |
|---:|---|
| 434 | Inundación por desborde de cauce |
| 278 | Colapso colectores de aguas lluvia / alcantarillados |
| 191 | Anegamiento de caminos / pasos a desnivel |
| 113 | Acumulación de nieve |
| 111 | Deslizamiento / derrumbe / rodado / caída |
| 86 | Interrupción de caminos |
| 62 | Subsidencia / licuefacción / socavamiento / erosión |
| 37 | Congelamiento de caminos |
| 35 | Daño o pérdida en infraestructura |
| 21 | Flujos de barro/detritos (aluvión) |
| 6 | Activación de quebradas |

Nivel de riesgo en Araucanía: **292 Muy Alto**, 472 Alto, 415 Medio, 183 Bajo,
12 solucionados.

Top comunas: Purén (106), Temuco (72), Curarrehue (71), Saavedra (69),
Padre Las Casas (68), Nueva Imperial (65), Ercilla (65), Curacautín (59),
Villarrica (58), Carahue (55), Pucón (54), Teodoro Schmidt (54).

> ✅ Encoding: verificado byte a byte — el servicio entrega **UTF-8 válido**
> (`Regi\xc3\xb3n`). El mojibake que aparece al inspeccionar desde consola Windows es
> de la consola, no del dato: usar `PYTHONIOENCODING=utf-8`. No aplicar "reparación"
> de mojibake al ingerir, porque corrompería el texto correcto.

### Otras capas SENAPRED públicas ✅

Del mismo org (`geoportalonemi`, 426 ítems): `Amenaza_por_Tsunami_2024`,
`AMENAZA_VOLCÁNICA_2024`, `Amenaza_por_Incendio_Forestal`, `Servicios_2024`
(salud/bomberos/educación/carabineros), `VIAS_EVAC`, `PE_VOLCÁNES_CHPREP`,
`OBRAS_MINVU_MOP`, `viviendas_afectadas`, `Inunda_R_Minas` (Río de las Minas,
Punta Arenas — única capa de inundación puntual).

> El proyecto `Valles/` ya tiene los scripts `08_descargar_senapred.py` y
> `09_sharding_senapred.py` que consumen este mismo org — **reutilizar, no reescribir**.

---

## 4. Amenaza modelada global (línea base continua)

### 4.1 JRC Global River Flood Hazard Maps v2.1 🔎

- Google Earth Engine: `JRC/CEMS_GLOFAS/FloodHazard/v2_1`
- JRC Data Catalogue: https://data.jrc.ec.europa.eu/collection/id-0069
- 7 períodos de retorno: 10, 20, 50, 75, 100, 200, 500 años. Resolución ~90 m.
- Modelos LISFLOOD (hidrología) + LISFLOOD-FP (hidrodinámica).
- **Licencia CC BY 4.0** — redistribución permitida con atribución.
- Limitación conocida: subestima cuencas pequeñas y no modela drenaje urbano.

### 4.2 Google Flood Hub 🔎

- Chile cubierto desde 2023 (pronóstico fluvial hasta 7 días).
- Julio 2026: se sumó pronóstico de **inundación urbana repentina a 24 h**
  (metodología Groundsource).
- Gratuito, sin registro. Existe API de Flood Forecasting de Google.

### 4.3 ARClim — inundación por desborde de ríos (MMA) ✅ verificado

> Estaba anotado en §7 como «referencia secundaria». Era un error de
> clasificación del mismo tipo que los de §1.2 y §5b: se archivó como atlas
> divulgativo algo que expone una **API pública documentada**. Consumido por
> `scripts/17_arclim_desbordes.py`.

- Vista: https://arclim.mma.gob.cl/atlas/view/desbordes_rios_cbit/
- API: `https://arclim.mma.gob.cl/api/datos/sitios_desbordes/geojson?attributes=…`
  Sin autenticación. ⚠️ La documentación escribe las rutas **con barra final** y
  así devuelven 404; van **sin** barra. El listado de capas es `/api/capas`.
- Los atributos de cada cadena de impacto no salen por API: están en un
  `var config = {…}` embebido en el HTML de la vista.
- Autoría: Ricchetti, Mendoza y Jerez (FCFM, U. de Chile), actualizada en 2022
  por MMA / Naciones Unidas / Centro de Cambio Global UC.

**252 sitios de análisis en centros poblados de Chile, 46 en La Araucanía**,
cubriendo **26 de las 32 comunas**. Cada sitio trae río principal, estaciones
fluviométricas DGA asociadas, e índices de amenaza, exposición, vulnerabilidad y
riesgo para T=25, 50 y 100 años, en presente y proyectado a 2035-2065.

**Por qué vale**: cubre **cinco de las siete comunas que no tienen ni un
documento** —Cholchol, Loncoche, Los Sauces, Melipeuco y **Padre Las Casas**, el
vacío más grave de la región— y las cinco que tenían documentos sin cartografía.
Quedan sin cubrir Curarrehue, Ercilla, Perquenco, Pucón, Purén y Saavedra.

⚠️ **No es una mancha de inundación**: es un punto por localidad con un índice
adimensional. No responde «¿se inunda mi casa?». Capa C, escala de localidad.

⚠️ **El índice de amenaza PRESENTE no mide amenaza.** Verificado sobre los 252
sitios del país: `t25` vale 0,4 en todos, `t50` 0,6 en todos, `t100` 0,8 en
todos. Es una recodificación del período de retorno, constante en el territorio:
no distingue Temuco de Lonquimay. El script **lo excluye de la salida** y se cae
si alguna vez deja de ser constante —porque entonces sí sería un dato útil y
excluirlo en silencio nos haría tirarlo. Lo que sí varía es la amenaza **futura**,
la exposición, la vulnerabilidad y el riesgo.

### 4.4 Elevación 🔎

- IDE Chile publica **DEM ALOS PALSAR 12,5 m** por región, descarga directa:
  https://ide.cl/descarga/capas.html
- No hay cobertura LiDAR nacional. LiDAR existe solo en zonas prioritarias.
- Alternativas globales: Copernicus GLO-30, FABDEM (DEM corregido por vegetación
  y edificios — relevante porque SRTM/ALOS sobrestiman altura bajo dosel en la
  Araucanía y arruinan el cálculo hidrológico).

---

## 5. Tiempo real

- **DGA HIDROlínea / Sistema Hidrométrico en Línea** 🔎 — 1.330 estaciones
  transmitiendo, dato horario. Fluviométricas (caudal, nivel, temperatura del agua),
  meteorológicas, nivométricas. https://snia.mop.gob.cl/dgasat/pages/dgasat_param/dgasat_param.jsp?param=1
- **Sentinel-1 SAR** — huella observada de inundación. Ver §5b: **no requiere
  cuenta**, contra lo que se había anotado.

## 5b. Sentinel-1 sin ninguna credencial ✅ verificado

> ⚠️ **Corrección al levantamiento inicial**, del mismo tipo que la de §1.2 y por
> el mismo motivo de fondo. La primera pasada anotó la capa B como «bloqueada por
> credenciales de Copernicus Data Space». Era cierto de CDSE y **falso del dato**:
> se registró «requiere credenciales» como una propiedad del *producto* cuando era
> una propiedad de *un proveedor*. El mismo Sentinel-1 se distribuye por varios
> espejos con políticas de acceso distintas.

Las tres piezas, todas verificadas leyendo bytes reales el 9-ago-2026:

| Pieza | Endpoint | Autenticación |
|---|---|---|
| Catálogo | `planetarycomputer.microsoft.com/api/stac/v1/search` | ninguna |
| Catálogo alternativo | `catalogue.dataspace.copernicus.eu/odata/v1/Products` | ninguna para consultar; OAuth **sólo para descargar** |
| Firma de acceso | `planetarycomputer.microsoft.com/api/sas/v1/token/sentinel1euwest/s1-grd` | ninguna |
| Píxeles | `sentinel1euwest.blob.core.windows.net/s1-grd/…/measurement/iw-vv.tiff` | el token SAS anterior |

**Los assets son COG**: un `Range: bytes=…` devuelve una ventana espacial sin
bajar la escena de ~1 GB. Medido: 1.739 × 1.305 px en 6,6 s.

✅ **Y está la anotación SAFE completa en el mismo contenedor**, que es lo que
permite calibrar de verdad en vez de trabajar con cuentas de sensor sin unidad:

```
…/annotation/calibration/calibration-iw-vv.xml    tabla sigmaNought  (1,0 MB)
…/annotation/iw-vv.xml                            anotación del producto
…/annotation/calibration/noise-iw-vv.xml          tabla de ruido térmico
```

**Validación de la cadena completa** (DN → σ⁰ → dB), medida sobre el lago
Villarrica el 4-ago-2026, que es agua indiscutible:

| Superficie | σ⁰ VV |
|---|---:|
| Lago Villarrica, centro | **−24,7 dB** |
| Tierra vegetada alrededor | **−9,4 dB** |

Quince decibeles de separación, y los dos valores caen donde la física dice que
tienen que caer. Si la calibración estuviera mal, el agua no aterrizaría en −25.

⚠️ **Trampas verificadas de esta vía**:

1. **El token SAS caduca en ~1 hora.** Hay que re-firmar *dentro* del bucle de
   proceso. Firmar una sola vez al principio hace que una corrida larga muera a
   mitad con un 403 que se lee como «no tengo permiso» cuando es «se me venció».
2. **El GRD viene en geometría de radar, no proyectado**: `crs` es `None` y trae
   **210 puntos de control**. Hay que reproyectar con ellos.
3. **`WarpedVRT` con rejilla de destino explícita ignora los GCPs y devuelve un
   arreglo de ceros, sin error.** Es el fallo silencioso más peligroso de todo
   esto: parece que la escena no cubre el área. Hay que usar
   `rasterio.warp.reproject(..., gcps=…, src_crs=…)`, que sí los honra.
4. **Al leer decimado hay que escalar los GCPs** por el mismo factor, o la escena
   aterriza corrida por ese factor.
5. **El `bbox` de un item del STAC es el rectángulo envolvente de una huella
   rotada**: que un punto caiga dentro del bbox no significa que la escena lo
   cubra. Costó una validación que salió «sin datos» sin ser un error.
6. **La colección `sentinel-1-rtc`, ya corregida por terreno, SÍ exige cuenta.**
   Con GRD la geocodificación corre por cuenta de uno.

> **Regla general que queda**: antes de anotar un dataset como bloqueado por
> credenciales, recorrer los espejos —CDSE, Planetary Computer, AWS Open Data,
> ASF— y probar una **lectura real de bytes**, no la existencia del registro.

### Pasadas disponibles sobre el evento del 30-jul al 4-ago-2026

Emparejar por **órbita relativa idéntica**, no por fecha: dos pasadas de
geometría de vista distinta difieren en retrodispersión por el terreno, no por el
agua. Tres tracks tienen pasada posterior al evento y referencia suficiente:

| Track | Plataforma | Posterior | Pasadas de referencia previas |
|---|---|---|---|
| 156 descendente | S1C | 3-ago | 22-jul, 10-jul, 28-jun (+ S1D 28-jul, 16-jul…) |
| 164 ascendente | S1C | 3-ago | 22-jul, 10-jul, 28-jun (+ S1D 28-jul, 16-jul…) |
| 83 descendente | S1D | 4-ago | 23-jul, 11-jul, 29-jun, 17-jun, 5-jun |

Varias pasadas previas permiten usar la **mediana** como referencia en vez de una
sola imagen, que es lo que evita confundir suelo mojado con inundación, y una
**desviación** que descarta superficies que ya venían variando solas.

### Resultado y los dos falsos positivos que hay que conocer

**4.303 ha** de huella observada dentro de La Araucanía, sobre 11.318 km² mirados. Por órbita:
12,4 km² (83 desc.), 12,9 (156 desc.) y 24,4 (164 asc.). Tres geometrías, dos plataformas y
dos fechas convergiendo en el mismo orden de magnitud.

Las tres órbitas **se solapan**, así que el total no es su suma, 49,7 km², sino su
unión: 43,0. Los 6,7 km² de diferencia son territorio que la misma agua ocupa en
dos y hasta tres pasadas.

Hasta el 25-dic-2026 decía 5.082 ha: 184 de 1.075 manchas eran de Biobío, Los Ríos o Argentina.
Se recorta con el límite del INE (`24_territorio.py`). El radar no se volvió a bajar: se usaron los
rásteres guardados en agosto, que llegan a la longitud 70,90° O. La región llega a 70,83° O: esa franja de
cordillera no se miró. Una corrida normal del script 14 tiene que bajar todo de nuevo por eso.

⚠️ **Nieve húmeda.** En banda C la nieve mojada absorbe casi toda la señal y es
**radiométricamente indistinguible del agua**. Sin filtro geomorfológico aportaba
el 74,7 % de las detecciones de este evento (tasa 8,9 % en la franja cordillerana
contra 0,1–1 % en el resto).

⚠️ **El océano.** Su rugosidad cambia con el viento entre pasadas. Una pasada que
lo encuentra liso lo ve caer >5 dB respecto de referencias que lo encontraron
picado, y eso cumple todos los criterios de «apareció agua». Aportaba 871 de los
903 km² que declaraba una órbita. En el DEM Copernicus el mar vale exactamente 0 m.

Los dos se descartan con **Copernicus GLO-30** (`copernicus-dem-30m.s3.amazonaws.com`),
que es COG público sin credenciales, con tiles de 1°×1° **nombrados por su esquina
suroeste**. Criterio aplicado: pendiente ≤ 5°, altura entre 0,5 y 1.200 m.

⚠️ **El umbral de agua se deriva del agua permanente CONTINENTAL, y por la
mediana, no por el percentil 90.** La cola brillante del agua permanente (p90
−15,8 dB contra p50 −20,1) es agua con viento, no píxeles de borde: erosionar la
máscara tres veces no la mueve. Calibrar contra el mar tampoco sirve: es mucho más
liso que una inundación sobre potrero, y produce un umbral que la huella real no
alcanza a cumplir.

---

## 6. Contexto: la emergencia en curso 🔎

Entre el 30-jul y el 4-ago-2026 un sistema frontal dejó en La Araucanía
**~14.569 personas afectadas**, ~4.800 aisladas, 275 damnificadas, 2.183 viviendas
con daño menor y 19 rutas cortadas. Desbordes en ríos Imperial, Cholchol, Cautín
y Toltén (estero Huilío). Comunas más golpeadas: Temuco, Nueva Imperial, Galvarino,
Pitrufquén, Traiguén, Lumaco, Angol, Victoria, Carahue, Toltén, Teodoro Schmidt.

> Esto da un **evento de validación reciente y bien documentado** para derivar la
> huella SAR y contrastarla contra los puntos críticos de SENAPRED.

---

## 6a. Fuentes que existen y quedan fuera por decisión (15-nov-2026)

| Fuente | Qué es | Por qué queda fuera |
|---|---|---|
| **GeoIDE MINVU, `Informacion_Regional/Ar_Araucania`** (`https://geoide.minvu.cl/server/rest/services/Informacion_Regional/Ar_Araucania/MapServer`) | Inundación por **tsunami** (inferido: tiempos de arribo en clases de 5 min, velocidades sobre 10 m/s, franja solo litoral; la descripción del servicio está vacía). Tres capas: profundidad (Bajo < 0,5 m, Medio 0,5 a 2 m, Alto > 2 m), tiempos de arribo, velocidad. Anónimo, EPSG:32718. Cubre Carahue, Saavedra, Teodoro Schmidt y Toltén (F-208, F-280). | Quedó fuera el 15-nov-2026 porque el visor era sólo fluvial. **Eso cambió el 27-dic-2026: el tsunami entra como capa aparte** (otro fenómeno, REGLAS §1.4), con las cartas del SHOA. Este servicio sigue fuera por otra razón: su descripción está vacía, no dice quién lo calculó ni para qué terremoto, y cubre comunas que ya tienen carta, salvo Teodoro Schmidt. Sirve para contrastar, no para publicar. |

## 6b. Fuentes sondeadas que NO rinden (para no volver a intentarlas)

Documentarlas ahorra la próxima sesión. Todas fueron verificadas, no descartadas
por suposición.

| Fuente | Qué se esperaba | Qué hay realmente |
|---|---|---|
| **DOH — `doh.mop.gob.cl`** | Los ~50 Planes Maestros de Aguas Lluvias | El sitio es WordPress pero **casi no publica**: su sitemap tiene 33 URLs y el tipo de contenido `document` contiene **1 solo registro** ("Consejo consultivo"). Los PDF de planes maestros existen sueltos bajo `/uploads/sites/8/…` pero no hay índice que los enumere. Habría que descubrirlos por búsqueda web uno a uno. |
| **Centro de Documentación MINVU — `catalogo.minvu.cl`** | Repositorio nacional de planes reguladores | Es un catálogo **bibliotecario** (Koha) con **597 registros** de "plan regulador", incluido el PRC de Padre Las Casas. Describe documentos **físicos**: no adjunta archivos y no expone OAI-PMH. Sirve para saber **qué existe**, no para obtenerlo. |
| **`repositoriodigital.minvu.cl`** | Versión digital del anterior | El dominio **no resuelve** (DNS). |
| **Tienda digital SERNAGEOMIN** | *Geología para el Ordenamiento Territorial: área de Temuco* (2007), que incluye el Mapa 5 de peligros geológicos a 1:100.000 | `tiendadigital.sernageomin.cl` **no resuelve** (DNS). La publicación existe y está citada; hay que conseguirla por otra vía. |
| **GORE Araucanía** | Estudios regionales | Responde **403** a peticiones automatizadas. |
| **SEIA — `seia.sea.gob.cl`** | Estudios de impacto ambiental con anexos de inundación | Daba **500** en agosto; al 24-ago-2026 **responde 200**, así que el descarte caducó. Sigue siendo enorme y sin filtro por tipo de amenaza: es un proyecto aparte, no un barrido. |
| **Registro global de ArcGIS Online** | Capas de inundación publicadas y olvidadas por municipios o consultoras, como pasó con la capa del MINVU | Barridas 26 consultas (por texto y por `bbox` de la región; ojo: `bbox` es **parámetro propio**, dentro de `q` devuelve 0 sin error) → 443 ítems, **34 pertinentes y ninguno útil**: son trabajos de estudiantes de INACAP e IPLACEX sobre incendios y volcanes. El ítem «RIESGOS DE INUNDACIÓN» es de un colegio. **No volver a barrer**: si aparece algo institucional será por el org de su servicio, no por el buscador global. |
| **`OSIG_GEOLOGIA_O` (org ArcGIS de SERNAGEOMIN)** | Capa de inundación propia | 47 ítems: hidrogeología, geotermia, geoquímica y peligro volcánico del Villarrica. **Ninguno de inundación** — confirma por segunda vía lo de §2.2. |
| **`sitemap.xml` de los 32 municipios** | Enumerar el sitio entero en vez de rastrear a profundidad 2 | **Cero documentos.** WordPress no lista los adjuntos en el sitemap, sólo entradas y páginas. La API de medios (`/wp-json/wp/v2/media`) sigue siendo la única vía que rinde. |
| **`datos.gob.cl` (CKAN)** | Catálogo nacional de datos abiertos | La API responde 200, pero busca «inundación OR araucanía OR riesgo» y devuelve **2 resultados** en todo el país. El catálogo está prácticamente vacío. |

## 6bis. La misma amenaza bajo tres marcos legales ✅ verificado 24-ago-2026

El hallazgo de método de esta pasada, y el que más rinde a futuro. Un municipio
chileno publica cartografía de la misma amenaza bajo **tres leyes distintas**,
con vocabularios que no comparten ni una palabra:

| Marco | Instrumento | Vigencia |
|---|---|---|
| Ley General de Urbanismo | Estudio Fundado de Riesgos del plan regulador | histórico |
| **Ley 21.364 (2021)** | **Plan Comunal para la Reducción del Riesgo de Desastres**, plan de emergencia comunal | 2024-2026 |
| **Ley 21.455 (2022)** | **Plan de Acción Comunal de Cambio Climático (PACCC)** | 2025-2026 |

El cosechador `12_cosechar_municipios.py` sólo tenía el vocabulario del primero
—`riesgo`, `prc`, `zonificacion`, `estudio fundado`— y **pasaba por encima de los
otros dos sin verlos**. No es que los municipios no publicaran: es que el barrido
no preguntaba por esos nombres.

Al agregar las tres familias aparecieron **40 documentos nuevos** en 11 comunas,
casi todos **posteriores al registro EAE**. El índice de láminas municipales pasó
de 140 a **173 documentos** y de 70 a **80 láminas candidatas**:

- **Curarrehue — el mejor hallazgo.** Su `Decreto-Exento-1802-30-12-2025-Aprueba-PLAN-RRD.pdf`
  trae en p71-73 la **«Zonificación de áreas inundables en la localidad de
  Catripulli»**: susceptibilidad alta y media de inundación, y riesgo alto y
  medio sobre edificaciones, equipamiento y caminos, con los ríos Trancura y
  Cavisañi y el estero Santa Rosa. Tiene **grilla UTM impresa y rotulada**
  (264000-270000 E), así que es georreferenciable con
  `08_georreferenciar_grilla.py`. Procede del levantamiento de riesgos de la
  actualización del PRC — es decir, el estudio del plan regulador **llegó antes
  por la vía del plan de desastres que por la del registro EAE**. Su PACCC
  (Decreto 950, julio-2025) aporta 2 láminas más.
- **Lautaro** — `PLAN-COMUNAL-PARA-LA-RRD-FINAL.pdf` (2024) y plan de emergencia.
  Verificado página a página: es texto y tablas, **sin cartografía**. El escáner
  acertó al no declarar láminas.
- **Collipulli** — PACCC aprobado por Decreto N°1752 de julio-2025, más
  `15.-y-16.-Mapa-de-Vulnerabilidad-fusionado.pdf`: dos láminas **A3 con grilla
  UTM SIRGAS 18S impresa y rotulada**, georreferenciables con
  `08_georreferenciar_grilla.py`. Contenido: índice de vulnerabilidad social
  SoVI 2017 y catastro de campamentos 2022-2023 — **no es amenaza de
  inundación**, sirve como exposición.
- **Lonquimay** — Plan de Cambio Climático comunal, junio-2025, con lámina.
- **Renaico** — el PLADECO trae 2 láminas y saca a la comuna de la lista de «sin
  cartografía». **Villarrica** y **Lonquimay** también ganan cartografía.
- **Saavedra** — dos planes de emergencia comunal y el PLADECO.
- PLADECO recientes de Purén, Freire, Temuco, Villarrica y Collipulli.

> **La lección que queda**: el estudio de riesgo de una comuna puede llegar antes
> por el plan de desastres o por el de cambio climático que por el registro
> ambiental, porque esos instrumentos **citan y reproducen** el levantamiento del
> plan regulador mientras el expediente EAE todavía está en trámite. Buscar por
> un solo marco legal deja fuera la copia más accesible del mismo mapa.

⚠️ **Punto ciego del escáner de láminas, confirmado.** `07_buscar_laminas_riesgo.py`
exige vocabulario hídrico **en la capa de texto** de la página. La lámina de
Collipulli es un PDF aparte, de 2 páginas, con el texto convertido a trazos: cero
caracteres extraíbles. El escáner no la ve, y es justo el formato más valioso —la
cartografía de verdad, en tamaño de plano. Una lámina publicada como PDF separado
sin capa de texto es invisible para el índice.

⚠️ **Ruido propio de este vocabulario.** «emergencia», «adaptación» y
«vulnerabilidad» traen compras de vehículos, bases de concurso para jefaturas de
protección civil y el Ingreso Familiar de Emergencia. Se descartan por nombre en
`RUIDO_NOMBRE` antes de gastar la descarga.

## 6c. Estado de cobertura por comuna (24-ago-2026)

De las 32 comunas de La Araucanía:

- **21 tienen al menos una lámina cartográfica** localizada (Renaico se sumó al
  agregar el vocabulario de §6bis).
- **4 tienen documentos pero sin cartografía detectada**: Carahue (2 doc),
  Lautaro (7, incluido su plan de RRD — verificado sin mapas), Curacautín (3),
  Victoria (4).
- **7 no tienen ningún documento**: Cholchol, Loncoche, Melipeuco,
  **Padre Las Casas**, Perquenco, Ercilla, Los Sauces.
  De ésas, **ARClim (§4.3) cubre cinco** con un sitio de desborde de río:
  Cholchol, Loncoche, Los Sauces, Melipeuco y **Padre Las Casas**. Siguen sin
  ninguna fuente **Ercilla y Perquenco**.

> ⚠️ **Padre Las Casas es el vacío más grave**: 76.000 habitantes, 54 puntos
> críticos de inundación y **38 crónicos** —el máximo de la región—, y cero
> documentos. Su sitio no expone API de WordPress ni buscador útil, y su PRC
> **no ha pasado por el registro EAE**: rige desde 1984, de cuando era un barrio
> de Temuco. En marzo de 2025 se anunció que tendrá su primer plan regulador
> propio. Mientras tanto, la única vía sería pedirlo directamente al municipio.

## 7. Referencias secundarias

- ~~ARClim (MMA)~~ → **promovido a §4.3**: no era una referencia secundaria, tiene
  API pública y ya está consumido. Quedan sin explotar sus otras dos cadenas de
  impacto de inundación: `asentamientos_inundaciones` e `inundaciones_urbanas`
  (esta última **fuera del alcance** del proyecto, que es inundación fluvial).
- IDE MMA, centro de descargas: https://ide.mma.gob.cl/centro-de-descargas
- Geoportal de Chile (IDE Chile): https://geoportal.cl/geoportal/catalog
- Kimün-Ko (UFRO, Temuco) — plataforma local de alertas hidrometeorológicas;
  el sitio tiene enlaces rotos apuntando a `localhost:1313`, no se pudo leer.
  Contacto potencial en terreno.
- Visor Chile Preparado (SENAPRED): https://www.visorchilepreparado.cl/ —
  app ArcGIS Web AppBuilder, ítem `5062b40cc3e347c8b11fd8b20a639a88`.
  Cubre solo volcánico, tsunami e incendio forestal. Sin inundación.
