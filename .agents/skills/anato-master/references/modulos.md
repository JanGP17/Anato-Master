# Módulos de ejecución (internos)

## recursos
Cotejar guion/voz con referencias (Netter 8.ª, Grant 15.ª, Latarjet, publicaciones pertinentes). Inventario por ID: cliente, original, fuente exacta, página/lámina/figura, licencia, atribución, derechos, uso y máscara. Buscar banco propio antes de adquirir. No generativo salvo autorización. Guardar versiones originales y derivadas. Inspeccionar máscara contra original sobre fondo blanco, negro y real a escala final/zoom. No declarar recorte limpio por un algoritmo; comparar bordes y detalles anatómicos. Guardar evidencia. Si no subsanable, reemplazar. No distribuir atlas dentro de la skill.

## design
Cargar perfil exacto, fondo, firma, colores, tipos y efectos. Composición a 1920×1080, zonas seguras, anatomía protagonista, mayor jerarquía de rótulos narrados. Textos directos y no subtítulos. Reservar tarjetas para conceptos, comparaciones o clínica: no encerrar cada ancla. No mezclar identidad ni bancos. Rutas sin cruces: anclas primero, distribuir rótulos, revisar grosor/halo y frames intermedios; reutilizar líneas impresas útiles. Resaltar sobre anatomía, no detrás. Citas discretas por escena, no suprimir atribuciones requeridas.

## motion
Construir capas editables. Animar entrada de cada imagen nueva según intención, mantener figuras que siguen explicándose; cambio de escala/desplazamiento/entrada suave con easing. Conectores revelados hacia ancla y nodo, resalte focal. Para lupa, mostrar ubicación y ampliar sustancialmente sin inventar detalle. Para biomecánica mostrar dirección y eje real; no atribuir magnitudes no verificadas. Caso clínico según guion, no desenlace ficticio. TC/RM original intacta, overlays diferenciados. Comparar variantes como ejemplos distintos. Inspeccionar movimiento, no solo fotos.

## sync
Hoja de cues por término y evento (frames, texto, escena, ancla, método y sonido). Cotejar audio real y guion, preferir alineación revisada escuchando. Estimada si solo pausas/proporciones. No superponer sonidos por palabra; usar únicamente SFX aprobados, voz dominante. Guardar audio original y mezcla; auditar clipping, inteligibilidad y alineación. El script controla intervalo y catálogo, no semántica ni correspondencia fonética.

## render
Componer clips sin audio a resolución nativa, CFR 24 y número exacto de frames. Registrar dependencias de cada bloque (compositor/código, recursos, fuente, cue/plan, fondo); actualizar clip si cambia dependencia. Render cachea normalización y reconstruye solo los clips que cambiaron. No usar `-shortest` para ocultar discrepancias. Una única mezcla continua, no cortes de voz entre bloques. No reemplazar el máster original. Generar candidato único, muestras y reporte. Compresión opcional solo después de verificar calidad; al cambiar candidato, auditar nuevamente.

## audit
Puertas Q01–Q17 de R03. Para cada escena inspeccionar recortes, anclas, etiquetas y trayectorias, contraste móvil, entrada y continuidad, sincronía real; clínica/lupa/TC solo si aplican y NA justificado. Para el conjunto validar guion, identidad, permisos, fuentes, audio, parámetros, uniones y decodificación. `audit` no evalúa anatomía por píxeles ni confirma que se escuchó; solo controla existencia y coherencia del registro y medidas técnicas. No marcar CONFORME sin evidencia verificable. El cierre requiere además aprobación explícita del usuario. Registrar causa y prevención de cada fallo.
