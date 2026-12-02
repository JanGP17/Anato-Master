# Chat Native Engine · 0.12.0-rc.1

## Alcance
El modo de producción en ChatGPT utiliza los mismos contratos, perfiles privados, compositor Studio, caché, sincronización, orquestador y QA de Anato Master. No requiere Codex, Node.js ni Remotion. No instala paquetes ni realiza solicitudes de red. Python/Pillow/NumPy/OpenCV y FFmpeg/FFprobe son requisitos del motor existente; CairoSVG es un backend opcional de conectores en Studio; MoviePy sigue siendo auxiliar no integrado.

## Arranque
Obtener una copia íntegra y verificable de la skill de una revisión concreta (ZIP o archivos de repositorio accesibles mediante conector), sin presuponer que un enlace instala una skill ni que un chat conserva archivos de otra sesión. Restaurar el proyecto privado con portfolio.py y comprobar sus hashes y estado. No reabrir entregas cerradas.

Desde la raíz del repositorio recuperado:
```bash
python .agents/skills/anato-master/scripts/chat_native.py --workspace /mnt/data
python .agents/skills/anato-master/scripts/chat_native.py --workspace /mnt/data --run-project /mnt/data/proyecto
python .agents/skills/anato-master/scripts/chat_native.py --workspace /mnt/data --run-project /mnt/data/proyecto -- --status
```
La ruta de workspace debe existir y admitir escritura. El preflight de entorno realiza una codificación FHD/24 de 24 frames y audio AAC, comprueba formato y decodifica ambos streams; elimina sus archivos temporales. No modifica el proyecto durante la sonda. Devuelve 2 si no hay entorno operativo. Si se solicita ejecutar el proyecto, invoca el orquestador original sin shell y conserva su código de salida; no aplica planes, comprime ni archiva sin los argumentos correspondientes y las autorizaciones vigentes.

## Producción en sesiones limitadas
Conservar el trabajo por bloques y los manifiestos, restaurar y consultar el estado del orquestador antes de continuar, preservar candidatos y QA, exportar ZIP privado verificable al cambiar de sesión. No prometer ejecución en segundo plano. Si el tiempo de ejecución no permite terminar, conservar el estado y declarar el bloqueo; nunca bajar FHD/FPS ni saltar controles. Entregar el video completo cuando esté efectivamente verificado.

## Extensiones de edición
- Pillow/NumPy/OpenCV: composición de capas, máscaras, movimientos y efectos del motor existente.
- SVG/CairoSVG: recurso vectorial auxiliar para curvas, contornos y conectores; rasterizar al tamaño de destino con alfa, revisar anclas y registrar dependencias. El compositor admite ahora trazado SVG declarativo opcional, descrito abajo.
- MoviePy: auxiliar opcional para montaje excepcional. Normalizar y verificar clips con FFmpeg, no sustituir el ensamblaje auditado sin regresiones.
- 3D y generación neuronal: solo si hay recursos/herramientas compatibles y autorización; no dependen del preflight.
- Mantener estándar R03, perfiles independientes, fuentes, sincronización, geometría, caso clínico, QA y compresión del motor original.

## Evidencia de esta candidata
En el entorno de ChatGPT del 2 de diciembre de 2026: Python 3.13.5, Pillow 12.3.0, NumPy 2.3.5, OpenCV 4.13.0, CairoSVG 2.8.2, MoviePy 2.1.2. Sonda real: 1920×1080, 24 FPS, 24 frames H.264/AAC, ambos streams decodificados. Cuatro pruebas nuevas ejecutadas localmente con éxito, incluidas delegación simulada y bloqueo. La terminal no pudo resolver github.com; se usó el conector para consultar/publicar archivos. No se ejecutó la suite anterior completa, el orquestador real de esta versión desde esta copia, ni un episodio anatómico completo. No promover a estable sin regresiones y prueba real. No publicar recursos privados.

## Extensión visual optativa

En composiciones manuales nuevas, agregar los campos opcionales al tipo existente `conector`. No cambiar planes generados ni escenas cerradas. Los puntos se conservan en coordenadas FHD; la curva redondea esquinas mediante segmentos cuadráticos muestreados (24 pasos por esquina). El control de cruces usa esa misma ruta muestreada. No certifica anclas anatómicas, contactos por grosor/halo ni trazos impresos en el atlas. Revisar visualmente todos los fotogramas pertinentes.

```json
{
  "camara": {"inicio": 24, "fin": 70, "desde": [960,540,1], "hasta": [960,540,1.15]},
  "capas": [
    {"id":"trazo","tipo":"conector","puntos":[[650,600],[900,600],[1030,530],[1200,530]],"curva_px":45,"motor_trazo":"svg","halo_px":10,"color_halo":"#29D7FF","grosor":8,"entrada_frames":18}
  ]
}
```

Ejemplo sintético para una escena de al menos 71 frames. `curva_px` 0–200; `halo_px` 0–32; colores avanzados #RRGGBB; grosor 1–64. `motor_trazo`: pillow o svg (requiere CairoSVG operativo, si falta se bloquea). El SVG se genera internamente a partir de geometría, no carga SVG de terceros. Se rasteriza un recorte local con alfa, antialiasing y halo. Capas sin campos nuevos conservan el trazado anterior. La cámara global admite zoom entre 1 y 2, interpola el recorte con suavizado, conserva tamaño FHD y no crea detalle anatómico nuevo. Puede recortar rótulos, referencias y firma: revisar encuadre durante todo el movimiento, o evitar la cámara global. El zoom no sustituye una imagen de mayor resolución. Para un zoom de una estructura aislada mantener la lupa existente. No se han implementado cámara 3D, transiciones entre bloques ni timeline MoviePy.

El estado de cámara participa en la clave de caché de fotogramas; el hash del nuevo módulo y versión del backend SVG participan en la clave de composición. La actualización de Studio invalida cachés anteriores: aplicarla solo a revisiones nuevas autorizadas, no a candidatos válidos ni proyectos cerrados.

### Evidencia adicional del 2 de diciembre
4/4 pruebas unitarias de motion.py en el entorno ChatGPT, y 3/3 pruebas de geometría/caché/cámara sobre una copia parcial de las funciones de Studio con un stub de constantes y nonempty de anato.py; no constituyen prueba del compositor completo. Se repitieron las 4 pruebas de chat_native (4/4). Se codificó una demostración geométrica local de 108 frames FHD/24 (4.5 s), sin narración, con 84 fotogramas calculados y 24 reutilizados; FFmpeg decodificó todo el video sin errores. El ejemplo no es validación clínica. Las pruebas de integración se añadieron a CI con CairoSVG; ejecución remota de la candidata completa aún pendiente al registrar esto.

## Transiciones de borde (ampliación candidata)

La composición manual puede declarar, junto a `capas` y `camara`, por ejemplo:

```json
{"transicion":{"tipo":"barrido_suave","entrada_frames":12,"salida_frames":12,"color":"#101820"}}
```

Tipos `fundido` (mezcla con color) y `barrido_suave` (revelación izquierda a derecha y cobertura inversa con borde difuminado). Cada duración es 0 o 2–48 fotogramas, y la suma debe ser menor que la longitud del bloque; no se insertan, eliminan ni solapan fotogramas y no se modifica audio. El efecto se aplica después de cámara y capas: puede ocultar rótulos, firma y citas; utilizar solo si el guion deja tiempo para ello, revisar límites y escoger un color coherente con el perfil. No aplicar globalmente ni convertirlo en transición obligatoria. No es un crossfade con otro bloque. La clave de caché incluye el estado de transición y el hash del módulo; composición sin transición conserva su imagen anterior. No cambiar archivos de escenas aprobadas.

Evidencia local: 4/4 pruebas de transitions.py y 2/2 de guard/caché sobre copia parcial de Studio con stub de anato.py; las 3 pruebas previas de cámara/caché también se repitieron con éxito. Demostración geométrica de 144 frames FHD/24 (6 s), sin audio, dos bloques de 72 frames, 132 calculados y 12 reutilizados; decodificación FFmpeg completa sin errores. No equivale a prueba de orquestador, suite completa ni episodio clínico. El montaje MoviePy permanece opcional no integrado.

## Movimiento individual, pulso focal y profundidad

Las opciones nuevas son declarativas y optativas, aplicables a composiciones manuales de una revisión nueva. Los tiempos son locales al bloque. Ejemplo para una escena de 144 frames:

```json
{"id":"segmento","tipo":"imagen","archivo":"originales/segmento.png","recurso":"R01","rect":[650,501,240,400],"entrada_frames":12,"movimiento":{"inicio":24,"fin":95,"desde":[0,0,0,1],"hasta":[0,0,-62,1],"pivote":[120,57]},"sombra":{"dx":14,"dy":18,"blur":16,"opacidad":0.65,"color":"#000000"}}
```

`movimiento` solo admite imagen: pose [dx,dy,angulo_grados,escala], giro en coordenadas de pantalla (positivo horario), pivote en coordenadas locales del rectángulo preparado (incluye márgenes contain), pose inicial neutra, escala 0.5–1.5 y giro −90 a 90 grados. Inicio tras completar la entrada, fin inclusivo antes del final de capa, recorrido máximo 1440 frames, suavizado y persistencia de pose final. Se valida el encuadre de cada pose del rectángulo; la sombra puede extenderse fuera y requiere inspección. El movimiento no simula biomecánica real ni garantiza que el pivote sea correcto: usar recursos separados, anclas verificadas y revisión editorial. Por seguridad, se bloquea todo conector estático cuya vigencia coincida con una imagen dotada de movimiento, incluso fuera de los frames de desplazamiento. Los conectores dinámicos vinculados a estructuras y los movimientos 3D quedan pendientes.

En capas `foco` se permite `"pulso_focal":{"periodo_frames":48,"opacidad_min":0.3}`: modulación cosenoidal desde la opacidad inicial, período 12–240 frames y mínimo 0.15–1. Usar para atención localizada sin destellos rápidos; no sustituye una máscara anatómica. En imagen/lupa, sombra de alfa con desplazamientos −60 a 60 px, blur 1–32, opacidad 0–0.8 y color #RRGGBB. La sombra se compone antes de la imagen y sigue sus transformaciones. Es profundidad 2D, no iluminación física. Revisar contraste, márgenes, fuentes y rótulos durante el efecto; no añadirlo indiscriminadamente.

Estado de pose/pulso participa en caché de frames, hash de layer_fx.py en caché de composición. Los proyectos sin nuevas opciones conservan la ruta de composición, pero el cambio de Studio invalida cachés de versiones anteriores. No tocar proyectos cerrados ni candidatos válidos.

Evidencia local 2026-12-02: 5/5 pruebas unitarias nuevas, 3/3 de integración de funciones de Studio en copia parcial con stub de anato.py, y 25/25 pruebas locales acumuladas de Chat Native, motion, transiciones y layer_fx en una misma ejecución (3.572 s). Los tres archivos nuevos coinciden por blob Git con sus copias probadas. Demostración geométrica sin audio: 144 frames FHD/24, decodificación íntegra FFmpeg sin errores, 144 calculados y ninguno reutilizado por el pulso continuo. No equivale a regresiones del repositorio completo, producción clínica, prueba de audio sincronizado ni CI remoto. MoviePy permanece auxiliar no integrado; no reemplazar el ensamblaje auditado sin necesidad demostrada.

## Anclajes móviles y revelado local (ampliación candidata)

En una composición manual, una capa de imagen que declare movimiento puede usar:
```json
{"revelado":{"inicio":11,"fin":42,"direccion":"abajo","suavizado_px":28}}
```
El revelado empieza después de la entrada y termina dentro de la vigencia de la capa (máximo 1440 frames); direcciones derecha, izquierda, abajo, arriba, suavizado 0–120 px. Multiplica la máscara por el alfa original del recurso preparado, antes de la transformación afín y de la sombra. No modifica los originales, no segmenta tejidos y no certifica anatomía. El estado del revelado participa en la caché.

Un conector puede declarar un origen vinculado:
```json
{"id":"linea","tipo":"conector","puntos":[[770,791],[1120,660],[1200,600]],"inicio":42,"entrada_frames":12,"ancla_movil":{"capa":"moving","punto_local":[120,290]},"curva_px":32,"halo_px":9,"grosor":7,"motor_trazo":"svg"}
```
Ejemplo para una imagen moving con rect [650,501,240,400]. El punto local se mide en la capa preparada, incluidos márgenes contain; el primer punto neutro debe coincidir exactamente. La capa vinculada debe existir, ser una imagen con movimiento, preceder al conector en el orden de pintado y permanecer visible durante toda su vigencia (entrada y revelado completados). Solo se transforma el origen, por la misma matriz afín del recurso, redondeado al píxel; los demás puntos permanecen fijos. Se comprueban degeneraciones, límites y cruces de rutas muestreadas en cada frame cambiante y al inicio del intervalo común. Se mantiene el bloqueo conservador de conectores estáticos simultáneos con capas móviles. No detecta colisiones del halo o grosor, oclusiones, anclas sobre píxeles transparentes ni correspondencia científica: inspeccionar toda la secuencia. La pose del objetivo y el hash del módulo anchors participan en las claves de caché. La deformación no rígida queda pendiente; no estirar órganos ni tejidos sin un modelo y validación propios.

Evidencia local: 31/31 pruebas de las extensiones en una ejecución de 3.337 s, incluidas 6 nuevas de anclajes, cruces durante el desplazamiento, máscara y caché. Las pruebas de Studio se ejecutaron sobre funciones extraídas con stub de anato.py; no constituyen ejecución del compositor/orquestador completos. Los blobs de anchors.py y test_anchors.py publicados coinciden con los probados. Demostración geométrica de 144 fotogramas 1920×1080 a 24 FPS (6 s), sin audio, 144 calculados, decodificación íntegra sin error. Sin validación clínica ni regresiones completas.

## Flujos ilustrativos y deformación esquemática

Nueva capa `flujo` (opcional, sin recurso raster propio), por ejemplo:
```json
{"id":"flujo","tipo":"flujo","puntos":[[250,500],[500,600],[850,500]],"radio":8,"velocidad_px_s":220,"separacion_px":62,"sentido":1,"color":"#FF9D90","entrada_frames":8}
```
Trayectoria poligonal de 2–128 puntos enteros en el lienzo FHD, con margen para el radio (2–20 px); velocidad 10–1200 px/s y separación 24–400 px, hasta 512 intervalos de partículas. Sentido 1 o -1; aparición/desaparición suave en extremos, sin saltos de timeline. No es medición de velocidad sanguínea o nerviosa; ruta, dirección y significado requieren verificación editorial/anatómica. No detecta oclusiones, colisiones con rótulos, ni encaje dentro de una luz vascular. El dibujo del conducto debe prepararse independientemente.

En una imagen exclusivamente esquemática, con márgenes alfa suficientes:
```json
{"esquematico":true,"deformacion":{"inicio":12,"fin":132,"amplitud_px":24}}
```
Curvatura visual 2D por desplazamiento horizontal por fila, máximo 1–24 px, extremos superior/inferior fijos y retorno a pose inicial; 2–1440 frames, tras entrada completa. Remuestreo alfa premultiplicado. Se valida margen lateral de amplitud + 2 px al preparar la capa. Incompatible con movimiento/revelado en la misma capa y con conectores simultáneos. No representa elongación, tensión, propiedades mecánicas ni deformación fisiológica: prohibido usar como sustituto de un modelo anatómico validado. No modifica originales. La fase de flujo, amplitud de deformación y hash de functional_fx.py participan en caché.

Evidencia local 2026-12-02: 37/37 pruebas acumuladas de extensiones (3.885 s), incluidas seis nuevas; funciones de Studio extraídas con stub de anato.py. Los blobs publicados de functional_fx.py y test_functional_fx.py coinciden con los probados. Demostración geométrica de 144 frames FHD/24, sin audio, decodificación completa sin errores; 144 frames calculados. Se ha integrado el código en Studio completo en la rama candidata, pero no se pudo clonar el repositorio en el entorno por fallo DNS de github.com. No se ha ejecutado localmente Studio completo ni la suite completa del repositorio. No promover la candidata a estable hasta validar integración real y regresiones. MoviePy sigue siendo auxiliar opcional, no dependencia obligatoria.

## Animación de palabras y sincronización

Para una capa de tipo texto, en una composición manual:
```json
{"id":"termino","tipo":"texto","texto":"Impulso eléctrico","fuente":"identidad/fuente.ttf","rect":[1120,510,680,135],"tamano":57,"contorno":2,"color":"#EFF8FF","color_contorno":"#101D30","inicio":64,"entrada":"none","palabras_animadas":{"frames":[64,86],"entrada_frames":5,"color_activo":"#79E7F3"}}
```
Ejemplo sintético, no marcas de una narración real. Una sola línea de hasta 24 palabras separadas por espacios simples. Los frames son locales al bloque, ordenados, con el primero igual al inicio de capa; cada palabra debe terminar su entrada antes del fin de capa. Duración de entrada 1–24 frames. La capa admite fade o none (no slide/scale). Se preparan todas las posiciones con métricas reales de fuente y contorno, se rechaza desbordamiento y se conserva la línea estable. Las palabras anteriores recuperan su color base y persisten, la última visible usa color_activo; al final persiste el acento en la última palabra. El color y el contorno deben ajustarse al perfil real; no se certifica contraste de todos los fondos automáticamente. No es subtitulado integral de la narración. Los estados de aparición y el hash de word_fx participan en caché.

En sincronizacion.json, los rótulos narrados vinculados a cues pueden usar esta opción si la frase seleccionada coincide literalmente tras normalización con el texto de la capa y hay una marca por palabra compatible. syncav identifica la ocurrencia seleccionada, toma los inicios de palabra a frames locales y conserva la primera mención cuando varias ocurrencias comparten rótulo. check propone diferencias y bloquea incoherencia; apply actualiza las marcas únicamente con las protecciones de revisión y planes existentes. Los títulos sin cue usan tiempos editoriales manuales; no confundir con alineación acústica. No omitir la verificación de escucha. Evitar configurar todos los términos como karaoke; la palabra activa se mantiene a tamaño de la línea, y jerarquía/tamaño general dependen del perfil.

Evidencia local 2026-12-02: 42/42 pruebas de extensiones (4.264 s), incluidas cinco nuevas de tiempos externos, persistencia, desbordamiento y caché; Studio parcial con stub de anato.py. Los blobs de word_fx.py y test_word_fx.py publicados coinciden con las copias probadas. Demostración sintética con voz eSpeak por fragmentos programados (no TTS profesional ni alineación fonética): 144 frames H.264 1920×1080/24, AAC de 6 s, decodificación íntegra sin error. Se añadió una regresión de syncav completo sobre su fixture original; aún no ejecutada aquí. Pendientes suite completa, orquestador y episodio real; no promover a estable.

## Biblioteca central de efectos — catálogo 1

Nueve presets declarativos: conector_fino, conector_protagonista, rotulo_narrado, rotulo_secundario, titulo, foco_suave, profundidad, lupa_clara, flujo_ilustrativo. El catálogo es genérico: no contiene identidad aprobada, nombre, fuente tipográfica, material privado ni permisos de clientes. La paleta debe proceder del perfil vigente de cada proyecto, con los cinco colores explícitos #RRGGBB (texto, contorno, acento, foco, sombra). No inventar aprobación; la paleta de ejemplo no es un perfil.

En borrador manual, indicar duracion_frames y preset por capa; mantener sus datos anatómicos, recursos, fuente, anclas, geometría, persistencia, entrada, cues y demás tiempos explícitos. Los valores explícitos prevalecen; el preset no genera marcas temporales ni movimientos. En palabras_animadas solo completa color_activo, conserva frames y duración de entrada; en flujo exige ruta, sentido y velocidad editorial. Los conectores de catálogo requieren CairoSVG; elegir otro motor explícitamente si corresponde. Consultar:

```bash
python .agents/skills/anato-master/scripts/presets.py list
python .agents/skills/anato-master/scripts/presets.py materialize PROYECTO --borrador originales/B01_borrador.json --paleta identidad/paleta_efectos.json --salida originales/B01_capas.json
```

Ejemplo de paleta técnica (no aprobada):
```json
{"texto":"#EFF8FF","contorno":"#101D30","acento":"#79E7F3","foco":"#55DDEE","sombra":"#000000"}
```
Materialización independiente y explícita: crea un archivo JSON nuevo tras validar con Studio, no sobrescribe borradores/composiciones, no modifica manifiestos ni vincula la escena. Bloquea proyectos cerrados, candidato/QA existentes, rutas fuera del proyecto y salida planificada. Revisar resultado, verificar fuentes, contraste, geometría, duración real y luego vincular como composición manual en escena; Studio rechaza presets sin materializar. No aplicar sobre salida de planner. La composición concreta conserva los valores resueltos, de modo que cambiar la paleta después no modifica una composición ya materializada. Conservar borrador y paleta privada como evidencia de procedencia; no se incorpora automáticamente su hash al proyecto. No confundir materialización con render o aprobación de identidad. No integrar automáticamente MoviePy por mera disponibilidad.

Evidencia 2026-12-02: 49/49 pruebas acumuladas de extensiones (4.288 s), siete nuevas de catálogo, aislamiento, preservación, palabras, validación y escritura protegida. Se usaron funciones parciales de Studio y un stub/mocks de anato.py para pruebas de escritura; no es ejecución del pipeline completo. Blobs de presets.py y test_presets.py coinciden con copias locales ejecutadas. Demo con dos paletas ilustrativas, 144 frames (6 s) FHD/24 H.264, sin audio, decodificación íntegra; no episodio real ni estilo de cliente aprobado. Regresiones completas y caso anatómico real siguen pendientes.

## Selector didáctico — catálogo 1

`scripts/selector_fx.py` incorpora recomendaciones editoriales deterministas a cada ficha de `output/preproduccion.json`, bajo `recomendaciones_efectos`. No añade capas a escenas.json ni altera cues, guion, duración, fuentes, recursos, perfil o permisos. Máximo tres recomendaciones por ficha, estado PROPUESTA_NO_APROBADA y requisitos por revisar.

- Clínica: secuencia orientadora del caso y focalización del mecanismo.
- Comparación: vistas homólogas con escala y orientación comparables.
- Transporte vascular o conducción nerviosa: propuesta de trayectoria animada si coexisten términos de estructura y mecanismo. Mencionar una arteria o un nervio no basta.
- Movimiento: propuesta de movimiento independiente si se identifica una acción en una ficha de movimiento o clínica; requiere segmentos separados, pivote, recorrido y anclas comprobados.
- Focalización: propuesta de foco suave, conector protagonista y rótulo narrado cuando hay espacio dentro del máximo de recomendaciones.

Una negación o término de bloqueo reconocido suprime las propuestas de flujo/movimiento, de manera conservadora; la heurística no resuelve alcance gramatical ni contexto clínico, y puede omitir efectos pertinentes o sugerir otros que no correspondan. Revisar siempre el fragmento, fuentes y continuidad. No inferir trayectorias, velocidades fisiológicas, pivotes, tiempos, deformaciones, escenas clínicas ni aprobaciones. Los presets se materializan únicamente tras revisión editorial y con paleta privada; no se aplican automáticamente. No modificar composiciones existentes ni proyectos cerrados.

Evidencia local 2026-12-02: 55/55 pruebas acumuladas de extensiones en 4.269 s, seis nuevas de selección, negación conservadora, requisitos, compatibilidad de catálogo y validación. Los blobs de selector_fx.py y test_selector_fx.py coinciden con los ejecutados. La integración en preproduce.py y una ampliación de test_preproduce.py están publicadas, pero esta regresión completa no se ejecutó localmente. Las pruebas previas de Studio siguen siendo parciales. No equivale a comprensión clínica semántica, montaje automático ni validación integral. No promover a estable sin suite completa y episodio real.

## Consolidación: recuperación y ejecución de los módulos centrales

2026-12-02, candidata base e50d8ff. DNS de github.com sigue bloqueado en la terminal; se recuperaron por el conector los archivos completos y se verificaron sus blobs Git: studio.py 7d25e484375a257595874746016eb06f59aa5713; anato.py ba474c737d83a79fb998b633319f4679fbfea4dc; templates/controles.json c231b9ce01e3019023016172cf6b2793cf6f8f35. Los nueve módulos de extensiones coinciden por blob con las versiones publicadas. Ya no se utiliza el stub de anato.py ni una extracción parcial de Studio en esta ejecución, aunque las pruebas unitarias de escritura conservan mocks deliberados.

- 55/55 pruebas de extensiones con ambos módulos reales importados (4.044 s).
- Prueba nueva test_chat_native_integration.py: 1/1 en 20.437 s. Blob 17090c8cb30126a03e8fbb840741a2242c2fa0e9, idéntico al publicado. Tres composiciones de 48 frames: presets, SVG, sombra, revelado, ancla móvil, deformación esquemática, flujo, transición, pulso focal, cámara y palabras. Preflight, composición, caché 3/3, ensamblaje 144 frames FHD/24 con AAC, PTS, decodificación, coincidencia de hash AAC, nueve muestras, QA inicial de 39 controles pendientes. Auditoría BLOQUEADO (resultado esperado); protección contra materialización sobre candidato/QA y detección de composición modificada sin reemplazar candidato.
- Demostración manual separada con tono sintético de 6 s: 144 frames, H.264/AAC, 339995 bytes, PTS y decodificación OK; primera composición 8.602 s de pared, 130 frames calculados y 14 reutilizados; segunda composición 3/3 clips cacheados. QA bloqueada correctamente con 44 incumplimientos pendientes (incluye identidad y escucha). Compresión técnica a dos pasadas conservó AAC y los 144 frames, SSIM medio 0.9999931, mínimo 0.999973; el resultado de 0.927635 MB superó el tamaño del máster de 0.339995 MB porque el objetivo de 1.5 MB era holgado. No constituye reducción de peso ni entrega; no usar la compresión para inflar un máster que ya cumple objetivo.
- 56 pruebas aprobadas entre dos ejecuciones, no suite completa del repositorio. No se recuperaron todavía preproduce.py, syncav.py, orchestrator.py y demás módulos completos para sus regresiones locales, ni se comprobó una corrida remota de Actions (sin ejecuciones devueltas para el commit consultado). Pendientes prueba de sincronización audiovisual completa, preproducción, orquestador, regresiones históricas, rendimiento de 3–4 minutos y episodio anatómico real.

La demostración y los fixtures temporales no certifican precisión científica, narración, identidad, derechos ni acabado profesional. No publicar fuentes tipográficas, ni material de clientes. Mantener versión candidata hasta satisfacer los controles.

## Verificación complementaria — 2026-12-02

La consulta por listado de ejecuciones de rama recuperó CI exitoso del commit ae2b2279b9d44fc66dd784be81217c080df6bde2, run [46927259975](https://github.com/JanGP17/Anato-Master/actions/runs/46927259975), job 143625413348. Logs: 98 pruebas, 65.159 s, OK, incluyendo dos de orquestador, tres de preproducción y cuatro de syncav (incluida test_animated_word_retime y la dependencia de render). No sumar estas 98 a las 56 locales, pues hay pruebas coincidentes. Este resultado cubre la candidata hasta animación tipográfica; no las incorporaciones posteriores de presets, selector o prueba integrada. La consulta por SHA 659d126cc8fd84048e034258080e332a67ed5bf3 no devolvió ejecuciones; no declarar aprobado el CI de la punta actual.

Prueba complementaria ejecutada desde el contenedor ChatGPT: 35 repeticiones de 6 segundos del demo sintético ya codificado, concatenación sin recodificar con FFmpeg, audio de tono AAC de 210 segundos. Resultado MP4: 1920×1080, 24 FPS CFR, 5040 fotogramas decodificados, duración video y audio 210.000 s, tamaño 11966952 bytes. Error máximo PTS 0.000000334 s; hash de pista AAC idéntico a referencia; decodificación completa con -xerror exit 0. Ensamblaje 0.68 s y decodificación 7.17 s en el entorno de prueba. Este ensayo verifica continuidad y ensamblaje largo de clips ya renderizados, no rendimiento de composición de 5040 fotogramas únicos ni calidad clínica. No utilizar estos tiempos o tamaño como estimación de un episodio anatómico real.

Quedan pendientes CI sobre la revisión final, rendimiento de composición real, y episodio de 3–4 minutos con guion, audio, identidad y recursos verificados. No promover ni mezclar la rama estable hasta completar estos controles.
