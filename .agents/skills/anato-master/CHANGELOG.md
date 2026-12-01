# Cambios

## 0.3.0
- Planificador determinista optativo: una o dos vistas, rótulos con jerarquía y ajuste de texto, contraste relleno/contorno, rutas sin cruces ni obstáculos simultáneos, bloqueo por saturación y visibilidad estable; anclas verificadas por el agente, no inferidas.
- Propuestas separadas; aplicación explícita sin reemplazar composiciones manuales. Hash de plan, motor y recursos para detectar obsolescencia; integración con Studio.
- Diagnóstico de máscaras a 3, 5 y 9 píxeles, islas y semialfa, sin alteración destructiva.
- Diario estructurado de correcciones con evidencia e integridad; promoción transversal pendiente de revisión y regresión.
- Nuevas pruebas unitarias de planificación y calidad. La prueba audiovisual integral pasó en ejecución aislada (16.667 s). Las siete pruebas pasaron entre ejecuciones separadas; la corrida conjunta alcanzó el límite del entorno. CI remoto y validación de un video real pendientes.


## 0.2.0
- Studio declarativo de composición FHD 24 FPS por capas; imagen, lupa, foco, texto, tarjeta y conectores poligonales, entradas fade, slide, scale con origen.
- Hash de escena y dependencias para caché; integración con preflight de render/audit para rechazar clips obsoletos.
- Geometría de intersecciones simultáneas y avisos de solape y entrada.
- Heurística de máscaras con evidencia sobre fondos claros/oscuros, no modificación destructiva.
- Importación de palabras temporizadas con coincidencias ambiguas registradas, sin sobreescribir cues.
- Compresión H.264 a dos pasadas con SSIM, conservación de audio y master.
- Conserva perfil Joemí y sus 4 SFX autorizados; identidad gráfica provisional. No incluye atlas ni fuentes de terceros.

## 0.1.0
- Orquestación, preflight, ensamblaje cacheado y puerta de evidencia por escena y global.
