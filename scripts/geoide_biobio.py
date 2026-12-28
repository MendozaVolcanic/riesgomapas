"""Zonas de agua de los planes del Biobío en GeoIDE, revisadas una por una.

Leídas el 26-dic-2026 en IPT/PRC_Biobio (51 capas), cruzadas polígono por polígono con la
capa nacional de áreas de riesgo del MINVU. Las usa 06_areas_riesgo_prc.py.
"""
from __future__ import annotations

COMUNA_DE_CAPA = {
    "PRC_Antuco_Area_de_riesgo": "Antuco",
    "PRC_Arauco_Area_de_riesgo": "Arauco",
    "PRC_Cabrero": "Cabrero",
    "PRC_Canete": "Cañete",
    "PRC_Contulmo_riesgos": "Contulmo",
    "PRC_Coronel": "Coronel",
    "PRC_Coronel_Area_de_riesgo": "Coronel",
    "PRC_Hualpen_Area_de_riesgo": "Hualpén",
    "PRC_Hualqui_Area_de_riesgo": "Hualqui",
    "PRC_Laja": "Laja",
    "PRC_Laja_Area_de_riesgo": "Laja",
    "PRC_Lebu": "Lebu",
    "PRC_Los_Alamos": "Los Álamos",
    "PRC_Los_Angeles": "Los Ángeles",
    "PRC_Mulchen": "Mulchén",
    "PRC_Nacimiento": "Nacimiento",
    "PRC_Negrete": "Negrete",
    "PRC_Penco": "Penco",
    "PRC_San_Pedro_de_la_Paz": "San Pedro de la Paz",
    "PRC_Santa_Barbara": "Santa Bárbara",
    "PRC_Talcahuano": "Talcahuano",
    "PRC_Tirua_Area_de_riesgo": "Tirúa",
    "PRC_Tome": "Tomé",
    "PRC_Yumbel": "Yumbel",
    # El seccional del lago Lanalhue toma dos comunas. Su zona inundable de Cañete es el
    # mismo polígono que trae PRC_Canete y se publica una vez, con esa; las otras cuatro
    # están en Contulmo, como dice también la capa nacional.
    "Seccional_Lago_Lanalhue_Canete": "Contulmo",
    "Seccional_San_Pedro_de_La_Paz_Venado": "San Pedro de la Paz",
}

COMUNA_DE_CAPA_SIN_HIDRICO = {
    "PRC_Alto_Biobio_Area_de_riesgo": "Alto Biobío", "PRC_Alto_Biobio": "Alto Biobío",
    "PRC_Antuco": "Antuco", "PRC_Arauco": "Arauco", "PRC_Chiguayante": "Chiguayante",
    "PRC_Concepcion": "Concepción", "PRC_Contulmo": "Contulmo",
    "PRC_Curanilahue_Area_de_Riesgo": "Curanilahue", "PRC_Curanilahue": "Curanilahue",
    "PRC_Florida": "Florida", "PRC_Hualpen_ZNE_linea": "Hualpén",
    "PRC_Hualpen_ZNE_poligono": "Hualpén", "PRC_Hualpen": "Hualpén",
    "PRC_Huaqui_Zona_no_edificable_Linea_de_gaseoducto": "Hualqui",
    "PRC_Hualqui_Zona_no_edificable": "Hualqui", "PRC_Hualqui": "Hualqui",
    "PRC_Lota": "Lota", "PRC_Nacimiento_Area_de_riesgo": "Nacimiento",
    "PRC_Santa_Juana": "Santa Juana", "PRC_Tirua": "Tirúa",
}
# Planes seccionales sin zonas de agua: no son el plan regulador de su comuna.
CAPAS_GEOIDE_NO_PRC = {
    "Limite_Urbano", "Seccional_Concepcion_Barrio_Palomares",
    "Seccional_Concepcion_Ribera_Norte", "Seccional_del_Laja_Balneario",
    "Plano_Seccional_La_Toma_Negrete",
}

_NAC = "capa nacional MINVU: "
_SP = "PRC_San_Pedro_de_la_Paz"
_VEN = "Seccional_San_Pedro_de_La_Paz_Venado"
_TAL = "PRC_Talcahuano"
_TIR = "PRC_Tirua_Area_de_riesgo"
_HUA = "PRC_Hualpen_Area_de_riesgo"

ZONAS_GEOIDE: dict[tuple[str, str, str], tuple[str, str]] = {
    # (capa, ZONA, NOMBRE): (tipo_hidrico, de dónde sale el tipo)
    # Un canal es un cauce, artificial pero cauce: misma decisión que en La Araucanía.
    ("PRC_Antuco_Area_de_riesgo", "AREA DE RIESGO", "AREA DE RIESGO POR POTENCIAL INUNDACION POR DESBORDE DE CANALES"): ("fluvial", "NOM"),
    ("PRC_Arauco_Area_de_riesgo", "", "AREA DE RIESGO DE INUNDACION POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    ("PRC_Arauco_Area_de_riesgo", "", "AREA DE RIESGO DE INUNDACION POR CAUCE"): ("fluvial", "NOM"),
    ("PRC_Arauco_Area_de_riesgo", "", "AREA DE RIESGO DE INUNDACION POR TSUNAMI"): ("litoral", "NOM"),
    ("PRC_Cabrero", "ZR-2", "ZR-2 ZONA DE RESTRICCION 2"): ("fluvial", _NAC + "INUNDACION"),
    ("PRC_Canete", "ZR-1", "ZONA DE RESTRICCION POR RIESGO DE INUNDACIONES, ANEGAMIENTOS Y DESLIZAMIENTOS"): ("fluvial", "NOM"),
    ("PRC_Canete", "ZR-2", "ZR-2"): ("fluvial", _NAC + "INUNDACION"),
    ("PRC_Contulmo_riesgos", "RI - 1", "RIESGO DE INUNDACION 1"): ("fluvial", "NOM"),
    ("PRC_Contulmo_riesgos", "RI - 2", "RIESGO DE INUNDACION 2"): ("fluvial", "NOM"),
    ("PRC_Contulmo_riesgos", "RI - 3", "RIESGO DE INUNDACION 3"): ("fluvial", "NOM"),
    # La capa nacional la llama «ZR-2 terrenos bajos e inundables».
    ("Seccional_Lago_Lanalhue_Canete", "ZR-2", "ZONA ZR-2"): ("fluvial", _NAC + "INUNDACION"),
    ("PRC_Coronel", "ZRI", "ZRI ZONA INUNDABLE POR DESBORDE DE CAUCES"): ("fluvial", "NOM"),
    ("PRC_Coronel_Area_de_riesgo", "", "AREA POTENCIALMENTE INUNDABLE CON MODERADA SUSCEPTIBILIDAD DE TSUNAMI"): ("litoral", "NOM"),
    ("PRC_Coronel_Area_de_riesgo", "", "AREA POTENCIALMENTE INUNDABLE POR ALTA SUSCEPTIBILIDAD DE TSUNAMI"): ("litoral", "NOM"),
    ("PRC_Coronel_Area_de_riesgo", "", "AREA POTENCIALMENTE INUNDABLE POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    (_HUA, "ZONA DE RIESGO DE INUNDACION POR TSUNAMI - ALTO", "RIESGO DE INUNDACION POR TSUNAMI - ALTO"): ("litoral", "NOM"),
    (_HUA, "ZONA DE RIESGO DE INUNDACION POR TSUNAMI - MEDIO", "RIESGO DE INUNDACION POR TSUNAMI - MEDIO"): ("litoral", "NOM"),
    (_HUA, "ZONA DE RIESGO DESBORDE DE CAUCES", "RIESGO DE INUNDACION POR DESBORDE DE CAUCE"): ("fluvial", "NOM"),
    (_HUA, "ZONA DE RIESGO POR ANEGAMIENTO", "RIESGO DE INUNDACION POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    ("PRC_Hualqui_Area_de_riesgo", "", "AREA DE RIESGO POR INUNDACION DE CAUCE NATURAL"): ("fluvial", "NOM"),
    ("PRC_Laja", "ZRI-2", "ZRI-2 ZONA DE RIESGO POR INUNDACION"): ("fluvial", "NOM"),
    ("PRC_Laja_Area_de_riesgo", "ZONA INUNDABLE", "ZONA INUNDABLE"): ("fluvial", "NOM"),
    ("PRC_Lebu", "ZR1", "ZONA RESTRICCION POR RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    ("PRC_Los_Alamos", "ZR1", "ZONA RESTRICCION POR RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    ("PRC_Los_Angeles", "ZR-1", "ZR-1 ZONA DE RIESGO DE INUNDACION DE CAUCES NATURALES"): ("fluvial", "NOM"),
    ("PRC_Los_Angeles", "ZR-2", "ZR-2 ZONA DE RIESGO DE INUNDACION DE CAUCES ARTIFICIALES"): ("fluvial", "NOM"),
    ("PRC_Los_Angeles", "ZR-3", "ZR-3 ZONA DE RIESGO INUNDACION AFLORAMIENTO DE NAPAS SUBTERRANEAS Y ESTANCAMIENTO AGUAS SUPERFICIAL"): ("napa_freatica", "NOM; " + _NAC + "AFLORAMIENTO NAPAS FREATICAS"),
    ("PRC_Mulchen", "ZR", "AREA ESPECIAL ZR"): ("fluvial", _NAC + "INUNDACION"),
    ("PRC_Nacimiento", "ZPR-1", "ZPR-1 ZONA DE RIESGO POR INUNDACION"): ("fluvial", "NOM"),
    # La norma dice «terraza ribereña, inundable, del río Biobío».
    ("PRC_Negrete", "ZR-1", "AREA ESPECIAL ZR-1"): ("fluvial", "norma de la zona: terraza inundable del río Biobío"),
    ("PRC_Penco", "ZEC-1", "ZEC-1 ZONA RESIDENCIAL CONDICIONADA POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    ("PRC_Penco", "ZEC-2", "ZEC-2 ZONA DE EQUIPAMIENTO CONDICIONADA POR ANEGAMIENTO E INUNDACION"): ("fluvial", "NOM"),
    ("PRC_Penco", "ZEC-3", "ZEC-3 ZONA DE ACTIVIDADES PRODUCTIVAS CONDICIONADAS POR INUNDACIONES"): ("fluvial", "NOM; " + _NAC + "INUNDACION"),
    ("PRC_Penco", "ZEC-4", "ZEC-4 ZONA PORTUARIA CONDICIONADA POR INUNDACIONES"): ("fluvial", "NOM; " + _NAC + "INUNDACION"),
    ("PRC_Penco", "ZEC-6", "ZEC-6 ZONA DE EQUIPAMIENTO DEPORTIVO CONDICIONADA POR INUNDACIONES"): ("fluvial", "NOM; " + _NAC + "INUNDACION"),
    # San Pedro de la Paz: la ordenanza (Decreto 310 de 2011, disposiciones generales) hace
    # áreas de riesgo a todas estas zonas, también las residenciales, y pide estudio antes de
    # lotear o edificar. No dice qué amenaza tiene cada una: eso sale de la capa nacional.
    (_SP, "ZE-2", "ZE-2 ZONA DE EQUIPAMIENTO DE ESPARCIMIENTO"): ("fluvial", _NAC + "INUNDACION"),
    (_SP, "ZE-3", "ZE-3 ZONA DE EQUIPAMIENTO DE ESPARCIMIENTO"): ("litoral", _NAC + "INUNDACION LITORAL"),
    (_SP, "ZH-1", "ZH-1 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION"),
    (_SP, "ZH-6", "ZH-6 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION"),
    (_SP, "ZH-8", "ZH-8 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION"),
    (_SP, "ZH-9", "ZH-9 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION"),
    (_SP, "ZH-10", "ZH-10 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION, INCENDIO FORESTAL Y REMOCION EN MASA"),
    (_SP, "ZH-11", "ZH-11 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION, INCENDIO FORESTAL Y REMOCION EN MASA"),
    (_SP, "ZH-12", "ZH-12 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION, INCENDIO FORESTAL Y REMOCION EN MASA"),
    (_SP, "ZH-13", "ZH-13 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION, INCENDIO FORESTAL Y REMOCION EN MASA"),
    (_SP, "ZH-16", "ZH-16 ZONA RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION E INCENDIO FORESTAL"),
    (_SP, "ZM-5", "ZM-5 ZONA MIXTA"): ("litoral", _NAC + "INUNDACION LITORAL"),
    (_SP, "ZPH", "ZPH ZONA PRODUCTIVA HORTICOLA"): ("fluvial", _NAC + "INUNDACION"),
    (_SP, "ZRC", "ZRC ZONA DE RIESGO COSTERO"): ("litoral", "NOM; " + _NAC + "INUNDACION LITORAL"),
    (_SP, "ZRI-1", "ZRI-1 ZONA DE RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    (_SP, "ZRI-2", "ZRI-2 ZONA DE RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    (_SP, "ZRQ", "ZRQ ZONA DE RIESGO POR DRENAJES Y QUEBRADAS"): ("fluvial", "NOM; " + _NAC + "INUNDACION"),
    (_VEN, "ZRQ (V10)", "ZRQ (V10) ZONA DE RIESGO DE DRENAJE DE QUEBRADA"): ("fluvial", "NOM; " + _NAC + "INUNDACION"),
    ("PRC_Santa_Barbara", "R1", "ZONA NO EDIFICABLE DE BORDE DE RIO, CON RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    ("PRC_Santa_Barbara", "R2", "ZONA NO EDIFICABLE DE PROTECCION DE LADERAS Y QUEBRADAS"): ("fluvial", "NOM; " + _NAC + "INUNDACION"),
    # Talcahuano: el nombre no dice nada del agua; la capa nacional repite estos mismos
    # polígonos con el código terminado en «_RIESGO».
    (_TAL, "ZAV-3", "ZAV-3 ZONA AREA VERDE"): ("fluvial", _NAC + "INUNDACION/QUEBRADAS"),
    (_TAL, "ZEXEQ-2", "ZEXEQ-2 ZONA EXTENSION EQUIPAMIENTO"): ("fluvial", _NAC + "QUEBRADAS"),
    (_TAL, "ZEXH-6T", "ZEXH-6T ZONA EXTENSION RESIDENCIAL"): ("fluvial", _NAC + "INUNDACION"),
    (_TAL, "ZEXI-1", "ZEXI-1 ZONA EXTENSION INDUSTRIAL"): ("fluvial", _NAC + "INUNDACION"),
    (_TAL, "ZII-2", "ZII-2 ZONA INTERES INSTITUCIONAL"): ("fluvial", _NAC + "INUNDACION"),
    (_TAL, "ZEXPC-1", "ZEXPC-1 ZONA EXTENSION PUERTO COMERCIAL"): ("litoral", _NAC + "INUNDACION LITORAL"),
    (_TAL, "ZEXPC-2", "ZEXPC-2 ZONA EXTENSION PUERTO COMERCIAL"): ("litoral", _NAC + "INUNDACION LITORAL"),
    (_TAL, "ZIN", "ZIN ZONA INFRAESTRUCTURA"): ("litoral", _NAC + "INUNDACION LITORAL"),
    (_TIR, "AREA RIESGO POR INUNDACION DE TSUNAMI", "AREA RIESGO POR INUNDACION DE TSUNAMI"): ("litoral", "NOM"),
    (_TIR, "LIMITE RIESGO POR INUNDACION DE TSUNAMI", "LIMITE RIESGO POR INUNDACION DE TSUNAMI"): ("litoral", "NOM"),
    (_TIR, "RIESGO POR INUNDACION FLUVIAL", "RIESGO POR INUNDACION FLUVIAL"): ("fluvial", "NOM"),
    ("PRC_Tome", "ZRES 2", "ZRES 2 ZONA DE RESTRICCION POR DESLIZAMIENTO EN MASA 2"): ("fluvial", _NAC + "INUNDACION"),
    ("PRC_Yumbel", "ZRI", "ZRI ZONA DE RESTRICCION POR INUNDACION"): ("fluvial", "NOM"),
}

# Qué más nombra la fuente en la misma zona, además del agua. Va en el polígono
# (`otras_amenazas`) y el visor lo dice: no todo lo que la zona restringe es por el río.
_IR = "incendio forestal y remoción en masa"
OTRAS_AMENAZAS: dict[tuple[str, str], str] = {
    ("PRC_Canete", "ZR-1"): "anegamiento y deslizamientos",
    ("PRC_Los_Angeles", "ZR-3"): "estancamiento de aguas superficiales",
    ("PRC_Penco", "ZEC-2"): "anegamiento",
    ("PRC_Santa_Barbara", "R2"): "laderas",
    (_SP, "ZH-10"): _IR, (_SP, "ZH-11"): _IR, (_SP, "ZH-12"): _IR, (_SP, "ZH-13"): _IR,
    (_SP, "ZH-16"): "incendio forestal",
}

# Lo que quedó dudoso al leer. Se publica con la duda a la vista (`nota_fuente`).
_COSTA = ("El plan dice «inundaciones» sin decir si son del mar o de un cauce, y la zona está "
          "junto a la costa. Se dejó como el MINVU la clasifica.")
_RIESGO_SP = ("La ordenanza nombra esta zona como área de riesgo sin decir de qué amenaza. "
              "El fenómeno es el que le da la capa nacional del MINVU: {}.")
_NAC_SOLA = ("El nombre de la zona no dice por qué se restringe. El fenómeno es el que le da "
             "la capa nacional del MINVU: {}.")


def _con_clase(nota: str, capa: str, zonas: tuple[str, ...]) -> dict[tuple[str, str], str]:
    """La nota de cada zona, con la clase que le puso la capa nacional."""
    clase = {(c, z): base.removeprefix(_NAC) for (c, z, _), (_, base) in ZONAS_GEOIDE.items()
             if base.startswith(_NAC)}
    return {(capa, z): nota.format(clase[capa, z].lower().replace("remocion", "remoción")
                                   .replace("inundacion", "inundación").replace("/", " y "))
            for z in zonas}


NOTAS_DUDA: dict[tuple[str, str], str] = {
    **_con_clase(_RIESGO_SP, _SP, ("ZE-2", "ZE-3", "ZH-1", "ZH-6", "ZH-8", "ZH-9", "ZH-10",
                                   "ZH-11", "ZH-12", "ZH-13", "ZH-16", "ZM-5", "ZPH")),
    **_con_clase(_NAC_SOLA, _TAL, ("ZAV-3", "ZEXEQ-2", "ZEXH-6T", "ZEXI-1", "ZII-2",
                                   "ZEXPC-1", "ZEXPC-2", "ZIN")),
    **_con_clase(_NAC_SOLA, "PRC_Cabrero", ("ZR-2",)),
    ("PRC_Canete", "ZR-2"): (
        "El plan no le pone nombre. La capa nacional del MINVU la describe así: «terrenos bajos e inundables, "
        "próximos a la ribera del Lago Lanalhue»."),
    **_con_clase(_NAC_SOLA, "PRC_Mulchen", ("ZR",)),
    ("Seccional_Lago_Lanalhue_Canete", "ZR-2"): (
        "Es del plan seccional del lago Lanalhue, de 1996. El plan de Contulmo de 2022 trae sus "
        "propias zonas de inundación, que en parte cubren el mismo terreno."),
    ("PRC_Penco", "ZEC-3"): _COSTA, ("PRC_Penco", "ZEC-4"): _COSTA, ("PRC_Penco", "ZEC-6"): _COSTA,
    ("PRC_Santa_Barbara", "R2"): (
        "El plan la llama protección de laderas y quebradas. Que sea por inundación lo dice la "
        "capa nacional del MINVU."),
    ("PRC_Tome", "ZRES 2"): (
        "La fuente se contradice: GeoIDE la llama restricción por deslizamiento en masa y la capa "
        "nacional del mismo MINVU, restricción por inundación. Confírmalo en la Dirección de Obras."),
    (_TIR, "RIESGO POR INUNDACION FLUVIAL"): (
        "La fuente se contradice: el plan la llama inundación fluvial y la capa nacional del "
        "MINVU, remoción en masa. Se dejó lo que dice el plan."),
}

# Zonas que el plan restringe sin decir por qué: el agua la pone sólo la capa nacional. No
# se les puede decir «área de riesgo por inundación» a secas, porque en San Pedro de la Paz
# son barrios enteros sobre el cerro. Llevan `amenaza_declarada: false`.
SIN_AMENAZA_DECLARADA: set[tuple[str, str]] = {
    k for k, nota in NOTAS_DUDA.items()
    if nota.startswith((_RIESGO_SP.split("{")[0], _NAC_SOLA.split("{")[0]))}

# El plan sí dice de qué es el riesgo, y no es agua: el agua la pone sólo la capa nacional.
NOMBRA_OTRA_AMENAZA: dict[tuple[str, str], str] = {
    ("PRC_Tome", "ZRES 2"): "deslizamiento en masa",
    ("PRC_Santa_Barbara", "R2"): "protección de laderas y quebradas",
}
SIN_AMENAZA_DECLARADA |= set(NOMBRA_OTRA_AMENAZA)

# Leídas y dejadas afuera. Las «protección de drenajes» y las fajas de cauce cuidan el
# estero, no declaran riesgo: mismo criterio que en La Araucanía y Ñuble.
EXCLUIDAS_GEOIDE: set[tuple[str, str, str]] = {
    # Su norma dice «áreas de bordes encajonados del río Laja, con riesgo de derrumbes»: es
    # ladera, no agua, aunque la capa nacional ponga INUNDACION/REMOSION a 3 de las 12.
    ("PRC_Cabrero", "ZR-1", "ZR-1 ZONA DE RESTRICCION 1"),
    ("PRC_Cabrero", "ZPD", "ZPD ZONA DE PROTECCION DE DRENAJE"),
    # La ordenanza de Chiguayante (texto refundido 2018) las define como el cauce más una
    # faja de 40 m en quebradas y de 10 m en canales, sin nombrar inundación.
    ("PRC_Chiguayante", "ZR4", "ZR4 ZONA ESPECIAL POR QUEBRADAS"),
    ("PRC_Chiguayante", "ZR5", "ZR5 ZONA ESPECIAL POR CANALES"),
    ("PRC_Laja", "ZPDR", "ZPDR ZONA DE PROTECCION DE DRENAJES"),
    ("PRC_Los_Alamos", "ZP1", "ZONA PROTECCION POR PRESENCIA DE QUEBRADAS"),
    ("PRC_Nacimiento", "ZPR-2", "ZPR-2 ZONA DE PROTECCION DE DRENAJE"),
    ("PRC_Nacimiento", "ZPR-3", "ZPR-3 ZONA DE PROTECCION DE DRENAJE"),
    ("PRC_Penco", "ZP-4", "ZP-4 ZONA DE PROTECCION POR PENDIENTES Y QUEBRADAS"),
    ("PRC_Penco", "ZP-5", "ZP-5 ZONA DE PROTECCION DE CAUCES NATURALES"),
    ("PRC_Santa_Barbara", "R3", "ZONA NO EDIFICABLE DE PROTECCION DE CURSOS DE AGUA Y CANALES"),
    ("PRC_Talcahuano", "ZPDR", "ZPDR ZONA PROTECCION DE DRENAJE"),
    ("PRC_Tome", "ZPD", "ZPD ZONA DE PROTECCION DE DRENAJE"),
    ("PRC_Yumbel", "ZPD", "ZPD ZONA DE PROTECCION DE DRENAJES"),
    # Dudosas, y tampoco están en la capa nacional: el nombre no declara inundación.
    ("PRC_Santa_Juana", "ZRBE", "ZRBE ZONA RESTRICCION BORDE ESTEROS"),
    ("PRC_Yumbel", "ZEH-2(C)", "ZEH-2(C) ZONA DE EXTENSION HABITACIONAL 2 CONDICIONADA POR RIESGOS NATURALES"),
    ("PRC_Alto_Biobio_Area_de_riesgo", "R2", "ZONA R2"),
    ("PRC_Alto_Biobio_Area_de_riesgo", "R3", "ZONA R3"),
    # Diez polígonos sin nombre ni código; los de agua calzan con la ZPR-1, que sí se publica.
    ("PRC_Nacimiento_Area_de_riesgo", "", ""),
}
PALABRAS_EXTRA = ("DRENAJE",)

# Capas sin fecha propia (27-dic-2026). El documento sale del límite urbano del mismo plan en
# GeoIDE, y coincide con el portal oficial de planes (portalipt.minvu.cl). El 06 lo vuelve a
# comparar en cada corrida.
#
# Trampa: PRC_Nacimiento trae DO = 28-04-2015, que es el decreto 1626 y sólo deja sin efecto
# expropiaciones. La zona de riesgo por inundación es del plan de 2009: lo dice la memoria de su
# modificación («área de riesgo de inundación definida por el PRC vigente»).
_LU = "según el límite urbano del mismo plan y el portal oficial de planes"
INSTRUMENTO_DE_CAPA: dict[str, tuple[str, str, str]] = {
    "PRC_Antuco_Area_de_riesgo": ("Resolución 253", "20/03/2013", _LU),
    "PRC_Coronel_Area_de_riesgo": ("Decreto 2465", "22/04/2013", _LU),
    "PRC_Hualqui_Area_de_riesgo": ("Decreto 1495", "25/03/2017", _LU),
    "PRC_Laja_Area_de_riesgo": ("Resolución 106", "16/10/2008", _LU),
    "PRC_Nacimiento": ("Resolución 15", "13/07/2009", _LU),
}

# El límite urbano de Horcones dice 1988, que es el plan original. Las áreas de riesgo llegaron
# con la modificación de 2014: se leyó en la publicación (portal, instrumento 870) y sus nombres
# son los de la leyenda del plano MH-02. El seccional El Venado, de San Pedro de la Paz, no está
# en el portal: esas 7 zonas siguen sin año.
INSTRUMENTO_LEIDO: dict[str, tuple[str, str, str]] = {
    "PRC_Arauco_Area_de_riesgo": (
        "Modificación del Plan Regulador Comunal de Arauco, Área Urbana Horcones, Resolución 110, "
        "Diario Oficial del 02/10/2014", "02/10/2014", "aprueba el plano MH-02, con sus áreas de riesgo"),
}
REPETIDOS_UNA_VEZ = True

_MISMA = "la misma área está en GeoIDE, con el código escrito de otro modo"
ZONAS_SUPERADAS: dict[tuple[str, str], str] = {
    ("ARAUCO", "AREARIESGOANEGAMIENTO"): _MISMA,
    ("ARAUCO", "AREARIESGOINUNDACION"): _MISMA,
    ("ARAUCO", "AREARIESGOTSUNAMI"): _MISMA,
    ("CABRERO", "ZR-1"): "la norma de la zona habla de derrumbes, no de agua (ver EXCLUIDAS_GEOIDE)",
    ("CORONEL", "RIESGOINUNDABLE"): _MISMA,
    ("CORONEL", "RIESGOTSUNAMI"): _MISMA,
    ("HUALPEN", "SE-7"): "GeoIDE trae las áreas de riesgo del plan nuevo; el desborde de cauce "
                         "cubre el 95 % de este sector (medido el 26-dic-2026)",
    ("HUALQUI", "AREARIESGOINUNDACION"): _MISMA,
    ("TIRUA", "RIESGOTSUNAMI"): _MISMA,
    **{("TALCAHUANO", f"{z}_RIESGO"): _MISMA for z in
       ("ZAV-3", "ZAV-", "ZEXEQ-2", "ZEXH-6T", "ZEXI-1", "ZEXPC-1", "ZEXPC-2", "ZII-2", "ZIN")},
}
