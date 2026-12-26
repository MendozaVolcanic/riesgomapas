"""Zonas de agua de los planes de Ñuble en GeoIDE, revisadas una por una.

Leídas el 25-dic-2026 en IPT/PRC_Nuble (25 capas). Las usa 06_areas_riesgo_prc.py.
"""
from __future__ import annotations

COMUNA_DE_CAPA = {
    "PRC_Bulnes_Area_de_riesgo": "Bulnes",
    "PRC_Chillan_Area_de_riesgo": "Chillán",
    "PRC_Chillan_Viejo_Area_de_riesgo": "Chillán Viejo",
    "PRC_Chillan_Viejo": "Chillán Viejo",
    "PRC_Cobquecura": "Cobquecura",
    "PRC_Coelemu": "Coelemu",
    "PRC_Pemuco_Area_de_riesgo": "Pemuco",
    "PRC_Yungay": "Yungay",
}

COMUNA_DE_CAPA_SIN_HIDRICO = {
    "PRC_Bulnes": "Bulnes", "PRC_Chillan": "Chillán", "PRC_El_Carmen": "El Carmen",
    "PRC_Ninhue": "Ninhue", "PRC_Niquen": "Ñiquén", "PRC_Pemuco": "Pemuco",
    "PRC_Portezuelo_Area_de_riesgo": "Portezuelo", "PRC_Portezuelo": "Portezuelo",
    "PRC_Quillon": "Quillón", "PRC_Quirihue_Area_de_riesgo": "Quirihue",
    "PRC_Quirihue": "Quirihue", "PRC_Ranquil": "Ránquil", "PRC_San_Carlos": "San Carlos",
    "PRC_San_Fabian": "San Fabián", "PRC_San_Ignacio": "San Ignacio",
}
# El seccional de las Termas de Chillán no es el plan regulador de Pinto.
CAPAS_GEOIDE_NO_PRC = {"Limite_urbano", "Seccional_Pinto_Termas_de_Chillan"}

ZONAS_GEOIDE: dict[tuple[str, str, str], tuple[str, str]] = {
    # (capa, ZONA, NOMBRE): (tipo_hidrico, de dónde sale el tipo)
    ("PRC_Bulnes_Area_de_riesgo", "ZONA INUNDABLE", "ZONA INUNDABLE"): ("fluvial", "NOM; capa nacional MINVU: INUNDACION"),
    ("PRC_Chillan_Area_de_riesgo", "", "AREA DE RIESGO DE ANEGAMIENTO"): ("anegamiento", "NOM"),
    ("PRC_Chillan_Area_de_riesgo", "", "AREA DE RIESGO DE INUNDACION"): ("fluvial", "NOM; capa nacional MINVU: INUNDACION"),
    ("PRC_Chillan_Viejo_Area_de_riesgo", "ZRA", "ZRA AREA DE RIESGO POR ANEGAMIENTO"): ("anegamiento", "NOM"),
    # «Drenaje» en los planes de Ñuble es el curso natural de agua (las otras comunas
    # tienen «zona de protección de drenajes» sobre sus esteros), y el mismo plan separa
    # esta zona de la de anegamiento. La capa nacional del MINVU la da como INUNDACION.
    ("PRC_Chillan_Viejo", "ZRID", "ZRID ZONA DE RIESGO DE INUNDACION POR DRENAJE"): ("fluvial", "NOM; capa nacional MINVU: INUNDACION"),
    ("PRC_Cobquecura", "ZRA", "ZRA ZONA DE CULTIVOS DE VEGA CON RIESGO DE ANEGAMIENTO"): ("anegamiento", "NOM"),
    # Junto al mar, en desembocaduras. La fuente no dice si es río o mar; el MINVU usa
    # INUNDACION LITORAL para el mar y a éstas les puso INUNDACION.
    ("PRC_Cobquecura", "ZRI", "ZRI ZONA DE RESTRICCION POR INUNDACION"): ("fluvial", "NOM; capa nacional MINVU: INUNDACION"),
    ("PRC_Coelemu", "S8", "S8 ZONA INUNDABLE POR CRECIDAS DE RIOS Y ESTEROS, Y ZONA DE MITIGACION DE RUIDOS"): ("fluvial", "NOM"),
    # Junta dos amenazas; el agua que nombra es anegamiento.
    ("PRC_Coelemu", "S19", "S19 ZONA DE RESTRICCION POR RIESGO DE ANEGAMIENTO Y REMOCION EN MASA"): ("anegamiento", "NOM"),
    ("PRC_Pemuco_Area_de_riesgo", "", "AREA DE RIESGO DE INUNDACION"): ("fluvial", "NOM"),
    # El nombre no dice nada («Zona ZR-1»): el tipo es el de la capa nacional.
    ("PRC_Yungay", "ZR-1", "ZONA ZR-1"): ("fluvial", "capa nacional MINVU: INUNDACION"),
    ("PRC_Yungay", "ZR-2", "ZONA ZR-2"): ("fluvial", "capa nacional MINVU: INUNDACION"),
}

# «Protección de drenajes» es zonificación para cuidar el cauce, no un área de riesgo
# por inundación: mismo criterio que en La Araucanía con las franjas de protección. La
# capa nacional del MINVU tampoco las clasifica como inundación.
EXCLUIDAS_GEOIDE: set[tuple[str, str, str]] = {
    ("PRC_Cobquecura", "ZRP", "ZRP ZONA DE RESTRICCION POR PENDIENTES Y QUEBRADAS"),
    ("PRC_El_Carmen", "ZPD", "ZPD ZONA DE PROTECCION DRENAJE"),
    ("PRC_Ninhue", "ZP", "ZP ZONA DE PROTECCION DE DRENAJE"),
    ("PRC_Niquen", "ZPD", "ZPD ZONA DE PROTECCION DE DRENAJES"),
    ("PRC_Pemuco", "ZD", "ZD ZONA DE DRENAJE"),
    ("PRC_Portezuelo_Area_de_riesgo", "ZP", "ZP ZONA DE PROTECCION DE DRENAJES"),
    ("PRC_Portezuelo", "ZP", "ZP ZONA DE PROTECCION DE DRENAJES"),
    ("PRC_Quillon", "ZPD", "ZPD ZONA DE PROTECCION DE DRENAJE"),
    ("PRC_Quirihue", "ZP", "ZP ZONA DE PROTECCION DE DRENAJE"),
    ("PRC_Ranquil", "ZP", "ZONA DE PROTECCION DE DRENAJES"),
    ("PRC_San_Carlos", "ZPD", "ZPD ZONA DE PROTECCION DE DRENAJES"),
}
PALABRAS_EXTRA = ("DRENAJE",)

# GeoIDE trae las mismas 59 áreas de Chillán (55 y 4) con el campo ZONA vacío.
ZONAS_SUPERADAS: dict[tuple[str, str], str] = {
    ("CHILLAN", "ZONARIESGOANEGAMIENTO"): "misma área en GeoIDE, sin código de zona",
    ("CHILLAN", "ZONARIESGOINUNDACION"): "misma área en GeoIDE, sin código de zona",
}
