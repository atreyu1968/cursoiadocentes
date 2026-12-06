# Publicación de la edición v6.1

## Publicación comprobada

Rama main, commit de publicación [3f9c49591ac7ea2dcd4538b028734d1dd39335d1](https://github.com/atreyu1968/cursoiadocentes/commit/3f9c49591ac7ea2dcd4538b028734d1dd39335d1).

| Archivo | SHA-1 del objeto Git verificado |
|---|---|
| [Generador HTML](../curso-portafolios-v6-1/generador/Generador_Portafolios_IAADG.html) | `6ecac2fc71daabb7c955b941770d79f4346d2939` |
| [Guía HTML](../curso-portafolios-v6-1/generador/Guia_v6_1.html) | `a32c557fee8d2f80f6b85db78ea4653b930f2bc8` |

Las dos huellas coinciden exactamente con los archivos del paquete original. El HTML del generador es autocontenido y se puede descargar desde GitHub y abrir localmente.

## Completar la transferencia

Se ha preparado un ZIP exclusivo de publicación, `IA_ADG_v6_1_Publicacion_GitHub.zip`, de 12.701.853 bytes, SHA-256 `7f1931d4ff9692eb6c6d93a53ad65a346fb8476748e9370c19b12cc76aae35a9`. Contiene 61 archivos públicos y cuatro archivos auxiliares de publicación. Incluye un script Windows actualizado que admite una publicación parcial anterior, verifica todos los originales por SHA-256, conserva archivos ya publicados idénticos, rechaza sobrescrituras diferentes, coteja los blobs del índice y comprueba el commit remoto tras el push. El script debe ejecutarse en un equipo con Git y autenticación autorizada; no se ha ejecutado contra GitHub porque el entorno de creación no resuelve github.com por Git. No se debe ejecutar el script antiguo que exigía que la carpeta no existiera.

1. Descomprimir el ZIP de publicación exclusiva.
2. Ejecutar `PUBLICAR_GITHUB.bat` en Windows con Git instalado y autenticado.
3. Revisar la selección de archivos y escribir PUBLICAR.
4. Comprobar el mensaje PUBLICACION VERIFICADA y el hash del commit.

El destino es `curso-portafolios-v6-1/` en main. El conjunto público consta de 13 PDF, 30 PNG, 6 ZIP de talleres, 7 JS, 2 JSON de entrenamiento, 2 HTML y 1 CSS. No incluye los cuestionarios evaluables, bancos reservados, datos personales, entregas reales, calificaciones ni claves. A fecha de este registro hay dos de los 61 archivos publicados; los demás requieren la transferencia indicada.

El [corrector Windows ya compilado](https://github.com/atreyu1968/cursoiadocentes/actions/runs/47587015059) sigue siendo el de revisión CSV compatible con esta edición. El piloto de AulaTIC y la validación pedagógica continúan pendientes.
