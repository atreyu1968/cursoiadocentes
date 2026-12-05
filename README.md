# IA aplicada a la docencia de Administración y Gestión

Repositorio del curso de formación permanente del profesorado de Formación Profesional en Canarias. El itinerario contempla seis unidades, 30 horas (12 de videoconferencia y 18 de trabajo autónomo), seis retos individuales y hasta 60 participantes.

## Distribución prevista

| Carpeta | Contenido | Edición |
|---|---|---|
| `materiales/` | Manuales, guiones, guías, plantillas, rúbricas, ejemplos, infografías y cuestionarios | Profesional |
| `scorm/UD01/` a `scorm/UD06/` | Paquetes SCORM 1.2 para AulaTIC | v5 local |
| `corrector-local/` | Aplicación de escritorio, código, pruebas y scripts Windows | v6 |
| `documentacion/` | Programación didáctica individual y orientaciones | 2026/2027 |

La publicación inicial establece esta estructura y sus instrucciones. Comprueba los archivos presentes en la rama main antes de descargarlos.

## Utilización

1. Importar cada ZIP SCORM por separado en AulaTIC. No importar el ZIP maestro como una actividad.
2. Los participantes completan las prácticas y entregan sus evidencias JSON y los documentos que correspondan en las tareas privadas de AulaTIC.
3. En Windows, seguir el archivo LEEME.txt del corrector. Ejecutar INSTALAR_WINDOWS.bat una vez e INICIAR_WINDOWS.bat para abrirlo.
4. El ponente importa las entregas, revisa las rúbricas y devuelve la retroalimentación individual por AulaTIC.
5. La compilación Windows puede realizarse con CREAR_PORTABLE_WINDOWS.bat. No se necesita Ubuntu ni alojamiento web.

## Privacidad y evaluación

El repositorio es público. No incorporar censos cumplimentados, trabajos reales, calificaciones, bases SQLite, copias privadas, claves API ni credenciales. La corrección cualitativa mediante API es opcional, requiere autorización y revisión humana; no publica notas definitivas. AulaTIC sigue siendo el registro oficial. La aplicación local puede utilizarse sin API.

## Estado de validación

El código v6 se ha probado con datos ficticios en Linux. Los talleres se han probado con una API SCORM simulada. Quedan pendientes las pruebas de integración real en AulaTIC y la validación del ejecutable en Windows. El umbral operativo de 70 puntos no sustituye las condiciones oficiales de certificación.

Los materiales y su reutilización quedan sujetos a los derechos y condiciones aplicables a la actividad formativa. No se concede aquí una licencia general de redistribución sin autorización expresa.
