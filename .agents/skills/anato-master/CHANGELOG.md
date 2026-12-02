# Cambios

## 0.12.0-rc.1 — 2026-12-02
- Modo Chat Native: diagnóstico offline, prueba FHD/24 H.264/AAC y delegación al orquestador.
- Cuatro pruebas nuevas del entorno superadas localmente; suite completa y producción real pendientes.
- Extensiones optativas de Studio: conectores curvos SVG, halo, cámara y transiciones de borde con caché sensible al estado. Seis pruebas de transiciones y siete de motion/geometría/caché superadas en pruebas unitarias o sobre copia parcial de Studio; no es validación integral. Demostraciones FHD/24 sintéticas.
- Movimiento 2D individual con pivote, pulso focal y sombra alfa; bloqueo de conectores estáticos simultáneos, caché sensible a pose y pulso. 25/25 pruebas locales de las extensiones (integración parcial), demostración de 144 frames; no certifica producción integral.


- Anclajes móviles de origen y máscara de revelación alfa no destructiva; comprobación de cruces durante cambios de pose y caché sensible al revelado. 31/31 pruebas locales acumuladas de las extensiones, con Studio parcial; deformación no rígida y validación integral pendientes.

- Flujo ilustrativo por ruta y deformación 2D esquemática acotada con margen alfa, caché y guardas. 37/37 pruebas locales de las extensiones (Studio parcial); suite completa y caso real pendientes.

- Animación persistente de palabras con acento, métricas de fuente y marcas externas. 42/42 pruebas locales de extensiones, Studio parcial; nueva regresión syncav completa añadida pero pendiente de ejecutar. Demo con audio sintético FHD/24.

- Catálogo 1 de nueve presets adaptables a paleta privada; materialización manual validada, sin sobrescribir ni inventar tiempos/anclas. 49/49 pruebas de extensiones (Studio parcial, mocks de escritura); demo FHD con dos paletas.

- Selector didáctico conservador de efectos en fichas de preproducción, máximo tres propuestas con requisitos explícitos, sin aplicación automática. 55/55 pruebas locales de extensiones; regresión completa de preproducción añadida y pendiente.

- Consolidación: Studio y anato.py completos recuperados y verificados por blob; 55 regresiones de extensiones y una nueva integración audiovisual de 144 frames pasan localmente. 56/56 entre dos ejecuciones; QA bloqueada correctamente. Suite histórica, orquestador y caso real pendientes.

## 0.11.0 — 2026-12-01
- CI de la candidata 6e4df1b completado con éxito (run 46634856680); promoción documental sin cambios de código.
- Tercera producción aprobada visualmente: aprendizajes de contacto, lesiones, localización, transiciones y compresión documentados como recomendaciones observadas.
- AM-IA-01 aplicado a recursos programados; generación neuronal, certificación fonética y derechos pendientes. Sin afirmar validación automática de anatomía.


## 0.11.0-rc.1
- AM-IA-01: selección híbrida de recursos, plantillas iniciales de imágenes y animaciones, auditoría de anatomía y continuidad, banco privado y aprendizaje por intento.
- Registro independiente de intentos y métricas, ocho regresiones nuevas. No invoca servicios generativos ni certifica recursos. CI de la candidata pendiente.
- Base 0.10.0-rc.1: ejecución 46631169843 completada con éxito.


## 0.10.0-rc.1
- Control de separadores visibles, con propuestas no destructivas y ocho pruebas unitarias nuevas.
- Reglas de simbología selectiva y respaldo editable privado tras aprobación.
- Segunda producción real: mejoras de proceso documentadas y limitaciones preservadas; CI conjunto pendiente.


## 0.9.0 — 2026-12-01
- Protocolo de escenificación clínica progresiva, título protagonista y limpieza de indicadores internos, con conservación de citas y firma.
- Guard independiente de revisiones H.264: comparación por PTS, límites de fotograma clave, duración, DTS, parámetros, audio y decodificación. No se modifica el orquestador ni el compositor de v0.8.
- 39/39 pruebas conjuntas aprobadas en CI para 622981c; promoción documental sin cambios de código. La conformidad general del piloto no certifica sincronización fonética, anclas, permisos ni automatización completa.
- Técnicas biomecánicas y focales recomendadas según pertinencia, no módulos autónomos de generación anatómica.


## 0.8.0
- Caché acotada a un fotograma consecutivo de composición, con estado exacto de todas las capas e igualdad de bytes del fondo dinámico. Conserva la salida RGB y todos los fotogramas; evita copia adicional de un fondo dinámico recién decodificado.
- Métricas por bloque (fotogramas calculados/reutilizados, caché de clip y duración de etapa), liberación explícita de tuberías FFmpeg, benchmark reproducible de compositor.
- Comparación RGB y hashes de fotogramas decodificados sin diferencias en fixtures; 4 pruebas nuevas y 3 regresiones relevantes aprobadas localmente. En el momento de implementación solo se había probado un subconjunto local; posteriormente la suite completa de 23 pruebas pasó en CI (run 46582677746). Otros motores conservan su código.
- Mediana de tres mediciones sintéticas de 240 frames: fondo estático 2.4319→0.1841 s (92.43% menos tiempo, 224 frames reutilizados); fondo cambiante 2.9438→2.3389 s (20.55% menos). Solo generación RGB, no rendimiento de un episodio real o tiempo total de exportación. Cambio de versión/hash de Studio invalida caché previa por seguridad.


## 0.7.0
- Motor de sincronización sobre marcas de palabras externas verificadas contra el texto narrado, ocurrencias explícitas para frases repetidas, desfases en ms y fotogramas, entradas coordinadas y persistencia de rótulos/conectores desde primera mención hasta fin de escena.
- Ajuste explícito de capas manuales y cues en proyectos sin candidato ni QA, con comprobación geométrica y del intervalo estable del objetivo; no altera salidas generadas por Planner.
- Mezcla PCM de 48 kHz/24 bits con SFX autorizados a posiciones de muestra derivadas de fotogramas, ganancia conservadora, reducción solo de efectos por margen de pico, verificación de duración/PCM y hashes. No atenúa ni modifica el archivo original de voz.
- Puerta de sincronía integrada en orquestador y render/audit cuando se declara sincronizacion.json; rechazo de entradas, mezcla y timings obsoletos. No sustituye la escucha ni reconoce fonemas.
- 3 pruebas nuevas y 16 regresiones pasaron localmente por módulos; nueva prueba audiovisual de 48 frames. Pendiente alineación acústica con narración real y CI remoto.


## 0.6.0
- Orquestador central local con registro persistente por etapas, huellas de entradas/salidas y logs; reanudación al volver a invocarlo, sin trabajo en segundo plano.
- Conecta propuestas de preproducción, preflight, planificación autorizada, diagnóstico de máscaras, composición, render, muestras, QA, auditoría y compresión opcional. Usa verificadores y cachés existentes.
- Conserva candidatos y QA válidos; bloquea candidatos obsoletos por defecto; archivo verificado de la revisión anterior con autorización explícita. No reconstruye automáticamente fuentes antiguas.
- Rechaza QA de otra revisión y cambios de evidencia registrados tras auditoría sin actualización explícita de QA. No altera identidades ni declara aprobaciones semánticas. Bloqueo consultivo de ejecución simultánea del orquestador y protección de proyectos cerrados.
- Tres pruebas nuevas y trece regresiones superadas por módulos, incluida integración planificador/Studio con fondo dinámico sintético y compresión. CI remoto y validación de episodio anatómico real pendientes.


## 0.5.0
- Espacio de trabajo privado multicliente, perfiles JSON versionados por SHA-256, selección vigente y snapshot por proyecto. Los perfiles vigentes se registran explícitamente; no se infieren aprobaciones ni se migran identidades antiguas.
- Banco por cliente con deduplicación exacta por contenido y registro de procedencia/derechos pendientes. Copia local al proyecto sin asignación automática a escenas.
- Inventario de proyectos y estado derivado; detección de alteraciones y diferencias con el perfil vigente. Nuevas revisiones mediante IDs independientes, sin reabrir entregas cerradas.
- Cierre con nueva auditoría y aprobación explícita vinculada al candidato; marcador de inventario y bloqueo de cinco CLI de edición.
- Transferencia ZIP con manifiesto, hashes, validación de rutas, límites, separación por cliente y restauración en destino nuevo; omite caché regenerable. No es firma digital, cifrado ni repositorio remoto de proyectos.
- Tres pruebas nuevas y diez regresiones superadas localmente por módulos; CI remoto y producción real multicliente aún pendientes. Ningún cliente real fue migrado en esta prueba.


## 0.4.0
- Motor de preproducción reproducible a partir de guion definitivo y duración real de narración; timeline continuo a 24 FPS, preferencia por cortes de frase y protección de términos compuestos del catálogo.
- Propuestas heurísticas de intención, recursos y animación por bloque, candidatos léxicos anatómicos y ocurrencias de términos revisados. Importación estricta de palabras temporizadas, sin afirmar alineación auditiva; tiempos proporcionales si no existen marcas.
- Selección de candidatos del banco únicamente del mismo cliente, autorizados y etiquetados; no asigna ni descarga recursos automáticamente. Genera fichas, escenas y cues propuestos sin sobrescribir ediciones. Aplicación explícita solo sobre timeline y cues vacíos.
- Tres pruebas nuevas y siete regresiones aprobadas por módulos. Prueba adicional de preproducción con copia local de un guion y audio reales de 203.4 s: 17 bloques y 4882 fotogramas, 506 palabras conservadas, tiempos estimados. Sin reabrir el video cerrado.
- Los motores audiovisuales conservan su versión 0.3.0 para mantener compatibilidad y evitar invalidar cachés sin necesidad. Pendiente CI remoto y uso de extremo a extremo en una producción nueva con revisión anatómica.


## 0.3.0
- Planificador determinista optativo: una o dos vistas, rótulos con jerarquía y ajuste de texto, contraste relleno/contorno, rutas sin cruces ni obstáculos simultáneos, bloqueo por saturación y visibilidad estable; anclas verificadas por el agente, no inferidas.
- Propuestas separadas; aplicación explícita sin reemplazar composiciones manuales. Hash de plan, motor y recursos para detectar obsolescencia; integración con Studio.
- Diagnóstico de máscaras a 3, 5 y 9 píxeles, islas y semialfa, sin alteración destructiva.
- Diario estructurado de correcciones con evidencia e integridad; promoción transversal pendiente de revisión y regresión.
- Nuevas pruebas unitarias de planificación y calidad. La prueba audiovisual integral pasó en ejecución aislada (16.667 s). Las siete pruebas pasaron entre ejecuciones separadas; la corrida conjunta alcanzó el límite del entorno. CI remoto y validación de un video real pendientes.


## 0.2.0
- Studio declarativo de composición FHD 24 FPS por capas; imagen, lupa, foco, texto, tarjeta y conectores poligonales, entradas fade, slide, scale con origen.
- Hash de escena y dependencias para caché; integración con preflight de render/audit para rechazar clips obsoletos.
- Geometría de intersecciones simultáneas y avisos de solape y entrada.
- Heurística de máscaras con evidencia sobre fondos claros/oscuros, no modificación destructiva.
- Importación de palabras temporizadas con coincidencias ambiguas registradas, sin sobreescribir cues.
- Compresión H.264 a dos pasadas con SSIM, conservación de audio y master.
- Conserva perfil Joemí y sus 4 SFX autorizados; identidad gráfica provisional. No incluye atlas ni fuentes de terceros.

## 0.1.0
- Orquestación, preflight, ensamblaje cacheado y puerta de evidencia por escena y global.
