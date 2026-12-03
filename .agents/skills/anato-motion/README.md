# Anato Motion 0.17.0-dev

Skill independiente dentro del repositorio de Anato Master. Ejecutable localmente, sin Codex, Remotion ni servicios generativos. El núcleo de composición requiere Python >=3.10 y FFmpeg/FFprobe con libvpx-vp9 y libx264. El prototipo de personaje R07 añade VTK, NumPy, SciPy, Pillow y un contexto OpenGL offscreen funcional.

## Render original R07
Copiar `models/personaje_r07.py` a una carpeta nueva y ejecutarlo allí. `--preview` solo produce PNG/JPEG. Sin argumentos produce un WebM transparente de 144 frames a 24 FPS y cuatro muestras PNG. El prototipo original no incluye CLI para acciones alternativas, rig universal ni exportación FBX. No ejecutar dentro de un respaldo aprobado.

## Puente a Anato Master
Preparar el proyecto abierto con `proyecto.json` (cliente, total_frames y fondo), `originales/`, y una especificación JSON como la siguiente. Las rutas son relativas al proyecto; el fondo debe corresponder a su identidad y ser PNG/JPEG. La resolución del clip final es 1920x1080 a 24 FPS; el recurso de origen conserva su resolución nativa. La posición y el tamaño de la figura son explícitos. Los frames siguen inicio inclusivo, fin exclusivo.

```json
{
  "scene_id": "M01", "resource_id": "motion_r07", "client": "demo",
  "start": 0, "end": 144, "rect": [920,60,960,960],
  "alpha": "originales/personaje.webm", "background": "originales/fondo.png",
  "code": "originales/personaje.py", "source": "Modelo 3D propio",
  "model_version": "R07", "license": "propia", "attribution": "Anato Motion",
  "rights": "AUTORIZADO"
}
```

```bash
python scripts/bridge.py /ruta/proyecto /ruta/spec.json
```

La salida `clips/M01_motion.mp4` es una escena sin audio prerenderizada, compatible con el contrato de clips de Anato Master. `evidencias/M01_motion.json` contiene hashes y los objetos `recurso` y `escena` propuestos; comprobarlos y vincularlos a `recursos.json` y `escenas.json`, respetando IDs existentes, dependencias, cues y revisión. No se alteran manifiestos ni se certifica QA. Rechaza proyectos cerrados, candidatos existentes, QA existente, rutas externas, derechos no autorizados, duración incorrecta y falta de transparencia. No reutilizar bancos particulares de otros clientes.

Fases futuras: API de acciones y rig reutilizable, expresiones y manos, cuerpo y ropa, biblioteca de acciones clínicas, escenarios y anatomía, composiciones con fondos dinámicos y capas nativas. No están implementadas en esta versión.

## Character Engine 0.2

```bash
python scripts/character.py profiles/presenter.json demo/presenter_nuevo
python scripts/character.py profiles/patient.json demo/patient_nuevo
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Los perfiles admiten `id`, `seconds` (2–12, entero), `size` (480/540/720/900/1080), `camera` (`waist`, `full`), `action` (`idle`, `explain`, `present`), `expression` (`neutral`, `friendly`) y `palette` (`skin`, `hair`, `jacket`, `trim`, `cuffs`, `shirt`, `pants`; #RRGGBB). Los valores omitidos reciben defaults. Las acciones derivan de la animación R07, escalada temporalmente a la duración solicitada; no hay locomoción ni IK. Se crea un directorio nuevo con WebM, tres muestras y manifiesto con configuración efectiva y SHA-256 del video y código. Se verifican FPS, duración exacta, PTS y alfa efectivo de cada frame. No hay escritura al importar. La geometría se crea una vez por instancia y puede renderizarse en cualquier instante; no cambia las geometrías del R07 conservado.

Para integrar, copiar el WebM, ambos archivos de código, el perfil y manifiesto; usar `bridge.py` con el código de geometría como `code`. Tras revisar su informe, añadir el perfil, manifiesto, CLI y copia del puente a las dependencias de escena para que el hash de Anato Master cubra toda la receta. Mantener el material privado fuera de GitHub. El puente sigue limitado a fondo fijo. La paleta no cambia morfología; el rostro y manos conservan límites del modelo R07. Las pruebas VTK son optativas y requieren contexto offscreen; las demás no requieren VTK.

## Motion Engine 0.3 (experimental)

Las acciones nuevas `walk`, `limp`, `point` y `knee_discomfort` se calculan mediante `models/motion_engine.py`, separadas de la geometría. La marcha tiene un ciclo continuo de apoyo y balanceo con anclaje del pie en coordenadas del mundo y una solución de dos segmentos de longitud fija para cada rodilla. `limp` modifica los tiempos de apoyo y la altura del pie; es una aproximación expresiva, no una marcha patológica validada. El gesto de señalar usa flexión diferencial de dedos; la molestia combina flexión de piernas, inclinación y cambios faciales. No existe todavía IK de brazos, colisión entre ropa/manos, rig universal ni contacto con objetos. El personaje mantiene sus proporciones estilizadas. Las acciones `walk`, `limp` y `knee_discomfort` exigen cámara `full`.

```bash
python scripts/character.py profiles/walk.json demo/walk_nuevo
python scripts/character.py profiles/limp.json demo/limp_nuevo
python scripts/character.py profiles/point.json demo/point_nuevo
python scripts/character.py profiles/knee_discomfort.json demo/knee_discomfort_nuevo
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Para reducir el coste de prueba se usaron perfiles de 2 s, 480 x 480 y 24 FPS. Cada recurso mantiene alfa verificado por fotograma; los clips de composición tienen 1920 x 1080 y 24 FPS, pero esto no aumenta el detalle nativo. Las demos no tienen audio. Se vectorizó el cálculo de superficies y se reutiliza la topología por instancia. La comparativa muestra cuatro escenas consecutivas (192 frames). La revisión visual detectó oclusión parcial de manos en la postura de molestia, gestos todavía rígidos y falta de rotación del pie durante la marcha; no son recursos clínicos aprobados. La marcha usa cámara de seguimiento; no equivale a desplazamiento en un escenario fijo ni a una simulación física. Sentarse, levantarse, interacciones y expresiones avanzadas siguen pendientes. Las acciones anteriores se conservan.

Al usar el puente, añadir también `motion_engine.py` y los archivos de configuración/manifiesto a las dependencias. No modificar proyectos cerrados. Las pruebas del motor son deterministas; no sustituyen la inspección visual y revisión clínica.

## Motion y Expression Engine 0.4 (experimental)

Se añaden `sit`, `stand`, `sit_stand` y `balance_recovery`, con cámara `full` obligatoria. Una silla geométrica aparece únicamente en las tres acciones sentadas. La cadera se desplaza hacia el asiento y los pies conservan su anclaje; las rodillas se calculan por IK de dos segmentos. La recuperación del equilibrio utiliza un paso posterior preprogramado, no física ni fuerzas medidas. La acción `knee_discomfort` ajusta el objetivo manual mediante la transformación inversa del torso. No hay detección de colisiones ni IK de brazos; el contacto, las deformaciones de ropa y las expresiones siguen siendo cualitativos.

`models/expression_engine.py` añade `pain`, `effort`, `surprise` a `neutral` y `friendly`; controla apertura ocular, curvas de cejas, comisuras y apertura de boca. Los estados corporales pueden activar estas expresiones. No es sincronización labial, diagnóstico ni simulación facial anatómica. Las tres expresiones nuevas tienen perfiles de muestra con cámara `waist`.

```bash
python scripts/character.py profiles/sit_stand.json demo/sit_stand_nuevo
python scripts/character.py profiles/balance_recovery.json demo/balance_nuevo
python scripts/character.py profiles/pain.json demo/dolor_nuevo
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Para reproducir la comparativa en un directorio demo nuevo, renderizar los perfiles `sit_stand`, `balance_recovery`, `knee_discomfort`, `pain`, `effort`, `surprise` con esos nombres de carpeta; ejecutar `python scripts/demo_v004.py demo`. Los seis clips de origen tienen 480×480, 24 FPS y alfa verificado; la comparativa de 312 fotogramas (13 s) se compone con el puente a 1920×1080, sin audio. El aumento de tamaño no añade detalle. Las acciones `sit` y `stand` se probaron matemáticamente; el ciclo conjunto `sit_stand` fue renderizado. 15/15 pruebas locales pasaron, incluida VTK. La revisión de muestras es visual, no validación clínica. No se ha ejecutado un episodio completo de Anato Master con esta versión.

Al integrar, conservar también `expression_engine.py`, `motion_engine.py`, el perfil efectivo, el manifiesto y los archivos de geometría y CLI como dependencias; conservar la transparencia original y revisar contacto, rostro, encuadre y fluidez. No sustituir recursos finales con estas pruebas de resolución reducida. El puente de fondo fijo permanece sin cambios. Próxima fase: Environment Engine e interacción con objetos, conservando revisión independiente de movimiento y expresión.

## v0.5.0-dev — Environment Engine

Tres escenarios procedimentales en VTK: `clinic`, `home`, `court`. El personaje y los objetos comparten un renderizador y coordenadas 3D. El personaje R07/R04 se conserva sin cambios; se reutilizan sus movimientos. La cámara del contexto sustituye el encuadre individual. Mobiliario estático, marcas de piso planas y sombra de contacto aproximada. La silla existente del motor corporal se conserva para sentarse/levantarse. No existe colisión, física de contacto, dinámica de tejidos ni simulación clínica. El escenario no es una imagen generada.

```bash
python scripts/environment.py profiles/environment_clinic.json salida_clinica
python scripts/environment.py profiles/environment_home.json salida_casa
python scripts/environment.py profiles/environment_court.json salida_cancha
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Render nativo 1280×720, escalado Lanczos a 1920×1080 CFR 24 FPS, H.264 sin audio. La transparencia de los personajes aislados sigue a cargo de `character.py`; el contexto es opaco intencionalmente. Cada salida incorpora muestras y un manifiesto SHA-256. En Anato Master usar como clip prerenderizado nuevo, previa revisión y registro de recurso, dependencias, identidad y tiempos; no pasar por `bridge.py` que exige alfa ni marcar QA automáticamente. Los perfiles y fuentes del motor deben acompañar el clip. La primera prueba no modifica ni ejecuta el orquestador de Anato Master.

Evidencia local: 18/18 tests con VTK habilitado, tres clips, 168 fotogramas en total, decodificación completa y metadatos comprobados. La silla tiene contacto visual ilustrativo y las manos/rostro conservan las limitaciones de v0.4. Ninguna escena equivale a una evaluación médica. El siguiente paso es una escena multi-personaje con puntos de interacción, límites y poses verificables.

## Interaction Engine 0.6.0-dev
Dos instancias independientes del personaje comparten cámara, luces y profundidad de un escenario clínico. `models/interaction_engine.py` calcula la coreografía, transforma coordenadas locales/mundiales y resuelve cinemática inversa de dos segmentos del brazo izquierdo del examinador. `models/character_geometry.py` admite renderer y ventana compartidos, raíz por instancia y estados de pose explícitos; la API anterior permanece disponible. El personaje sentado mantiene su silla dentro de su raíz. Los perfiles de personaje existentes permanecen intactos.

```bash
python scripts/interaction.py profiles/interaction_clinic.json demo/nueva_interaccion
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Prueba local: 21/21 pruebas (incluye VTK), clip de 72 frames a 24 FPS, render nativo 960×540, MP4 H.264 1920×1080, decodificación completa. La prueba de brazo valida longitudes y la disminución de distancia al objetivo, no colisión ni contacto real; la escena muestra aproximación a rodilla. El modelo conserva el estilo y morfología anteriores con paletas diferentes. No existe simulación física ni validación clínica. La postura puede presentar proximidad de cabezas y manos. Para usar en producción revisar el clip completo, registrar fuente/licencia y copiar perfil, código, manifest y clip al proyecto privado de Anato Master, vincular manualmente la escena prerenderizada y ejecutar su auditoría. No hay integración automática de esta nueva escena con el orquestador; el puente de alfa anterior no aplica a un contexto opaco. No promover a estable sin CI y producción real.

## Anatomy Engine v0.7.0-dev

Ejecutar `python scripts/anatomy.py profiles/anatomy_knee.json SALIDA_NUEVA` con Python, VTK, NumPy, Pillow y FFmpeg/FFprobe locales. La salida es un clip opaco prerenderizado FHD/24, nativo 1280×720, con 120 fotogramas para el perfil de cinco segundos; no se genera audio. La geometría es propia, aproximada, con diez estructuras independientes. Las superficies óseas se extraen de uniones implícitas de elipsoides; los meniscos son cuñas curvas; los haces ligamentarios actualizan extremos en coordenadas locales. El movimiento es una flexión de 0–45° alrededor de un eje fijo, con desplazamiento patelar cualitativo, órbita de cámara y revelado por transparencia. No representa la cinemática real de seis grados de libertad, deformación meniscal, tensión medida, contactos ni colisiones. No es anatomía clínica validada. Las referencias conceptuales son [Knee](https://www.ncbi.nlm.nih.gov/books/NBK500017/) y [Knee Patella](https://www.ncbi.nlm.nih.gov/books/NBK519534/), StatPearls; no se incorporan imágenes de terceros.

Para integrar el clip, revisar el video y los anclajes, registrar el recurso propio y vincularlo como escena prerenderizada de una revisión nueva de Anato Master, conservando perfil, código y manifest. La compatibilidad de formato y decodificación se ha comprobado mediante `bridge.video` y FFmpeg. No se ha realizado una producción anatómica completa con este módulo ni la transición desde un personaje. No vincular sin revisión visual y anatómica. Las pruebas opcionales VTK requieren `ANATO_TEST_VTK=1`. Resultado local: 25 pruebas aprobadas, incluidas las cuatro nuevas. No promover a estable hasta completar validación remota y revisión clínica.

## Cinematic Engine 0.8

`python scripts/cinematic.py profiles/cinematic_knee.json demo/nueva` produce una escena de seis segundos con personaje en contexto doméstico, cámara continua, revelado de rodilla registrada en el mismo mundo 3D y flexión/extensión ilustrativa. Se conserva el punto de giro de la rodilla y se alinean los ejes sagitales de muslo y pierna al comenzar el revelado. Se desvanece el personaje y el escenario: **no** es un modelo corporal segmentado ni una disección de piel real. No representa una lesión específica ni permite inferir diagnóstico o fuerzas. El clip no tiene narración; debe revisarse y registrarse como escena prerenderizada de Anato Master, sin aprobar automáticamente QA ni modificar proyectos cerrados. No se añade un backend generativo.

Evidencia local: 29/29 pruebas con `ANATO_TEST_VTK=1 python -m unittest discover -s tests -v`; cuatro nuevas pruebas de registro, timeline, perfiles y render compartido. Demo real: 144 frames CFR 24, H.264, 1920×1080 (render nativo 960×540). La llamada de render se interrumpió tras exportar todos los frames y antes de escribir el manifiesto. Se recuperó el MP4 temporal con comprobación de número de frames, PTS y decodificación completa; manifestación registrada en `demo/knee_cinematic/manifest.json`. Validación clínica y de producción completa pendientes.

## Render Engine v0.9.0-dev

`python scripts/render_quality.py profiles/cinematic_knee.json SALIDA_NUEVA --quality studio` renderiza la escena cinematográfica en 1920×1080 nativos, CFR 24 FPS, H.264 CRF 15. `--quality preview` conserva 960×540 nativos y escala a FHD con Lanczos, CRF 17. El preset es optativo: no cambia el renderizador anterior, los proyectos ni las animaciones existentes. Ajusta tres luces de estudio y propiedades Phong de los actores sin alterar sus colores, opacidades, geometría o poses. Usa FXAA para suavizar bordes con MSAA desactivado y mantiene depth peeling para transparencias. No introduce materiales PBR, texturas nuevas, sombras físicas, simulación biomecánica ni un modelo anatómico validado. El resultado no es garantía de acabado cinematográfico. La escena sigue siendo opaca y sin narración; registrar y revisar antes de vincular como clip prerenderizado de Anato Master. No cambia QA ni cierra proyectos. Conservar código, perfil, manifiesto y evidencia de revisión.

Pruebas: `ANATO_TEST_VTK=1 python -m unittest discover -s tests -v`. 31 pruebas locales superadas, incluidas las nuevas de perfiles y render Full HD con revelado reproducible. La v0.8 superó CI remota; v0.9 pendiente de CI y de producción real. No confundir la validación técnica de píxeles y PTS con revisión clínica.

## Visual Engine v0.10.0-dev — primera etapa del acabado visual

`detail: "refined"` activa, de forma optativa, una geometría de personaje más elaborada. `classic` sigue siendo el valor por defecto. `models/visual_engine.py` construye la piel de cada mano mediante unión suave de campos implícitos de palma, pulgar y cuatro dedos; extrae una superficie cerrada con VTK Flying Edges y normales suavizadas. Los dedos siguen tres segmentos de longitud fija con flexión y separación programadas, y las uñas siguen el sistema local de la falange distal. Se actualizan las mallas en cada pose; no es skinning por pesos ni un rig facial completo. El rostro usa una nariz integrada, mejillas y mandíbula retocadas, contornos animados de párpados y cejas afinadas. Cabello paramétrico continuo, pliegues de mangas/torso y costuras geométricas, no textura PBR. Se mantienen las poses y los perfiles anteriores sin sustituir el modelo clásico.

```bash
python scripts/character.py profiles/refined_presenter.json SALIDA_REFINADA
python scripts/character.py profiles/classic_comparison.json SALIDA_CLASICA
python scripts/demo_refinement.py SALIDA_CLASICA/personaje.webm SALIDA_REFINADA/personaje.webm COMPARATIVA.mp4
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Prueba local: 36/36 pruebas, 5 nuevas (perfiles, longitudes, marco de uñas, dominio de muestreo, conectividad/cierre, render); 6 combinaciones de poses comprobadas para malla conectada sin bordes libres/no manifold. Dos clips nativos 1080×1080, 72 fotogramas cada uno a 24 FPS, alfa comprobado por frame. Comparativa FHD 72 fotogramas, 24 FPS, H.264 y decodificación completa. Integración de clip refinado comprobada con `bridge.compose` sobre fixture sintético FHD de 72 frames; no equivale a ejecución de un episodio completo ni revisión clínica. Para uso real conservar y registrar perfil, código y dependencias (`character_geometry.py`, `visual_engine.py`, `character.py`, `motion_engine.py`, `expression_engine.py`), manifest, animación, fondo y evidencia; revisar manualmente el clip y vincular a una revisión nueva. No marcar QA ni aprobar automáticamente.

Límites: manos y rostro estilizados; no existe colisión de dedos, piel realista, pelo por hebras, rig facial basado en músculos ni tela física. El modo refinado ha sido probado en personaje aislado y el puente alfa; no se habilita de oficio en Cinematic Engine ni se certifican escenas multipersonaje refinadas. Mobiliario, anatomía, texturas y materiales físicamente realistas quedan para otra etapa. La v0.9 superó CI remota; v0.10 pendiente de CI. No promover a estable por estas pruebas.

## Portrait Engine v0.11.0-dev — rostro, proporciones y cabello

El perfil optativo `detail: "portrait"` conserva las manos de malla continua y los movimientos de `refined`. Reduce el ancho y la altura de la cabeza 9 % y la profundidad 6 % sin modificar los segmentos de las extremidades ni las poses; modifica las mejillas, mandíbula, nariz, proporciones de los ojos y contornos de párpados, y reduce la amplitud de sonrisa. El cabello usa una unión suave volumétrica entre el casquete y un copete orientado, extraída con VTK Flying Edges y suavizada. No se usan imágenes, modelos externos ni texturas. El material facial es Phong con mayor componente ambiental. Los perfiles `classic` y `refined` se conservan.

```bash
python scripts/character.py profiles/portrait_presenter.json SALIDA_NUEVA
python scripts/character.py profiles/portrait_full.json SALIDA_CUERPO_COMPLETO
python scripts/demo_portrait.py VIDEO_REFINADO_V010.webm SALIDA_NUEVA/personaje.webm COMPARATIVA.mp4
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Evidencia local: 41 pruebas superadas (5 nuevas); malla de cabello conectada y cerrada sin aristas libres/no manifold; continuidad de coordenadas faciales, cierre geométrico de contornos de párpados y render VTK determinista. Dos clips 1080×1080 nativos, 72 y 48 fotogramas, 24 FPS, alfa verificado en todos los frames. Comparativa FHD de 72 frames con clip refinado v0.10, misma pose y paleta. El clip de 72 frames se compuso con el puente existente en un fixture de Anato Master. No equivale a un episodio completo ni a una auditoría clínica. Conservar también `portrait_engine.py` y todas las dependencias del manifiesto en los proyectos privados. La v0.10 superó CI; v0.11 pendiente de validación remota. La geometría del torso y extremidades no cambia; el ajuste de proporción se limita a cabeza y ojos. No es un rig facial muscular, pelo por hebras, textura de piel ni simulación física. El modo portrait es experimental, probado como personaje aislado; no se activa automáticamente en escenas clínicas. No promover a estable sin pruebas de producción.

## Body Engine v0.12.0-dev — continuidad corporal y vestimenta

`detail: "tailored"` conserva el rostro, cabello y manos de `portrait`. Añade dos superficies implícitas animadas independientes: una chaqueta con torso y mangas fusionados, y un pantalón con cintura y piernas fusionadas. Los campos se reconstruyen desde las coordenadas de la pose existente; el dominio se verifica antes de extraer la malla con Flying Edges y suavizar normales. Los puños, cuello, camisa, cinturón y calzado continúan como piezas independientes. Las zapatillas tienen puntera redondeada, suela aplanada y cordones geométricos ligados a la posición del tobillo. No se modifican las trayectorias de Motion Engine ni los perfiles anteriores. El modo por defecto sigue siendo `classic`.

```bash
python scripts/character.py profiles/portrait_walk_comparison.json SALIDA_ANTERIOR
python scripts/character.py profiles/tailored_walk.json SALIDA_NUEVA
python scripts/demo_body.py SALIDA_ANTERIOR/personaje.webm SALIDA_NUEVA/personaje.webm COMPARATIVA.mp4 --frames 48
python scripts/character.py profiles/tailored_sit_stand.json SALIDA_SILLA
ANATO_TEST_VTK=1 python -m unittest discover -s tests -v
```

Validación local: 46 pruebas superadas con VTK habilitado (5 nuevas); dominio de las mallas comprobado en tres tiempos de las ocho acciones; chaqueta y pantalón conectados y sin aristas libres/no manifold en cuatro poses muestreadas. La v0.11 superó CI remota. Las pruebas no garantizan que no haya intersecciones, artefactos ni deformaciones poco naturales en cualquier pose. No hay simulación física de telas, skinning por pesos, colisiones ni materiales PBR; la anatomía y la marcha siguen siendo ilustrativas. El mayor coste de recomputar campos requiere render por bloques cuando sea necesario. Preservar el perfil, código (`body_engine.py` además de las dependencias anteriores), manifiesto y revisión visual antes de usar un recurso. No activar de oficio este perfil en escenas con múltiples personajes ni en episodios cerrados. Validación remota v0.12 pendiente.

## Material Engine 0.13 (experimental, optativo)

Usar `material: "studio"` junto a cualquier perfil de personaje existente. El valor predeterminado `original` conserva el sombreado histórico. Los perfiles `profiles/material_original.json` y `profiles/material_studio.json` comparan la misma malla `tailored`, pose, paleta y cámara. `models/material_engine.py` aplica patrones procedurales GLSL en coordenadas locales de la malla, reflejos Phong diferenciados y una iluminación de tres puntos en el renderizador aislado. No utiliza imágenes externas, mapas UV, PBR, normal maps ni simulación de sombras físicas. Las superficies que se regeneran al animar pueden mostrar desplazamiento del patrón; inspeccionar el clip completo. El motor compartido conserva sus luces de escenario. La clasificación se basa en coincidencia exacta de colores de la paleta; usar colores distintos para materiales distintos. Se conservan la geometría y las poses. El canal alfa no se modifica deliberadamente. Mantener todos los módulos dependientes y el perfil en el respaldo.

```bash
python scripts/character.py profiles/material_original.json salida_original
python scripts/character.py profiles/material_studio.json salida_studio
python scripts/demo_material.py salida_original/personaje.webm salida_studio/personaje.webm comparativa.mp4 --frames 48
```

Pruebas: `ANATO_TEST_VTK=1 python -m unittest discover -s tests -v` con VTK y OpenGL operativos. No declarar acabado fotorrealista, certificación física o validación clínica.

## Morphology Engine v0.14 (experimental)
Perfiles `morph_slender`, `morph_athletic`, `morph_older` mediante el CLI de `character.py`. `morphology` vale `standard` por defecto; las variantes requieren `detail: "tailored"` y una acción individual admitida (`idle`, `explain`, `present`, `walk`, `limp`, `point`). La geometría de base y los materiales se conservan. Cada variante aplica proporciones de cuerpo y cabeza, deformación localizada de mandíbula/nariz y un peinado volumétrico; la variante mayor añade gafas modeladas. La apariencia de edad es estilizada y no simula envejecimiento fisiológico. El escalado no uniforme se ancla al plano de apoyo nominal; no garantiza longitudes biomecánicas en coordenadas del mundo. Se bloquean escenas compartidas y posturas sentadas no registradas para evitar desalineación con otros objetos y anatomía interna. No afirmar compatibilidad universal. No se han incorporado nuevas tipologías de prendas, personajes femeninos ni infantiles.

Ejemplo: `python scripts/character.py profiles/morph_older.json demo/older_new`.
La comparativa se reproduce con `python scripts/demo_morphology.py demo/slender/personaje.webm demo/athletic/personaje.webm demo/older/personaje.webm demo/comparativa_nueva.mp4`. Los recursos de prueba son 540×540 nativos, 2 s y 24 FPS; la comparativa es FHD. Conservar el código, el perfil y los manifiestos. Revisar los movimientos y el encuadre antes de integrar un recurso como clip en Anato Master. El aspecto del personaje sigue siendo estilizado.

## v0.15.0-dev — Natural Motion

`motion_style: "natural"` es optativo. Conserva el estilo `classic` como predeterminado. Admite acciones aisladas idle, explain, present, walk, limp y point. No se habilita para mundos compartidos, sillas ni exploraciones clínicas hasta verificar los contactos.

La marcha utiliza interpolación quintica para el desplazamiento del pie, elevación con derivadas nulas en el contacto, postura menos agachada y brazos pendulares de segmentos constantes. Se añaden movimientos secundarios de cabeza y dedos, y parpadeo asimétrico en tiempo real. No es una simulación dinámica del centro de masa, ni certifica una marcha clínica. La demostración conserva el perfil atlético de la v0.14, a 540×540 nativos, 48 frames por variante, composición FHD/24. No se han renderizado clips completos de los otros gestos nuevos.

Render: `python scripts/character.py profiles/athletic_natural_v015.json demo/natural_new`. Para entornos con límite de ejecución, `python scripts/render_frames.py profiles/athletic_natural_v015.json demo/frames_new 0 16` y repetir con 16–32, 32–48; codificar la secuencia PNG con FFmpeg libvpx-vp9 yuva420p a 24 FPS, 48 frames. Verificar mediante bridge.video y bridge.check_alpha. No sobrescribir resultados. La comparación usa el original v0.14 verificado.

Evidencia: suite CPU 59 casos, 43 aprobados y 16 omitidos (VTK opcional); tras la última corrección de altura, seis pruebas nuevas aprobadas, incluida la prueba VTK. El intento de ejecutar toda la suite VTK simultáneamente con renders excedió el límite y no se certifica. Ver logs. Validación remota pendiente.

## v0.16.0-dev — Environment Studio

Se añade un decorador optativo de escenarios; los presets y la implementación v0.5 no cambian. `scripts/environment_studio.py` admite una ficha con `environment`, `character`, `style: classic|studio`. Los tres perfiles studio incluyen consultorio, vivienda y cancha. El decorador construye mallas de mobiliario con biseles redondeados y normales suaves, añade ventana, armarios, suministros, lavabo con depresión visual y estructura de camilla, almohadones, libros y marcos, protecciones deportivas y marcas planas en el suelo. Ajusta iluminación de tres puntos y añade sombras elípticas estáticas aproximadas debajo de algunos muebles. No usa imágenes, texturas externas ni simulación física de sombras. No modifica la geometría del personaje ni la silla de contacto. No permite morfologías no estándar o motion_style natural hasta recalibrar contactos.

Ejemplo: `python scripts/environment_studio.py profiles/studio_clinic.json demo/clinic_new`. Usar `--fhd` para solicitar render nativo FHD (la demo se verificó a 960×540 nativos, no a FHD nativo). Para reproducir la demostración, renderizar los perfiles `classic_clinic_v016`, `studio_clinic`, `studio_home`, `studio_court` en carpetas con el mismo nombre dentro de un directorio nuevo, luego `python scripts/demo_environment_studio.py directorio`; la comparación generada por ese script no incluye los rótulos adicionales de la demo entregada. Los cuatro clips tienen 48 frames, la comparación 48, el montaje de tres entornos 144. Salida 1920×1080/24, H.264 y sin audio. Se verificó conteo, PTS y decodificación; aún se requiere revisión visual y registro de escena y derechos en Anato Master. La escena completa puede usarse como clip prerenderizado según el contrato de Anato Master; no se ha ejecutado el orquestador completo en esta revisión. No usar el puente de alfa para un entorno opaco.

Evidencia: 6/6 pruebas nuevas, incluidas dos VTK; suite general 65 casos, 47 aprobados y 18 omitidos por VTK opcional. CI v0.15 superada (run 47078412606). Se conserva el diseño estilizado, las poses y los contactos aproximados anteriores. Las sombras no son físicamente trazadas, los objetos siguen estáticos y el personaje no tiene simulación de colisión con mobiliario. La validación remota v0.16 está pendiente al empaquetar.

## Anatomy Engine Studio v0.17
Modelo didáctico opcional `detail: studio` de rodilla. El modelo anterior permanece intacto en `models/anatomy_engine.py`. Ejecutar `python scripts/anatomy_studio.py profiles/anatomy_studio_v017.json DIRECTORIO_NUEVO` para generar 96 fotogramas a 1920×1080 nativos, 24 FPS; `--preview` reduce la resolución nativa a 960×540. Para comparación, utilizar `profiles/anatomy_classic_v017.json`, con la misma cámara, iluminación y timeline. El modo Studio contiene 13 estructuras/grupos independientes, incluyendo colaterales medial y lateral y volumen distal del cuádriceps, refinamiento de huesos y meniscos redondeados con cuernos afinados. Los extremos de las fibras se actualizan con la transformación rígida tibial. No modela raíces meniscales, cartílago articular independiente, cápsula completa, inserciones métricas, contracción muscular ni contacto físico; no se certifica anatomía, biomecánica ni diagnóstico. Las referencias generales (no mallas copiadas) se registran en el manifiesto del render: https://www.ncbi.nlm.nih.gov/books/NBK500017/, https://www.ncbi.nlm.nih.gov/books/NBK570163/, https://pmc.ncbi.nlm.nih.gov/articles/PMC9463428/. Revisar visualmente cada escena y validar anatomía con fuentes pertinentes antes de usarla en producción clínica. Para Anato Master, vincular el clip prerenderizado FHD como escena de una revisión abierta con sus dependencias, inventario y manifiesto; no modificar el guion ni QA.
Pruebas locales: `ANATO_TEST_VTK=1 python -m unittest discover -s tests -p test_anatomy_detail.py -v` (5 aprobadas); suite general sin VTK: 70 ejecutadas, 50 aprobadas, 20 omitidas. Dos clips FHD nativos de 96 fotogramas y comparativa FHD de 96 fotogramas decodificados. El orquestador completo no se ejecutó en esta fase.
