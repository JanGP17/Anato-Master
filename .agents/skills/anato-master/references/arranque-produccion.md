# Arranque y recuperación — Anato Master 0.10.2 candidata operativa asistida
Corte: 7 de diciembre de 2026. Rama `anato-master-stable`, independiente de Anato Motion.
Base de código verificada: `4df4182d63195293dd6dd4d83f676b8a3d2d1281`, [237 pruebas superadas](https://github.com/JanGP17/Anato-Master/actions/runs/47755876047), 84.841 s. No equivale a aprobación de un video ni a una versión final estable.

## 1. Recuperar en otra sesión
Clonar una sola rama, instalar dependencias y abrir el agente en la raíz:
```bash
git clone --single-branch --branch anato-master-stable https://github.com/JanGP17/Anato-Master.git
cd Anato-Master
python -m pip install -r .agents/skills/anato-master/requirements.txt
ffmpeg -version
ffprobe -version
```
Si existe una copia, comprobar rama y cambios locales antes de actualizar con `git pull --ff-only`. Nunca sobrescribir una edición activa. En otro proyecto, copiar la carpeta completa de la skill, no solo SKILL.md. Leer AGENTS.md, SKILL.md y referencias obligatorias, con prioridad a este documento y direccion-animacion-abierta.md. La disponibilidad de herramientas depende del agente; un chat que solo puede conversar no instala ni ejecuta el motor. Blender es opcional, necesario únicamente para los trabajos que lo usen. No integrar Anato Motion en esta rama.

### Instrucción de arranque para el agente
"Usa $anato-master del repositorio JanGP17/Anato-Master, rama anato-master-stable. Lee AGENTS.md, SKILL.md y references/arranque-produccion.md. Continúa directamente la producción con el guion, narración, fuentes, recursos y perfil de este proyecto. Activa abierto-v2. Analiza semánticamente todo el guion, identifica por iniciativa propia los momentos imprescindibles, complementarios y estáticos; diseña, genera, sincroniza e incorpora las animaciones específicas del tema o escenificaciones clínicas que correspondan. No me pidas elegir efectos o animaciones rutinarias. No entregues únicamente propuestas. Ejecuta el orquestador y resuelve bloqueos hasta tener un candidato completo, con QA y evidencias reales. Si una herramienta o permiso indispensable falta, indica cuál. Conserva originales y proyectos aprobados. No inventes revisiones ni derechos."

## Realización trazable (bloque 4)
Para nuevas producciones añadir `produccion_animacion: "trazable-v1"` junto a abierto-v2. Registrar en cada escena realizaciones por índice de intervención imprescindible: capas dinámicas vinculadas a recursos, o clip aplanado inventariado y procedencia declarada en dependencias. No limitar técnicas ni solicitar al usuario elegir las animaciones. Consultar SKILL.md, sección Flujo de realización trazable. El orquestador genera output/produccion_animaciones.json y output/produccion_animaciones_render.json; atender pendientes y revisar las muestras reales antes de cerrar. El modo nuevo no migra proyectos previos. No confundir existencia de una capa dinámica con aprobación científica o audiovisual.

## 2. Flujo de producción
1. Crear o localizar carpeta privada por cliente y video; comprobar versión, guion definitivo, audio, identidad, recursos y fuentes. Si falta audio, generar solo si hay un motor autorizado y accesible; no usar voz provisional como definitiva. Formato 16:9 FHD y 24 FPS por defecto; vertical nativo (9:16, 9:19.5, 9:20) u otros formatos admitidos según solicitud. 30/60 FPS si se pide; tamaño flexible según calidad.
2. Inicializar solo proyecto nuevo con anato.py init. Completar proyecto.json y establecer `"protocolo_animacion": "abierto-v2"`. Para un proyecto existente sin candidato ni edición cerrada, aplicar solo después de revisar su estado. No convertir proyectos cerrados ni mezclar bancos.
3. Ejecutar preproduce.py con las marcas de palabras externas si existen, revisar output/preproduccion.json y output/necesidades_animacion.json. Aplicar preproduce --apply únicamente sobre timeline/cues vacíos. El agente resuelve semánticamente todos los fragmentos: no basta el barrido léxico. La decisión no requiere aprobación rutinaria del usuario.
4. Completar recursos.json, escenas.json, cues.json y direccion_animacion de cada escena según el contrato abierto-v2. Crear los recursos realmente necesarios; técnicas libres, no catálogo de efectos. Cada momento imprescindible requiere intervención y recurso inventariado. La animación puede ser principal o complementaria. Si no hay técnica suficiente, construir una solución específica o usar otra herramienta autorizada. Mantener fuentes, licencias, anclas, evidencia y editabilidad. No reutilizar material particular de otro cliente. Para escenificación clínica, actuación, ambiente, continuidad y paso a anatomía deben seguir el guion.
5. Vincular intervenciones a frases y marcas temporales en sincronizacion.json cuando estén disponibles; escuchar y revisar cues antes de declarar ESCUCHA o ALINEACION_REVISADA. No falsear marcas ni inventar hallazgos. Usar SFX del perfil aprobado y proteger la voz.
6. Ejecutar orquestador. Cada estado pendiente es una tarea para el agente, no una petición automática al usuario. Completar recursos, composiciones/planes, anclas, sincronía, corregir defectos y reanudar. Solo consultar al usuario por decisión que realmente requiera su permiso, dato esencial o aprobación. No archivar ni sobrescribir un candidato previo sin autorización.
7. Inspeccionar el MP4 real, incluyendo cada momento imprescindible, continuidad, lectura móvil, movimiento y audio. Frame Quality toma muestras de cambios visuales, no certifica pertinencia. Corregir y renderizar la revisión correspondiente. QA pendiente no es entrega conforme; entregar el candidato como revisión y cerrar solo tras autorización y auditoría.

Comandos de referencia desde la raíz (ajustar rutas a los archivos reales):
```bash
python .agents/skills/anato-master/scripts/anato.py init proyectos/NuevoVideo --cliente ID --tema "Tema" --formato 16:9 --fps 24
python .agents/skills/anato-master/scripts/preproduce.py proyectos/NuevoVideo
python .agents/skills/anato-master/scripts/preproduce.py proyectos/NuevoVideo --apply
python .agents/skills/anato-master/scripts/orchestrator.py proyectos/NuevoVideo
python .agents/skills/anato-master/scripts/orchestrator.py proyectos/NuevoVideo --status
```
Entre estos comandos el agente debe completar las entradas, análisis, recursos y verificaciones indicados. No son un script de generación autónoma de extremo a extremo.

## Validación integrada (bloque 5)
CI 47764975490: 262 pruebas superadas; regresión abierto-v2 + trazable-v1 valida bloqueo sin realización, reanudación, render y reporte vinculado al máster. El piloto independiente tests/demo_integrated_elbow.py combina escena cotidiana ilustrada, animación vectorial original y síntesis estática en una narración. Referencias OpenStax 11.1 y 11.5; no usar como plantilla ni producción de cliente. El flujo normal debe detenerse por cues ESTIMADA; exclusivamente en el diagnóstico aislado se permite render de bajo nivel, sin autorización de entrega. La ejecución y evaluación perceptiva están pendientes. Antes de usar un cliente real, verificar fuentes, voz, permisos y perfil, y corregir todos los hallazgos de la producción. El piloto 3D corregido sigue pendiente de confirmación.

## 3. Estado y límites
- CI de 237 pruebas confirmado. Incluye detección contextual preliminar, cobertura del guion, obligación de intervenir en momentos imprescindibles y diagnóstico de cambios en muestras.
- Motor nativo: composición, rótulos, efectos, flujos, movimiento articulado, deformación, cámara, profundidad, continuidad, redistribución, sincronización con marcas, QA y compresión flexible.
- Pilotos narrados de corazón y codo renderizados y decodificados, no aprobados; sirven de diagnóstico. Sus limitaciones visuales están documentadas. Render clínico Blender de actor proxy aún no confirmado al corte; actuación realista y generación avanzada de escenarios no están consolidadas.
- La interpretación semántica general y creación de animaciones arbitrarias son trabajo del agente con herramientas disponibles, no de un clasificador Python autónomo. El agente debe resolver el contenido y ejecutar, no prometer resultados sin archivos.
- Primera producción real con abierto-v2: aún por realizar. Usar en producción asistida y supervisada, corregir problemas encontrados antes de promoción definitiva. No modificar main, ni reabrir videos aprobados.

## 4. Continuidad fuera del chat
El repositorio conserva reglas, código, pruebas y documentación; los proyectos y recursos privados permanecen en la carpeta local/Drive autorizada, no en GitHub. Guardar allí manifiestos, fuentes, versiones, registros del orquestador, MP4 y editables. En un chat nuevo, indicar esa ubicación y el estado de la producción, o abrir el mismo espacio de trabajo. No asumir que el historial de conversación o los artefactos temporales de CI permanecerán accesibles. Verificar archivos y hashes antes de declarar entregas. GitHub Actions retiene muestras por tiempo limitado; no usarlo como banco de clientes.
