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
