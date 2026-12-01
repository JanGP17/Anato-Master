# SyncAV v0.7 — sincronización declarativa y mezcla

## Requisitos
Proyecto inicializado, guion definitivo lineal, narración original, escenas y cues existentes y capas declaradas. La habilidad no contiene un modelo de ASR o alineación forzada. Obtener marcas de palabras de una fuente autorizada y revisar por escucha. Las marcas deben cubrir en orden el guion normalizado íntegro, con inicio_s/fin_s, una palabra por fila y sin solapes relevantes. Ver preproduccion-v04.md. Si no existen, seguir el método estimado y revisar la voz; no fabricar marcas.

Crear sincronizacion.json en la raíz del proyecto. Ejemplo sintético (sustituir por IDs, tiempos, archivos y términos reales):

```json
{
  "palabras": "originales/palabras.json",
  "vinculos": [
    {"cue": 0, "rotulo": "label", "conector": "line", "objetivo": "fig", "ocurrencia": 1}
  ],
  "sonidos": [
    {"cue": 0, "archivo": "02_Toque.wav", "ganancia_db": -22, "offset_frames": 0}
  ]
}
```

- cue es índice entero base cero en cues.json; debe haber un vínculo por cada cue de tipo narrado. Revalidar índices si se reordena la lista. Los IDs son de capas dentro de la escena. objetivo debe ser imagen o lupa, rótulo texto o tarjeta, conector de tipo conector. El texto del rótulo debe coincidir con el cue normalizado. El motor no verifica anatómicamente los extremos del conector: el agente debe comprobar el ancla real y registrar evidencia.
- frase es opcional: forma literal de la narración que corresponde al término del cue, revisada por el agente. No usar frases no relacionadas para forzar sincronía. ocurrencia es base uno dentro de la escena; obligatorio si hay varias coincidencias. Una frase debe caber en la escena.
- Los intervalos de capa son relativos al bloque; los cues y marcas son globales. El inicio se redondea a frame más cercano (24 FPS). El rótulo y el trazado comienzan juntos y persisten hasta fin de escena. Repeticiones explícitas pueden vincular la misma pareja de capas y objetivo, conservando primera entrada. El objetivo debe estar visible y estable desde la aparición hasta el fin. Mantener continuidad o dividir escena si no es posible. No reanimar cada mención de un término ya persistente.
- Todos los efectos declarados en cues deben tener evento correspondiente. Un sonido por cue, exclusivamente nombre aprobado y archivo presente en identidad/sonidos/. Ganancia de -36 a -18 dB; valor predeterminado -22, offset entero hasta 3 frames en cualquier dirección; revisar su intención y balance. No confundir ganancia del efecto con loudness medido de la voz. Los nombres aprobados no autentican bytes de archivos privados; verificar catálogo e identidad antes de usar. Los efectos pueden terminar después de la escena pero nunca después del audio; revisar transiciones.

## Comandos
```bash
python scripts/syncav.py PROYECTO check
# Tras revisar informe, solo sin candidato/QA:
python scripts/syncav.py PROYECTO apply
# Revisar timings por escucha, actualizar método de cues si realmente corresponde.
# Si existen SFX declarados, generar mezcla después de fijar los cues:
python scripts/syncav.py PROYECTO mix
python scripts/syncav.py PROYECTO check
```

check escribe output/sincronizacion.json con cambios propuestos, desviaciones en milisegundos, frame de comienzo/final de frase y estado. No cambia manifiestos. AJUSTES_PENDIENTES o BLOQUEADO devuelve 2. COHERENTE_CON_MARCAS no equivale a sincronía auditiva verificada. Si la mezcla requerida no es válida devuelve bloqueo incluso con capas coherentes.

apply ajusta los cues y capas manuales de escenas independientes si la propuesta no tiene errores de objetivo ni geometría. No sobrescribe una composición generada por Planner: revisar tiempos de rotulos de planes.json, regenerar y repetir check. Cambiar un cue invalida la certificación anterior de su método temporal y lo deja ESTIMADA. Si existe candidato/QA, no modificar: conservar la revisión y crear otra autorizada. El motor no ajusta automáticamente la anatomía, los cruces ni los obstáculos irresolubles. Inspeccionar entradas, legibilidad, anclas, trazos, permanencia, continuidad y palabras importantes que aún no están declaradas.

mix crea output/mezcla_sync.wav PCM 48 kHz/24 bits mono o estéreo y actualiza la ruta mezcla de proyecto.json, sin cambiar narración. Coloca cada SFX por muestra correspondiente al fotograma y aplica su ganancia; si hay poco margen de pico reduce globalmente solo los efectos o bloquea. Limita simultaneidad a dos efectos, duración individual a diez segundos y narración a treinta minutos. Verifica número de muestras y PCM recodificado con tolerancia 2e-6; no garantiza calidad perceptiva. No añadir música/sonidos no declarados. Verificar output/mezcla_sync.json con hashes y niveles y escuchar el resultado completo. Modificar cues o marcas o SFX invalida la mezcla; revisar y mezclar antes del candidato. Cambios de dependencias de Studio que no modifican el timeline no invalidan la mezcla.

## Integración
Con sincronizacion.json presente, el orquestador verifica sincronía después del Planner y antes de componer; el render y auditoría verifican nuevamente e incluyen sus dependencias en la huella de insumos. No retira controles para forzar exportaciones. Proyectos antiguos sin esta especificación mantienen compatibilidad; aplicar la revisión auditiva obligatoria. No se certifica fonema, pronunciación, sincronía acústica, anatomía o estética automáticamente. No se implementa ASR local ni animación intrapalabra fonética. La prueba audiovisual nueva es sintética de dos segundos, no un episodio real. Ver PRUEBAS.md.
