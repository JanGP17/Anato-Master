# Anato Motion v0.22 — función del mecanismo extensor

Base: v0.21, commit e46e99db6d0d3df4eead8450dba04cc60e5e0048. CI remoto de v0.21: success, run 47143671566.

Nuevo recurso silencioso, generado mediante VTK y FFmpeg, 6 s, 144 fotogramas, 1920 × 1080 nativos, 24 FPS. No se reescribe el candidato narrado anterior.

- Deformación geométrica impuesta del cuádriceps distal con jacobiano unitario, no simulación fisiológica.
- Anclaje proximal del tendón transformado con el músculo; extremos distales siguen la patela y la tibia programadas.
- Flexión ilustrativa entre 0 y 40 grados; retorno programado, sin cálculo de fuerza ni contacto.
- Flechas de tracción cualitativas, no flujo de fuerza ni magnitud.
- Cinco pruebas nuevas aprobadas, incluida una VTK; suite general 64 aprobadas, 22 omitidas.
- Decodificación y PTS verificados. No se ejecutó el orquestador de Anato Master ni su auditoría con este recurso nuevo.
- Pendientes: validación anatómica, modelo completo del cuádriceps, ajuste de colisiones e inserciones, expresión corporal y sincronización con narración. No es una producción aprobada.

## Referencias anatómicas generales
- Waligora et al., Clinical Anatomy of the Quadriceps Femoris and Extensor Apparatus of the Knee: https://pmc.ncbi.nlm.nih.gov/articles/PMC2772911/
- StatPearls, Anatomy, Bony Pelvis and Lower Limb, Knee Patella: https://www.ncbi.nlm.nih.gov/books/NBK519534/
- Merck Manual, Knee Extensor Mechanism Injuries: https://www.merckmanuals.com/professional/injuries-poisoning/sprains-and-other-soft-tissue-injuries/knee-extensor-mechanism-injuries

## Reproducción
Desde source: `python scripts/production_functional.py ../nuevo_render`.
Pruebas: `ANATO_TEST_VTK=1 python -m unittest discover -s tests -p test_functional_tissue.py -v`.
