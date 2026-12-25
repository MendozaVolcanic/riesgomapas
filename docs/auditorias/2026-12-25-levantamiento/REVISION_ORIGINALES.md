# Revisión de las 113 copias de originales

Hecha el 25-dic-2026. **Las 92 aptas se publicaron ese día**, aprobado por
Nicolás el 25-dic-2026: https://github.com/MendozaVolcanic/riesgomapas/releases/tag/originales

## Resultado

| Grupo | Documentos | MB | Qué se propone |
|---|---:|---:|---|
| Aptos | 92 | 675 | Publicados en una release de GitHub, con su huella |
| Retenidos | 21 | 175 | No copiar. El visor sigue enlazando al sitio oficial |

El encargo era mirar las 10 copias con páginas escaneadas (son 9 archivos; el de la DGA de 1986 aparece en
dos comunas). **Ahí no estaba el problema.** De sus 43 páginas sin texto, ninguna trae datos de vecinos: sólo hay
firmas y nombres de autoridades en el decreto de Perquenco. El problema estaba en documentos que el filtro daba
por limpios: las listas de asistencia de los informes ambientales van como **imagen** dentro de páginas que sí
tienen texto (el encabezado), y el filtro sólo lee texto.

## Cómo se revisó

1. Texto de los 111 PDF completos: RUT con y sin puntos, correos de cualquier dominio, celulares y «lista de
   asistencia». Los RUT sin puntos que aparecieron son códigos de estaciones de la DGA y de sondajes, no personas.
2. Miniaturas de las 730 páginas con imagen sobre 30 % de la hoja y menos de 700 letras.
3. Miniaturas de otras 187 páginas que nombran asistentes, firmas o teléfonos.
4. Lectura a tamaño legible de una muestra de lo sospechoso, para confirmar qué dato es.

**Cómo sabría que me equivoco.** No se miró página por página: son más de 8.000. Se puede escapar una imagen
chica con datos en una página con mucho texto y sin ninguna de esas palabras. Tampoco se revisaron las láminas de
plano a tamaño completo: llevan nombre y firma de profesionales y autoridades, como todo plano oficial. Hay fotos
de talleres con gente en baja resolución (presentaciones de Curarrehue, informes de Purén y Lumaco) que se dejaron
como aptas: si prefieres no copiarlas, se pasan a la otra lista.

## Qué lo hace cumplir

`config/originales_revision.yaml` guarda las dos listas. `scripts/26_fuentes_y_originales.py --preparar` sólo copia
un archivo apto cuya huella sea la revisada: uno nuevo, o una versión distinta, queda fuera hasta que alguien lo mire.

Para preparar la carpeta (no publica nada):

```powershell
python scripts/26_fuentes_y_originales.py --preparar C:\ruta\de\la\carpeta
```

## Lo que se decidió, y lo que falta

1. Se publican los 92 aptos. Son documentos que organismos públicos ya publicaron, y varios
   enlaces oficiales se caen.
2. ¿Qué se hace con los 21 retenidos? Recomendación: dejarlos sólo con enlace. La alternativa es una copia sin
   esas páginas, pero deja de ser el original y su huella ya no lo demuestra.

## Retenidos (21)

No se anotan las páginas: el repositorio es público.

| Comuna | Documento | MB | Por qué |
|---|---|---:|---|
| Galvarino | [02_1er_IA_PRC_Galvarino.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_1er_IA_PRC_Galvarino.pdf.pdf) | 5.7 | lista de asistencia con teléfonos, correos o firmas |
| Galvarino | [02_2do_IA_PRC_Galvarino.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_2do_IA_PRC_Galvarino.pdf.pdf) | 8.2 | lista de asistencia con teléfonos, correos o firmas |
| Galvarino | [02_3er_IA_PRC_Galvarino.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_3er_IA_PRC_Galvarino.pdf.pdf) | 3.9 | lista de asistencia con teléfonos, correos o firmas |
| Galvarino | [02_4to_IA_PRC_Galvarino.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_4to_IA_PRC_Galvarino.pdf.pdf) | 4.0 | lista de asistencia con teléfonos, correos o firmas |
| Gorbea | [02_1er_IA_PRC_Gorbea.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_1er_IA_PRC_Gorbea.pdf.pdf) | 2.7 | lista de asistencia con teléfonos, correos o firmas |
| Lonquimay | [02_IA-Incompleto_PRC_Lonquimay_2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_IA-Incompleto_PRC_Lonquimay_2.pdf.pdf) | 9.5 | registro de consulta con nombres, RUT y firmas |
| Lonquimay | [04_Anteproyecto-Completo_PRC_Lonquimay.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Completo_PRC_Lonquimay.pdf.pdf) | 15.8 | formulario con domicilio y teléfono de una persona |
| Lonquimay | [04_Anteproyecto_PRC_Lonquimay_2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Lonquimay_2.pdf.pdf) | 20.4 | formulario con domicilio y teléfono de una persona |
| Nueva Imperial | [02_2do_IA_PRC_Nueva_Imperial.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_2do_IA_PRC_Nueva_Imperial.pdf.pdf) | 5.7 | lista de asistencia con nombres y firmas |
| Nueva Imperial | [02_3er_IA_PRC_Nueva_Imperial.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_3er_IA_PRC_Nueva_Imperial.pdf.pdf) | 2.6 | lista de asistencia con nombres y firmas |
| Perquenco | [perquenco_plan-emergencia_2025.pdf](https://www.perquenco.cl/files/2026/plan%20de%20emergencia/Plan%20de%20emergencia%20comunal.pdf) | 2.6 | directorio con celulares |
| Teodoro Schmidt | [02_IA-Completo_PRC_Teodoro_Schmidt.pdf](https://eae.mma.gob.cl/storage/documents/02_IA-Completo_PRC_Teodoro_Schmidt.pdf) | 8.4 | lista de asistencia con teléfonos, correos o firmas |
| Teodoro Schmidt | [02_IA-Incompleto_PRC_Teodoro_Schimdt.pdf](https://eae.mma.gob.cl/storage/documents/02_IA-Incompleto_PRC_Teodoro_Schimdt.pdf) | 7.5 | lista de asistencia con teléfonos, correos o firmas |
| Toltén | [02_1er_IA_PRC_Tolten.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_1er_IA_PRC_Tolten.pdf.pdf) | 13.7 | lista de asistencia con teléfonos, correos o firmas |
| Toltén | [tolten_memoria-prc_2024.pdf](https://drive.google.com/file/d/1_x_uWUVzpreJsl1lYlJr9lTSq6cLqX_S/view) | 29.8 | listas de asistencia con RUT y cartas de vecinos |
| Traiguén | [02_IA-Completo_Actualizacion_PRC_Traiguén.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_IA-Completo_Actualizacion_PRC_Traiguén.pdf.pdf) | 10.4 | lista de asistencia con teléfonos, correos o firmas |
| Traiguén | [02_IA-Incompleto_Actualizacion_PRC_Traiguén.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_IA-Incompleto_Actualizacion_PRC_Traiguén.pdf.pdf) | 10.0 | lista de asistencia con teléfonos, correos o firmas |
| Vilcún | [02_IA_PRC_Vilcún.pdf](https://eae.mma.gob.cl/storage/documents/02_IA_PRC_Vilcún.pdf) | 6.0 | lista de asistencia y cartas de vecinos |
| Villarrica | [02_1er_IA_PRI_Villarrica-Pucon.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_1er_IA_PRI_Villarrica-Pucon.pdf.pdf) | 1.3 | lista de asistencia con teléfonos, correos o firmas |
| Villarrica | [02_2do_IA_PRI_Villarrica-Pucon.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_2do_IA_PRI_Villarrica-Pucon.pdf.pdf) | 2.6 | lista de asistencia con teléfonos, correos o firmas |
| Villarrica | [02_3er_IA_PRI_Villarrica-Pucon.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_3er_IA_PRI_Villarrica-Pucon.pdf.pdf) | 4.0 | lista de asistencia con teléfonos, correos o firmas |

## Aptos (92)

| Comuna | Documento | MB |
|---|---|---:|
| Angol | [02_3er_IA_PRC_Angol.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_3er_IA_PRC_Angol.pdf.pdf) | 1.0 |
| Angol | [02_4to_IA_PRC_Angol.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_4to_IA_PRC_Angol.pdf.pdf) | 1.0 |
| Angol | [02_5to_IA_PRC_Angol.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_5to_IA_PRC_Angol.pdf.pdf) | 0.9 |
| Angol | [04_Anteproyecto_PRC_Angol_2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Angol_2.pdf.pdf) | 5.1 |
| Angol | [04_Anteproyecto_PRC_Angol_5.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Angol_5.pdf.pdf) | 4.9 |
| Angol | [Estudio_Riesgo.pdf](https://angol.cl/images/planregulador/Estudio_Riesgo.pdf) | 4.2 |
| Angol | [Informe_Ambiental.pdf](https://angol.cl/images/planregulador/Informe_Ambiental.pdf) | 2.0 |
| Carahue | [carahue_trovolhue-ordenanza-prc.pdf](https://drive.google.com/file/d/1SuF8EFwOrdyCb63LqtHSnF0fKYaQmAyQ/view) | 1.9 |
| Carahue | [carahue_trovolhue-plano-pr2.jpg](https://drive.google.com/file/d/1N0RsRSKfKj30niwzgvmqBMYMMIOHvJe8/view) | 0.8 |
| Collipulli | [04_Anteproyecto-Completo-Planos_PRC_Collipulli.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Completo-Planos_PRC_Collipulli.pdf.pdf) | 9.5 |
| Collipulli | [04_Anteproyecto-Completo_PRC_Collipulli.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Completo_PRC_Collipulli.pdf.pdf) | 5.5 |
| Collipulli | [04_Anteproyecto-Incompleto_PRC_Collipulli.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Incompleto_PRC_Collipulli.pdf.pdf) | 4.9 |
| Cunco | [02_4to_IA_PRC_Cunco.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_4to_IA_PRC_Cunco.pdf.pdf) | 11.2 |
| Cunco | [04_Anteproyecto_PRC_Cunco_5.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Cunco_5.pdf.pdf) | 8.5 |
| Cunco | [cunco_rio-trafampulli-dga_2022.pdf](https://snia.mop.gob.cl/PIA/server/api/core/bitstreams/c263a776-87f6-4ee3-b8c8-df2fb3924de1/content) | 11.2 |
| Curarrehue | [3_PPT_IO_PRC_CATRIPULLI_04_08_21.pdf](https://curarrehue.cl/on/wp-content/uploads/2021/10/3_PPT_IO_PRC_CATRIPULLI_04_08_21.pdf) | 2.4 |
| Curarrehue | [4_PPT_IO_PRC_REIGOLIL_05_08_21.pdf](https://curarrehue.cl/on/wp-content/uploads/2021/10/4_PPT_IO_PRC_REIGOLIL_05_08_21.pdf) | 2.4 |
| Curarrehue | [5_Resumen_IO_PRC-Curarrehue_final.pdf](https://curarrehue.cl/on/wp-content/uploads/2022/03/5_Resumen_IO_PRC-Curarrehue_final.pdf) | 5.6 |
| Curarrehue | [Resumen_IO_PRC-Curarrehue_Nov_2021_compressed-1.pdf](https://curarrehue.cl/on/wp-content/uploads/2021/11/Resumen_IO_PRC-Curarrehue_Nov_2021_compressed-1.pdf) | 2.4 |
| Curarrehue | [curarrehue_conexion-vial-trancura_2013.pdf](https://repositoriodirplan.mop.gob.cl/biblioteca/server/api/core/bitstreams/4f26da8d-c2ca-4607-9a11-acd6d690c5aa/content) | 15.4 |
| Curarrehue | [curarrehue_estudio-riesgos-prc_2022.pdf](https://curarrehue.cl/on/wp-content/uploads/2026/10/Estudio-de-Riesgos-PRC_Curarrehue.pdf) | 12.6 |
| Freire | [02_2do_IA_PRC_Freire.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_2do_IA_PRC_Freire.pdf.pdf) | 2.8 |
| Freire | [02_3er_IA_PRC_Freire.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_3er_IA_PRC_Freire.pdf.pdf) | 2.0 |
| Galvarino | [04_Anteproyecto-Planos_PRC_Galvarino_2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Galvarino_2.pdf.pdf) | 1.9 |
| Galvarino | [04_Anteproyecto-Planos_PRC_Galvarino_3.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Galvarino_3.pdf.pdf) | 1.9 |
| Galvarino | [04_Anteproyecto-Planos_PRC_Galvarino_4.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Galvarino_4.pdf.pdf) | 1.9 |
| Gorbea | [04_Anteproyecto_PRC_Gorbea_1.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Gorbea_1.pdf.pdf) | 3.9 |
| Gorbea | [04_Anteproyecto_PRC_Gorbea_2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Gorbea_2.pdf.pdf) | 3.7 |
| Loncoche | [loncoche_ordenanza-prc_1991.pdf](https://drive.google.com/file/d/1Ak93HU0hh1zYd9SNMylz_-zdV81dNwpY/view) | 0.8 |
| Loncoche | [loncoche_plano-pr08.jpg](https://drive.google.com/file/d/1ZNuNRR_M9fmCns5FUY2rt3QNXacSIPdc/view) | 1.0 |
| Lonquimay | [04_Anteproyecto_PRC_Lonquimay_1.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Lonquimay_1.pdf.pdf) | 4.5 |
| Lumaco | [02_1er_IA_PRC_Lumaco.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_1er_IA_PRC_Lumaco.pdf.pdf) | 4.0 |
| Lumaco | [02_2do_IA_PRC_Lumaco.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_2do_IA_PRC_Lumaco.pdf.pdf) | 4.0 |
| Nueva Imperial | [02_1er_IA_PRC_Nueva_Imperial.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_1er_IA_PRC_Nueva_Imperial.pdf.pdf) | 19.8 |
| Nueva Imperial | [dga_alerta-crecidas-etapa1_1986.pdf](https://snia.mop.gob.cl/PIA/server/api/core/bitstreams/c58f3840-d90a-40c5-907a-3415e0401cbe/content) | 32.1 |
| Nueva Imperial | [nueva-imperial_estudio-riesgos.pdf](https://drive.google.com/file/d/1RlR7R6dLyBtcpytH259l6UlSZAwahLVT/view) | 2.5 |
| Nueva Imperial | [nueva-imperial_plano-prc.pdf](https://drive.google.com/file/d/1vWWH9Zu5tD_TGI9Qv8sarxu_rLc2OuZ9/view) | 2.5 |
| Padre Las Casas | [padre-las-casas_informe-fundado-prc_2026.pdf](http://www.padrelascasas.cl/planregulador/2026/20260707%20%20PLC%20SEREMI%20MINVU%20Informe%20Fundado%20para%20ser%20evaluado.pdf) | 3.9 |
| Perquenco | [perquenco_paccc.pdf](https://www.perquenco.cl/files/2025/Transparencia/medio%20ambiente/Decreto%20Aprueba%20Plan%20de%20Accion%20Comunal%20Cambio%20Climatico%20PERQUENCO.pdf) | 6.1 |
| Pitrufquén | [02_IA-Incompleto_PRC Pitrufquén.pdf](https://eae.mma.gob.cl/storage/documents/02_IA-Incompleto_PRC Pitrufquén.pdf) | 5.2 |
| Pitrufquén | [04_Anteproyecto-Memoria_PRC_Pitrufquén.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Memoria_PRC_Pitrufquén.pdf) | 6.0 |
| Pitrufquén | [04_Anteproyecto-Planos_PRC_Pitrufquén.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Pitrufquén.pdf) | 7.9 |
| Pitrufquén | [04_Anteproyecto-Planos_PRC_Pitrufquén_2.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Pitrufquén_2.pdf) | 7.9 |
| Pucón | [02_2do_IA_PRC_Pucon.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_2do_IA_PRC_Pucon.pdf.pdf) | 6.1 |
| Pucón | [04_Anteproyecto-Memoria_PRC_Pucón_v3.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Memoria_PRC_Pucón_v3.pdf.pdf) | 1.4 |
| Pucón | [04_Anteproyecto-Memoria_PRC_Pucón_v4.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Memoria_PRC_Pucón_v4.pdf.pdf) | 7.1 |
| Pucón | [04_Anteproyecto-Planos_PRC_Pucón_v3.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Pucón_v3.pdf.pdf) | 7.6 |
| Pucón | [04_Anteproyecto-Planos_PRC_Pucón_v4.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Pucón_v4.pdf.pdf) | 7.7 |
| Pucón | [04_Anteproyecto_PRC_Pucon-2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Pucon-2.pdf.pdf) | 18.1 |
| Pucón | [04_Anteproyecto_PRC_Pucon.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Pucon.pdf.pdf) | 16.5 |
| Pucón | [estudio_fundado_riesgos.pdf](https://www.sustentapucon.cl/wp-content/uploads/2022/02/Estudio_Fundado_Riesgos_Proteccion_Ambiental-3.pdf) | 2.9 |
| Purén | [02_2do_IA_PRC_Puren.pdf.pdf](https://eae.mma.gob.cl/storage/documents/02_2do_IA_PRC_Puren.pdf.pdf) | 3.2 |
| Purén | [04_Anteproyecto-Estrudio-Riesgos_PRC_Purén_VF.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Estrudio-Riesgos_PRC_Purén_VF.pdf.pdf) | 3.7 |
| Purén | [04_Anteproyecto-Memoria_PRC_Purén_VF.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Memoria_PRC_Purén_VF.pdf.pdf) | 7.6 |
| Purén | [04_Anteproyecto-Planos_PRC_Purén_VF.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Purén_VF.pdf.pdf) | 2.3 |
| Purén | [ESTUDIO-DE-RIESGOS_-PUREN_2024.pdf](https://munipuren.cl/wp-content/uploads/2024/04/ESTUDIO-DE-RIESGOS_-PUREN_2024.pdf) | 3.9 |
| Purén | [ESTUDIO-DE-RIESGOS_-PUREN_OCTUBRE_2025.pdf](https://munipuren.cl/wp-content/uploads/2025/10/ESTUDIO-DE-RIESGOS_-PUREN_OCTUBRE_2025.pdf) | 3.7 |
| Purén | [MEMORIA-EXPLICATIVA-PUREN_OCTUBRE-2025.pdf]() | 7.6 |
| Purén | [PRC-P-09208-01-Puren-GIS_31_mayo.pdf](https://munipuren.cl/wp-content/uploads/2023/09/PRC-P-09208-01-Puren-GIS_31_mayo.pdf) | 4.0 |
| Purén | [Plano-PRC-Caupolican-2024-1.pdf](https://munipuren.cl/wp-content/uploads/2024/03/Plano-PRC-Caupolican-2024-1.pdf) | 0.8 |
| Purén | [Plano-PRC-Caupolican-2024.pdf](https://munipuren.cl/wp-content/uploads/2024/03/Plano-PRC-Caupolican-2024.pdf) | 0.8 |
| Purén | [Plano-PRC-Ciudad-de-Puren_octubre_-2025.pdf](https://munipuren.cl/wp-content/uploads/2025/10/Plano-PRC-Ciudad-de-Puren_octubre_-2025.pdf) | 1.5 |
| Purén | [Plano-PRC-Localidad-Caupolican_octubre_-2025.pdf](https://munipuren.cl/wp-content/uploads/2025/10/Plano-PRC-Localidad-Caupolican_octubre_-2025.pdf) | 0.8 |
| Purén | [Plano-PRC-Puren-2024-1.pdf](https://munipuren.cl/wp-content/uploads/2024/03/Plano-PRC-Puren-2024-1.pdf) | 1.5 |
| Purén | [Plano-PRC-Puren-2024.pdf](https://munipuren.cl/wp-content/uploads/2024/03/Plano-PRC-Puren-2024.pdf) | 1.5 |
| Saavedra | [04_Anteproyecto_PRC_Saavedra_1.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Saavedra_1.pdf.pdf) | 15.2 |
| Saavedra | [ANEXO-INUNDACIONES-2.0.pdf](https://munisaavedra.cl/wp-content/uploads/2024/07/ANEXO-INUNDACIONES-2.0.pdf) | 0.7 |
| Saavedra | [Plan-de-Emergencia-por-variable-de-riesgo-evento-meteorologico.pdf](https://munisaavedra.cl/wp-content/uploads/2019/06/Plan-de-Emergencia-por-variable-de-riesgo-evento-meteorologico.pdf) | 3.4 |
| Temuco | [Cap9-2-Estudio-Aguas-Lluvias.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/Cap9-2-Estudio-Aguas-Lluvias.pdf) | 2.0 |
| Temuco | [Cap9-5-Estudio-Fundado-Riesgos.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/Cap9-5-Estudio-Fundado-Riesgos.pdf) | 7.5 |
| Temuco | [PRC01.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/PRC01.pdf) | 19.3 |
| Temuco | [PRC02.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/PRC02.pdf) | 44.4 |
| Temuco | [PRC03.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/PRC03.pdf) | 18.9 |
| Temuco | [estudio_aguas_lluvias.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/Cap9-2-Estudio-Aguas-Lluvias.pdf) | 2.0 |
| Temuco | [planregulador_Antecedentes-inicio-EAE.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/planregulador_Antecedentes-inicio-EAE.pdf) | 3.3 |
| Temuco | [prc_estudio_riesgos.pdf](https://www.temuco.cl/wp-content/uploads/2022/04/Cap9-5-Estudio-Fundado-Riesgos.pdf) | 7.5 |
| Teodoro Schmidt | [04_Anteproyecto-Planos_PRC_Teodoro_Schimdt_1.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Teodoro_Schimdt_1.pdf) | 5.3 |
| Teodoro Schmidt | [04_Anteproyecto_PRC_Teodoro_Schimdt_1.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Teodoro_Schimdt_1.pdf) | 28.2 |
| Teodoro Schmidt | [04_Anteproyecto_PRC_Teodoro_Schmidt_2.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Teodoro_Schmidt_2.pdf) | 52.4 |
| Teodoro Schmidt | [04_Anteproyecto_Planos_PRC_Teodoro_Schmidt_v2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_Planos_PRC_Teodoro_Schmidt_v2.pdf.pdf) | 7.1 |
| Teodoro Schmidt | [estudio_riesgos_prc.pdf](https://muniteodoro.cl/portal/wp-content/uploads/2023/05/Estudio-Riesgos-PRCTS-E5.pdf) | 5.2 |
| Teodoro Schmidt | [teodoro-schmidt_plan-emergencia-inundacion_2025.pdf](https://muniteodoro.cl/portal/wp-content/uploads/2026/09/PLAN-COMUNAL-DE-EMERGENCIAS-ANEXOS-INUNDACION-ANEGAMIENTO.pdf) | 13.6 |
| Toltén | [04_Anteproyecto_PRC_Tolten_1.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Tolten_1.pdf.pdf) | 24.9 |
| Toltén | [04_Anteproyecto_PRC_Tolten_2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_PRC_Tolten_2.pdf.pdf) | 7.3 |
| Traiguén | [04_Anteproyecto-Memoria_Actualizacion_PRC_Traiguén.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Memoria_Actualizacion_PRC_Traiguén.pdf.pdf) | 5.8 |
| Traiguén | [04_Anteproyecto-Plano_Actualizacion_PRC_Traiguén.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Plano_Actualizacion_PRC_Traiguén.pdf.pdf) | 11.0 |
| Traiguén | [04_Anteproyecto_Memoria_Explicativa_PRC_Traiguén.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_Memoria_Explicativa_PRC_Traiguén.pdf.pdf) | 5.8 |
| Traiguén | [04_Anteproyecto_Planos_PRC_Traiguén.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto_Planos_PRC_Traiguén.pdf.pdf) | 11.0 |
| Victoria | [victoria_ordenanza-prc_1992.pdf](https://drive.google.com/file/d/1c42xt6QSpYoMBOeYQtubjAEGVXul9j_E/view) | 0.7 |
| Vilcún | [04_Anteproyecto-Planos_PRC_Vilcún.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRC_Vilcún.pdf) | 16.1 |
| Villarrica | [04_Anteproyecto-Planos_PRI_Villarrica-Pucon_2.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRI_Villarrica-Pucon_2.pdf.pdf) | 3.7 |
| Villarrica | [04_Anteproyecto-Planos_PRI_Villarrica-Pucon_3.pdf.pdf](https://eae.mma.gob.cl/storage/documents/04_Anteproyecto-Planos_PRI_Villarrica-Pucon_3.pdf.pdf) | 3.9 |
