# Anato Motion 0.1.0-dev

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
