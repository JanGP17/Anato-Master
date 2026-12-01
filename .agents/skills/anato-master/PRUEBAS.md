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
- Regresión `test_studio.Studio.test_workflow`: OK en ejecución aislada (16.667 s); ver registro siguiente. La ejecución conjunta superó el límite del entorno al comenzar esta última prueba, después de seis resultados OK. Las siete pruebas han pasado entre ambas ejecuciones, no en una sola ejecución conjunta.

Pruebas sintéticas; aún no equivalen a validación de un video anatómico real ni de permisos. Los hashes Git de los seis archivos de código/pruebas modificados se compararon con los bytes locales.

### Cierre de la prueba audiovisual pendiente

Se ejecutó el código sin modificaciones del commit `e1c9953c0bb9732d2e86a0d541563748638cfaef`; hashes Git de los cuatro scripts y cuatro archivos de pruebas coincidentes con la copia local. Pillow 12.3.0, OpenCV 4.13.0, NumPy 2.3.5, FFmpeg/FFprobe disponibles.

Desde la carpeta de la skill (Bash):

```bash
PYTHONPATH=tests python -m unittest test_studio.Studio.test_workflow -v
```

Salida observada:

```text
test_workflow (test_studio.Studio.test_workflow) ... ok

----------------------------------------------------------------------
Ran 1 test in 16.667s

OK
```

Resultado: composición FHD de 24 fotogramas con imagen animada, lupa, conector y tarjeta; máscara de prueba, caché, ensamblaje, compresión con verificación de audio y SSIM, propuesta de sincronización ambigua, invalidación de caché al cambiar el texto y rechazo de conectores cruzados. La prueba utiliza una figura geométrica sintética, fondo estático y tono de 1 s, no narración humana. No valida un episodio real de tres minutos ni un fondo animado. La corrida conjunta `python -m unittest discover -s tests -v` registró seis OK antes del límite de ejecución; el éxito remoto de CI no está verificado. Para entornos limitados, ejecutar las pruebas por módulos o en un proceso con tiempo suficiente.
