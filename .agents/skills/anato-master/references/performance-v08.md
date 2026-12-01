# Performance v0.8 — composición exacta y recursos

## Optimización
Studio mantiene una caché de un fotograma RGB por escena. Calcula una clave de estado de cada capa (inactiva, en entrada con progreso entero, estable). Una escena de capas preparadas e inmutables permite reutilizar el RGB anterior solo si la clave coincide y, en fondo dinámico, los bytes completos del fondo son idénticos. Se envía un fotograma por cada posición temporal, no se salta ninguno. Los cambios de una sola muestra de color invalidan la reutilización. Con un fondo recién convertido desde RGB dinámico, se compone directamente sobre la imagen propia sin copiarla otra vez; la ruta de composición sobre fondo estático sigue copiándolo. No se cambia orden de capas, alfa, fórmulas de animación, codificador, CRF, resolución ni 24 FPS. La memoria de caché queda acotada al RGB anterior y (si es dinámico) sus bytes de fondo, más el estado de capas. No modifica la caché persistente de clips ni los controles de render. Se cierran las tuberías de lectura/escritura de FFmpeg al finalizar, incluso ante errores. Las composiciones manuales no cargan planner innecesariamente; los planes generados continúan verificándose.

## Métricas
output/composiciones.json conserva frames y añade rendimiento: modo (frame_cache o clip_cache), frames_calculados, frames_reutilizados, segundos_etapa (incluye composición, codificación y validación; excluye lectura inicial de layout). Si se reutiliza un clip entero, ambos contadores son cero y modo clip_cache lo indica. Si se compone, ambos suman frames. Comparar métricas de escenas similares; no confundir reducción de generación RGB con tiempo de render total.

## Benchmark
Desde la raíz: make benchmark. Desde la carpeta de habilidad: python tests/benchmark_frames.py --frames 240 --repeats 3. Alterna orden del algoritmo por repetición y reporta medianas en fondo estático y fondo que cambia cada frame. Excluye preparación de fondo, I/O, FFmpeg y controles. Escenas sintéticas; resultados dependen de hardware y complejidad, no garantizan igual ganancia en episodios reales. Medición local: 2.4319→0.1841 s estático (224/240 reutilizados), 2.9438→2.3389 s dinámico (0/240 reutilizados). El ahorro dinámico se beneficia de no copiar otra vez un fondo propio.

## Seguridad y compatibilidad
Cambio de versión y código de Studio invalida cachés antiguas por diseño. Conservar candidato/QA anterior y trabajar en nueva revisión autorizada cuando corresponda; nunca reabrir un proyecto cerrado para actualizar. Sincronización, planificación, audio y demás módulos siguen sin modificaciones. El contrato de planos, tiempos, perfiles y auditoría permanece vigente. No se requiere regenerar proyectos cerrados ni se modifican originales. No acelerar reduciendo calidad, controles o duración de narración.

## Validación
Cuatro pruebas nuevas: igualdad exacta RGB estático/dinámico con ruta de referencia, invalidez por cambios de fondo, equivalencia de hashes de frames codificados y prueba de integración FFmpeg de fondo dinámico y caché de clip. Tres regresiones de pipeline/Studio pasaron. Las restantes 16 de v0.7 no se repitieron debido a la limitación de acceso local al repositorio completo; la suite de 23 y CI remotos siguen pendientes. Ver PRUEBAS.md. No afirmar equivalencia universal ni velocidad de exportación integral sin probar material real.

## Verificación posterior
La suite íntegra de 23 pruebas pasó en CI para v0.8 (run 46582677746); las 39 pruebas conjuntas de v0.9 pasaron para 622981c (run 46612563475). No cambia el alcance del benchmark.
