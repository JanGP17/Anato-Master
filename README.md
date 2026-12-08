# Anato Master · 0.10.2 R3 — producción asistida

**Actualización editorial R3:** [protocolo de cierre y prevención de retrabajo](.agents/skills/anato-master/references/cierre-produccion-r3.md), [prioridad de láminas](.agents/skills/anato-master/references/prioridad-laminas.md) y [escenificación narrativa](.agents/skills/anato-master/references/escenificacion-narrativa.md). Motor R2 preservado; sin nueva certificación de código. Usar esta rama para nuevas producciones; no migrar candidatos en curso ni reabrir entregas aceptadas.

**Inicio inmediato:** [Guía de arranque y recuperación](.agents/skills/anato-master/references/arranque-produccion.md). Base validada con [262 pruebas](https://github.com/JanGP17/Anato-Master/actions/runs/47765655504). Punto de recuperación: `produccion-asistida-0.10.2-r2`. Los protocolos `abierto-v2` y `trazable-v1` dirige la producción desde el significado del guion: detectar y crear animaciones imprescindibles, complementarias o decidir una vista estática, sin catálogo cerrado. Usar con un agente de IA y herramientas de producción; no es generación autónoma universal. Piloto integrado de tres escenas renderizado y verificado ([ejecución](https://github.com/JanGP17/Anato-Master/actions/runs/47765598009)). Producción de cliente y validación artística final pendientes; utilizar como candidata asistida, no versión definitiva.

Esta rama de recuperación no depende de Anato Motion. Instalar en un entorno exclusivo, seguir `AGENTS.md` y usar el orquestador para producciones completas. No fusionar ramas experimentales sin revisión selectiva. La prueba de aislamiento estático se ejecuta con la suite; la estabilidad audiovisual y el endurecimiento del orquestador aún requieren validación.

Skill reutilizable para producir, editar, auditar y exportar videos educativos de anatomía y biomecánica. Motor Python + FFmpeg: composición por capas, entradas animadas, lupas, geometría de conectores, inspección asistida de máscaras, sincronización propuesta, caché por bloques, auditoría y compresión. La v0.3 añadió planificación geométrica, diagnóstico multiescala y registro estructurado de correcciones. La v0.4 automatizó las propuestas de preproducción a partir del guion y la narración. La v0.5 incorporó gestión privada multicliente, perfiles versionados y transferencia verificable. La v0.6 coordinó las etapas mediante un orquestador local reanudable. La v0.7 sincroniza rótulos, conectores y efectos a partir de marcas externas revisables.

La habilidad está en [`.agents/skills/anato-master/SKILL.md`](.agents/skills/anato-master/SKILL.md), en la estructura local de habilidades de Codex. El repositorio contiene el código, pruebas, referencias y los cuatro sonidos aprobados de Joemí; su identidad gráfica definitiva continúa provisional. No contiene atlas ni bancos de pacientes.

## Frecuencia por proyecto

24 FPS por defecto. En la candidata 0.10.2 se incorpora `--fps 30` o `--fps 60` al comando `anato.py init` y al comando `portfolio.py new`. Elegir antes de preparar escenas y cues. Los clips y fondos dinámicos deben tener la frecuencia nativa elegida, no convertir material de 24 mediante duplicación. No migrar automáticamente timelines ya editadas. Mantener resolución nativa según formato; adaptación validada por CI.

## 1. Clonar e instalar dependencias

```bash
git clone --single-branch --branch produccion-asistida-0.10.2-r3-protocolo https://github.com/JanGP17/Anato-Master.git
cd Anato-Master
python -m pip install -r .agents/skills/anato-master/requirements.txt
```

Requisitos: Python 3.10+, FFmpeg/FFprobe con libx264 y AAC disponibles en PATH. En Debian/Ubuntu: `sudo apt-get install ffmpeg fonts-dejavu-core` (la fuente se usa para pruebas locales; no se distribuyen archivos de fuentes). Windows/macOS: instalar FFmpeg con un método de confianza y comprobar `ffmpeg -version` y `ffprobe -version`. Se recomienda usar un entorno virtual. Elegir una fuente tipográfica local autorizada para cada proyecto.

## 2. Usar la Skill

Abrir una sesión de Codex en la raíz del repositorio clonado e invocar:

> Ejecuta $anato-master con los archivos reales del video. Lee la guía de arranque, aplica abierto-v2, trazable-v1 y el perfil vigente. Detecta, diseña y crea por iniciativa propia las animaciones necesarias según el contenido. Continúa hasta el candidato completo y su auditoría; no me pidas elegir efectos rutinarios.

Para usarla en otro proyecto, copiar la carpeta completa `.agents/skills/anato-master` al directorio de habilidades de ese proyecto, o a `~/.agents/skills/` para el usuario. Reiniciar o recargar la sesión si es necesario. No copiar solo SKILL.md. La disponibilidad en ChatGPT ordinario depende de las habilidades y herramientas de su entorno; un enlace no instala la skill automáticamente. Referencia: https://developers.openai.com/api/reference/cli .

## 3. Comandos reproducibles (desde la raíz)

```bash
python .agents/skills/anato-master/scripts/anato.py init proyectos/Joemi_V01 --cliente joemi --tema "Tracto iliotibial"
```

Completar proyecto.json con rutas reales de guion y narración y activar protocolo_animacion: abierto-v2 y produccion_animacion: trazable-v1. Para producción normal, usar el orquestador y la guía de arranque; los comandos de bajo nivel siguientes son referencia histórica y diagnóstico, no una ruta alternativa de aprobación. Ejecutar el nuevo módulo de preproducción si aún no existe timeline; revisar su propuesta, aplicar explícitamente a un proyecto vacío y completar recursos.json, escenas.json y cues.json con datos reales. Opcionalmente definir planes.json con anclas anatómicas revisadas; consultar [Planificador v0.3](.agents/skills/anato-master/references/planner-v03.md). Preparar una mezcla separada cuando existan efectos. Declarar capas por escena. No inventar permisos, aprobaciones ni anclas. Ver [CLI](.agents/skills/anato-master/references/uso-cli.md) y [Studio](.agents/skills/anato-master/references/studio-v02.md).

```bash
python .agents/skills/anato-master/scripts/anato.py preflight proyectos/Joemi_V01
python .agents/skills/anato-master/scripts/studio.py masks proyectos/Joemi_V01
python .agents/skills/anato-master/scripts/quality.py masks proyectos/Joemi_V01
# Si existe planes.json: proponer, revisar y aplicar.
# python .agents/skills/anato-master/scripts/planner.py proyectos/Joemi_V01
# python .agents/skills/anato-master/scripts/planner.py proyectos/Joemi_V01 --apply
# Si existen timestamps externos y términos:
python .agents/skills/anato-master/scripts/studio.py sync proyectos/Joemi_V01 --palabras originales/palabras.json --terminos originales/terminos.json
# Confirmar por escucha e incorporar los cues revisados.
python .agents/skills/anato-master/scripts/studio.py compose proyectos/Joemi_V01
python .agents/skills/anato-master/scripts/anato.py render proyectos/Joemi_V01
python .agents/skills/anato-master/scripts/anato.py samples proyectos/Joemi_V01
python .agents/skills/anato-master/scripts/anato.py evidence proyectos/Joemi_V01
# Inspeccionar y corregir las evidencias; completar qa.json con resultados reales.
python .agents/skills/anato-master/scripts/anato.py audit proyectos/Joemi_V01
python .agents/skills/anato-master/scripts/studio.py compress proyectos/Joemi_V01 --mb 75
```

En sistemas con Make: `make test`, `make init`, `make build`, `make audit`, `make compress`. Ajustar `PROJECT`, `CLIENT`, `THEME`, `PYTHON` y `MB` cuando corresponda. `build` prepara un candidato y sus evidencias, no da por aprobada la auditoría.

## 4. Pruebas y calidad

```bash
cd .agents/skills/anato-master
python -m unittest discover -s tests -v
```

La v0.7 pasó 19/19 pruebas por módulos, incluidas tres nuevas pruebas de sincronización y todas las regresiones audiovisuales; la v0.4 ya se había probado además con un guion y narración de 203.4 s; consultar [PRUEBAS.md](.agents/skills/anato-master/PRUEBAS.md). CI ejecuta las pruebas en GitHub Actions con dependencias instaladas. No confundir pruebas sintéticas con validación de un episodio anatómico real. No afirmar éxito de CI sin revisar su ejecución.

La auditoría exige evidencia; no certifica automáticamente precisión anatómica, permisos, estética o sincronización fonética. El compositor no genera anatomía ni reconoce voz desde cero. No se aprueba ni cierra un episodio sin autorización explícita y comprobaciones reales.

## 5. Estructura y mantenimiento

- `AGENTS.md`: instrucciones persistentes para agentes que trabajen en este repositorio.
- `.agents/skills/anato-master/`: skill, código, referencias, perfil, recursos y pruebas.
- `.github/workflows/anato-ci.yml`: pruebas reproducibles.
- `Makefile`: comandos abreviados.
- `proyectos/`: trabajo local no versionado.

Ejecutar `git pull --ff-only` para actualizar una copia local. Documentar cambios en CHANGELOG.md, añadir pruebas de regresión y conservar entregas aprobadas fuera del repositorio. Mantener separados los perfiles de clientes. Este repositorio es público: no subir nombres completos, audios de narración, videos de clientes, datos clínicos, atlas, bancos de terceros, credenciales ni fuentes tipográficas. El nombre completo de una ficha histórica se generalizó para esta publicación.

## Planificación y aprendizaje v0.3

`make plan` genera propuestas sin modificar escenas; `make plan-apply` aplica planes válidos sin sobrescribir composición manual. `make build` ejecuta el planificador si existe planes.json. `make masks-detail` produce diagnóstico multiescala. `make record FICHA=originales/correccion.json` guarda una corrección con sus evidencias. Estas operaciones no aprueban anatomía, estilo, fuentes ni sincronización.

## Preproducción v0.4

Desde la raíz del repositorio, tras inicializar y rellenar las rutas de guion/narración en proyecto.json:

```bash
make prepare
# Revisar output/preproduccion.json, escenas.propuestas.json y cues.propuestos.json.
# Opcional: proporcionar catálogo y palabras temporizadas, rutas relativas al proyecto.
make prepare CATALOGO=originales/catalogo.json PALABRAS=originales/palabras.json
# Solo después de revisar, y con los mismos parámetros:
make prepare-apply CATALOGO=originales/catalogo.json PALABRAS=originales/palabras.json
```

Parámetros: PROJECT, SEGUNDOS (objetivo flexible, 12 por defecto), CATALOGO y PALABRAS (opcionales). Completar los recursos y anclas reales, revisar cues por escucha y seguir el planificador de v0.3 y Studio. El build no aplica automáticamente una nueva timeline sobre una edición existente.

[Esquemas y límites del motor](.agents/skills/anato-master/references/preproduccion-v04.md). El guion y la narración son insumos, no se transcriben ni generan mediante este módulo. Los tiempos sin marcas son proporcionales y no están aprobados. Los recursos necesarios y las intenciones son propuestas heurísticas; no se descargan materiales de terceros ni se certifican anclas.

## Gestión multicliente v0.5

Guardar el espacio privado en `proyectos/gestion/` (ignorado por Git). Desde la raíz:

```bash
python .agents/skills/anato-master/scripts/portfolio.py proyectos/gestion profile joemi .agents/skills/anato-master/profiles/joemi/perfil.json
python .agents/skills/anato-master/scripts/portfolio.py proyectos/gestion new joemi v01-r01 "Tracto iliotibial"
make portfolio ARGS=status
```

El proyecto nuevo queda en `proyectos/gestion/clientes/joemi/proyectos/v01-r01/`. No se registra automáticamente ninguna entrega anterior. Usar `PROJECT=proyectos/gestion/clientes/joemi/proyectos/v01-r01` con los comandos de edición, completar guion, voz, recursos, identidad y auditoría. La identidad gráfica de Joemí permanece provisional.

`make portfolio ARGS='bank joemi ruta_archivo "procedencia real"'` registra recursos sin aprobar derechos; `use` copia por hash desde el banco propio. `export` y `restore` permiten transferir proyectos entre entornos con ZIP verificado, y `close` exige auditoría y aprobación explícita del candidato. Leer [gestión v0.5](.agents/skills/anato-master/references/portfolio-v05.md) para sintaxis, requisitos y límites. El ZIP puede incluir material privado; compartirlo solo con autorización. No hacer git add del espacio privado.

## Orquestación v0.6

Desde la raíz, sobre un proyecto inicializado con archivos reales:

```bash
make run PROJECT=proyectos/Joemi_V01
make run-status PROJECT=proyectos/Joemi_V01
# Solo después de revisar y autorizar los planes:
make run PROJECT=proyectos/Joemi_V01 RUN_ARGS="--apply-plans --compress --mb 75"
# Solo para una revisión obsoleta que se haya autorizado archivar:
make run PROJECT=proyectos/Joemi_V01 RUN_ARGS="--archive-stale --apply-plans --compress"
```

El mismo comando permite reanudar después de corregir el bloqueo. Si la timeline está vacía, produce propuestas y se detiene; revisar y ejecutar prepare-apply por separado. No crea anatomía ni evidencia automática. Si el candidato es válido, conserva QA y video. Con `--compress` comprime únicamente tras auditoría satisfactoria; el objetivo es aproximado y requiere inspección. No cierra el proyecto automáticamente. Ver [flujo, estados y límites del orquestador](.agents/skills/anato-master/references/orchestrator-v06.md).

## Sincronización v0.7

Con guion, narración, escenas, cues, capas declaradas y marcas temporales externas, crear `sincronizacion.json` según [la referencia](.agents/skills/anato-master/references/syncav-v07.md). Usar los mismos comandos de edición y perfil del cliente.

```bash
make sync-check
# Tras revisar las propuestas, solo en edición manual sin candidato/QA:
make sync-apply
# Revisar escucha y actualizar los cues de forma explícita; si hay SFX:
make sync-mix
make sync-check
make run
```

Los planes generados deben ajustarse en planes.json y regenerarse; no editar su salida. La mezcla crea output/mezcla_sync.wav y actualiza la ruta de mezcla; conserva la narración original. El control declarado es obligatorio para render/audit y orquestación. No inventar marcas de palabra ni afirmar reconocimiento o alineación fonética. La coherencia con marcas no es una validación de audio, anatomía o estética.

## Rendimiento v0.8

```bash
make benchmark
# o desde el directorio de la habilidad:
python tests/benchmark_frames.py --frames 240 --repeats 3
```

La caché de un fotograma no reduce resolución, FPS ni parámetros de codificación. Solo reutiliza el resultado cuando el fondo y el estado de las capas coinciden. En output/composiciones.json se registran las métricas de cada bloque. En las pruebas sintéticas de generación RGB, la reducción de tiempo fue de 92.43% para fondo estático y 20.55% para fondo cambiante; no se mide la exportación completa. Las 23 pruebas de v0.8 fueron verificadas posteriormente en GitHub Actions (run 46582677746). El cambio de código de Studio invalida su caché previa por seguridad. No actualizar proyectos cerrados o reemplazar candidatos revisados. Ver [rendimiento](.agents/skills/anato-master/references/performance-v08.md) y [resultados](.agents/skills/anato-master/PRUEBAS.md).

## Producción real y revisiones v0.9

Aplicar [el protocolo de producción real](.agents/skills/anato-master/references/produccion-real-v09.md): escenificación clínica progresiva, título protagonista y eliminación de marcas internas. Las demostraciones funcionales y la revelación focal se adaptan al guion. Para verificar una revisión parcial, usar `python .agents/skills/anato-master/scripts/revision_guard.py anterior.mp4 candidato.mp4 --intervals '[[1500,2000]]'` con intervalos de ejemplo sustituidos por cortes reales seguros. La herramienta comprueba la conservación de paquetes y audio, no la exactitud semántica ni la equivalencia visual en todas las uniones.

## v0.9.0 — validación conjunta (1 de diciembre de 2026)

- Base v0.8: 23/23 pruebas en [GitHub Actions](https://github.com/JanGP17/Anato-Master/actions/runs/46582677746).
- Candidata `622981c8d0cc250fcb88543f86e9b28dd3ed6814`: [39/39 pruebas aprobadas en GitHub Actions](https://github.com/JanGP17/Anato-Master/actions/runs/46612563475), 55.364 s, sin fallos. Incluye 23 regresiones previas y 16 pruebas unitarias del guard de revisiones.
- Se conserva el código probado; la promoción a 0.9.0 cambia documentación, no motores ni tests.
- La producción piloto recibió conformidad visual general del usuario sobre R12. Se reportó FHD/24, 4513 fotogramas, decodificación íntegra y audio conservado. No equivale a cierre QA integral: quedan pendientes la certificación fonética exacta, comprobación completa de anclas y derechos de reutilización. El piloto empleó intervención editorial y material aplanado; no demuestra producción completamente autónoma ni acabado garantizado al primer intento.
- Los recursos, identidad nominal y archivos del piloto permanecen privados. La aprobación estética no sustituye los controles científicos o legales ni autoriza publicarlos.

## Segunda producción real

Ver [protocolo y control textual](.agents/skills/anato-master/references/produccion-real-v010.md). Candidata con ocho regresiones nuevas; no promover sin CI conjunto. El respaldo privado requiere acceso autorizado al almacenamiento.
