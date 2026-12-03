# Prueba de integración v0.18

Candidato experimental, no aprobado. Base v0.17. Se ejecutaron las etapas reales de anato.py (init, preflight, render, samples, evidence y audit) sobre tres clips preexistentes, no el orquestador completo. El núcleo y los controles locales coincidieron con los blobs Git de la base. El candidato contiene 579 fotogramas, 24,125 s, FHD/24 CFR; la decodificación, los PTS y la integridad AAC se verificaron. La auditoría de cierre devolvió BLOQUEADO (código 2), como corresponde a un proyecto provisional.

## Reproducción
Requiere Python, NumPy, Pillow, FFmpeg/FFprobe, eSpeak y DejaVu Sans instalado. Crear un proyecto independiente con anato.py init y cliente motion-demo. Copiar preparar.py a la raíz del nuevo proyecto y los videos y manifiestos originales a originales/:
- clinica.mp4 y clinica_manifest.json: clip context.mp4 y manifiesto de studio_clinic v0.16.
- cinematica.mp4 y cinematica_manifest.json: clip cinematic.mp4 y manifiesto de knee_studio v0.9.
- anatomy.mp4 y manifest.json: clip y manifiesto de studio v0.17.

Ejecutar preparar.py en el proyecto nuevo; después las etapas de anato.py. No ejecutar sobre proyectos cerrados o revisiones previas. Los binarios se conservan en el paquete de demostración, no en Git.

## Límites
Voz eSpeak provisional; rótulos por frase, sin alineación fonética. Se retemporizan clips ya existentes, sin nueva animación ni interpolación. La escena cinematográfica usa el modelo clásico; la última usa el refinado de flexión limitada. No hay continuidad de identidad y vestuario entre escenas, nuevos conectores anatómicos ni SFX aprobados. No se certifica precisión clínica, revisión humana ni producción completa de un cliente. El informe adjunto conserva todos los pendientes sin simular su aprobación.
