# Planner v0.3 — decisiones visuales asistidas

## Flujo
Mantener los archivos originales, el perfil del cliente y las capas fijas. Usar el planificador cuando se hayan identificado las estructuras en imágenes reales. No sustituye una revisión anatómica. Se adapta a la composición de Studio v0.2 y a sus controles; no altera narración, cues ni permisos. Los intervalos son relativos al bloque, en fotogramas enteros.

Crear `planes.json` en el proyecto. Cada entrada identifica una escena ya declarada en escenas.json y contiene capas base y rótulos. Las capas siguen el esquema de Studio. `auto_rect: true` admite hasta dos vistas no persistentes; las coloca en el centro y reserva columnas laterales. Las vistas persistentes requieren rectángulo fijo. Los rótulos se proponen en márgenes con ajuste a la fuente y jerarquía; se buscan rutas cortas sin intersecciones con otros conectores simultáneos ni cajas de texto/otras imágenes. Se conserva el ancla pixelar de la fuente, se comprueba alfa y recorte y se transforma al lienzo. El agente debe aportar evidencia real de la identificación, no solo un archivo que afirme que existe. El motor comprueba la existencia/hash de evidencia, no su veracidad. No adivina estructuras.

Ejemplo sintético; sustituir las rutas, evidencia y coordenadas por material revisado:
```json
[
  {
    "escena":"B01",
    "capas":[{"id":"vista","tipo":"imagen","recurso":"R01","archivo":"originales/vista.png","auto_rect":true,"entrada_frames":12}],
    "rotulos":[{"id":"r1","objetivo":"vista","ancla_px":[100,200],"texto":"Término anatómico","fuente":"identidad/fuente.ttf","evidencia_ancla":"evidencias/ancla_R01.png","jerarquia":"narrado","inicio":12,"fin":72,"color":"#FFFFFF"}]
  }
]
```

El rótulo debe comenzar tras finalizar la entrada de su objetivo y terminar antes o en su salida; ajustar tiempos a la voz, no retrasarlos sin criterio. `jerarquia` narrado/complementario; tamaños iniciales 56/42, mínimos 44/34 px. El color elegido debe contrastar con su contorno al menos 4.5:1; ello no garantiza contraste con el fondo real. Entradas de imagen predeterminadas fade, scale si existe origen y slide para intención comparar. Capas ya persistentes no se reaniman. Una animación biomecánica compleja sigue requiriendo composición específica.

```bash
python scripts/planner.py PROYECTO
# revisar output/planes y output/planificacion.json
python scripts/planner.py PROYECTO --apply
python scripts/studio.py compose PROYECTO
```

Sin --apply se escribe solo una propuesta. Con --apply se crean originales/planificados/ID.json y se actualiza composición de escena, sin reemplazar composiciones manuales. Si cualquier plan está bloqueado no se aplica el lote. Un plan generado se verifica por hash de especificación, código, recursos, fuente tipográfica y evidencia; cualquier cambio requiere nueva planificación antes del render. Conservar la última versión aprobada separada. No confundir caché de clips con aprobación de calidad.

## Límites
Rutas poligonales deterministas y búsqueda finita codiciosa: no garantizan encontrar toda solución posible, ni detectan trazos impresos o todos los estados intermedios de animación. En caso de bloqueo, redistribuir capas, conservar una vista orientadora o dividir escena, no forzar cruces. Límite preventivo: más de seis cajas de texto/tarjeta simultáneas o más de 24% de área sumada bloquea la propuesta; es una heurística modificable mediante regresión, no una regla anatómica. No se reposicionan vistas persistentes automáticamente. El fondo, la firma y el color continúan sujetos al perfil aprobado. Comprobar visualmente cada bloque en movimiento.

## Diagnóstico y diario
```bash
python scripts/quality.py masks PROYECTO
python scripts/quality.py record PROYECTO --ficha originales/correccion.json
```
El diagnóstico genera evidencias/mascaras_avanzadas/informe.json y muestras claro/oscuro con candidatos de entrantes/salientes a 3/5/9 px, islas pequeñas y fracción de semialfa en borde. No altera imágenes. Puede señalar anatomía legítima; no certifica halos cromáticos, baches ni bordes a escala final. Revisar y reconstruir desde el original si procede.

Ficha de corrección (JSON): id único, fecha, defecto, causa, correccion, regla_propuesta, alcance (escena/cliente/transversal), estado (OBSERVADA/APROBADA_USUARIO), evidencias (lista de rutas locales); si aprobada, aprobacion (ruta a constancia real). Se registra en aprendizajes.json con hashes e idempotencia. Un cambio usa nuevo ID. Toda promoción queda pendiente de revisión y regresión. No subir materiales privados ni aprendizajes identificables al repositorio público; generalizar y añadir pruebas de regresión antes de promover una regla. No es entrenamiento del modelo.

## Estado
Automatización geométrica probada con fixtures sintéticos, no validada aún en un episodio real. La prueba audiovisual integral sintética pasó en ejecución aislada; la corrida conjunta alcanzó el límite del entorno. CI remoto y validación de un episodio real siguen pendientes. El módulo no reconoce anatomía, fonemas, halo cromático ni intención clínica automáticamente.
