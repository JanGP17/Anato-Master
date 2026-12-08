# Prioridad operativa: producir videos desde el guion

**Protocolo R3 obligatorio (8 de diciembre de 2026):** leer `.agents/skills/anato-master/references/cierre-produccion-r3.md`, `.agents/skills/anato-master/references/prioridad-laminas.md` y `.agents/skills/anato-master/references/escenificacion-narrativa.md` desde la raíz de la habilidad antes de preparar o continuar una producción. Resolver las puertas de preproducción, alineación, recursos y calidad desde el primer montaje. R3 es una consolidación editorial sobre el motor R2; no certifica una nueva versión de código ni reduce controles.

**Puerta de entrada obligatoria:** leer `.agents/skills/anato-master/references/procedimiento-obligatorio.md` junto al estándar R03 y el expediente vigente. Ninguna nueva animación permite omitir preparación, identidad, recortes, sonido ni auditoría. Prohibido sustituir el orquestador maestro por composición y concatenación de bloques. Resolver incumplimientos antes de seguir.

Leer primero `.agents/skills/anato-master/references/arranque-produccion.md` y `SKILL.md`. En proyectos nuevos aplicar `protocolo_animacion: abierto-v2` y `produccion_animacion: trazable-v1`. El agente interpreta TODO el guion, decide momentos imprescindibles, complementarios o estáticos y crea animaciones originales según contexto. No esperar que el usuario elija técnicas ni detenerse en propuestas. Completar recursos autorizados, composición, sincronía, render y revisión; resolver cada bloqueo ejecutable antes de informar. No inventar aprobaciones ni superar límites de herramientas/permiso. Conservar proyectos cerrados y fuentes privadas. La rama es candidata operativa asistida con 262 pruebas verificadas, no versión final certificada. Punto de recuperación de los seis bloques: `produccion-asistida-0.10.2-r2`. Antes de fabricar el primer video, leer el criterio de acabado de la guía de arranque; las demos son diagnósticos, no modelos artísticos. No usar formas primitivas como sustituto de anatomía reconocible ni confundir cambio de píxeles con comprensión. En escenas de síntesis, ilustrar o señalar las estructuras nombradas si son objetivo de la explicación. Cuando el contexto requiera realismo, escoger una técnica autorizada que lo permita o señalar el bloqueo concreto.

# Política de tamaño de exportación

Calidad audiovisual prioritaria. No imponer tamaño fijo de MP4; 75 MB y otros objetivos anteriores son referencias opcionales. Usar compresión por calidad variable por defecto cuando se solicite comprimir; verificar copia y mantener máster. Si la copia no supera los controles, no sacrificar resolución, frecuencia, nitidez ni audio para reducir peso.

# Línea de recuperación independiente de Anato Master

24 FPS es el estándar de producción; usar 30 o 60 FPS solo si el usuario lo solicita. Configurar `proyecto.json.fps` al inicializar y antes de preparar escenas y cues. Mantener frecuencia nativa y FHD; no convertir mediante duplicación ni modificar proyectos cerrados. Las menciones de 24 FPS en referencias anteriores son el valor por defecto.

Esta rama parte de v0.10.0-rc.1 (8c572a73461adca1e9ce042edb21645583d1a59a). Es candidata de recuperación; no equivale a certificación de producción.

- Instalar exclusivamente la skill completa `.agents/skills/anato-master` de esta rama en un entorno separado. No cargar Anato Motion ni sus ramas, scripts, perfiles, dependencias o módulos experimentales. Las animaciones nativas de Master siguen disponibles.
- Las ramas experimentales y main se conservan intactas. No fusionarlas íntegramente en esta línea. Evaluar mejoras posteriores de forma individual, con regresiones y revisión de calidad.
- Para un video completo, dirigir la producción mediante `scripts/orchestrator.py`. Las CLI auxiliares sirven para etapas puntuales y diagnóstico; no constituyen una ruta alternativa de entrega. Integrar los bloques en los manifiestos, conservar su procedencia y ejecutar la auditoría real.
- No omitir controles aplicables, fabricar evidencias, validar rótulos por estimación ni aprobar automáticamente. Un pendiente o fallo bloquea la entrega conforme. Un borrador debe identificarse como tal.
- Vincular la revisión al candidato exacto por hash; cualquier recodificación o cambio posterior exige verificación de esa salida antes de entregarla. Las pruebas de software no certifican calidad científica, visual o acústica.
- Mantener intactos proyectos aprobados. No publicar material privado. No declarar una nueva versión estable sin CI y validación audiovisual real.
- La prueba de aislamiento estático detecta la skill hermana y referencias explícitas a Anato Motion en scripts y dependencias; no es un sandbox ni demuestra por sí sola trazabilidad de ejecución.

# Instrucciones de producción Anato Master

Para toda tarea anatómica o biomecánica en este repositorio, cargar primero `.agents/skills/anato-master/SKILL.md` y leer completas las referencias obligatorias del flujo. Usar el perfil real del cliente; no inferir aprobaciones ni mezclar bancos. Los proyectos audiovisuales son locales y nunca se publican aquí.

- Calidad desde primera iteración: corregir defectos previsibles antes de entregar. No presentar bocetos como videos editados.
- Ejecutar preflight, composición por bloques, render, muestras, plantilla de evidencia y audit cuando corresponda. Comprobar los archivos, no inventar resultados ni aprobar automáticamente.
- Revisar máscaras sin baches, anclas anatómicas, conectores sin cruces, jerarquía, animaciones y sincronización mediante evidencia visual y escucha. Si falla un control, corregir el bloque y repetirlo. Si falta recurso o herramienta, informar el bloqueo.
- Conservar identidad y entregas aprobadas. No generar imágenes por IA sin autorización. No publicar recursos de terceros, pacientes, fuentes o audios privados.
- Cambios de software: ejecutar las pruebas desde la carpeta de la skill; registrar cambios en CHANGELOG.md y añadir regresiones. No modificar un video cerrado sin autorización.

Para v0.3, leer también references/planner-v03.md. Usar planificación con anclas verificadas y `quality.py masks`; examinar todas las propuestas y resolver bloqueos. Registrar correcciones mediante `quality.py record` sin inferir aprobaciones. No convertir un aprendizaje en regla universal sin revisión de alcance, prueba de regresión y aprobación.

Para v0.4, leer references/preproduccion-v04.md. En proyectos nuevos, generar y revisar la propuesta de preproducción con el guion narrado definitivo y audio real. Aplicar solo sobre un timeline y cues vacíos. No inventar timestamps, recursos, términos ni aprobaciones; revisar el catálogo, anclas y tiempos mediante fuentes y escucha. Completar los manifiestos antes del preflight. Mantener las entregas cerradas intactas.

Para v0.5, leer references/portfolio-v05.md y gestionar perfiles, bancos, versiones y transferencias en espacio local privado. No sincronizar archivos de clientes con GitHub. No alterar snapshots antiguos ni inventar registros de cierre. El estado se deriva de archivos y auditoría; transferir solo con autorización y validar hashes. Evitar dos escritores simultáneos. El marcador de cierre no es una barrera de seguridad del sistema de archivos.

Para v0.6, leer references/orchestrator-v06.md. Usar el orquestador para proyectos completos, consultar estado/logs, corregir bloqueos reales y reanudar. No aplicar planes nuevos sin revisión ni archivar candidato previo sin autorización; no inventar aprobaciones, inspecciones, anclas o sincronización. No publicar logs privados ni ejecutar dos escritores sobre el proyecto. LISTO_PARA_REVISION_USUARIO no autoriza cerrar. Usar las CLI individuales solo cuando corresponda a la tarea.

Para v0.7, leer references/syncav-v07.md. Cuando existan marcas externas compatibles, declarar sincronizacion.json y vincular cada cue a sus capas y ancla revisada. Ajustar antes de render, mantener los términos persistentes, comprobar por escucha y usar únicamente SFX aprobados. No equiparar coherencia con marcas a alineación acústica. Si se declara el control, no eliminarlo para eludir bloqueos; resolver la causa. No alterar candidato o QA existentes mediante sync-apply o sync-mix.

Para v0.8, leer references/performance-v08.md. No sacrificar calidad, resolución, duración ni verificaciones para acelerar; no omitir fotogramas. Consultar métricas por bloque, verificar equivalencia y realizar pruebas reales. Actualizar motores antes de iniciar una revisión nueva, no durante revisión de un candidato válido; conservar entregas cerradas. El benchmark mide solo generación RGB.

Para v0.9, leer references/produccion-real-v09.md y aplicar sus criterios aprobados. Cuando una revisión parcial deba preservar paquetes, ejecutar revision_guard.py con intervalos de presentación y conservar la evidencia; revisar visualmente las uniones. No usar las pruebas unitarias para certificar calidad anatómica, sincronización fonética o derechos. Los datos de clientes permanecen privados.
