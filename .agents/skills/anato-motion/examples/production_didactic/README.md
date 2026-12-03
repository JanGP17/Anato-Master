# Anato Motion v0.20 — presentación didáctica

Base v0.19: 3659e6f6937e66711f6a1e95092cf3a258ca4be3. Candidato experimental, no aprobado.

- Render nuevo de 336 fotogramas RGB a 1920×1080 nativos, CFR 24 FPS, 14 segundos. El código no incluye escalado de salida. Escena y geometrías originales de v0.19, con encuadre anatómico ampliado 8 % en escala de cámara.
- Cinco términos incorporados progresivamente y persistentes en leyenda. El término activo conserva resalte cromático y un conector proyectado desde un anclaje matemático 3D, animado por longitud de trayectoria durante 8 fotogramas. Solo se dibuja un conector activo, evitando cruces entre conectores. El anclaje no constituye validación de inserciones ni de oclusión anatómica. No hay disección real.
- Se mantuvo exactamente el WAV provisional y sus eventos de voz eSpeak de v0.19. No se ha validado la sincronización por escucha ni mejorado la voz. No se añadieron SFX sin autorización de catálogo.
- Suite local: 77 pruebas, 57 aprobadas y 20 opcionales omitidas. Incluye 4 nuevas pruebas de persistencia, trazado, cronología y animación, y 3 de registro y rango de la v0.19.
- Anato Master: init, preflight, render, samples y evidence ejecutados correctamente; audit devolvió 2/BLOQUEADO con 23 pendientes. Los datos técnicos (336 fotogramas, PTS, decodificación, FHD/24, audio AAC) son correctos. No se ejecutó el orquestador completo.
- Inspección de muestras: mejora de contraste y legibilidad, con proximidad del pie informativo a la tibia en algunas posiciones. Modelo anatómico aún esquemático, revisión especializada pendiente; no se certifica uso clínico ni identidad aprobada. No corresponde declarar versión estable.

## Reproducción
En una copia nueva del proyecto, con Python, VTK, NumPy, SciPy, Pillow, FFmpeg y DejaVu Sans:

```sh
cd source
python -m unittest discover -s tests -v
python scripts/production_didactic.py ../audio/profile.json ../render-nuevo
```
El renderizador no sobrescribe un directorio existente. `preparar_v020.py` requiere un proyecto independiente inicializado mediante `master/scripts/anato.py init` y las carpetas `audio`, `render` y `produccion`. No ejecutar sobre un proyecto cerrado. El paquete conserva los insumos originales, manifiestos, código y auditoría.
