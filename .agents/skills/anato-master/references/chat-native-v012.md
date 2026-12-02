# Chat Native Engine · 0.12.0-rc.1

## Alcance
El modo de producción en ChatGPT utiliza los mismos contratos, perfiles privados, compositor Studio, caché, sincronización, orquestador y QA de Anato Master. No requiere Codex, Node.js ni Remotion. No instala paquetes ni realiza solicitudes de red. Python/Pillow/NumPy/OpenCV y FFmpeg/FFprobe son requisitos del motor existente; CairoSVG y MoviePy se detectan como extensiones opcionales, no como motores ya integrados en Studio.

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
- SVG/CairoSVG: recurso vectorial auxiliar para curvas, contornos y conectores; rasterizar al tamaño de destino con alfa, revisar anclas y registrar dependencias. Integración declarativa automatizada pendiente.
- MoviePy: auxiliar opcional para montaje excepcional. Normalizar y verificar clips con FFmpeg, no sustituir el ensamblaje auditado sin regresiones.
- 3D y generación neuronal: solo si hay recursos/herramientas compatibles y autorización; no dependen del preflight.
- Mantener estándar R03, perfiles independientes, fuentes, sincronización, geometría, caso clínico, QA y compresión del motor original.

## Evidencia de esta candidata
En el entorno de ChatGPT del 2 de diciembre de 2026: Python 3.13.5, Pillow 12.3.0, NumPy 2.3.5, OpenCV 4.13.0, CairoSVG 2.8.2, MoviePy 2.1.2. Sonda real: 1920×1080, 24 FPS, 24 frames H.264/AAC, ambos streams decodificados. Cuatro pruebas nuevas ejecutadas localmente con éxito, incluidas delegación simulada y bloqueo. La terminal no pudo resolver github.com; se usó el conector para consultar/publicar archivos. No se ejecutó la suite anterior completa, el orquestador real de esta versión desde esta copia, ni un episodio anatómico completo. No promover a estable sin regresiones y prueba real. No publicar recursos privados.
