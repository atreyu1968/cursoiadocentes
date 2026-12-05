# Estado de desarrollo · 5 de diciembre de 2026

## Compilación Windows comprobada

La ejecución [47573411198](https://github.com/atreyu1968/cursoiadocentes/actions/runs/47573411198), del commit 4c047a09c6ad8e12acf7a7b20a38f5ed22135f94, terminó correctamente. Se verificaron los registros: 18 pruebas, una omitida, DPAPI real superada, compilación de IAADG_Local.exe y extract_worker.exe, prueba de extracción y publicación del artefacto IAADG_Local_Windows (41.845.885 bytes). Esto no sustituye la apertura y prueba manual de la interfaz gráfica en Windows ni la validación en AulaTIC.

## Materiales y distribución

Se han recuperado los seis talleres v5.1 originales y los seis cuestionarios de 90 preguntas. Se comprobó la integridad ZIP, los manifiestos y las huellas SHA-256 de los seis manuales de referencia de los cuestionarios; las treinta infografías tienen 1929 × 1080 píxeles. La edición original contiene datos identificativos de autoría/ponencia en documentos y páginas del visor, por lo que se conserva en privado hasta preparar una copia de publicación revisada. No subir sin revisión de privacidad y derechos de difusión. No publicar censos, datos de participantes, entregas, claves, calificaciones ni bases de datos. No publicar el banco docente de respuestas separado en un repositorio público.

## Configuración curricular

Se recuperó el catálogo de referencia de 31/10/2026: cuatro ciclos, 58 módulos/ámbitos y 2.428 criterios. Existe una incidencia de codificación señalada en el catálogo, que exige contraste docente. El candidato v5.2 integra la selección en los seis talleres y conserva el esquema JSON IAADG-Rn-1. No se considera una versión definitiva: deben probarse la interacción, persistencia, transferencia entre unidades y la recepción de entregas en AulaTIC.

## Cuestionarios

Seis bancos de 90 preguntas, 30 por intento, 4 opciones, un intento inicial y hasta tres repeticiones. Umbral superior al 70 %: 22/30. Se conserva la mejor nota. Cada pregunta tiene referencia a la página del manual. La comprobación de la API SCORM simulada no acredita por sí sola el registro real de la nota en AulaTIC.

## Pendientes de aceptación

1. Revisar privacidad de todos los formatos, incluidos recursos visuales y metadatos; confirmar calendario definitivo y derechos de publicación.
2. Transferir los archivos binarios revisados y comprobar sus huellas desde GitHub.
3. Probar los seis selectores curriculares y los doce SCORM en AulaTIC con usuarios ficticios; comprobar reanudación, notas y descargas.
4. Abrir la distribución portable en Windows 10 y 11 y completar el circuito de importación, evaluación, retroalimentación y copia de seguridad.
5. Validar manuales generales y emitir versión definitiva únicamente tras superar las pruebas.

El corrector se ejecuta en Windows local, sin alojamiento ni servidores propios. La consulta opcional de IA mediante API externa es una operación separada, desactivable, que requiere autorización; no se necesita para las tareas de gestión, revisión manual ni cuestionarios.
