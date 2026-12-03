# Anato Motion 0.3.0-dev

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
