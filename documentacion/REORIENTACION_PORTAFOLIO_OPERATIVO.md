# Reorientación de los seis retos: portafolio operativo y corrector automático

El producto final obligatorio que se debe exigir al docente participante es un portafolio digital de actividades para su alumnado, operativo, con su propio sistema de corrección automática independiente del corrector de participantes del curso. No basta con materiales estáticos o memoria.

| Reto | Entregable | Verificación |
|---|---|---|
| 1 | Asistente IA y prompts para actividades estructuradas | Generar y verificar ejercicios y soluciones |
| 2 | Selección curricular, matriz RA/CE, número de actividades y ponderaciones | Cobertura y entrenamiento de todos los criterios incluidos |
| 3 | Banco JSON de actividades con enunciados, datos, soluciones, pistas y retroalimentación | Validación de estructura, coherencia, cálculos, variedad y soluciones |
| 4 | Portafolio digital del alumnado, HTML autocontenido y opción SCORM | Resolver, comprobar, guardar, recuperar, finalizar, exportar JSON |
| 5 | Corrector independiente del docente | Importación múltiple, recálculo por RA/CE desde las respuestas, rechazo de duplicados/conflictos, informes y CSV |
| 6 | ZIP del proyecto completo y pruebas de aceptación | Circuito real con entregas ficticias correctas e incorrectas, guía, fuentes, banco reservado, limitaciones |

El docente debe poder generar el producto sin saber programar, con una plantilla común y un banco generado mediante IA y validado antes de publicar. La autocorrección objetiva es determinista, sin llamadas API. La evaluación del texto libre requiere rúbrica y revisión humana o API externa autorizada; no confundir con autocorrección objetiva. No instalar motores IA locales ni exponer claves. Una solución HTML sin servidor no ofrece autenticación, ni impide consultar las soluciones incluidas en el archivo; no presentarla como examen seguro.

Se ha generado y probado un ejemplo funcional externo al repositorio para TDC 0443, RA1, seis expedientes, 42 actividades, 156 campos, con identificación por código, guardado/recuperación, primer y último intento, exportación JSON y corrector HTML independiente. Prueba Chromium aislada: 42 actividades realizadas, 97,62% primer intento y 100% último intento; duplicados, archivo incompleto, nota declarada manipulada y exportación CSV comprobados. 60 registros adicionales simulados; cero errores JS. La prueba usa almacenamiento simulado y no acredita integración real con AulaTIC. RA1.e y RA1.g exigen observación complementaria del desempeño real. La fuente editable actual es específica de TDC. No se publica el banco ni el paquete binario en este commit.

Pendiente de implementar: generador generalizable sin código para cualquier módulo; adaptación de los seis talleres v5.3, manuales y rúbricas a estas evidencias obligatorias; validación del piloto en AulaTIC. Esta especificación no implica que se hayan actualizado los SCORM vigentes.
