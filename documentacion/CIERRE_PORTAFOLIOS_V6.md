# Curso IA ADG · edición v6 portafolio operativo (candidata)

La formación se reorienta al producto obligatorio: un portafolio de actividades utilizable por el alumnado de FP y su corrector automático independiente. Se mantienen 30 horas, seis unidades, 12 h síncronas y 18 h de práctica, 60 proyectos individuales y evaluación formativa de los talleres. El calendario y las condiciones oficiales de certificación quedan pendientes de confirmación.

| UD | Entregable |
|---|---|
| 1 | Asistente y tres prompts probados de generación, contraste y mejora |
| 2 | Matriz RA/CE, cantidad, tipos y ponderaciones |
| 3 | Banco JSON estructurado y revisado |
| 4 | Portafolio HTML operativo y entrega de prueba |
| 5 | Corrector HTML, dos entregas de prueba y CSV |
| 6 | ZIP del proyecto completo con guía y pruebas |

El corrector del curso utiliza el contrato IAADG-Rn-2 para los retos nuevos, conservando IAADG-Rn-1 para los anteriores. El ZIP de producto se inspecciona estáticamente, sin ejecutar archivos. Se impide la validación si faltan componentes obligatorios o se detectan incidencias estáticas. El evaluador incorpora criterios específicos de la nueva edición. La revisión docente de operatividad sigue siendo necesaria. El motor objetivo del alumnado es determinista, sin API. La IA del ponente es opcional, exclusivamente mediante API externa.

## Distribución generada fuera del repositorio

- Curso_IA_ADG_Portafolios_v6_Completo.zip: 54.591.381 bytes; 98 archivos; SHA-256 d767237075b562df321f8ec0e7a08bee317b06d1d52855bea0eff8a6e0c9647c.
- IA_ADG_12_SCORM_Portafolios_v6.zip: 8.493.605 bytes; SHA-256 613e5986cf9bd1647db7f142d19efc9e94da4ca6dd5cddc631a024b2c9fb79e4.
- Generador HTML sin código con validación JSON, cobertura y pesos, exportación de ambos HTML, SCORM 1.2 de piloto y empaquetado de productos R3–R6.
- Seis manuales actualizados de ocho páginas, 30 infografías de 1929 × 1080 y programación/guía de implantación. Seis bancos evaluables nuevos, cada uno de 30 decisiones con tres variantes (90 preguntas), trazados a páginas y SHA-256 del manual.
- Ejemplo TDC de 42 actividades, siete criterios, dos entregas ficticias (la correcta es una fixture derivada de las últimas respuestas correctas), CSV y producto R6 de ocho archivos.
- Corrector portable Windows: [compilación 47584345453](https://github.com/atreyu1968/cursoiadocentes/actions/runs/47584345453), 34 pruebas, 33 superadas y una omitida, sin fallos. ZIP recuperado de 41.924.896 bytes; SHA-256 42c59578b06eb663964bbbab37b7159586dacee1541322ba5046346f2166fa9b.

## Pruebas y publicación

Chromium aislado: seis talleres finalizados con estado técnico precargado, selector curricular y exportación JSON; seis cuestionarios con 24 intentos y 720 respuestas; generador probado con TDC y un banco técnico de dos RA (no se afirma su validez curricular); importación de entregas y recálculo; CSV; SCORM generado con API simulada; empaquetador probado con ocho componentes. La compatibilidad real con AulaTIC, la apertura del ejecutable en Windows de usuario, la validez pedagógica de preguntas/currículo y la revisión de derechos quedan pendientes de piloto. No hay prueba real de API externa.

El código del corrector está publicado en main; los materiales y paquetes binarios requieren ejecutar el script PUBLICAR_GITHUB.bat desde Git autenticado, tras revisión de derechos. No publicar los cuestionarios evaluables, bancos reservados, entregas reales, calificaciones ni claves. El HTML de entrenamiento contiene soluciones y no es una prueba segura. No confundir huella de compatibilidad con autenticación. No se garantiza la corrección de respuestas abiertas ni la observación de desempeño físico mediante campos objetivos.

Esta edición sustituye como propuesta de impartición a v5.3; no mezclar los talleres y cuestionarios de las dos ediciones. No se declara definitiva antes de la aceptación.
