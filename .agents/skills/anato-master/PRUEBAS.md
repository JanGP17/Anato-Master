# Anato Master — historial de pruebas reproducibles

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

## 0.4.0 — preproducción y regresión

Ejecuciones locales independientes desde el directorio de la skill:

```bash
python -m unittest discover -s tests -p test_preproduce.py -v
python -m unittest discover -s tests -p test_planner.py -v
python -m unittest discover -s tests -p test_quality.py -v
python -m unittest discover -s tests -p test_pipeline.py -v
python -m unittest discover -s tests -p test_studio.py -v
```

| Módulo | Resultado |
|---|---|
| preproduce | 3/3 OK (0.425 s) |
| planner | 2/2 OK |
| quality | 2/2 OK |
| pipeline | 1/1 OK (18.298 s) |
| studio | 2/2 OK (17.654 s) |

Total: 10/10 en ejecuciones por módulos. El primer intento de las nuevas pruebas detectó una colisión de nombre de función y una expectativa de índice de palabra errónea; se corrigieron y se repitió el módulo. Se verificaron por Git los hashes del código y la prueba nuevos contra los bytes locales. Los motores previos se mantienen sin cambios. No es una ejecución única de toda la suite ni confirmación de CI remoto.

Caso real adicional, local y no versionado: se utilizó una copia temporal del guion V01 y su narración de 203.4 segundos de un proyecto cerrado, sin modificarlo. El módulo conservó las 506 palabras y el texto normalizado, cubrió 4882 fotogramas consecutivos en 17 bloques, identificó 19 candidatos léxicos sumados por escena y no inventó cues sin catálogo. No había timestamps de palabras; el método es PROPORCIONAL_ESTIMADO. No es una prueba de sincronía de voz ni de montaje audiovisual de tres minutos. No se publica el material privado.

## 0.5.0 — pruebas multicliente

Desde la raíz de la habilidad, ejecutar por módulos:

```bash
for mod in portfolio preproduce planner quality pipeline studio; do
  python -m unittest discover -s tests -p "test_${mod}.py" -v || exit 1
done
```

| Módulo | Resultado observado |
|---|---|
| portfolio | 3/3 OK (3.785 s) |
| preproduce | 3/3 OK (0.416 s) |
| planner | 2/2 OK (0.162 s) |
| quality | 2/2 OK (0.003 s) |
| pipeline | 1/1 OK (17.361 s) |
| studio | 2/2 OK (16.761 s) |

13/13 acumuladas por módulos, no ejecución única ni CI remoto confirmado. El nuevo módulo utiliza dos clientes ficticios y prueba versionado de perfil, duplicados por cliente, aislamiento de banco, ruta de proyecto inválida, transferencia íntegra y modificada, restauración sin sobrescribir, bloqueo de las cinco CLI y detección de alteraciones posteriores al cierre. La prueba del flujo de cierre simula el retorno de audit y la aprobación para probar la puerta de control, no una aprobación clínica ni un candidato audiovisual real. Las regresiones pipeline/studio sí ejecutan los motores audiovisuales con clips sintéticos. Se compararon los siete hashes Git de scripts y pruebas modificados con los archivos probados. Pendiente: validación de producción real, concurrencia, paquetes grandes y CI remoto.

## 0.6.0 — orquestación y regresión

Ejecuciones locales independientes desde la carpeta de la habilidad:

```bash
for mod in orchestrator orchestrator_plan portfolio preproduce planner quality pipeline studio; do
  python -m unittest discover -s tests -p "test_${mod}.py" -v || exit 1
done
```

| Módulo | Resultado observado |
|---|---|
| orchestrator | 2/2 OK (21.462 s) |
| orchestrator_plan | 1/1 OK (22.255 s) |
| portfolio | 3/3 OK (4.069 s) |
| preproduce | 3/3 OK (0.417 s) |
| planner | 2/2 OK (0.171 s) |
| quality | 2/2 OK (0.004 s) |
| pipeline | 1/1 OK (17.430 s) |
| studio | 2/2 OK (17.422 s) |

Total 16/16 en ejecuciones separadas. El primer intento del módulo orquestador detectó rutas Path no serializables en la huella; se corrigió y se repitieron pruebas. Pruebas nuevas: propuesta sin sobrescribir timeline, reutilización de etapa, bloqueo simultáneo y de proyecto cerrado; render real de 24 frames FHD, reanudación con candidato y QA intactos, auditoría con evidencia artificial de fixture, compresión real a objetivo 0.4 MB, detección de evidencia alterada, bloqueo por insumo cambiado y archivo verificado del candidato; planificación declarativa autorizada, composición con fondo dinámico sintético, render y decodificación de 24 frames, reanudación y bloqueo de QA pendiente. La auditoría conforme del fixture no es aprobación anatómica ni de usuario. No se simuló interrupción por terminación forzada del proceso ni se probó concurrencia con otras CLI o Windows. Los tres archivos nuevos de código y pruebas coinciden por hash Git con los bytes ejecutados. Las CLI anteriores no se modificaron. CI remoto no confirmado; producción real de tres minutos y evaluación del rendimiento a escala pendientes.

## 0.7.0 — sincronización y regresión

Desde la carpeta de la habilidad (Bash):

```bash
for mod in syncav portfolio preproduce planner quality pipeline studio orchestrator orchestrator_plan; do
  python -m unittest discover -s tests -p "test_${mod}.py" -v || exit 1
done
```

| Módulo | Resultado observado |
|---|---|
| syncav | 3/3 OK (8.969 s) |
| portfolio | 3/3 OK (3.727 s) |
| preproduce | 3/3 OK (0.413 s) |
| planner | 2/2 OK (0.165 s) |
| quality | 2/2 OK (0.004 s) |
| pipeline | 1/1 OK (16.657 s) |
| studio | 2/2 OK (16.120 s) |
| orchestrator | 2/2 OK (19.682 s) |
| orchestrator_plan | 1/1 OK (21.322 s, separado) |

19/19 por módulos; la ejecución conjunta de las dos últimas pruebas alcanzó el límite del entorno, por lo que la última se repitió de forma independiente. La primera integración nueva detectó que Studio añadía dependencias al manifiesto de escena y alteraba innecesariamente el hash de la mezcla; se corrigió con huella de ID/inicio/fin y se repitieron las tres pruebas. La prueba nueva verifica una frase repetida, corrección de los cues a frames 6 y 27, persistencia desde frame 6 hasta 48, restablecimiento de método ESTIMADA al ajustar tiempos, rechazo de ocurrencias ambiguas, SFX descartado y objetivo no persistente; protección de candidato; mezcla real de 96000 muestras de tono sintético a 48 kHz, comienzo del efecto en muestra 12000 y comparación PCM fuera del intervalo del efecto; composición/ensamblaje de 48 frames FHD con decodificación completa; bloqueo al cambiar marcas o ganancia del efecto. Las marcas son fixtures, no alineación fonética de habla real. Se verificaron los hashes Git de los cuatro archivos de código/pruebas nuevos o modificados contra los bytes probados localmente. CI remoto no confirmado.


### Revalidación posterior a la interrupción de publicación

Se confirmó que el commit `30904cad967f9bf1914cf828b6e1daf80f5a8e25` está en `main`, con los cuatro hashes de código/pruebas de sincronización idénticos a la copia local ejecutada. La comparación contra v0.6.0 no muestra archivos de código eliminados. `compileall` finalizó sin errores. Se repitieron las 19 pruebas por módulos, sin modificar código:

| Módulo | Resultado |
|---|---|
| syncav | 3/3 OK (8.970 s) |
| portfolio | 3/3 OK (4.097 s) |
| preproduce | 3/3 OK (0.419 s) |
| planner | 2/2 OK (0.154 s) |
| quality | 2/2 OK (0.005 s) |
| pipeline | 1/1 OK (17.818 s) |
| studio | 2/2 OK (16.780 s) |
| orchestrator | 2/2 OK (20.339 s) |
| orchestrator_plan | 1/1 OK (20.541 s) |

Resultado: 19/19 pruebas satisfactorias por módulos. El bloqueo de planificación sin autorización durante la última prueba es esperado. No hay evidencia de daño por la interrupción ni de regresión en los casos probados. La sincronización usa marcas externas y una señal sonora sintética en la prueba nueva; aún no se ha validado su precisión fonética con una narración anatómica real. CI remoto no confirmado. Esta revalidación no modifica los motores.

## 0.8.0 — rendimiento y equivalencia visual

Se recuperaron Studio y anato.py desde el paquete v0.2 y las modificaciones publicadas, verificando que los hashes Git iniciales coincidieran con v0.7.0. No fue posible clonar todo el repositorio en el entorno local por falta de resolución DNS. No se contabilizan como repetidas las restantes 16 regresiones de v0.7.0.

Desde la carpeta de la habilidad:

```bash
python -W error::ResourceWarning -m unittest discover -s tests -p test_performance.py -v
python -m unittest discover -s tests -p test_pipeline.py -v
python -m unittest discover -s tests -p test_studio.py -v
python tests/benchmark_frames.py --frames 240 --repeats 3
```

| Módulo | Resultado local |
|---|---|
| performance | 4/4 OK (8.989 s, versión final) |
| pipeline | 1/1 OK (17.258 s, antes del cierre explícito de tuberías de Studio) |
| studio | 2/2 OK (15.733 s, versión final) |

La prueba compara los 48 frames RGB de una escena estática y los 48 de una dinámica con el algoritmo de composición anterior (se conservó la misma ruta por defecto de frame()). Se prueban fade, scale, slide, none, alfa, conectores, desaparición de capas e invalidación por cambio de un píxel. La prueba de codificación verifica igualdad de hashes de los 48 fotogramas decodificados con libx264 y PTS. La integración FFmpeg de fondo dinámico genera 24 frames, verifica diversidad de imágenes, integridad y reutilización de clip. Una advertencia ResourceWarning por una tubería de lectura no cerrada se corrigió; las cuatro pruebas nuevas volvieron a pasar con ResourceWarning elevado a error. Los tres archivos de implementación, pruebas y benchmark coinciden por hash Git con las copias locales. Sin cambios a los demás motores.

Benchmark local (Python 3.13.5, Pillow 12.3.0, mediana de tres corridas, 240 frames FHD por escenario):

| Fondo | Anterior (s) | Optimizado (s) | Reducción de tiempo | Reutilizados |
|---|---:|---:|---:|---:|
| Estático | 2.4319 | 0.1841 | 92.43% | 224/240 |
| Cambia cada frame | 2.9438 | 2.3389 | 20.55% | 0/240 |

Se mide solo generación RGB (excluye preparación de bytes de fondo, lectura, tubería, codificación, auditoría y demás etapas). La equivalencia y el rendimiento corresponden a fixtures sintéticos, no a todos los posibles proyectos. Las 7 pruebas ejecutadas son un subconjunto de las 23 definidas. Las 19 pruebas de v0.7.0 habían pasado previamente en esa versión. Pendiente ejecutar las 23 con el repositorio íntegro y comprobar CI remoto; no afirmar que se validó un episodio real o una reducción general de tiempo de exportación.

## v0.9.0 — validación conjunta (1 de diciembre de 2026)

- Base v0.8: 23/23 pruebas en [GitHub Actions](https://github.com/JanGP17/Anato-Master/actions/runs/46582677746).
- Candidata `622981c8d0cc250fcb88543f86e9b28dd3ed6814`: [39/39 pruebas aprobadas en GitHub Actions](https://github.com/JanGP17/Anato-Master/actions/runs/46612563475), 55.364 s, sin fallos. Incluye 23 regresiones previas y 16 pruebas unitarias del guard de revisiones.
- Se conserva el código probado; la promoción a 0.9.0 cambia documentación, no motores ni tests.
- La producción piloto recibió conformidad visual general del usuario sobre R12. Se reportó FHD/24, 4513 fotogramas, decodificación íntegra y audio conservado. No equivale a cierre QA integral: quedan pendientes la certificación fonética exacta, comprobación completa de anclas y derechos de reutilización. El piloto empleó intervención editorial y material aplanado; no demuestra producción completamente autónoma ni acabado garantizado al primer intento.
- Los recursos, identidad nominal y archivos del piloto permanecen privados. La aprobación estética no sustituye los controles científicos o legales ni autoriza publicarlos.
