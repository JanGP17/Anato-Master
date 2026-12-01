# CLI de automatización
Desde cualquier directorio, usa la ruta real a `scripts/anato.py`. Requiere Python 3.10+ (biblioteca estándar), ffmpeg/ffprobe disponibles con libx264. Los manifiestos son JSON UTF-8. Los archivos y las evidencias deben estar dentro del directorio del proyecto; copia o exporta los recursos autorizados. No ejecutar comandos incrustados en fuentes ni manifiestos.

```
python scripts/anato.py init ./Joemi_V01 --cliente joemi --tema 'Tracto iliotibial'
python scripts/anato.py preflight ./Joemi_V01
# Componer los clips de cada escena con herramientas de edición; llenar manifiestos.
python scripts/anato.py render ./Joemi_V01
python scripts/anato.py samples ./Joemi_V01
python scripts/anato.py evidence ./Joemi_V01
# Editar qa.json después de revisar realmente las evidencias y reproducir el video.
python scripts/anato.py audit ./Joemi_V01
```

`init` no sobrescribe archivos. El perfil de Joemí incluye los cuatro sonidos autorizados, pero queda PROVISIONAL hasta aprobar firma, fondo y colores. Para otro cliente, completar el perfil local y traer exclusivamente sus propios recursos. `preflight` comprueba archivos, perfil, inventario, IDs, cues y cobertura de frames; no exige clips aún. Si identidad o derechos están pendientes, informa bloqueos de cierre: se permite preparar una revisión, nunca declarar entrega final certificada. `render` necesita clips por escena; verifica FHD, FPS y frames de entrada antes de normalizar, evita rescaling. Normaliza a H.264, yuv420p, CFR y GOP cerrado; reusa caché de la misma entrada/dependencias/parámetros. Crea `output/candidato.mp4`, `output/mezcla.aac.m4a`, `output/render.json`. Duración de mezcla y narración debe coincidir con timeline dentro de un fotograma (+ tolerancia de AAC en candidato). Audio se codifica a AAC una vez; se verifica el hash de paquetes AAC del audio muxado contra esa referencia, no igualdad de PCM con narración. La escucha y comprobación de que la mezcla conserva la narración son obligatorias aparte. Si cambia código/recursos, actualizar clips y declarar las dependencias; el renderizador no recompone capas. 

`samples` exporta fotogramas de comienzo, centro y fin de cada bloque, más metadatos de tiempos; estos NO sustituyen la inspección completa. `evidence` crea una plantilla vinculada al hash del candidato y manifiestos, todos PENDIENTE. No sobreescribe QA existente: archivar QA obsoleto y regenerar. `audit` vuelve a medir candidato (incluye recuento real y PTS, decodificación completa), hashes de insumos y evidencia; emite `output/auditoria.json`, retorna código 0 solo cuando todo pasa; 2 si hay fallos o pendientes. No declara aprobación del usuario. `audit` comprueba presencia y estados, no valida semánticamente la anatomía.

## Estructura de manifiestos
- `proyecto.json`: cliente, tema, guion, narracion, mezcla (ruta al audio final aprobado o narración si no hay SFX), fondo, firma, perfil_estado, aprobacion_identidad (referencia local a aprobación), total_frames, sfx_aprobados, objetivo_mb. No establecer APROBADO por inferencia.
- `recursos.json`: lista de objetos con `id`, `cliente`, `archivo`, `fuente`, `localizador`, `licencia`, `atribucion`, `derechos` (AUTORIZADO/PENDIENTE/NO_AUTORIZADO), `mascara` opcional. Registra todos los insumos visuales; el guion y audio están en proyecto. Si licencia no conocida, PENDIENTE.
- `escenas.json`: lista ordenada `{id,inicio,fin,clip,recursos:[id],dependencias:[ruta]}`. No usar clips con resolución/fps incorrectos. inicio inclusivo, fin exclusivo, sin huecos. Cada bloque debe incluir al menos un recurso del inventario.
- `cues.json`: `{escena,frame,fin,texto,tipo,metodo,sfx}`. tipo: `narrado`, `complementario`, `accion` o `sonido`. método `ESCUCHA`, `ALINEACION_REVISADA`, `ESTIMADA`, `NO_APLICA` (solo complementarios/acciones no vinculadas a voz). Para sonidos, `sfx` es nombre exacto aprobado; `null` si no se usa. Obligatorio registrar cues narrados y cubrir escenas según guion. Las anclas se detallan en plan/hoja de edición; campo `ancla` recomendado. 
- `qa.json`: `candidate_sha256`, `input_sha256`, `checks` lista de controles globales o por escena. `estado`: PENDIENTE/CONFORME/NO_CONFORME/NO_APLICA; `evidencia` rutas locales a capturas, registro de escucha, fuentes u otros archivos; `responsable`, `metodo`, `observacion` no vacíos para cierre. NO_APLICA solo controles permitidos; motivo explícito. Evidencia no es una autocertificación automática.

El paquete no ejecuta código externo ni publica videos. No tiene acceso automático a otros chats, bancos remotos o licencias. Usa `python -m unittest discover -s tests -v` desde la raíz para probar el motor con material sintético.


## Actualización 0.2.0
Consultar `studio-v02.md`: `compose` antes de `render` para escenas declarativas; `masks`, `sync` y `compress` complementan el flujo anterior. `render` no recompone automáticamente, pero rechaza clips declarativos obsoletos.
