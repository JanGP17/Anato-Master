# Validación integral — candidata 0.10.2

Estado: pendiente de validación audiovisual real. No es un informe de aprobación.

## Condiciones de ingreso

- Fijar commit exacto de `anato-master-stable`; CI completo sin fallos. Registrar versiones de FFmpeg, Python y dependencias.
- Ejecutar en un proyecto nuevo o copia de trabajo separada, con guion, voz definitiva, fuentes anatómicas autorizadas e identidad aprobada. No reabrir entregas cerradas.
- No usar registros sintéticos, observaciones genéricas ni aprobaciones de prueba en producción.
- 24 FPS por defecto; 60 FPS únicamente en un caso nuevo autorizado. FHD nativo. Peso variable según calidad; no imponer 75 MB.

## Casos de aceptación

| Caso | Alcance | Evidencia exigida |
|---|---|---|
| A | Producción de anatomía de duración completa, 24 FPS | Guion, voz, composiciones, recursos, máster, QA y revisión real de cada término |
| B | Movimiento o biomecánica con 60 FPS nativos, cuando se solicite | Secuencia de movimiento verificable, continuidad, audio y PTS; no duplicación de material a 24 |
| C | Compresión opcional por calidad | Máster y copia exactos, SSIM por escena, comparación local, escucha e inspección completa |
| D | Recuperación de fallo de exportación | Máster verificable sin autorizar copia fallida, registro de fallo y reanudación segura |
| E | Protección de revisión | Hashes antes/después, rechazo de insumos y evidencias alterados; versiones cerradas intactas |

## Recorrido de ejecución

1. Preparar timeline desde guion y narración aprobados; verificar fuentes y anclas.
2. Completar y revisar los cues por escucha. Planificar y componer mediante el orquestador; corregir bloqueos antes de render.
3. Inspeccionar diagnósticos previos, fotogramas y audio; comprobar manualmente el video completo. Revisar cada rótulo y texto incrustado (sin metatextos innecesarios, conservar avisos exigibles), conectores desde origen anatómico, trazado y flechas de ruta, ampliaciones, focos, transiciones, cadencia y acabado de elementos a escala móvil. Comprobar orientación, anclas y proporciones; no asumir calidad por antialias o métricas.
4. Revisar los 17 criterios originales en su ámbito, con evidencia específica; completar `qa.json` y `revision_evidencias.json`. No promover si existen pendientes.
5. Ejecutar el orquestador y verificar con `--verify-delivery` el máster exacto.
6. Si se solicita compresión, ejecutar `--compress` sin peso obligatorio. Revisar copia real escena por escena, repetir verificación sobre el archivo concreto.
7. Registrar por separado aprobación explícita del usuario. La candidata no cierra automáticamente el proyecto.

## Acta de resultados

Registrar caso, commit, duración, FPS, total de fotogramas, tamaños reales, tiempos de etapas, número de escenas y cues, hallazgos iniciales/corregidos/pendientes, evidencias y hashes. Comparar defectos perceptivos con una referencia de 0.10 si está disponible, sin reescribirla. Si no existe referencia adecuada, indicarlo.

Criterio de promoción: CI íntegro, recorrido de producción completa real, controles técnicos conformes, revisión audiovisual específica completa y aprobación explícita. Una prueba sintética valida software y no sustituye la revisión de anatomía, narración, diseño o calidad didáctica. No publicar como estable si falta una condición.
