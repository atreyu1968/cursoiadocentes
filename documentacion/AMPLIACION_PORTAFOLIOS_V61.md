# Ampliación práctica v6.1 (candidata)

Se mantiene el itinerario de seis retos, la evaluación IAADG-Rn-2, los seis manuales v6 y sus cuestionarios. No se modifican las condiciones oficiales. Se amplía la herramienta de autoría con cuatro pasos visuales: currículo, casos/documentos, actividades/soluciones y revisión. Es posible editar e importar bancos sin escribir JSON, guardar borradores privados y generar prompts. Cambios del borrador invalidan la aprobación previa; la edición manual de datos requiere recalcular las claves. Se mantiene la pareja estándar HTML para los productos obligatorios de los retos R3–R6, compatible con el inspector y CSV del corrector del curso.

## Plantillas y variantes

Seis familias de plantillas: factura con descuento e IGIC supuesto, tesorería, existencias PMP, conciliación bancaria, nómina simplificada con tipos ficticios y asiento de compra. El docente asigna explícitamente el CE, verifica currículo, reglas, claves y dificultad. Las plantillas no representan tipos fiscales o laborales vigentes. El ejemplo ampliado TDC tiene 18 expedientes en seis grupos de tres alternativas, 162 actividades, conciliación de cantidades/precios/bases y partes de incidencias. Cada variante individual selecciona un caso por grupo (54 actividades). Se exige la misma distribución de criterios y tipos de campo dentro del grupo; se rechazan alternativas idénticas y combinaciones insuficientes. La equivalencia pedagógica requiere verificación humana.

El paquete opcional genera hasta 60 HTML individuales y un corrector conjunto, con código asignado, banco por variante, recálculo objetivo, notas por CE/RA y CSV. Rechaza entregas ajenas al banco y duplicados. Distribuir únicamente los HTML individuales; conservar el corrector y el registro en privado. No usar el CSV de variantes como CSV estándar de los retos del curso. Las soluciones en HTML local no ofrecen seguridad de examen ni acreditan autoría. No utiliza modelos IA locales ni API para corregir actividades objetivas.

## Pruebas ejecutadas

Chromium aislado, almacenamiento simulado y viewport 900 × 520: 60 combinaciones distintas, 54 actividades por variante; dos sesiones completas (108 actividades resueltas desde la interfaz, 100 % y 99,5238095 %), 58 entregas sintéticas adicionales, 60 importadas, 60 filas de resultados. Rechazo de variante incompatible, duplicados, grupos no equivalentes estructuralmente y combinaciones insuficientes; cero errores JS. Se insertaron 18 alternativas de seis plantillas, validación estructural y comprobaciones de relaciones numéricas; el cambio de borrador invalidó la aprobación. Los seis SCORM talleres contienen el nuevo HTML y una guía de uso. Se verificaron los manifiestos y la integridad ZIP; no se ha repetido todo el piloto de los talleres. Cuestionarios evaluables sin cambios. Corrector Windows de revisión CSV, [compilación anterior satisfactoria](https://github.com/atreyu1968/cursoiadocentes/actions/runs/47587015059), 35 pruebas superadas y una omitida. No se afirma una nueva compilación de Windows en esta edición.

## Archivos generados fuera del repositorio

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| Curso_IA_ADG_Portafolios_v6_1_Completo.zip | 54683870 | 588c7f4f5a387f672e8d279cf5aedf96d4fce1eb4d06129e36ea31f57f992f96 |
| IA_ADG_12_SCORM_Portafolios_v6_1.zip | 8552355 | 7545ab03395e9d031faffab316f2bd7255329bc21c0b5cafe4feb95c6a8cb0a6 |
| TDC_Distribucion_60_Portafolios_v6_1.zip | 12878124 | b427c87ae5fc656a6dffa7401096251d9a8e53e30c4f1df1b01a5047c4997b87 |
| Generador_Portafolios_IAADG_v6_1.html | 125039 | f5684dd4e8922b3654073abe3f72bdbeb130821da6e754158aba322511754192 |

106 archivos en la distribución completa. Incluye extensión y plantillas JS, guía, tests y resultados. El script de publicación prepara la carpeta curso-portafolios-v6-1 y exige revisión y Git autenticado. No se han transferido los binarios ni las fuentes de ampliación al repositorio; esta actualización documenta el estado. No publicar los cuestionarios evaluables, bancos reservados, datos personales ni claves. Aceptación real AulaTIC, revisión pedagógica y Windows de usuario aún pendientes.
