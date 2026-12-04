---
name: anato-motion
description: Construye y anima personajes, anatomía y escenarios 3D mediante código, renderiza recursos transparentes e integra clips verificados en Anato Master Chat Native. No depende de Codex, Remotion ni generación de imágenes por fotogramas.
---
# Anato Motion · 0.30.1-dev

Motor experimental independiente, compatible con Anato Master 0.12.0-rc.1. Conservar siempre código, versión, parámetros y originales. La referencia estética orienta el modelado, no sustituye la geometría. No usar IA generativa para simular el render programático.

## Flujo
1. Recuperar el modelo y registrar versión, acción, duración, cámara y licencia. Modelar y animar con Python/VTK, NumPy y SciPy; para R07, usar `models/personaje_r07.py` en una carpeta nueva. No confundir este prototipo con un rig de producción o anatomía validada.
2. Renderizar con alfa real a 24 FPS. El contrato inicial acepta WebM VP9 con transparencia efectiva en cada fotograma y duración exactamente igual al intervalo de escena. Verificar expresiones, manos, movimientos, artefactos y encuadre.
3. Dentro de una revisión nueva del proyecto Anato Master, preparar el fondo fijo del perfil y copiar WebM, código y especificación. Ejecutar `python scripts/bridge.py PROYECTO ESPECIFICACION.json`. Consultar README para el contrato. El puente devuelve un recurso y una escena propuestos, nunca los vincula automáticamente ni modifica audio, guion, cues o QA.
4. Revisar la escena y sus hashes; vincular los registros a los manifiestos de la revisión solo tras comprobar el inventario y tiempos reales. Usar el flujo nativo de Anato Master para montaje, sincronización, exportación y auditoría. Mantener original transparente y código en el respaldo privado.

## Límites de 0.1.0-dev
Solo composición prerenderizada con fondo fijo, no capas de video nativas de Studio ni biblioteca clínica automatizada. El modelo R07 es experimental, no una certificación de anatomía ni de biomecánica. No publicar datos ni recursos privados de clientes. No promover a estable sin CI y producción real aprobada.

## Character Engine 0.2
Para una animación de personaje nueva, usar `scripts/character.py PERFIL.json DIRECTORIO_NUEVO`. Consultar los perfiles sintéticos y `README.md`. Configurar cámara, acción, expresión, paleta, tamaño y duración. Mantener el R07 original intacto. La geometría es reutilizable y el motor crea instancias aisladas; no es un rig universal ni una biblioteca clínica completa. Preservar configuración, manifiesto, WebM, código del motor, geometría y puente en el proyecto privado. Añadir todos esos archivos a las dependencias de la escena en Anato Master. No confundir la aprobación de QA técnico con validación visual o anatómica.

## Motion Engine 0.3
Para caminar, marcha asimétrica, señalar o expresar molestia de rodilla, usar los perfiles `walk`, `limp`, `point`, `knee_discomfort` con el CLI de Character Engine. Recuperar también `models/motion_engine.py`. Mantener el código y todos los manifiestos privados al integrar la escena. Validar postura, manos, apoyo y encuadre visualmente; las acciones son aproximaciones cualitativas, no una simulación biomecánica ni una biblioteca clínica aprobada. Los perfiles de prueba son 480 x 480, 2 s, 24 FPS; el clip integrado es FHD. No sustituir recursos finales de alta calidad por perfiles de prueba. Sentarse, levantarse, colisiones e interacciones quedan pendientes.

## Motion y Expression Engine 0.4
Usar perfiles `sit`, `stand`, `sit_stand`, `balance_recovery`, `pain`, `effort`, `surprise` cuando corresponda a la escena, y el CLI existente. Incluir `models/expression_engine.py` entre las dependencias. La silla se renderiza junto con las acciones sentadas; no es un escenario completo. Revisar la postura, el contacto de manos y objetos y el rostro; no afirmar simulación física, contacto exacto, sincronización labial ni validación clínica. Las demos 480×480 son prototipos; la composición FHD no recupera detalle. Conservar las acciones y perfiles anteriores. Leer README para reproducir las seis demostraciones con el puente.

## Environment Engine v0.5 (experimental)
Usar `scripts/environment.py PERFIL SALIDA_NUEVA` con los perfiles `profiles/environment_*.json`. Consultorio, sala y cancha son geometrías propias VTK, no imágenes ni video neuronal. Mantener `character.py` para personajes transparentes. Los clips de contexto son opacos prerenderizados FHD/24 (nativos 720p) y se vinculan manualmente al proyecto nuevo de Anato Master después de comprobar recursos, hashes, tiempos y QA. No reutilizar un clip de otro cliente sin autorización. Conservar fuentes, perfil, manifest y evidencia; no sobrescribir salidas ni proyectos cerrados. Los contactos y las sombras son aproximados, el mobiliario es estático; revisar visualmente cada postura, no declarar física validada. Ejecutar las pruebas y verificar el MP4 completo antes de entregar.

## Interaction Engine v0.6 (experimental)
Usar `scripts/interaction.py profiles/interaction_clinic.json SALIDA_NUEVA`. El motor añade dos instancias de Character Engine a un único renderer VTK con transformaciones separadas; calcula la aproximación de una mano a la región de la rodilla y conserva las longitudes de los segmentos de ese brazo mediante cinemática inversa. El perfil solo admite duración (3–8 s), IDs distintos y paletas por actor. La postura del paciente es sentada; no es un examen físico validado ni hay colisiones, fuerzas, contactos certificados o sincronización labial. Revisar oclusiones y anatomía antes de usar. El clip opaco FHD/24 (960×540 nativo) se vincula manualmente como escena prerenderizada en una revisión nueva, con todas las fuentes, perfil y manifest. Preservar los proyectos cerrados. No usar imágenes generadas ni servicios externos para sustituir el render.

## Anatomy Engine v0.7 (experimental)
Usar `scripts/anatomy.py profiles/anatomy_knee.json SALIDA_NUEVA`. Genera una escena tridimensional de rodilla propia con diez estructuras, flexión de eje fijo, desplazamiento patelar aproximado, fibras con extremos actualizados y transparencia de planos profundos. Es una representación cualitativa, no una malla médica validada ni simulación de fuerzas, colisiones o deformaciones reales. Revisar las inserciones, oclusiones, materiales y orientación antes de incorporar a un episodio. Conservar el código, perfil, manifest y fuentes; vincular manualmente como clip opaco prerenderizado FHD/24 en una revisión nueva. No generar imágenes para sustituir el modelado ni afirmar validación clínica. El siguiente desarrollo deberá incorporar mallas anatómicas de procedencia comprobada y transición desde el personaje.

## Cinematic Engine 0.8

Usar `scripts/cinematic.py PERFIL SALIDA` con `profiles/cinematic_knee.json` como ejemplo. Cámara continua y registro de un modelo de rodilla respecto al pivote y ejes de la pierna. La transición usa desvanecimiento del contexto, no piel anatómica segmentada. Mantener explícita la naturaleza cualitativa del modelo, no confundir con una lesión demostrada ni una simulación clínica. Revisar alineación, oclusión, encuadre, continuidad y referencias; vincular solamente como clip prerenderizado revisado, sin saltar el QA de Anato Master. No sobrescribir salidas ni alterar versiones cerradas.

## Calidad de render v0.9
Para escenas Cinematic nuevas, usar `scripts/render_quality.py PERFIL SALIDA_NUEVA --quality studio` cuando el entorno permita render nativo Full HD a 24 FPS. `preview` es solo un preset de prueba explícito con escala posterior; no degradar silenciosamente la entrega. Mantener geometrías y animaciones originales, verificar transparencias, encuadre, anatomía y decodificación, guardar manifest. Iluminación Phong y FXAA no equivalen a PBR, texturas o sombras físicas. No sustituir la versión previa ni declarar aprobación de calidad visual o clínica automáticamente. Consultar README. Las escenas opacas se vinculan como clips prerenderizados, no mediante el puente alfa.

## Realismo visual v0.10 (experimental)
Para personajes aislados nuevos, `scripts/character.py profiles/refined_presenter.json SALIDA_NUEVA` activa `detail: "refined"`: manos de superficie implícita continua, cinco dedos con segmentos de longitud fija, uñas locales, nariz integrada, párpados animados y pliegues geométricos. El valor por defecto sigue siendo `classic`; no cambiar proyectos existentes ni escenas aprobadas. Conservar `models/visual_engine.py` junto a todos los módulos de personaje y el manifiesto. Revisar visualmente manos, cara, ropa y movimiento; no declarar realismo físico ni clínico por conectividad de malla o pruebas automáticas. Para integración en Anato Master usar el puente alfa, registrar manualmente todas las dependencias y aplicar su QA. No usar imágenes generadas como sustituto de geometría. No activar automáticamente el refinamiento en escenas opacas, cinematográficas o multipersonaje sin pruebas específicas. Consultar README para reproducir la comparativa.

## Refinamiento de retrato v0.11
Usar `detail: "portrait"` solo como opción experimental autorizada. Leer la sección Portrait Engine de README.md. Mantener los perfiles clásicos, geometría, movimientos y manos anteriores. Conservar `portrait_engine.py` junto con las dependencias, configuración, clip y manifiesto; verificar alfa, fotogramas, encuadre, expresiones y compatibilidad antes de vincularlo a Anato Master. No confundir la nueva superficie capilar y proporción cefálica con anatomía clínica o simulación de pelo; no habilitar automáticamente en producciones cerradas o escenas de múltiples personajes. El modo opera localmente, sin Codex ni generación de imágenes.

## Body Engine v0.12.0-dev
Para un personaje aislado con prendas de superficie continua utilizar el perfil optativo `detail: "tailored"`, según `README.md`. Conserva geometría de cabeza y manos de `portrait`, fusiona torso/mangas y pelvis/piernas mediante campos implícitos dependientes de pose, y añade calzado con detalles geométricos. Mantener `classic` como valor por defecto y conservar perfiles anteriores. Ejecutar pruebas, revisar las uniones visibles, registrar todos los archivos fuente incluido `body_engine.py` y verificar alfa y PTS antes de componer mediante `bridge.py`. No declarar colisión física, ropa físicamente simulada ni validación clínica. No cambiar proyectos aprobados ni activar este perfil automáticamente en interacciones o escenas cinematográficas.

## Material Engine 0.13 (experimental, optativo)

Usar `material: "studio"` junto a cualquier perfil de personaje existente. El valor predeterminado `original` conserva el sombreado histórico. Los perfiles `profiles/material_original.json` y `profiles/material_studio.json` comparan la misma malla `tailored`, pose, paleta y cámara. `models/material_engine.py` aplica patrones procedurales GLSL en coordenadas locales de la malla, reflejos Phong diferenciados y una iluminación de tres puntos en el renderizador aislado. No utiliza imágenes externas, mapas UV, PBR, normal maps ni simulación de sombras físicas. Las superficies que se regeneran al animar pueden mostrar desplazamiento del patrón; inspeccionar el clip completo. El motor compartido conserva sus luces de escenario. La clasificación se basa en coincidencia exacta de colores de la paleta; usar colores distintos para materiales distintos. Se conservan la geometría y las poses. El canal alfa no se modifica deliberadamente. Mantener todos los módulos dependientes y el perfil en el respaldo.

```bash
python scripts/character.py profiles/material_original.json salida_original
python scripts/character.py profiles/material_studio.json salida_studio
python scripts/demo_material.py salida_original/personaje.webm salida_studio/personaje.webm comparativa.mp4 --frames 48
```

Pruebas: `ANATO_TEST_VTK=1 python -m unittest discover -s tests -v` con VTK y OpenGL operativos. No declarar acabado fotorrealista, certificación física o validación clínica.

## Morphology Engine v0.14 (experimental)
Usar `morphology: standard|slender|athletic|older` con Character Engine; para variantes no estándar exigir `detail: tailored` y acción `idle`, `explain`, `present`, `walk`, `limp` o `point`. Consultar README y los tres perfiles de prueba. No usar variantes no registradas en escenas de múltiples personajes, interacción con silla o revelado anatómico. Conservar `models/morphology_engine.py`, `models/portrait_engine.py`, la configuración y todos los archivos de dependencia al vincular una escena en Anato Master. La diversidad es estilizada y el escalado no uniforme no es una simulación biomecánica. Validar visualmente los movimientos, el contacto, las proporciones y la transparencia; no sustituir el render programático por imágenes generadas. Las pruebas de render requieren VTK operativo y `ANATO_TEST_VTK=1`.

## Natural Motion v0.15
Para marcha y gestos aislados, usar `motion_style: "natural"` solo en acciones admitidas (`idle`, `explain`, `present`, `walk`, `limp`, `point`). Validar mediante character.py y comprobar visualmente el contacto de pies, gesto y parpadeo. Mantener el estilo clásico para mundos compartidos, asientos y exploraciones; no prometer biomecánica validada. Guardar fuentes, perfil, frames y alfa verificados.

## Environment Studio v0.16 (experimental)
Para un escenario refinado, usar `scripts/environment_studio.py` con uno de los perfiles `studio_clinic.json`, `studio_home.json` o `studio_court.json`; mantener `style: classic` para comparar. Validar morfología estándar y movimiento clásico antes del render. El decorador conserva la silla y el personaje, y genera mobiliario redondeado y detalles en VTK. Las sombras de contacto son artísticas y los objetos estáticos. Revisar encuadres, penetraciones, poses y superficies. El clip opaco se registra como escena prerenderizada FHD/24, no mediante el puente alfa. Conservar fuente, perfil y manifiesto, sin sobrescribir escenas cerradas. No declarar realismo físico ni validación clínica.

## Anatomy Engine Studio v0.17
Modelo didáctico opcional `detail: studio` de rodilla. El modelo anterior permanece intacto en `models/anatomy_engine.py`. Ejecutar `python scripts/anatomy_studio.py profiles/anatomy_studio_v017.json DIRECTORIO_NUEVO` para generar 96 fotogramas a 1920×1080 nativos, 24 FPS; `--preview` reduce la resolución nativa a 960×540. Para comparación, utilizar `profiles/anatomy_classic_v017.json`, con la misma cámara, iluminación y timeline. El modo Studio contiene 13 estructuras/grupos independientes, incluyendo colaterales medial y lateral y volumen distal del cuádriceps, refinamiento de huesos y meniscos redondeados con cuernos afinados. Los extremos de las fibras se actualizan con la transformación rígida tibial. No modela raíces meniscales, cartílago articular independiente, cápsula completa, inserciones métricas, contracción muscular ni contacto físico; no se certifica anatomía, biomecánica ni diagnóstico. Las referencias generales (no mallas copiadas) se registran en el manifiesto del render: https://www.ncbi.nlm.nih.gov/books/NBK500017/, https://www.ncbi.nlm.nih.gov/books/NBK570163/, https://pmc.ncbi.nlm.nih.gov/articles/PMC9463428/. Revisar visualmente cada escena y validar anatomía con fuentes pertinentes antes de usarla en producción clínica. Para Anato Master, vincular el clip prerenderizado FHD como escena de una revisión abierta con sus dependencias, inventario y manifiesto; no modificar el guion ni QA.
Pruebas locales: `ANATO_TEST_VTK=1 python -m unittest discover -s tests -p test_anatomy_detail.py -v` (5 aprobadas); suite general sin VTK: 70 ejecutadas, 50 aprobadas, 20 omitidas. Dos clips FHD nativos de 96 fotogramas y comparativa FHD de 96 fotogramas decodificados. El orquestador completo no se ejecutó en esta fase.

## Layer Reveal Engine v0.25 (experimental)

Use `python scripts/production_layer_reveal.py SALIDA_NUEVA` for the reversible five-layer demonstration; consult `examples/production_layer_reveal/README.md`. `--fhd` enables native FHD; `--opacity LAYER=VALUE` is repeatable for independent visibility. Preserve v0.24 and all previous modes. The superficial layers are schematic moving garment proxies, not segmented tissues; the deeper anatomy remains qualitative. Validate render, anatomy, registration and complete decoding before linking as a prerendered scene in an open Anato Master revision. Do not declare production approval on the basis of tests alone. Retain the source, manifest, frames and clip. No changes to client projects.

## Surface Engine v0.26 (experimental, opt-in)

Use `python scripts/production_surface_reveal.py SALIDA_NUEVA` for the six-layer demonstration; see `examples/production_surface_reveal/README.md`. The superficial layers are closed, schematic garment-derived shells with model-unit depths, not segmented tissues. Preserve v0.25 and all earlier modes. The default is native 720p, FHD output; `--fhd` selects native FHD. Validate each render and its anatomical accuracy before registering it in a new Anato Master revision; no automatic integration or claims of clinical validation. Keep code, manifest, and evidence with the project.

## Dissection Engine v0.27 (experimental, opt-in)

Use `python scripts/production_dissection.py SALIDA_NUEVA` for the reversible exploded teaching view; see `examples/production_dissection/README.md`. The variable aperture cuts the garment patch; superficial shells separate laterally while deeper anatomy stays registered. This is schematic geometry, not surgical dissection or clinically validated segmentation. Preserve earlier engines; validate the entire render, anatomy and integration before use in client scenes. Keep code, manifest and evidence with each project.

## General-purpose Rig Engine v0.28 (experimental, opt-in)

Anato Motion remains an autonomous motion module with Anato Master as an optional consumer. Prior anatomical features remain available but are not the current development focus. Use `python scripts/production_rig.py SALIDA_NUEVA --size 480` to render the in-place gesture demonstration; see `examples/production_rig/README.md`. The two-link IK solver is renderer-independent, and the legacy adapter preserves the existing character pipeline. This is stylized procedural geometry, not a skinned production rig, photorealistic human, contact simulation or speech animation. Verify the full transparent clip and inspect movement before optional integration via the existing bridge.

## Motion Composition Engine v0.29 (experimental, opt-in)

Use `python scripts/production_composition.py SALIDA_NUEVA --size 480` for the ten-second walk-pause-turn-gesture sequence. See `examples/production_composition/README.md`. The independent controller reuses v0.28 IK and explicit world-space ankle targets. The fixed timeline is a prototype, not arbitrary scene composition, collision physics, dynamic balance or a photorealistic rig. Verify complete alpha render and visual naturalness before optional integration. Preserve prior modes and client projects.

## Character Asset Engine v0.30 (experimental, opt-in)

The independent asset engine separates mesh appearance from v0.29 motion. Use the NPZ + provenance contract in `examples/character_assets/README.md`, the optional Blender exporter, and `python scripts/production_asset.py MESH MANIFEST NEW_OUTPUT`. Four numerical tests and a synthetic 240-frame alpha clip passed locally. No real human mesh, Blender exporter runtime, textures, facial rig or exact foot contact has been validated. MPFB is a candidate, not an installed dependency. Preserve prior procedural modes and verify each real asset, license, visual movement and clip before optional Anato Master integration.

## MakeHuman integration v0.30.1 (experimental, opt-in)

Use `scripts/import_makehuman.py` with the pinned official CC0 data described in `examples/makehuman/README.md`. This converter maps the actual hm08 body and source joint/weight data to the existing asset engine; it does not require Blender. The preview has a uniform neutral tint and no modeled clothes, hair or textures; only the reduced limb/core rig is supported. Check the real model render and motion visually before promoting. Anato Master and previous modes remain unchanged.
