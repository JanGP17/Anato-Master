# Orquestador v0.6 — ejecución local reanudable

## Contrato
Coordina los motores ya existentes; no reemplaza el análisis anatómico ni el trabajo del agente. Ejecutar sobre proyectos inicializados y mantener un único escritor. No inventar recursos, anclas, identidad aprobada, tiempos escuchados o evidencia de QA. Los archivos se mantienen en el proyecto privado. No subir estado, logs o medios a GitHub. No modifica los motores anteriores. No ejecuta tareas en segundo plano.

## Comandos

```bash
python scripts/orchestrator.py PROYECTO
python scripts/orchestrator.py PROYECTO --status
python scripts/orchestrator.py PROYECTO --catalogo originales/catalogo.json --palabras originales/palabras.json
# Solo tras revisar los planes:
python scripts/orchestrator.py PROYECTO --apply-plans
# Solo tras revisar y autorizar una nueva revisión:
python scripts/orchestrator.py PROYECTO --archive-stale --apply-plans
# Solicitar copia comprimida una vez superada QA:
python scripts/orchestrator.py PROYECTO --compress --mb 75
```

Desde la raíz del repositorio: make run PROJECT=RUTA RUN_ARGS="...", make run-status PROJECT=RUTA. Por defecto MB=75. La preproducción usa duración de bloque predeterminada del motor; para personalizarla, usar prepare directamente. El mismo comando se puede ejecutar tras completar un bloqueo. No se sobreescribe la timeline al generar propuestas.

## Etapas y estados
- Si no hay escenas, genera propuestas desde guion/voz y se detiene en revision_preproduccion. Revisar y aplicar mediante preproduce --apply; completar manifiestos, mezcla, fuentes, anclas y cues reales. No aplica propuestas automáticamente.
- Si existe candidato o QA, verifica archivos y huellas contra render. Un candidato obsoleto bloquea por defecto. Si está autorizado, --archive-stale conserva copia verificada del candidato, audio, revisión, QA y evidencias presentes en revisiones/revision-FECHA; elimina solo los artefactos activos de revisión que serían reemplazados, nunca los originales. Es un archivo del candidato anterior, no una copia íntegra reproducible del proyecto. Un insumo ya sobrescrito no puede recuperarse por ese archivo.
- Preflight valida manifiestos. Con planes.json, verifica planes aplicados; si faltan o caducan, exige --apply-plans. No reemplaza composición manual. Si una planificación nueva afecta un candidato conservado, iniciar una revisión separada.
- Genera diagnóstico de máscaras y ejecuta composición declarativa si la necesita, usando los verificadores existentes y el caché de Studio. Si ya existe candidato/QA válido, no regenera máscaras. Renderiza con anato.py y su caché de bloques; reutiliza candidatos que pasan verificación de insumos y hashes. No crea capas si no se han declarado ni inventa clips externos.
- Extrae muestras y crea plantilla QA solo si no existe QA. Con QA existente, no reemplaza las muestras; si faltan o están obsoletas, detenerse y revisar explícitamente. No completar QA automáticamente. Audita después de inspeccionar video completo, escuchar y registrar evidencia real. Si QA se refiere a otro candidato, se bloquea. Si una auditoría anterior registró hashes de evidencia y cambian sin actualizar QA, exige reinspección.
- Con --compress, ejecuta Studio compress después de auditoría satisfactoria; conserva máster, compara SSIM y pista AAC según motor. Revisar visualmente la copia y confirmar su utilidad. Estado LISTO_PARA_REVISION_USUARIO no implica aprobación final.
- Para cerrar, usar portfolio close con aprobación explícita del candidato exacto y auditoría válida. No reabrir un proyecto marcado como cerrado.

output/orquestador.json conserva la última etapa/estado y registros por etapa: EN_CURSO, OK, BLOQUEADO, LISTO_PARA_REVISION_USUARIO. output/orquestador_logs/ contiene stdout/stderr de la última ejecución de cada comando. Código 0 indica listo para revisión (no cierre), 2 indica bloqueo o revisión pendiente. Los registros OK se reutilizan cuando coinciden huellas de archivos declarados, argumentos, código de motores, controles y salidas; también se adoptan composiciones/candidatos verificables mediante sus registros nativos. Un registro histórico de etapa no es prueba de vigencia; el motor la comprueba al reanudar. Los cambios de QA no requieren volver a renderizar si el candidato sigue válido. Los hashes no certifican el contenido anatómico ni autorizaciones.

## Límites
La recuperación es por reinvocación y por etapa/bloque: no se retoma un proceso FFmpeg a mitad de un frame, ni se corrige autónomamente anatomía, estética o sincronización. Si el programa se interrumpe, comprobar que el subproceso terminó antes de reinvocar; el bloqueo de archivo es consultivo y solo cubre ejecuciones del orquestador, no las CLI directas. No se probó interrupción forzada, Windows ni concurrencia con escritores externos. Las huellas del orquestador no incluyen todas las versiones de herramientas externas; ante cambio de dependencias, revalidar mediante los motores. Si el traslado cambia rutas absolutas, puede recalcular etapas; el caché nativo conserva bloques válidos. No modificar manifiestos, logs o insumos mientras se ejecuta. El estado local no es firma digital ni aprobación del usuario. Las pruebas emplean clips sintéticos cortos, incluido fondo dinámico, no un episodio anatómico completo. Ver PRUEBAS.md.
