# Anato Motion v0.19 — continuidad y sincronización

Base: 96cf4877142bdd050814a455e3bb773655abb6b3. Candidato experimental, no aprobado.

- Render nuevo de 336 fotogramas a 960×540 nativos, exportado a 1920×1080 / 24 FPS. Una escena VTK compartida con consultorio, personaje portrait estándar y rodilla v0.17 registrada; sin retemporización de videos anteriores.
- Caso ilustrativo de flexión leve de rodilla en bipedestación, no levantarse de una silla (la flexión anterior excedía el límite del modelo detallado). Ángulo cualitativo limitado a 45 grados; anclajes proyectados desde coordenadas 3D, un conector activo por vez. No hay certificación de visibilidad anatómica completa ni de exactitud clínica. La transición desvanece el cuerpo/escenario, no realiza una disección.
- Narración local eSpeak provisional con eventos de inicio de palabra extraídos del sintetizador, no alineación fonética validada mediante escucha. El sistema de QA registra cues ESTIMADA. No SFX (sin perfil autorizado). No se ha validado la calidad de la locución ni la precisión de todos los puntos anatómicos.
- Tres pruebas nuevas de continuidad, registro, rango y transformación de anclajes pasaron. No se volvió a ejecutar toda la suite local. v0.18 superó CI.
- Núcleo anato.py original: init, preflight, render, samples, evidence superados. audit devuelve 2/BLOQUEADO: identidad, cues y controles pendientes. No se ejecutó el orquestador completo. Candidato de 14 s, 336 fotogramas, FHD CFR 24, decodificación y PTS OK, AAC coincidente con referencia.

## Reproducción
Desde `source/`, con Python, VTK, SciPy, NumPy, Pillow, libespeak.so.1, FFmpeg y DejaVu Sans instalados:

```sh
python scripts/voice_timing.py ../audio-nuevo
python scripts/production_continuous.py ../audio-nuevo/profile.json ../render-nuevo
python -m unittest discover -s tests -p test_continuous_trial.py -v
```
Usar una copia independiente del paquete si se va a reconstruir el proyecto de Anato Master, nunca sobre una revisión aprobada. `preparar_v019.py` espera las carpetas `audio`, `render` y `produccion` recién inicializada. Los clips originales y el resultado de auditoría están incluidos en el respaldo.
