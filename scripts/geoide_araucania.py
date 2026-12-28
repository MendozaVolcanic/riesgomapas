"""Zonas de agua de los planes de La Araucanía en GeoIDE, revisadas una por una.

Las lee 06_areas_riesgo_prc.py. Cada región tiene su archivo.
"""
from __future__ import annotations

# Comuna de cada capa de GeoIDE que aporta zonas hídricas. Explícito y no
# deducido del campo COM, que viene con la localidad («Puerto Saavedra»).
COMUNA_DE_CAPA = {
    "PRC_Angol_Area_de_riesgo": "Angol",
    "PRC_Carahue": "Carahue",
    "PRC_Collipulli_Area_de_riesgo": "Collipulli",
    "PRC_Collipulli": "Collipulli",
    "PRC_Gorbea": "Gorbea",
    "PRC_Loncoche": "Loncoche",
    "PRC_Nueva_Imperial_AR": "Nueva Imperial",
    "PRC_Pitrufquen": "Pitrufquén",
    "PRC_Puerto_Saavedra": "Saavedra",
    "PRC_Renaico_Area_de_riesgo": "Renaico",
    "PRC_Renaico_Tijeral_Area_de_riesgo": "Renaico",
    "PRC_Temuco_Areas_de_proteccion_y_riesgo": "Temuco",
    "PRC_Tolten_Queule_Area_de_riesgo": "Toltén",
    "PRC_Tolten_Villa_OHiggins_Area_de_riesgo": "Toltén",
    "PRC_Tolten_Nueva_Tolten_Area_de_riesgo": "Toltén",
    "PRC_Tolten_Villa_Boldos_Area_de_riesgo": "Toltén",
    "PRC_Traiguen": "Traiguén",
    "PRC_Villarrica": "Villarrica",
}

# Capas de GeoIDE sin zonas hídricas: sirven para saber qué comunas tienen su
# plan regulador publicado en GeoIDE aunque no traiga área de riesgo por
# inundación. La solicitud por Transparencia pregunta distinto en ese caso: no
# «por qué no está publicada», sino «el plan publicado no la trae, ¿la define?».
# Una capa que no esté aquí ni en COMUNA_DE_CAPA bota el script.
COMUNA_DE_CAPA_SIN_HIDRICO = {
    "PRC_Pucon": "Pucón", "PRC_Victoria": "Victoria",
    "PRC_Tolten_Queule": "Toltén", "PRC_Tolten_Villa_OHiggins": "Toltén",
    "PRC_Tolten_Nueva_Tolten": "Toltén", "PRC_Tolten_Villa_Boldos": "Toltén",
    "PRC_Renaico_Tijeral": "Renaico", "PRC_Renaico": "Renaico", "PRC_Renaico_ZNE": "Renaico",
    "PRC_Temuco": "Temuco", "PRC_Temuco_Cajon": "Temuco",
    "PRC_Padre _Las_Casas": "Padre Las Casas", "PRC_Nueva_Imperial": "Nueva Imperial",
    "PRC_Lonquimay_Villa_Portales": "Lonquimay", "PRC_Lautaro ": "Lautaro",
    "PRC_Freire_Quepe": "Freire", "PRC_Curacautin": "Curacautín",
    "PRC_Carahue_Area_de_riesgo": "Carahue", "PRC_Angol": "Angol",
}
CAPAS_GEOIDE_NO_PRC = {"Limite_Urbano"}

# Qué zonas de GeoIDE son área de riesgo hídrica y de qué fenómeno.
#
# La llave es (capa, ZONA, NOM) normalizados, y el tipo NO se deduce del texto:
# «zona potencialmente inundable por napa freática» contiene «inundable» y no es
# un desborde; «inundación por tsunami» tampoco. Una heurística sobre el texto
# clasificaba mal las dos. Cuando la fuente no trae texto (Loncoche ZR-2A y
# ZR-2B), el tipo es el que les da la capa nacional del MINVU en
# CLASIFICACION_RIESGOS, y así se declara.
ZONAS_GEOIDE: dict[tuple[str, str, str], tuple[str, str]] = {
    # (capa, ZONA, NOM): (tipo_hidrico, de dónde sale el tipo)
    ("PRC_Angol_Area_de_riesgo", "AR-2A", "AREAS DE RIESGO INUNDABLES O POTENCIALMENTE INUNDABLES"): ("fluvial", "NOM"),
    ("PRC_Angol_Area_de_riesgo", "AR-2B", "AREAS DE RIESGO POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    ("PRC_Carahue", "Z-R10", "Z-R10 ZONA INUNDABLE O POTENCIALMENTE INUNDABLE POR QUEBRADAS"): ("fluvial", "NOM"),
    ("PRC_Carahue", "Z-R9", "Z-R9 ZONA INUNDABLE O POTENCIALMENTE INUNDABLE POR RIOS Y ESTEROS"): ("fluvial", "NOM"),
    ("PRC_Carahue", "ZR1A", "ZR1A AREAS INUNDABLES, ALVEOS O CURSOS DE AGUAS DE DOMINIO PUBLICO"): ("fluvial", "NOM"),
    ("PRC_Carahue", "ZR-1B", "ZR-1B ZONA DE CAUSES NATURALES DE CORRIENTES DISCONTINUAS FORMADAS POR AGUAS PLUVIALES"): ("fluvial", "capa nacional MINVU: INUNDACION"),
    ("PRC_Collipulli_Area_de_riesgo", "ZR-1", "ZR-1 AREA DE RIESGO POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    ("PRC_Collipulli_Area_de_riesgo", "ZR-2", "ZR-2 AREA DE RIESGO POR INUNDACION"): ("fluvial", "NOM"),
    # un canal es un cauce, artificial pero cauce: misma decisión que TIPO_HIDRICO
    ("PRC_Collipulli_Area_de_riesgo", "ZR-3", "ZR-3 AREA EN TORNO A CANALES"): ("fluvial", "NOM"),
    ("PRC_Collipulli_Area_de_riesgo", "ZR-5", "ZR-5 AREA Y/O FRANJA DE RESTRICCION POR QUEBRADAS"): ("fluvial", "NOM"),
    # la capa general de Collipulli trae un ZR-2 y un ZR-5 más, que no se tocan
    # con los de la capa de riesgo (medido: IoU 0 contra todos)
    ("PRC_Collipulli", "ZR-2", "ZR-2 AREA DE RIESGO POR INUNDACION"): ("fluvial", "NOM"),
    ("PRC_Collipulli", "ZR-5", "ZR-5 AREA DE RESTRICCION POR QUEBRADAS"): ("fluvial", "NOM"),
    ("PRC_Gorbea", "AR1", "ZONA INUNDABLE O POTENCIALMENTE INUNDABLE"): ("fluvial", "NOM"),
    ("PRC_Loncoche", "ZR-2A", "ZONA ZR-2A"): ("fluvial", "capa nacional MINVU: INUNDACION"),
    ("PRC_Loncoche", "ZR-2B", "ZONA ZR-2B"): ("fluvial", "capa nacional MINVU: INUNDACION"),
    ("PRC_Nueva_Imperial_AR", "AR-1", "AR-1 AREA DE RIESGOS ZONAS INUNDABLES O POTENCIALMENTE INUNDABLES"): ("fluvial", "NOM"),
    # ⚠️ la fuente se contradice: ZONA dice AR-2 y NOM dice AR-1 (94 ha). Se
    # clasifica por NOM, que es el texto descriptivo, y queda anotado en el
    # polígono (`nota_fuente`).
    ("PRC_Nueva_Imperial_AR", "AR-2", "AR-1 AREA DE RIESGOS ZONAS INUNDABLES O POTENCIALMENTE INUNDABLES"): ("fluvial", "NOM; ZONA dice AR-2"),
    ("PRC_Nueva_Imperial_AR", "AR-2", "AR-2 AREA DE RIESGO ZONA POTENCIALMENTE INUNDABLE POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    ("PRC_Pitrufquen", "R1-A", "AREA R1-A. ZONA INUNDABLE O POTENCIALMENTE INUNDABLE"): ("fluvial", "NOM"),
    ("PRC_Puerto_Saavedra", "INUNDABLE RESTRINGIDA", "SIN INFORMACION"): ("fluvial", "ZONA; capa nacional MINVU: INUNDACION"),
    ("PRC_Renaico_Area_de_riesgo", "AR - 1", "ZONAS INUNDABLES O POTENCIALMENTE INUNDABLES"): ("fluvial", "NOM"),
    ("PRC_Renaico_Tijeral_Area_de_riesgo", "AR-1", "AREA DE RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    # «restricción inundación anegamiento»: la capa nacional lo clasifica ANEGAMIENTO
    ("PRC_Temuco_Areas_de_proteccion_y_riesgo", "ARRI", "ARRI RESTRICCION INUNDACION ANEGAMIENTO"): ("anegamiento", "capa nacional MINVU: ANEGAMIENTO"),
    ("PRC_Tolten_Queule_Area_de_riesgo", "AR-1", "AREA DE RIESGO ZONAS INUNDABLES O POTENCIALMENTE INUNDABLES"): ("fluvial", "NOM"),
    ("PRC_Tolten_Queule_Area_de_riesgo", "AR-2", "AREA DE RIESGO ZONAS POTENCIALMENTE INUNDABLES POR NAPAS FREATICAS"): ("napa_freatica", "NOM"),
    # tsunami: inundación litoral, ni fluvial ni de drenaje (la fuente escribe «Tsuanami»)
    ("PRC_Tolten_Queule_Area_de_riesgo", "AR-3", "AREA DE RIESGO ZONA DE INUNDACION POR TSUANAMI"): ("litoral", "NOM"),
    ("PRC_Tolten_Villa_OHiggins_Area_de_riesgo", "AR-3", "AREA DE RIESGO ZONA DE INUNDACION POR TSUNAMI"): ("litoral", "NOM"),
    ("PRC_Tolten_Nueva_Tolten_Area_de_riesgo", "AR1", "ZONA INUNDABLE POR CERCANIA A RIO"): ("fluvial", "NOM"),
    ("PRC_Tolten_Nueva_Tolten_Area_de_riesgo", "AR2", "ZONA POTENCIALMENTE INUNDABLE POR NAPA FREATICA"): ("napa_freatica", "NOM"),
    ("PRC_Tolten_Nueva_Tolten_Area_de_riesgo", "AR3", "ZONA POTENCIALMENTE INUNDABLE POR CERCANIA A RIO"): ("fluvial", "NOM"),
    ("PRC_Tolten_Nueva_Tolten_Area_de_riesgo", "AR4", "ZONA INUNDABLE POR NAPA FREATICA"): ("napa_freatica", "NOM"),
    ("PRC_Tolten_Villa_Boldos_Area_de_riesgo", "AR1", "ZONA INUNDABLE POR CERCANIA A RIO"): ("fluvial", "NOM"),
    ("PRC_Tolten_Villa_Boldos_Area_de_riesgo", "AR2", "ZONA POTENCIALMEBTE INUNDABLE POR NAPA FREATICA"): ("napa_freatica", "NOM"),
    ("PRC_Traiguen", "ZR1", "ZR1 ZONA DE RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    ("PRC_Villarrica", "ZR-4", "AREAS INUNDABLES"): ("fluvial", "NOM"),
    ("PRC_Villarrica", "ZR-9", "ZONA ZR-9: ZONAINUNDABLE POR QUEBRADAS, CURSOS DE AGUA NO CANALIZADO"): ("fluvial", "NOM"),
}

# Zonas con texto que suena a agua y que NO se publican como área de riesgo
# hídrica. Son franjas de protección de cauces, lechos y riberas: zonificación
# urbana, no un área de riesgo del Art. 2.1.17 por inundación, y la capa
# nacional del MINVU tampoco las clasifica hídricas (eso lo comprueba
# reemplazar_por_geoide). Están listadas para que la exclusión sea una decisión
# visible y no un olvido: lo que no está en ninguna de las dos tablas bota el
# script. Temuco ARC (restricción canal) y ZE7 quedan como decisión pendiente.
EXCLUIDAS_GEOIDE: set[tuple[str, str, str]] = {
    ("PRC_Villarrica", "ZR-2", "ZONA ZR-2 DE PROTECCION VERTIENTE Y CURSOS NATURALES DE AGUA"),
    ("PRC_Villarrica", "ZR-3", "PROTECCION DE VERTIENTES Y CAUCES NATURALES DE AGUA"),
    ("PRC_Villarrica", "ZR-7", "ZONA ZR-7 DE PROTECCION DE LADERAS Y QUEBRADAS NATURALES"),
    ("PRC_Victoria", "ZR-1", "ZR-1; ZONA DE PROTECCION DE VERTIENTES Y CURSOS NATURALES DE AGUA"),
    ("PRC_Temuco", "ZE7", "ZE7 ZONA ESPECIAL RESTRICCION POR ANEGAMIENTO DE INUNDACION"),
    ("PRC_Temuco_Areas_de_proteccion_y_riesgo", "ARC", "ARC RESTRICCION CANAL"),
    ("PRC_Loncoche", "LECHO DE CAUCE NATURAL", "LECHO DE CAUCE NATURAL"),
    ("PRC_Loncoche", "ZR-1", "ZONA DE PROTECCION DE VERTIENTES Y CURSOS NATURALES DE AGUA"),
    ("PRC_Gorbea", "CURSO DE AGUA", "CURSO DE AGUA"),
    ("PRC_Freire_Quepe", "LECHO DE CAUCE NATURAL", "LECHO DE CAUCE NATURAL"),
    ("PRC_Collipulli", "ZAV-2", "ZAV-2 ZONA DE AREAS VERDES CANALES"),
    ("PRC_Collipulli", "ZP-2", "ZP-2 ZONA DE MANEJO DE CAUCE"),
    ("PRC_Carahue", "LECHO DE CAUCE", "LECHO DE CAUCE"),
    ("PRC_Carahue", "ZR1", "ZR1 ZONA DE PROTECCION DE ALVEOS O CURSOS NATURALES DE AGUA"),
    ("PRC_Tolten_Nueva_Tolten", "CURSO DE AGUA", ""),
    ("PRC_Tolten_Villa_Boldos", "CURSO AGUA", ""),
}

# Zonas del agregado que GeoIDE reemplaza por OTRA zona, no por la misma.
# Sin esta tabla, reemplazar_por_geoide exige que cada zona hídrica que había
# siga existiendo en GeoIDE.
ZONAS_SUPERADAS = {
    ("NUEVA IMPERIAL", "ZR-1"): "el PRC actualizado (Resolución 111 del 26-07-2025) "
                                "la reemplaza por las zonas AR-1 y AR-2",
}

# Loncoche: GeoIDE no trae fecha ni en la capa ni en el límite urbano. Leído en el Diario Oficial
# del 14-ene-1991 (data/raw/levantamiento_2026-12/loncoche_ordenanza-prc_1991.pdf), artículo 22.
INSTRUMENTO_LEIDO: dict[str, tuple[str, str, str]] = {
    "PRC_Loncoche": ("Plan Regulador Comunal de Loncoche, Resolución 28, Diario Oficial del 14/01/1991",
                     "14/01/1991", "artículo 22, zonas ZR-2A y ZR-2B: áreas de inundación"),
}
NOTAS_DUDA: dict[tuple[str, str], str] = {
    ("PRC_Loncoche", "ZR-2A"): "La ordenanza la define como área de inundación frecuente: todos los años o cada 2 años.",
    ("PRC_Loncoche", "ZR-2B"): "La ordenanza la define como área de inundación periódica: cada 10 años.",
}
