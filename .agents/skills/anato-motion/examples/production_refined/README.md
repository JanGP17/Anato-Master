# Producción continua v0.21 (experimental)

Se conservan los motores y los perfiles de v0.20. `scripts/production_refined.py` añade dos superficies tendinosas continuas, ancladas al modelo cualitativo; desvanecimiento escalonado del escenario, personaje y anatomía; resalte cromático moderado y aviso inferior fuera de la región ósea. La anatomía no deriva de una segmentación real y no constituye validación clínica. La voz provisional y los tiempos estimados se mantienen. No se ha añadido SFX ni se ha validado una expresión corporal nueva.

Renderizar con `python scripts/production_refined.py perfil.json salida_nueva` (VTK, NumPy, SciPy, Pillow, FFmpeg). El perfil es el de `examples/production_didactic/profile.json` de v0.20. Para el montaje en Anato Master se conservan los manifiestos, la voz y los eventos de palabras del proyecto de demostración. Los candidatos no deben cerrarse sin revisión anatómica, visual y auditiva.

`test_motion_production_v021.py` ejecuta el orquestador original de Master sobre un clip sintético, confirma el bloqueo de auditoría y comprueba que una segunda ejecución conserva el candidato y QA. No sustituye la validación del video educativo real. Las pruebas locales de superficies requieren VTK (`ANATO_TEST_VTK=1`).
