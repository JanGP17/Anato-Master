# Anato Master 0.2.0 — pruebas reproducibles

Ejecutar `python -m unittest discover -s tests -v` desde la raíz. Requiere FFmpeg/FFprobe con libx264, Python y dependencias de Studio; la prueba de composición usa una fuente local de prueba, no distribuida. Los archivos temporales son sintéticos y no se comparten con otros clientes.

| Prueba | Alcance |
|---|---|
| `test_pipeline.Pipeline.test_workflow` | Regresión de 0.1: inicialización sin sobrescritura, preflight, catálogo de sonidos, ensamblaje FHD, caché, extracción de muestras, bloqueo de QA incompleta, hash de insumos. La QA conforme de prueba es un fixture artificial, no aprobación clínica. |
| `test_studio.Geometry.test_crossings` | Cruce simultáneo rechazado; rutas que se cruzan en el espacio pero no coinciden temporalmente aceptadas. |
| `test_studio.Studio.test_workflow` | Composición FHD/24 de imagen, lupa, tarjeta, entrada animada y conector; alerta por irregularidad/isla sintética de máscara; caché de composición, invalidación por rótulo modificado y bloqueo de cruces; compresión con audio conservado y SSIM; coincidencia textual y ambigüedad, cues ESTIMADA. |

Límites: pruebas con fondo estático y clips cortos, no un episodio anatómico completo. El soporte de fondo dinámico requiere validación con materiales reales. No valida semánticamente anclas ni recortes ni escucha ni derechos. La alineación importa timestamps externos; no transcribe. El tamaño de compresión es objetivo, no garantía. Ningún control técnico sustituye la inspección anatómica o estética.

## Resultado de la ejecución final

```text
test_workflow (test_pipeline.Pipeline.test_workflow) ... ok
test_crossings (test_studio.Geometry.test_crossings) ... ok
test_workflow (test_studio.Studio.test_workflow) ... ok

----------------------------------------------------------------------
Ran 3 tests in 33.969s

OK
```


## 0.3.0 — resultados locales
- `test_planning_and_stale`: OK; composición de dos rótulos y prueba de preparación de capas; propuestas no alteran manifiesto, rechazo de anclas inválidas, ausencia de evidencia, temporalidad y composición manual; detección de plan modificado.
- `test_route_obstacles_and_crossing`: OK; rutas alternativas y barrera sin salida.
- `test_mask_candidates`: OK; candidatos e islas sin modificar alfa.
- `test_record`: OK; registro idempotente y rechazo de aprobación sin evidencia.
- Regresión `test_pipeline.Pipeline.test_workflow`: OK.
- Regresión `test_studio.Geometry.test_crossings`: OK.
- Regresión `test_studio.Studio.test_workflow`: no concluyó dentro del límite de ejecución; no se contabiliza como aprobada. Ejecutar en CI o entorno con tiempo suficiente.

Pruebas sintéticas; aún no equivalen a validación de un video anatómico real ni de permisos. Los hashes Git de los seis archivos de código/pruebas modificados se compararon con los bytes locales.
