# Anato Master 0.9.0 — inicio rápido

Actualización incremental sobre 0.1.0 (incluida la orquestación anterior). Incorpora compositor declarativo, validación de conectores, detección asistida de defectos de máscara, propuestas de tiempos desde timestamps externos y compresión a dos pasadas. Ver [guía de Studio](references/studio-v02.md). No incluye motor de reconocimiento de voz ni reconstrucción anatómica autónoma. Requiere FFmpeg/FFprobe, Python 3.10+ y dependencias de `requirements.txt` para Studio. No instala automáticamente la habilidad.

## Ejecución

```sh
python scripts/anato.py init ./Joemi_V01 --cliente joemi --tema 'Tracto iliotibial'
# Completar manifiestos reales, registrar recursos y aprobar identidad cuando corresponda.
python scripts/anato.py preflight ./Joemi_V01
python scripts/studio.py masks ./Joemi_V01
# Preparar capas JSON; si existen timestamps, importar propuestas con studio.py sync.
python scripts/studio.py compose ./Joemi_V01
python scripts/anato.py render ./Joemi_V01
python scripts/anato.py samples ./Joemi_V01
python scripts/anato.py evidence ./Joemi_V01
# Revisar y corregir visual, anatómica y auditivamente; completar QA real.
python scripts/anato.py audit ./Joemi_V01
python scripts/studio.py compress ./Joemi_V01 --mb 75
```

Los clips externos siguen permitidos. Si una escena declarativa cambia, volver a ejecutar compose; el ensamblador bloquea composiciones obsoletas. La compresión es una copia que debe revisarse por separado. No declarar cierre sin aprobación explícita. Las pruebas son sintéticas; no certifican un episodio real.

## Documentación y compatibilidad heredada


Si tu interfaz tiene Habilidades, utiliza Complementos → Habilidades → Agregar → Cargar desde tu computadora y selecciona el ZIP de la habilidad. La disponibilidad depende de la cuenta y el entorno. Si no ofrece carga nativa, adjunta el ZIP en el chat con el siguiente mensaje:

> Ejecuta $anato-master para Joemí, video V01. Descomprime y lee SKILL.md y sus referencias obligatorias. Ejecuta los scripts donde sea posible, trabaja sobre archivos reales y respeta el perfil vigente. No avances a cierre si hay controles pendientes. Realiza correcciones internas antes de entregar. Si falta identidad aprobada, continúa con preproducción sin certificar el cierre.

La mera adjunción no instala ni activa automáticamente la habilidad. No se ha instalado en tu cuenta desde este paquete. Para Codex, copia la carpeta `anato-master` completa a un directorio de skills reconocido por tu instalación y luego invócala como `$anato-master`. No separar SKILL.md de sus archivos asociados.

## Contenido
- `SKILL.md`: flujo obligatorio de principio a fin.
- `references/`: estándar R03 universal, antecedentes R02, regresiones V01–V06, módulos y CLI.
- `profiles/joemi/`: cuatro efectos aprobados (01, 02, 05 y 07); diez diseños de interacción como propuesta, no aprobados. Fondo, firma y paleta definitivos pendientes. No se incluyen los tres sonidos descartados.
- `scripts/anato.py`: inicialización, preflight, ensamblaje/cache, muestras, plantilla QA y auditoría.
- `templates/controles.json`: 17 categorías de control; las visuales se expanden por escena.
- `tests/`: prueba de integración reproducible. `PRUEBAS.md`: alcance y resultado.

## Qué automatiza y qué no
Comprueba archivos, aislamiento de recursos declarado, catálogo de SFX, timeline, tiempos de cues, integridad de dependencias, FHD/24 FPS, fotogramas, PTS, decodificación, duración y hash del audio AAC muxado. Reutiliza clips normalizados por hash. Exige un registro de evidencia de cada control aplicable. No comprueba por sí solo si una fuente está jurídicamente autorizada, si un ancla es anatómicamente correcta, si un recorte tiene baches, si los rótulos realmente coinciden con la voz o si la composición es premium; esos son controles de inspección. El ensamblador no dibuja anatomía; Studio compone capas declaradas antes del ensamblaje. No hay mecanismo externo que obligue a un chat a invocarla: el bloqueo lo aplica el script al estado de auditoría.

## Versionado
El usuario aprueba cambios de identidad y cierres. Actualizar referencias y perfil a partir de decisiones explícitas. No guardar atlas ni bancos de terceros en la habilidad. Antes de modificar un proyecto existente, archivar el máster, logs y QA de la versión anterior en otra carpeta; no modificar una entrega cerrada. El candidato de trabajo `output/candidato.mp4` se reemplaza al renderizar; el caché conserva clips. Las correcciones transversales deben agregarse a `references/regresiones.md` y, si son medibles, al motor y pruebas.

## Actualización 0.9.0

Leer `SKILL.md` y `references/produccion-real-v09.md`. Consultar el README raíz para orquestación, preproducción, sincronización y rendimiento; los comandos de Studio anteriores siguen siendo válidos. La suite de 39 pruebas pasó en CI; la habilidad requiere inspección y edición real, no certifica automáticamente la anatomía ni reconoce fonemas. No se instala nativamente por abrir el repositorio.
