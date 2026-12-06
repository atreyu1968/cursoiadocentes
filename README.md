# IA aplicada a la docencia de Administración y Gestión

Curso de formación permanente del profesorado de Formación Profesional en Canarias: 30 horas, seis unidades, 12 horas de videoconferencia y 18 de trabajo autónomo. Los 60 participantes desarrollan seis retos estrictamente individuales sobre su propia programación y unidad de trabajo.

## Edición v6.1 · Ampliación práctica (candidata)

[Editor visual, plantillas profesionales, variantes individuales y pruebas](documentacion/AMPLIACION_PORTAFOLIOS_V61.md). Se mantiene la pareja estándar y la evaluación de v6. El [generador visual HTML](curso-portafolios-v6-1/generador/Generador_Portafolios_IAADG.html) y su [guía](curso-portafolios-v6-1/generador/Guia_v6_1.html) están publicados y sus blobs Git coinciden con los originales. Los otros 59 archivos públicos (fuentes auxiliares, PDF, PNG y talleres ZIP) están preparados para completar la publicación autenticada; consulta [el procedimiento de publicación](documentacion/PUBLICACION_V61.md). Los cuestionarios evaluables y bancos reservados permanecen fuera del repositorio. Piloto real de AulaTIC pendiente.

## Edición v6 · Portafolio operativo (candidata)

**La edición v6 sustituye la propuesta de impartición v5.3.** El producto obligatorio es un banco JSON, un portafolio del alumnado operativo y un corrector automático independiente. Véase [informe de reestructuración y validación v6](documentacion/CIERRE_PORTAFOLIOS_V6.md). Código del corrector v6 publicado y [compilación Windows satisfactoria](https://github.com/atreyu1968/cursoiadocentes/actions/runs/47584345453). Los materiales binarios están empaquetados fuera del repositorio y requieren publicación autenticada; piloto AulaTIC y validación pedagógica pendientes. Los apartados históricos siguientes describen las ediciones anteriores.

## Edición candidata de cierre anterior (histórico)

[Informe de cierre técnico, distribución, huellas y pruebas de aceptación](documentacion/CIERRE_TECNICO.md). El corrector completo está compilado: 31 pruebas superadas y una omitida. El conjunto de distribución incluye doce SCORM vigentes candidatos, seis históricos, materiales, manual general y portable Windows; los binarios de materiales aún requieren publicación autenticada. El estado definitivo depende del piloto real y de las condiciones oficiales.

## Estado de publicación

| Componente | Edición | Estado |
|---|---|---|
| [Corrector local](corrector-local/) | v7 | Código completo publicado (18 archivos originales verificados) |
| [Manual del corrector](corrector-local/LEEME.txt) | v7 | Publicado |
| [Pruebas y compilación Windows](.github/workflows/windows.yml) | v7 | [Compilación Windows satisfactoria](https://github.com/atreyu1968/cursoiadocentes/actions/runs/47573411198); piloto gráfico pendiente |
| SCORM 1.2 para AulaTIC | v5.1, optimizados para portátiles de 13 pulgadas | Originales recuperados; paquete de publicación verificado, transferencia binaria pendiente |
| Materiales didácticos | Edición profesional | Pendientes de transferir |
| Programación didáctica individual | 2026/2027 | Pendiente de transferir |

El código fuente del corrector y el generador visual v6.1 con su guía están disponibles en main. La transferencia de los PDF, PNG y SCORM sigue pendiente; los estados históricos anteriores no describen la edición v6.1. Véase [inventario de publicación](documentacion/INVENTARIO_PUBLICACION.md).

## Avance de la edición candidata

- [Estado técnico y pruebas](documentacion/ESTADO_DESARROLLO_2026-12-05.md).
- [Validación interactiva de los seis talleres y 24 intentos de evaluación](documentacion/VALIDACION_INTERACTIVA_RC.md): superadas en entorno aislado con API SCORM simulada; piloto real pendiente.
- [Selector curricular candidato v5.2](desarrollo/curriculum-ui.js): recupera cuatro ciclos y 2.428 criterios; el selector ha superado las pruebas de interacción aislada; falta transferir el catálogo y los paquetes. No sustituir los v5.1 antes de la aceptación.
- Seis cuestionarios recuperados: 90 preguntas por unidad, 30 por intento y hasta tres repeticiones; aprobación estrictamente superior al 70 % (22/30). Pruebas de interacción y puntuación simulada superadas. Pendientes de validación real en AulaTIC.
- Prueba de volumen con datos ficticios: 360 entregas, 360 reimportaciones duplicadas rechazadas, 360 retroalimentaciones, 60 PDF individuales y copia SQLite correctos.

- [Talleres v5.3 e identificación automática de AulaTIC](documentacion/IDENTIFICACION_AULATIC_v53.md): seis paquetes candidatos generados y pruebas simuladas superadas; compilación Windows actualizada. Binarios de los talleres pendientes de transferencia y piloto real.

- **Edición candidata de cierre:** cuadro de mando, importación de cuestionarios con mapeo CSV, expedientes, fechas oficiales, subsanaciones, asistencia, propuesta orientativa y exportación de notas validadas por reto con identificador de plataforma. Presupuesto local de reservas de IA y registro de tokens. Pendientes: prueba del formato real de AulaTIC y aceptación visual Windows; no hay certificación automática ni garantía sobre facturación externa.

## Aplicación local del ponente

Descargar o clonar el repositorio. Abrir `corrector-local/`, instalar Python 3.11 o 3.12 con Tcl/Tk, ejecutar `INSTALAR_WINDOWS.bat` y después `INICIAR_WINDOWS.bat`. No requiere Ubuntu, servidor web, alojamiento ni túneles. La instalación inicial de dependencias necesita Internet. La base de datos queda en `%LOCALAPPDATA%\IAADG_Local\curso.sqlite`.

El alumnado exporta evidencias JSON y entrega los originales en AulaTIC. El ponente descarga las entregas y las importa, revisa las rúbricas y devuelve la retroalimentación individual. AulaTIC sigue siendo el registro oficial. La corrección cualitativa con API es opcional, requiere autorización y confirmación; la calificación definitiva corresponde al ponente.

### Decisión de arquitectura definitiva

El ponente ha descartado expresamente incorporar modelos de IA ejecutados en el propio ordenador. No se desarrollará un motor de inferencia local ni se exigirá GPU, Ollama u otro gestor de modelos. La aplicación, la base de datos, la importación, la revisión de rúbricas y los informes permanecen en Windows local. La IA cualitativa se ofrece exclusivamente mediante una API externa compatible, opcional y configurada por el ponente; requiere conexión a Internet y autorización para enviar el contenido pertinente. Sin API, se mantiene la evaluación manual y la gestión local. No se necesita desplegar ningún servidor propio.

## Compilación Windows

El [workflow de GitHub Actions](.github/workflows/windows.yml) ejecuta las pruebas con datos ficticios y compila el corrector y el extractor documental. Tras una ejecución satisfactoria, descargar el artefacto `IAADG_Local_Windows` desde [Actions](https://github.com/atreyu1968/cursoiadocentes/actions). Conservar toda la carpeta extraída. Alternativamente, ejecutar `CREAR_PORTABLE_WINDOWS.bat` después de preparar las dependencias.

La existencia de un artefacto no acredita por sí sola el funcionamiento completo de su interfaz en Windows. Las pruebas reales en AulaTIC y la validación del ejecutable siguen pendientes hasta que se realicen y documenten.

## Privacidad y derechos

Repositorio público: no publicar censos cumplimentados, trabajos reales, calificaciones, bases SQLite, copias privadas, claves API ni credenciales. La plantilla de censo incluida está vacía. Las reglas de exclusión son una ayuda, no un sustituto de la revisión antes de publicar.

Los materiales y su reutilización quedan sujetos a los derechos y condiciones aplicables a la actividad formativa. No se concede aquí una licencia general de redistribución sin autorización expresa.

## Estado de validación

Corrector v7: 17 pruebas superadas y una omitida en Linux; comprobar los resultados de Windows en Actions. SCORM v5.1 probado con API SCORM simulada en distintos tamaños de ventana. El umbral operativo de 70 puntos no sustituye las condiciones oficiales de certificación. Véase [historial](CHANGELOG.md).
