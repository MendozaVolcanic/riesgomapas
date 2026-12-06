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

### ¿Tiene que avisarte el vendedor o el arrendador que el lugar se inunda?

Se buscó el 6-dic-2026 en el Código Civil, la Ley General de Urbanismo (art. 18),
la Ley del Consumidor (19.496) y la Ley de Arrendamiento de Predios Urbanos
(18.101). **Ninguna obliga expresamente a informar que un inmueble es inundable
o que está en un área de riesgo.** El art. 18 de la Ley General de Urbanismo
trata de las fallas de construcción, no del riesgo del terreno [F2, art. 18].

Lo que sí existe son reglas generales que podrían aplicarse:

- **Compraventa, Código Civil.** Se llaman *vicios redhibitorios* los defectos
  que existían al vender, que impiden usar la cosa o la hacen servir
  imperfectamente, y que el vendedor no manifestó [F26, art. 1858]. Si el
  vendedor **conocía el vicio y no lo declaró**, además de devolver o rebajar el
  precio debe indemnizar los perjuicios [F26, art. 1861]. Para un inmueble, la
  acción redhibitoria dura **un año desde la entrega real** [F26, art. 1866].
- **Arriendo, Código Civil.** Si el mal estado de la cosa impide usarla para lo
  que se arrendó, el arrendatario puede pedir el término del contrato, lo
  conociera o no el arrendador [F26, art. 1932]; y si el arrendador lo conocía o
  debía preverlo, la indemnización incluye el lucro cesante [F26, art. 1933].
- **Vivienda comprada a una constructora, inmobiliaria o SERVIU.** Se aplica la
  Ley del Consumidor [F27, art. 2 letra e], que da derecho a una información veraz
  y oportuna sobre las características relevantes de lo que se vende
  [F27, art. 3 letra b]. No rige para la venta entre particulares.

**PENDIENTE DE REVISIÓN HUMANA:** si un tribunal considera que la
inundabilidad de un terreno **es** un vicio redhibitorio o una «característica
relevante». No se encontró una sentencia en una fuente oficial que lo diga, así
que la guía sólo cita las normas y no afirma que se apliquen a tu caso. Por eso
el consejo práctico sigue siendo el mismo: pide el certificado y pregunta
**por escrito**, para que la respuesta quede.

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

**¿Y el municipio?** Se buscó el 6-dic-2026 en la Ley 19.525, en la Ley de
Municipalidades y en la jurisprudencia de la Contraloría. Lo que se encontró:

- La Ley 19.525 no nombra al municipio ni remite a un reglamento [F7].
- El aseo y ornato de la comuna es función privativa del municipio
  [F4, art. 3 letra f], y su unidad de aseo se encarga del aseo de las vías
  públicas y, en general, de los bienes nacionales de uso público
  [F4, art. 25 letra a]. Ninguno de los dos artículos nombra los sumideros.
- La Contraloría dictaminó que el SERVIU **no puede traspasarle al municipio** la
  mantención de un sistema de aguas lluvias de la red secundaria, porque esa
  mantención es competencia del propio SERVIU [F35].
- La empresa sanitaria no responde por la limpieza de sumideros, salvo que esa
  labor esté incluida en su tarifa [F36].
- A pedido de la Municipalidad de Temuco, la Contraloría dijo que limpiar cauces
  y riberas de ríos es función municipal de aseo [F37]. Trata de cauces, no de
  sumideros.

**PENDIENTE DE REVISIÓN HUMANA:** quién debe destapar una rejilla de sumidero
llena de hojas o basura. No hay un dictamen que lo diga expresamente: separar
«rejilla tapada es aseo municipal» de «colector es mantención del SERVIU» sería
una inferencia, y la guía no la hace. En la práctica: **reclama por escrito al
municipio y al MINVU a la vez**, y que ellos se deriven entre sí.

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
  la Transparencia (amparo)** dentro de **15 días hábiles** desde la negativa o
  desde que venció el plazo [F9, art. 24] [F18]. La ley dice sólo «quince días»,
  y su reglamento tampoco lo precisa [F28, art. 44]; pero el Consejo los cuenta
  **hábiles** (sin sábados, domingos ni festivos) en sus decisiones y lo dice en
  su boletín jurídico [F29] [F30]. Que no te confunda el plazo del reclamo
  siguiente, ante la Corte de Apelaciones contra lo que resuelva el Consejo: ese
  sí es de **15 días corridos** por ley [F9, art. 28].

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

**Qué es, según la Corte Suprema.** La ley no la define, así que el contenido lo
fijan los tribunales. La Corte Suprema ha dicho que hay falta de servicio cuando
el servicio **«ha funcionado deficientemente, no ha funcionado debiendo hacerlo o
lo ha hecho en forma tardía»**, en un caso de viviendas inundadas por aguas
lluvias en Pudahuel [F31]. Para pedir indemnización, quien demanda debe
**acreditar que el servicio no funcionó, o funcionó tarde o mal, y que eso le
causó un daño** [F32]. En el caso de Pudahuel, la Corte rechazó el daño a los
bienes porque se probó sólo de forma genérica [F31]: el daño hay que probarlo en
detalle.

**Plazo.** El Código Civil fija **cuatro años desde la perpetración del acto**
para las acciones por daño [F26, art. 2332], y sus reglas de prescripción se
aplican a favor y en contra del Estado y de las municipalidades
[F26, art. 2497]. La Corte Suprema ha aplicado ese plazo de cuatro años a la
acción por falta de servicio contra una municipalidad [F33]. Es el criterio de
un fallo, no una regla escrita para este caso: **no esperes al último año**.

**Ante qué tribunal.** Las demandas contra el Fisco son *causas de hacienda* y
las conocen en primera instancia los jueces de letras de las comunas asiento de
Corte de Apelaciones [F34, art. 48]. Una municipalidad tiene personalidad
jurídica propia y no es el Fisco [F4, art. 1].

**PENDIENTE DE REVISIÓN HUMANA:** ante qué tribunal se demanda a una
municipalidad. La regla general es el juez del domicilio del demandado
[F34, art. 134], pero no se encontró una norma o sentencia que lo aplique
expresamente a la falta de servicio municipal. Para un caso concreto, consulta a
una abogada o un abogado.

Lo que sirve en cualquier caso: **guardar los reclamos escritos con fecha**,
porque muestran que el organismo sabía del problema, y fotos o facturas de cada
daño, porque el daño se prueba en detalle.

### 3.7 Ayudas después de una emergencia: la Ficha Básica de Emergencia (FIBE)

- La **FIBE** se aplica en terreno a los hogares afectados por una emergencia,
  incluidas las inundaciones, en coordinación con los municipios y SENAPRED. La
  aplican **sólo funcionarias y funcionarios acreditados por el Ministerio de
  Desarrollo Social y Familia**, de manera presencial [F15].
- **No se postula** a la FIBE. Si no estabas cuando pasó el equipo encuestador,
  comunícate con tu municipalidad: cada municipio tiene un encargado comunal del
  Sistema de Información Social en Emergencias (SISE) [F16].
- **No hay un plazo para ti, pero sí para la emergencia.** El manual de la FIBE
  no le fija plazo al hogar: lo que se cierra es el evento en la plataforma
  SISE, en forma automática según el nivel de la emergencia [F38]. Según la
  tabla 21 del manual (una imagen dentro de la norma), el cierre es a los
  **5 días corridos** si la emergencia es local, **8** si es comunal, **30** si es
  regional y **40** si es nacional, plazos que las autoridades pueden acortar o
  ampliar [F38]. Después del cierre, sólo la autoridad puede pedir reabrir el
  evento, y una de las causales es que el hogar **haya reclamado o denunciado
  que no lo encuestaron** mientras el evento estaba abierto [F38]. Por eso: **si
  no te encuestaron, reclama pronto y por escrito** en tu municipalidad.
- Cada ficha vale para **una emergencia a la vez** [F15], y **la sola aplicación
  de la FIBE no garantiza el acceso a beneficios** [F15].
- Las ayudas se definen para cada emergencia. Ejemplo vigente: el **Bono de
  Recuperación** para hogares afectados por el sistema frontal que comenzó el
  14 de julio de 2026 entre Atacama y Los Ríos (incluye La Araucanía); exige
  tener aplicada la FIBE y no hay que postular [F17].
- Cuando hay viviendas destruidas por una emergencia, SENAPRED puede encargar
  **viviendas de emergencia**, y el MINVU puede crear barrios transitorios en
  coordinación con el municipio [F3, art. 52].

- **Subsidios del MINVU.** Cuando el Ministerio del Interior declara una zona
  afectada por catástrofe, el MINVU o los SERVIU **pueden** abrir llamados
  extraordinarios a postulación para los damnificados [F39, art. 1]. Por el
  sistema frontal de julio de 2026, La Araucanía fue declarada zona afectada por
  catástrofe [F40, art. 1]. El programa regular de mejoramiento de viviendas pide
  estar en el Registro Social de Hogares [F41].

**PENDIENTE DE REVISIÓN HUMANA:** si hoy existe un llamado especial del MINVU
para La Araucanía por esa catástrofe. Se revisaron resoluciones del MINVU de
2026 en el Diario Oficial y no se encontró ninguno; tampoco se verificaron los
textos vigentes del DS 27, el DS 49 ni el DS 255. Pregunta en el SERVIU
Araucanía (sección 3.2 para el contacto del MINVU).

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
| Un organismo no entrega la información pedida | Amparo ante el Consejo para la Transparencia, 15 días hábiles | [F9, art. 24] [F29] |
| Un servicio o municipio que no cumple | Sugerencia de fiscalización a Contraloría | [F20] |
| Daño causado por un organismo público | Responsabilidad por falta de servicio: 4 años según la Corte Suprema (consulta a una abogada o un abogado) | [F8] [F4, art. 152] [F33] |
| Ayuda después de la emergencia | FIBE, por tu municipalidad | [F15] [F16] |

---

## Fuentes

Las leyes se citan en su texto vigente en la Biblioteca del Congreso Nacional
(Ley Chile), leído el día indicado. Las páginas de organismos se abrieron ese día
y respondieron con código 200, salvo donde se dice otra cosa.

| Ref | Fuente | Enlace | Consultada |
|---|---|---|---|
| F1 | Ordenanza General de Urbanismo y Construcciones (DS 47 de 1992, MINVU), arts. 1.4.4 y 2.1.17 | https://www.bcn.cl/leychile/navegar?idNorma=8201 | 2026-12-06 |
| F2 | Ley General de Urbanismo y Construcciones (DFL 458 de 1975), arts. 12, 18, 43, 60 y 116 | https://www.bcn.cl/leychile/navegar?idNorma=13560 | 2026-12-06 |
| F3 | Ley 21.364, Sistema Nacional de Prevención y Respuesta ante Desastres, arts. 1, 8, 28, 32, 38 y 52 | https://www.bcn.cl/leychile/navegar?idNorma=1163423 | 2026-12-06 |
| F4 | Ley 18.695, Orgánica Constitucional de Municipalidades (DFL 1 de 2006), arts. 1, 3, 4, 25, 26 bis y 152 | https://www.bcn.cl/leychile/navegar?idNorma=251693 | 2026-12-06 |
| F5 | Código de Aguas (DFL 1.122 de 1981), arts. 41, 171, 299 y 304 | https://www.bcn.cl/leychile/navegar?idNorma=5605 | 2026-12-06 |
| F6 | DFL 850 de 1997 del MOP, Ley Orgánica del Ministerio de Obras Públicas, arts. 14 y 96 | https://www.bcn.cl/leychile/navegar?idNorma=97993 | 2026-12-06 |
| F7 | Ley 19.525, sistemas de evacuación y drenaje de aguas lluvias, arts. 1 y 2 | https://www.bcn.cl/leychile/navegar?idNorma=76725 | 2026-12-06 |
| F8 | Ley 18.575, Bases Generales de la Administración del Estado (DFL 1/19.653), arts. 4, 21 y 42 | https://www.bcn.cl/leychile/navegar?idNorma=191865 | 2026-12-06 |
| F9 | Ley 20.285, Acceso a la Información Pública, arts. 12, 14, 24 y 28 | https://www.bcn.cl/leychile/navegar?idNorma=276363 | 2026-12-06 |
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
| F26 | Código Civil, arts. 1858, 1861, 1866, 1932, 1933, 2332 y 2497 | https://www.bcn.cl/leychile/navegar?idNorma=172986 | 2026-12-06 |
| F27 | Ley 19.496, protección de los derechos de los consumidores, arts. 2 y 3 | https://www.bcn.cl/leychile/navegar?idNorma=61438 | 2026-12-06 |
| F28 | DS 13 de 2009 (Segpres), Reglamento de la Ley 20.285, art. 44 | https://www.bcn.cl/leychile/navegar?idNorma=1001095 | 2026-12-06 |
| F29 | Consejo para la Transparencia, decisión de amparo C2509-25 («quince días hábiles»; plazo vencido el 30-ene-2025 corre hasta el 20-feb-2025). Mismo criterio en C12925-24, C10203-24, C1058-22, C1827-20 y C875-19 | https://extranet.consejotransparencia.cl/Web_SCW/Archivos/C2509-25/DecisionWeb_C2509-25.pdf | 2026-12-06 |
| F30 | Consejo para la Transparencia, Boletín Jurídico N° 62 (mayo de 2026): amparo «dentro del plazo de 15 días hábiles» | https://www.consejotransparencia.cl/wp-content/uploads/instruccion/2026/07/Boleti%CC%81n-Juri%CC%81dico-N62.pdf | 2026-12-06 |
| F31 | Corte Suprema, Tercera Sala, Rol 1083-2010, 30-ene-2013 (inundación de viviendas por aguas lluvias, Pudahuel; considerando 34°). El buscador no da enlace permanente: buscar por rol | https://juris.pjud.cl/busqueda?Corte_Suprema | 2026-12-06 |
| F32 | Corte Suprema, Rol 82-2021, 5-ago-2021 (Luchsinger Mackay con Fisco): qué debe acreditar quien demanda | https://www.pjud.cl/prensa-y-comunicaciones/getRulingNew/4170 | 2026-12-06 |
| F33 | Corte Suprema, Tercera Sala, Rol 65.998-2021, 8-jun-2022 (Construcciones Taito con Fisco, Serviu y Municipalidad de Tucapel; considerando 8°): aplica el art. 2332 a la falta de servicio. Buscar por rol | https://juris.pjud.cl/busqueda?Corte_Suprema | 2026-12-06 |
| F34 | Código Orgánico de Tribunales, arts. 48 y 134 | https://www.bcn.cl/leychile/navegar?idNorma=25563 | 2026-12-06 |
| F35 | Contraloría General de la República, dictamen E139914 de 2025 (20-ago-2025): la mantención de la red secundaria de aguas lluvias es competencia del SERVIU y no se traspasa al municipio | https://www.contraloria.cl/pdfbuscador/dictamenes/E139914N25/html | 2026-12-06 |
| F36 | Contraloría General de la República, dictamen 11.600 de 2005 (7-mar-2005): limpieza de sumideros y empresas sanitarias | https://www.contraloria.cl/pdfbuscador/dictamenes/011600N05/html | 2026-12-06 |
| F37 | Contraloría General de la República, dictamen 26.522 de 2017 (19-jul-2017), a la Municipalidad de Temuco: limpieza de riberas y cauces | https://www.contraloria.cl/pdfbuscador/dictamenes/026522N17/html | 2026-12-06 |
| F38 | Resolución exenta 43 de 2025, Subsecretaría de Servicios Sociales: Manual de procedimiento de la Ficha Básica de Emergencia (cierre y reapertura de eventos en SISE, tablas 21 y 22) | https://www.bcn.cl/leychile/navegar?idNorma=1211035 | 2026-12-06 |
| F39 | DS 332 de 2000, MINVU, sistema de atención habitacional para situaciones de emergencia, art. 1 | https://www.bcn.cl/leychile/navegar?idNorma=181530 | 2026-12-06 |
| F40 | DS 113 de 2026, Ministerio del Interior, declara zonas afectadas por catástrofe (incluye La Araucanía), art. 1 | https://www.bcn.cl/leychile/navegar?idNorma=1226225 | 2026-12-06 |
| F41 | ChileAtiende, Programa de Mejoramiento de Viviendas y Barrios (ficha 5180) | https://www.chileatiende.gob.cl/fichas/5180/1/pdf | 2026-12-06 |

## Afirmaciones pendientes de revisión humana

Los cinco puntos que la primera versión (6-dic-2026, mañana) dejó pendientes se
investigaron el mismo día en la BCN, la jurisprudencia de la Contraloría, el
buscador de sentencias del Poder Judicial y las páginas del CPLT, el MINVU y
ChileAtiende. Lo que quedó anclado pasó al cuerpo de la guía y al visor. Lo que
sigue sin texto oficial queda aquí, **fuera del visor**, con lo que se buscó:

| # | Punto | Qué quedó anclado | Qué sigue pendiente, y dónde se buscó |
|---|---|---|---|
| 1 | Informar que el inmueble se inunda (§1) | No hay deber expreso; rigen los vicios redhibitorios y el arriendo del Código Civil, y la Ley del Consumidor si vende una empresa | Si la inundabilidad **es** vicio redhibitorio o «característica relevante». Buscado en Código Civil, LGUC art. 18, Ley 19.496 y Ley 18.101; sin sentencia oficial que lo resuelva |
| 2 | Sumideros (§3.2) | El SERVIU mantiene la red secundaria y no la traspasa al municipio; la sanitaria no responde salvo tarifa; el aseo de bienes de uso público es municipal | Quién destapa una rejilla tapada. Buscado en Ley 19.525, Ley 18.695 y jurisprudencia de la Contraloría (dictámenes E139914, 11.600, 26.522, 6.336 y D365); ninguno lo dice expresamente |
| 3 | Falta de servicio (§3.6) | Definición y prueba según la Corte Suprema; cuatro años (art. 2332) aplicados por la Corte; causas contra el Fisco ante juez de letras de asiento de Corte | Tribunal competente para demandar a una municipalidad. Buscado en COT, Ley 18.695 y sentencias; sólo la regla general del domicilio, sin aplicación expresa |
| 4 | FIBE y subsidios (§3.7) | Cierre del evento SISE por nivel (5, 8, 30, 40 días corridos) y reapertura si el hogar reclamó; llamados extraordinarios del MINVU tras zona de catástrofe; La Araucanía declarada | Si hay hoy un llamado especial del MINVU para La Araucanía. Buscado en resoluciones MINVU 2026 del Diario Oficial, SERVIU Araucanía y ChileAtiende; no se encontró. DS 27, 49 y 255 sin verificar en su texto vigente |
| 5 | Plazo del amparo (§3.4) | **Resuelto:** 15 días hábiles, criterio del Consejo en sus decisiones y su boletín jurídico | Sin sentencia judicial que lo discuta, pero no hace falta: es el criterio de quien recibe el reclamo |
