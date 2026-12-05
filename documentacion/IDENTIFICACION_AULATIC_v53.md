# Talleres v5.3: identificación AulaTIC

## Instalación y funcionamiento
1. Actualizar el corrector local a la compilación Windows de la ejecución 47578323864 (24 pruebas superadas y una omitida).
2. Importar el censo CSV de matriculados, conservando las asignaciones anteriores.
3. En una copia de curso de prueba de AulaTIC, incorporar los seis ZIP v5.3 como SCORM 1.2 y comprobar que la API expone cmi.core.student_id y student_name. Web Crypto SHA-256 requiere un contexto seguro.
4. El alumno no necesita introducir P01–P60 cuando la identidad automática está disponible. Si trabaja fuera de AulaTIC, se conserva el código manual.
5. Descargar los archivos de la tarea oficial. Usar Importar ZIP / carpeta para la primera vinculación. La vista previa muestra código, nombre del censo, ruta de origen y tipo de vinculación. Confirmar con el registro oficial. Los nombres seudonimizados y datos identificativos siguen siendo privados; no publicar entregas.
6. Las siguientes unidades de la misma cuenta mantienen el código vinculado. El corrector no envía el identificador ni el nombre del censo a la API; revisar igualmente las evidencias y anexos.

## Límites
El ID SCORM no es autenticación independiente y el JSON puede modificarse. Se propone la primera vinculación únicamente cuando el nombre coincide de forma inequívoca con el censo (incluido el formato Apellidos, Nombre). Los conflictos, homónimos y nombres ausentes se bloquean; no se adivina la correspondencia. El formato real de exportación del censo y la identidad de AulaTIC están pendientes de piloto. Las entregas finales previas conservan su código manual para no invalidar la huella y la retroalimentación anterior. La nueva edición requiere el corrector actualizado.

## Reproducción
Descomprimir los seis ZIP v5.2 en una carpeta con subcarpetas UD01 a UD06. Ejecutar:
python desarrollo/build_scorm_identity.py CARPETA_V52 CARPETA_SALIDA_NUEVA

Los materiales y cuestionarios no cambian. Los seis ZIP v5.3 se han generado y comprobado localmente; no están aún transferidos como binarios al repositorio.

## Validación
Chromium, página aislada, API SCORM simulada y función SHA-256 simulada mediante hashlib cuando no estaba disponible Web Crypto: 6/6 identificación automática, mismo identificador, campo no editable, rechazo de identidad ajena, selector curricular y código manual. Cero errores de página. Se comprobaron seis reconstrucciones HTML idénticas. Windows CI: 25 pruebas, 24 superadas y 1 omitida; las cuatro pruebas de identidad superadas. Piloto real de AulaTIC y apertura del ejecutable en un Windows de usuario aún pendientes.
