# v0.23 — Fibras superficiales y movimiento sincronizado

Extensión experimental de v0.22. El personaje realiza una flexión bilateral poco profunda y la rodilla anatómica comparte exactamente el mismo ángulo de 0–40°. Se emplean dos vistas simultáneas, no una disección registrada del cuerpo. Los pies permanecen fijos en el modelo cinemático y las longitudes de los segmentos se conservan.

Las trayectorias musculares se proyectan por intersección de rayos sobre la superficie anterior del cuádriceps distal. Se deforman mediante la misma transformación geométrica de volumen conservado que la malla muscular. Las estrías tendinosas siguen las secciones de las superficies móviles originales, con una pequeña separación visual para evitar z-fighting. Sus conectores se anclan a puntos de las trayectorias en cada fotograma. No representan fascículos histológicos, una unión miotendinosa validada ni fuerzas calculadas.

Desde la raíz de la skill anato-motion:

```sh
ANATO_TEST_VTK=1 python -m unittest discover -s tests -p test_fiber_engine.py -v
python scripts/production_fibers.py /ruta/nueva/demo
```

El render estándar es 1280 × 720, exportado a 1920 × 1080, 24 FPS. `--native-fhd` solicita resolución nativa Full HD, no evaluada en esta demostración. Requiere las dependencias existentes de VTK, NumPy, SciPy, Pillow, FFmpeg y DejaVu Sans. Recurso silencioso, no una producción aprobada. Se requiere revisión anatómica, biomecánica y audiovisual antes de uso docente definitivo. No se ha ejecutado el orquestador completo con este clip.
