# Tercera producción real — consolidación v0.11.0

## Evidencia y límites
- La tercera producción recibió conformidad visual explícita en R05. Las revisiones de las tres producciones fueron 12, 7 y 5. Es una comparación descriptiva de temas distintos, no una prueba de causalidad ni medición de velocidad.
- Se prepararon tres ilustraciones y cinco animaciones programadas de cuatro segundos a 24 FPS. No se utilizó un generador neuronal de imagen/video; sus plantillas siguen pendientes de validación real.
- La auditoría del máster final reportó 4561 fotogramas, conservación de audio y decodificación íntegra. La copia de entrega redujo el peso de aproximadamente 83.04 MB a 34.67 MB, con SSIM medio 0.999073 sobre toda la secuencia. El resultado no garantiza igual calidad en otros contenidos ni sustituye inspección de bordes, texto, gradientes y movimiento.
- Continúan sin certificación exhaustiva la alineación fonética, la totalidad de anclas y los derechos de reproducción del atlas. La aprobación del montaje no elimina estos límites.
- Los archivos, nombres, voces y respaldos de producción son privados; no se publican en Git.

## Recomendaciones para el siguiente montaje
Estas técnicas se documentan como aprendizajes observados, no como nuevas reglas transversales certificadas. Validarlas en cada composición, registrar resultados y obtener autorización y regresiones antes de elevarlas a requisito automático.
1. Localizar el plano de corte en una vista orientadora antes de ampliar; contrastar orientación e inserciones individuales con la fuente. No anclar un término a una estructura invisible.
2. En modelos de contacto, evitar huecos incompatibles con el mecanismo mostrado y perfiles articulares excesivamente rectangulares. Comparar estados inicial, intermedio y final; distinguir carga cualitativa de una simulación validada.
3. En lesiones, conservar la rotura existente y animar su efecto mecánico si la narración no describe una progresión de la lesión. No inventar cambios patológicos.
4. En cambios de composición, evitar que dos títulos completos se superpongan; comprobar los fotogramas de entrada y salida. Mantener la incorporación progresiva de rótulos dentro de una composición estable.
5. Conservar máster y exportar una copia optimizada separada. Comparar secuencia completa, audio, tiempos y muestras visuales. El peso objetivo es flexible, no un requisito de llenar megabytes.
6. Preparar escenificaciones reconocibles de las situaciones del guion antes de pasar a la vista anatómica. No inventar diagnósticos, síntomas, pruebas ni resultados.
7. Registrar el método real de cada recurso: programado, modelo 3D, fuente existente o IA generativa. No atribuir a IA generativa lo que se produjo mediante programación; no afirmar mejora de prompts ni métricas que no se midieron.

## Promoción de software
La candidata 6e4df1b1f5765b16e9253077d97ceefc59d058cd completó CI con éxito: https://github.com/JanGP17/Anato-Master/actions/runs/46634856680. Esta promoción modifica documentación, no scripts ni pruebas. La validación de CI no demuestra automatización integral ni certificación clínica.
