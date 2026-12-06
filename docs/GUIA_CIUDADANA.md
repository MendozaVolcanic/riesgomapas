# Qué hacer frente al riesgo de inundación en La Araucanía, y a quién reclamar

Guía para quien usa el visor. Escrita el 6 de diciembre de 2026 por el proyecto
riesgomapas (Nicolás Mendoza y Roberto Laregla), a título personal y sin respaldo
institucional. **No es asesoría legal.** Resume lo que dicen las leyes y las
páginas oficiales, y cada afirmación lleva entre corchetes la fuente donde se
puede comprobar ([F1], [F2]...). La tabla de fuentes, con la fecha en que se
consultó cada una, está al final.

Por qué existe: el visor responde «¿se inunda donde vivo?» y arma una solicitud
por Ley de Transparencia, pero no decía qué hacer con esa respuesta. Una guía con
un error legal le hace daño a quien la usa, así que aquí no se afirma nada de
memoria: si algo no se pudo anclar a un texto oficial, está marcado
**PENDIENTE DE REVISIÓN HUMANA** y no aparece en el resumen del visor.

Cómo se mantiene: las leyes cambian. Si un artículo citado se modifica, esta guía
queda vieja aunque el enlace siga funcionando. Revisar las fuentes antes de cada
temporada de lluvias. La prueba `tests/test_guia_ciudadana.py` exige que todo
enlace vaya a un organismo oficial y que cada cita tenga fuente y fecha, pero no
puede saber si la ley cambió.

---

## 1. Antes: saber si tu terreno está en un área de riesgo

### El documento que lo dice: el Certificado de Informaciones Previas

- Lo emite la **Dirección de Obras Municipales (DOM)** de tu comuna, a petición
  de cualquier interesado [F2, art. 116] [F1, art. 1.4.4]. Donde la municipalidad
  no tiene DOM, lo emite la Seremi de Vivienda y Urbanismo [F1, art. 1.4.4].
- Plazo para emitirlo: **7 días**, o **15 días** si la DOM no tiene información
  catastral del predio [F1, art. 1.4.4].
- En la solicitud se identifica el predio con un croquis de su ubicación y las
  calles que lo rodean [F1, art. 1.4.4]. El MINVU publica el formulario tipo
  «Solicitud de certificado de Informaciones Previas» [F24].
- Entre lo que el certificado debe informar están las **«áreas de riesgo o de
  protección que pudieren afectarlo, contempladas en el Instrumento de
  Planificación Territorial, señalando las condiciones o prevenciones que se
  deberán cumplir en cada caso»** [F1, art. 1.4.4, número 5 letra k].
- Si la comuna no tiene plan regulador, el certificado debe dejar constancia de
  eso [F1, art. 1.4.4].

**Lo que el certificado no te dice.** Sólo informa las áreas de riesgo que el plan
regulador definió [F1, art. 1.4.4]. Si el plan no estudió la inundación en tu
sector, o si es antiguo, el certificado puede no decir nada aunque el terreno se
inunde. Por eso conviene mirar también las otras capas del visor (radar, modelos,
puntos críticos de SENAPRED), que no tienen efecto legal pero sí dicen algo.

### Qué significa estar en un «área de riesgo»: condiciona, no prohíbe

La Ordenanza General de Urbanismo distingue dos cosas [F1, art. 2.1.17]:

- **Área de riesgo:** territorio donde, previo estudio fundado, se limita cierto
  tipo de construcciones por seguridad contra desastres naturales, y que para
  usarse requiere obras de ingeniería u otras que subsanen o mitiguen el efecto.
  Las zonas **«inundables o potencialmente inundables»** por cercanía a ríos,
  esteros, quebradas, lagos, napas freáticas o pantanos son una de las causas
  expresas [F1, art. 2.1.17, número 1].
- **Zona no edificable:** franjas de protección de infraestructura peligrosa
  (líneas de alta tensión, embalses, oleoductos y similares), donde sólo se
  aceptan actividades transitorias [F1, art. 2.1.17].

Para construir en un área de riesgo, la solicitud de permiso de edificación debe
acompañar **un estudio fundado, elaborado por un profesional especialista y
aprobado por el organismo competente**, que diga qué obras hay que hacer. La obra
puede recibirse cuando esas acciones se hayan ejecutado [F1, art. 2.1.17]. La DOM
revisa que el estudio esté firmado por los especialistas y aprobado, pero **no se
pronuncia sobre su calidad técnica** [F1, art. 2.1.17].

En resumen: un área de riesgo **no prohíbe** construir, pero obliga a estudiar el
riesgo y mitigarlo antes. Toda construcción, urbana o rural, requiere permiso de
la DOM salvo las excepciones de la Ordenanza [F2, art. 116].

### Antes de comprar o arrendar

Lo que sigue es **recomendación práctica del proyecto**, no obligación legal:

1. Pide el Certificado de Informaciones Previas del predio (ver arriba) y lee la
   letra sobre áreas de riesgo.
2. Busca la dirección en el visor y mira todas las capas, no sólo la del plan
   regulador. Imprime o guarda la ficha: lleva las fuentes y los márgenes de error.
3. Pregunta al vendedor o arrendador si el lugar se ha inundado y cuándo. Pregunta
   también a vecinos.
4. Si tu comuna no tiene estudio de riesgo, puedes pedirlo por Ley de
   Transparencia (sección 3.4): el visor arma la solicitud.

**PENDIENTE DE REVISIÓN HUMANA:** si el vendedor o el arrendador tienen la
obligación legal de informar que el inmueble se inunda, y qué acciones tiene
quien compra o arrienda sin saberlo. No se encontró una norma que lo diga
expresamente y no se afirma nada al respecto.

---

## 2. Durante: a quién llamar y de dónde vienen las alertas

### Números de emergencia

**131** ambulancia (SAMU), **132** Bomberos, **133** Carabineros [F14].

### Quién responde: el Sistema Nacional de Prevención y Respuesta ante Desastres

- La Ley 21.364 creó el **Sistema Nacional de Prevención y Respuesta ante
  Desastres (SINAPRED)**: el conjunto de entidades públicas y privadas con
  competencias en el ciclo del riesgo, organizado desde la comuna hacia arriba
  (comunal, provincial, regional y nacional) [F3, art. 1].
- En tu comuna existe un **Comité Comunal para la Gestión del Riesgo de
  Desastres**, presidido por el alcalde e integrado por el jefe de la Unidad de
  Gestión del Riesgo de Desastres de la comuna, el oficial de Carabineros de
  mayor jerarquía en la comuna y el superintendente de Bomberos o su
  representante [F3, art. 8].
- La gestión del riesgo de desastres en el territorio de la comuna, incluida la
  respuesta y la recuperación, es una función que la ley les da a las
  municipalidades [F4, art. 4 letra i].
- El municipio elabora el **Plan Comunal para la Reducción del Riesgo de
  Desastres** y el **Plan Comunal de Emergencia**, aprobados por decreto
  alcaldicio con acuerdo del Comité Comunal [F3, arts. 28 y 32] [F4, art. 26 bis].
  Son los documentos que dicen qué hace tu comuna en una emergencia. Muchos están
  publicados en el sitio del municipio; si no, se pueden pedir por Transparencia.

### Las alertas

- **SENAPRED** declara los estados de alerta y los difunde a la población, sobre
  la base del monitoreo de los organismos técnicos [F3, art. 38]. Las alertas se
  tipifican en **Alerta Temprana Preventiva (verde), Alerta Amarilla y Alerta
  Roja**, según la gravedad e intensidad del evento [F13].
- La **Dirección General de Aguas (DGA)** declara la alerta de amenaza asociada
  al recurso hídrico y se la comunica a SENAPRED [F5, art. 299 letra b número 4].
  La Dirección Meteorológica, la DGA y la Dirección de Obras Hidráulicas están
  entre los organismos técnicos que monitorean amenazas [F3, art. 38].
- El **Sistema de Alerta de Emergencia (SAE)** envía mensajes a todos los
  teléfonos compatibles, y no depende de la congestión de las redes celulares
  [F11] [F12]. Ojo: SENAPRED lo describe para emergencias **como tsunamis,
  incendios forestales, erupciones volcánicas o aluviones** [F11]. No
  encontramos una página oficial que diga que se usa para crecidas de ríos, así
  que **no esperes el mensaje en el celular para salir de una zona que se está
  inundando**. Las pruebas del SAE son los miércoles y jueves a las 11:00, con
  cobertura comunal [F11].

**En la emergencia, la fuente válida es SENAPRED y tu municipalidad**, no este
visor.

---

## 3. Después, y para que no se repita: a quién reclamar

La regla general: **reclama por escrito y guarda el comprobante** (número de
ingreso, fecha, copia timbrada). Un reclamo verbal no deja rastro.

### 3.1 Obras de defensa en ríos y esteros: Ministerio de Obras Públicas

- La ley le asigna al **Director General de Obras Públicas** del MOP el estudio,
  construcción y conservación de **«las obras de defensa de terrenos y
  poblaciones contra crecidas de corrientes de agua y regularización de las
  riberas y cauces de los ríos, lagunas y esteros»**, y autorizar y vigilar esas
  obras cuando las hacen particulares u otras entidades [F6, art. 14 letra l].
- Dentro del MOP, la **Dirección de Obras Hidráulicas (DOH)** es la que construye
  las defensas fluviales y las obras de control aluvional, a través de su
  División de Cauces y Drenaje Urbano [F23].
- La Dirección General de Obras Públicas puede ordenar modificar o destruir obras
  de defensa u otras en riberas o cauces que pongan en peligro inminente a
  poblaciones [F6, art. 96].
- Quien quiera modificar un cauce (cambiar su trazado, abovedarlo, construir
  obras en él) necesita aprobación previa de la **DGA**; si es una obra de
  defensa o regularización, también la de la **DOH** [F5, arts. 41 y 171].
- La **DGA** ejerce la policía y vigilancia de los cauces naturales y debe impedir
  que en ellos se construyan, modifiquen o destruyan obras sin autorización
  [F5, art. 299 letra c]. También vigila las bocatomas para evitar inundaciones o
  daños a las obras de defensa [F5, art. 304].

**Qué puedes hacer:** si ves rellenos, muros o extracción en un río o estero que
desvían el agua hacia tu sector, puedes **denunciar ante la DGA**. Entre las
materias denunciables están las «obras no autorizadas en cauces». La denuncia es
escrita, se entrega en oficina o por oficina de partes virtual, y no tiene costo
[F22]. Si lo que falta es una defensa o su mantención, el destinatario es la DOH
de la región.

**Lo que no está claro:** qué obra concreta le toca a quién cuando el cauce cruza
un camino (Vialidad, también del MOP) o una ciudad. La ley reparte por tipo de
obra, no por lugar. Pregunta por escrito al MOP regional y deja que te deriven:
la derivación también queda por escrito.

### 3.2 Aguas lluvias (colectores y sumideros): depende de qué red sea

- La Ley 19.525 divide los sistemas de aguas lluvias de las ciudades en dos
  redes [F7, arts. 1 y 2]:
  - **Red primaria:** a cargo del **Ministerio de Obras Públicas** (en la
    práctica, la DOH [F23]). Se define en los **planes maestros** de aguas
    lluvias que hace el MOP.
  - **Red secundaria:** todo lo que no está en la red primaria. Su planificación
    es del **MINVU**, y su construcción, reparación y mantención, de los
    **SERVIU** [F7, art. 1].
- Cómo saber cuál es la tuya: depende de si el colector está en el plan maestro
  de tu ciudad [F7, art. 2]. Desde fuera es difícil saberlo, así que **reclama al
  MINVU (SIAC, Minvu Aló 600 901 11 11, o el formulario de reclamos) y pide que
  te digan por escrito si el colector es de la red primaria o secundaria** [F25].

**PENDIENTE DE REVISIÓN HUMANA:** el papel exacto del municipio en la limpieza
de sumideros y en la mantención menor. La Ley 19.525 no lo nombra en los
artículos revisados, y no se afirma nada al respecto.

### 3.3 El plan regulador: municipio y Seremi de Vivienda

- El plan regulador debe señalar los terrenos afectados por riesgos y las normas
  que se les aplican [F2, art. 60].
- Lo elabora la **municipalidad**. Antes de aprobarlo, la **Seremi de Vivienda y
  Urbanismo** revisa el anteproyecto y emite un informe técnico [F2, art. 43].
- Mientras se tramita, tienes derecho a participar: el anteproyecto se publica en
  el sitio del municipio con un resumen en lenguaje claro, hay una o más
  **audiencias públicas**, se expone por al menos 30 días, y **cualquier
  interesado puede presentar observaciones fundadas por escrito** hasta 30 días
  después de la última audiencia. El concejo debe pronunciarse sobre cada materia
  observada [F2, art. 43].
- Si la DOM dicta una resolución que contraviene la ley, la Ordenanza o el plan
  regulador (por ejemplo, un permiso en un área de riesgo sin el estudio fundado),
  los particulares interesados pueden **reclamar ante la Seremi de Vivienda y
  Urbanismo** [F2, art. 12].
- Contra cualquier acto de un servicio público procede además el **recurso de
  reposición**, dentro de **5 días** ante el mismo órgano, y el recurso
  jerárquico ante su superior [F10, art. 59].

### 3.4 Pedir la información: Ley de Transparencia y Consejo para la Transparencia

- Cualquier persona puede pedir información a un organismo público. La solicitud
  va por escrito o por sitio web e indica nombre, dirección, la información
  pedida y el organismo [F9, art. 12]. Se puede hacer en el Portal de
  Transparencia, que recibe solicitudes a ministerios, servicios y municipios
  [F19]. El visor arma el texto de la solicitud (botón en la ficha de tu comuna).
- El organismo tiene **20 días hábiles** para responder, prorrogables una vez
  por **10 días hábiles** si lo avisa antes del vencimiento [F9, art. 14].
- Si no responde, o niega la información, puedes **reclamar ante el Consejo para
  la Transparencia (amparo)** dentro de **15 días** desde la negativa o desde que
  venció el plazo [F9, art. 24] [F18]. La ley no dice si esos 15 días son
  hábiles o corridos: **cuéntalos corridos** para no perder el plazo.

### 3.5 Contraloría General de la República

- Si crees que un servicio o un municipio no está cumpliendo, puedes **sugerir una
  fiscalización**: una propuesta ciudadana con información y fundamentos sobre un
  tema que conviene fiscalizar, por ejemplo eventuales irregularidades o falta de
  control. Cubre a todas las municipalidades del país [F20].
- Las denuncias en línea se hacen en el sistema de trámites de la Contraloría,
  que pide ClaveÚnica [F21].

### 3.6 Responsabilidad del Estado por falta de servicio

**Esto no es asesoría legal.** Es lo que dice la ley, para que sepas que existe.

- La ley establece que **el Estado es responsable por los daños que causen los
  órganos de la Administración en el ejercicio de sus funciones** [F8, art. 4], y
  que los órganos de la Administración **son responsables del daño que causen
  por falta de servicio** [F8, art. 42].
- Para las **municipalidades** rige una norma propia: incurren en
  responsabilidad por los daños que causen, **principalmente por falta de
  servicio** [F4, art. 152]. La regla del art. 42 de la Ley 18.575 no se aplica a
  municipios, Carabineros, Fuerzas Armadas ni gobiernos regionales, que se rigen
  por sus propias leyes [F8, art. 21].
- Ninguna de las dos leyes define qué es «falta de servicio».

**PENDIENTE DE REVISIÓN HUMANA:** qué se entiende por falta de servicio (su
contenido lo han ido fijando los tribunales, no la ley), qué hay que probar, ante
qué tribunal se demanda y en qué plazo prescribe la acción. Son preguntas para
una abogada o un abogado; esta guía no las responde. Lo que sí sirve en
cualquier caso: **guardar los reclamos escritos con fecha**, porque muestran que
el organismo sabía del problema.

### 3.7 Ayudas después de una emergencia: la Ficha Básica de Emergencia (FIBE)

- La **FIBE** se aplica en terreno a los hogares afectados por una emergencia,
  incluidas las inundaciones, en coordinación con los municipios y SENAPRED. La
  aplican **sólo funcionarias y funcionarios acreditados por el Ministerio de
  Desarrollo Social y Familia**, de manera presencial [F15].
- **No se postula** a la FIBE. Si no estabas cuando pasó el equipo encuestador,
  comunícate con tu municipalidad: cada municipio tiene un encargado comunal del
  Sistema de Información Social en Emergencias (SISE) [F16].
- Cada ficha vale para **una emergencia a la vez** [F15], y **la sola aplicación
  de la FIBE no garantiza el acceso a beneficios** [F15].
- Las ayudas se definen para cada emergencia. Ejemplo vigente: el **Bono de
  Recuperación** para hogares afectados por el sistema frontal que comenzó el
  14 de julio de 2026 entre Atacama y Los Ríos (incluye La Araucanía); exige
  tener aplicada la FIBE y no hay que postular [F17].
- Cuando hay viviendas destruidas por una emergencia, SENAPRED puede encargar
  **viviendas de emergencia**, y el MINVU puede crear barrios transitorios en
  coordinación con el municipio [F3, art. 52].

**PENDIENTE DE REVISIÓN HUMANA:** plazo para pedir que te apliquen la FIBE (no
encontrado en páginas oficiales) y los subsidios de reparación o reconstrucción
del MINVU para viviendas dañadas por inundación (no revisados).

---

## 4. Resumen: a quién va cada cosa

| Problema | Destinatario | Fuente |
|---|---|---|
| Saber si tu predio está en área de riesgo | DOM de tu municipalidad (Certificado de Informaciones Previas) | [F1, art. 1.4.4] |
| Emergencia en curso | 131, 132, 133; SENAPRED y tu municipalidad | [F14] [F3] |
| Falta o mantención de una defensa fluvial | MOP, Dirección de Obras Hidráulicas regional | [F6, art. 14] [F23] |
| Obras o rellenos no autorizados en un río o estero | Denuncia ante la DGA | [F5, art. 299] [F22] |
| Colector de aguas lluvias que no da abasto | MINVU/SERVIU o MOP, según la red; reclama al MINVU y pide que lo aclare | [F7] [F25] |
| Un permiso de la DOM contrario al plan o a la Ordenanza | Seremi de Vivienda y Urbanismo | [F2, art. 12] |
| Opinar sobre un plan regulador en trámite | Observaciones escritas al municipio | [F2, art. 43] |
| Un organismo no entrega la información pedida | Amparo ante el Consejo para la Transparencia | [F9, art. 24] [F18] |
| Un servicio o municipio que no cumple | Sugerencia de fiscalización a Contraloría | [F20] |
| Daño causado por un organismo público | Responsabilidad por falta de servicio (consulta a una abogada o abogado) | [F8] [F4, art. 152] |
| Ayuda después de la emergencia | FIBE, por tu municipalidad | [F15] [F16] |

---

## Fuentes

Las leyes se citan en su texto vigente en la Biblioteca del Congreso Nacional
(Ley Chile), leído el día indicado. Las páginas de organismos se abrieron ese día
y respondieron con código 200, salvo donde se dice otra cosa.

| Ref | Fuente | Enlace | Consultada |
|---|---|---|---|
| F1 | Ordenanza General de Urbanismo y Construcciones (DS 47 de 1992, MINVU), arts. 1.4.4 y 2.1.17 | https://www.bcn.cl/leychile/navegar?idNorma=8201 | 2026-12-06 |
| F2 | Ley General de Urbanismo y Construcciones (DFL 458 de 1975), arts. 12, 43, 60 y 116 | https://www.bcn.cl/leychile/navegar?idNorma=13560 | 2026-12-06 |
| F3 | Ley 21.364, Sistema Nacional de Prevención y Respuesta ante Desastres, arts. 1, 8, 28, 32, 38 y 52 | https://www.bcn.cl/leychile/navegar?idNorma=1163423 | 2026-12-06 |
| F4 | Ley 18.695, Orgánica Constitucional de Municipalidades (DFL 1 de 2006), arts. 4, 26 bis y 152 | https://www.bcn.cl/leychile/navegar?idNorma=251693 | 2026-12-06 |
| F5 | Código de Aguas (DFL 1.122 de 1981), arts. 41, 171, 299 y 304 | https://www.bcn.cl/leychile/navegar?idNorma=5605 | 2026-12-06 |
| F6 | DFL 850 de 1997 del MOP, Ley Orgánica del Ministerio de Obras Públicas, arts. 14 y 96 | https://www.bcn.cl/leychile/navegar?idNorma=97993 | 2026-12-06 |
| F7 | Ley 19.525, sistemas de evacuación y drenaje de aguas lluvias, arts. 1 y 2 | https://www.bcn.cl/leychile/navegar?idNorma=76725 | 2026-12-06 |
| F8 | Ley 18.575, Bases Generales de la Administración del Estado (DFL 1/19.653), arts. 4, 21 y 42 | https://www.bcn.cl/leychile/navegar?idNorma=191865 | 2026-12-06 |
| F9 | Ley 20.285, Acceso a la Información Pública, arts. 12, 14 y 24 | https://www.bcn.cl/leychile/navegar?idNorma=276363 | 2026-12-06 |
| F10 | Ley 19.880, Bases de los Procedimientos Administrativos, art. 59 | https://www.bcn.cl/leychile/navegar?idNorma=210676 | 2026-12-06 |
| F11 | SENAPRED, Pruebas del Sistema de Alerta de Emergencia (SAE) | https://senapred.cl/pruebas-sae/ | 2026-12-06 |
| F12 | SUBTEL, Sistema de Alerta de Emergencia | https://www.subtel.gob.cl/sae/ | 2026-12-06 |
| F13 | SENAPRED, Alertas (contenido cargado con JavaScript; leído en navegador) | https://senapred.cl/alertas/ | 2026-12-06 |
| F14 | Gobierno de Chile, consejos para enfrentar la emergencia climática (números 131, 132, 133) | https://www.gob.cl/noticias/consejos-para-enfrentar-emergencia-climatica/ | 2026-12-06 |
| F15 | ChileAtiende, Ficha Básica de Emergencia (FIBE) | https://www.chileatiende.gob.cl/fichas/89601-ficha-basica-de-emergencia-fibe | 2026-12-06 |
| F16 | Ministerio de Desarrollo Social y Familia, Sistema de Información Social en Emergencias | https://sise.gob.cl/ | 2026-12-06 |
| F17 | ChileAtiende, Bono de Recuperación | https://www.chileatiende.gob.cl/fichas/121985-bono-de-recuperacion | 2026-12-06 |
| F18 | Consejo para la Transparencia, reclamos (amparo) y formulario en línea | https://www.consejotransparencia.cl/estado-reclamo/ y https://extranet.consejotransparencia.cl/Web_SCL2/PaginasP/FormularioSR_New.aspx | 2026-12-06 |
| F19 | Portal de Transparencia del Estado, solicitud de información (rechaza clientes automáticos; leído en navegador) | https://www.portaltransparencia.cl/PortalPdT/ingreso-sai-v2 | 2026-12-06 |
| F20 | Contraloría General de la República, sugerir una fiscalización | https://www.contraloria.cl/web/cgr/sugerir-una-fiscalizacion | 2026-12-06 |
| F21 | Contraloría General de la República, servicios y atención ciudadana | https://www.contraloria.cl/web/cgr/servicios-cgr | 2026-12-06 |
| F22 | Dirección General de Aguas, cómo realizar una denuncia | https://dga.mop.gob.cl/tramites/denunciar/como-puedo-realizar-una-denuncia/ | 2026-12-06 |
| F23 | Dirección de Obras Hidráulicas, quiénes somos | https://doh.mop.gob.cl/direccion-de-doh/ | 2026-12-06 |
| F24 | MINVU, formularios de trámites de Direcciones de Obras Municipales | https://www.minvu.gob.cl/elementos-tecnicos/formularios-de-tramites-direcciones-de-obras-municipales-dom/ | 2026-12-06 |
| F25 | MINVU, atención ciudadana (SIAC, Minvu Aló, formulario de reclamos) | https://www.minvu.gob.cl/atencion-ciudadana/ | 2026-12-06 |

## Afirmaciones pendientes de revisión humana

Ninguna de estas aparece en el resumen del visor (`web/que-hacer.html`):

1. Si el vendedor o el arrendador deben informar que el inmueble se inunda (§1).
2. El papel del municipio en la limpieza de sumideros de aguas lluvias (§3.2).
3. Qué es la falta de servicio según los tribunales, qué se prueba, dónde se
   demanda y en qué plazo prescribe (§3.6).
4. Plazo para pedir la FIBE, y subsidios MINVU de reparación tras inundación (§3.7).
5. Si los 15 días del amparo ante el Consejo para la Transparencia son hábiles o
   corridos (§3.4): la guía recomienda contarlos corridos.
