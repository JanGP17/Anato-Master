# Estándar transversal de producción anatómica — calidad desde la primera iteración

**Revisión:** R03 · **Fecha:** 30/11/2026  
**Aplicación:** todos los videos anatómicos activos y futuros, de cualquier cliente.  
**Base:** actualización transversal R02, protocolo operativo R02, estándar Diego D05/G6-R17 y aprendizajes de Diego V01 R13–R15, incluidas las correcciones solicitadas para R16.

## 0. Instrucción de inicio para cada chat

Leer este documento completo y el expediente vigente del cliente antes de editar. Aplicar todas las reglas compatibles desde la primera versión del montaje. Esta adenda prevalece sobre criterios anteriores incompatibles de calidad, recorte, señalización, continuidad y renderizado. Mantener la identidad, firma, fondo, catálogo sonoro, guion, voz y decisiones específicas ya aprobadas de cada persona. No trasladar el estilo particular de Diego a otros clientes. No reabrir videos cerrados sin autorización ni reiniciar etapas válidas.

El objetivo es entregar una primera versión completa al nivel de acabado que se alcanzó durante las revisiones avanzadas de Diego V01, evitando que el usuario tenga que detectar reiteradamente defectos previsibles. Realizar las correcciones internas necesarias antes de presentar la versión. Una primera entrega de calidad no significa renunciar a las verificaciones ni garantizar que no habrá cambios posteriores.

## 1. Preparación y búsqueda de recursos

1. Leer íntegramente el guion, escuchar la narración y reconocer sus bloques, términos importantes, relaciones anatómicas, mecanismos y aplicaciones clínicas. Respetar voz y texto aprobados.
2. Consultar el banco propio de los seis videos del cliente, incluidas las entregas de otros chats accesibles. Reutilizar solo recursos compatibles; no mezclar bancos particulares de clientes. Confirmar que los archivos existen y se pueden abrir, no asumirlo por su nombre o por un enlace anterior.
3. Preparar una propuesta visual coherente por tema cuando todavía esté pendiente. Definir una vista maestra por región, sus ampliaciones, los recursos complementarios, animaciones, rótulos, anclas y tiempos. No imponer un máximo de escenas ni reducir cobertura para ajustarse a una cifra arbitraria. La voz y la complejidad del contenido determinan el ritmo.
4. Método activo: recopilación no generativa. Buscar ilustraciones existentes, modelos 3D fiables y recursos científicos con permisos compatibles. Consultar Netter, Grant, Latarjet y publicaciones pertinentes como referencias de exactitud. El acceso a un atlas no equivale a permiso de reproducción. Registrar fuente, página/lámina, licencia, atribución, archivo original y destino.
5. Resolver faltantes de manera autónoma cuando sea posible; comprobar archivos originales y alternativas autorizadas. Pedir al usuario únicamente los recursos indispensables que no se puedan obtener. Una miniatura web, maqueta o enlace no constituye un recurso descargado y validado.
6. Si el usuario reactiva expresamente el método de IA, recuperar el protocolo completo de tandas/mosaicos: búsqueda previa en el banco, prompt completo por tanda y por pieza, ejecución, recorte individual, inventario, auditoría anatómica y subsanación. No cambiar de método por iniciativa propia.

## 2. Recortes: estándar obligatorio de precisión y homogeneidad

**Ningún recorte con baches, dientes de sierra, mordeduras, halos de fondo o irregularidades artificiales debe pasar al montaje presentado.** La corrección empieza en la extracción original, no en el último renderizado.

### Procedimiento

- Conservar el archivo original a su máxima resolución útil. Extraer la figura con una máscara independiente y editable. Preferir trazado manual/vectorial o segmentación asistida con refinado manual cuando la separación cromática no sea fiable.
- Inspeccionar toda la silueta, especialmente curvas, concavidades, uniones, extremos, cabellos, nervios, vasos y bordes claros. Eliminar residuos del fondo, píxeles aislados, halos y agujeros introducidos por la extracción.
- Reconstruir desde el original los tramos afectados; ajustar la curva de la máscara y aplicar antialias subpíxel o supersampling cuando proceda. No limitarse a difuminar repetidamente una máscara ya dañada. No aplicar erosión, cierre morfológico o simplificación indiscriminada que borre estructuras pequeñas o fusione espacios anatómicos.
- Mantener la máxima fidelidad de la anatomía. Suavizar únicamente irregularidades artificiales: una apófisis, una sutura o una concavidad verdadera debe conservarse. Cuando precisión y limpieza parezcan incompatibles, revisar manualmente el original o utilizar un recurso más adecuado; no modificar la anatomía para ocultar el defecto.
- Evitar bordes gruesos de color, transparencias accidentales dentro de la figura y resplandores que disimulen una máscara defectuosa. El acabado de iluminación se aplica después de aprobar el recorte.
- Exportar alfa real si la figura debe integrarse al fondo. En TC, RM y registros cuyo contexto rectangular resulte necesario, conservar el encuadre informativo y preparar márgenes limpios; no forzar transparencia.

### Puerta de aceptación de recursos (antes del montaje)

Inspeccionar cada máscara sobre fondo claro, oscuro y el fondo real del cliente, a escala nativa y a la escala máxima prevista en el video. Comparar el borde con el original. Revisar a ampliación adicional si hay dudas y confirmar el resultado en 1920 × 1080 y en una vista reducida equivalente a celular. Guardar original, máscara, recorte final y evidencia comparativa. Rechazar cualquier bache artificial visible, halo residual, pérdida anatómica o recorte que se degrade durante un zoom. Corregirlo antes de montar la escena. Si un recurso no puede subsanarse, reemplazarlo o registrar el bloqueo.

## 3. Composición, acabado y continuidad visual

- Trabajar desde el inicio en resolución nativa 1920 × 1080, relación 16:9 y 24 FPS constantes, salvo especificación aprobada distinta. Mantener fondo y firma exactos del cliente, márgenes seguros y contraste legible.
- Mostrar anatomía reconocible, preferentemente a color y suficientemente grande. Utilizar el espacio disponible; evitar figuras diminutas, zonas vacías sin función y saturación. No sacrificar escala anatómica para introducir elementos innecesarios.
- Enriquecer ilustraciones planas con contraste local, luz direccional, sombras por planos, textura original y profundidad aparente cuando aporte claridad. La iluminación debe ser homogénea, controlada y estética; preservar color y relaciones anatómicas. No presentar relieve simulado como modelo 3D real.
- Mantener una vista maestra cuando la explicación continúa en la misma región. Añadir, desplazar o reducir elementos de forma progresiva en vez de cambiar toda la escena sin motivo. Evitar repetir una imagen si no aporta, pero conservarla cuando sirva de referencia.
- La portada muestra el título específico del tema. Diseñar una entrada con intención didáctica: cuando corresponda, una vista secundaria puede emerger desde la región que amplía, crecer y desplazarse a su posición definitiva mientras se conserva la anatomía principal. Evitar movimientos genéricos que desorienten.

## 4. Rótulos, textos y jerarquía

- Mostrar solo términos relevantes para comprender la narración. Títulos contundentes, rótulos principales grandes, secundarios proporcionados y contraste suficiente para leer en celular. Usar el estilo tipográfico y cromático aprobado de cada cliente.
- Escribir denominaciones directas: «Paciente», «Drenaje», «Quiasma óptico», «Seno esfenoidal». Eliminar del contenido destinado al espectador expresiones redundantes como «Paciente ilustrativo», «Imagen ilustrativa», «Referencia ósea», «Esquema», «Bosquejo» o «Representación» cuando no enseñan nada. Aplicar la misma limpieza a los textos didácticos escritos.
- No eliminar incertidumbre científica necesaria, atribuciones obligatorias ni distinciones clínicas relevantes. Registrar en la documentación técnica la procedencia de imágenes, carácter didáctico y limitaciones de evidencia. El rótulo «Paciente» no implica que un modelo o una ilustración corresponda a una persona diagnosticada realmente.
- Prohibidos los subtítulos de narración, karaoke, transcripción progresiva de frases completas, adornos textuales sin función y etiquetas provisionales visibles. No confundir la animación de términos anatómicos relevantes con subtitulado.
- Animar cada término pertinente en su capa: entrada diferenciada, ligero crecimiento y retorno cuando corresponda, estabilización y persistencia hasta que deje de aportar o cambie el escenario. No borrar y reintroducir rótulos sin motivo.

## 5. Señalización anatómica e iluminación focal

**Cero cruces entre anotaciones simultáneas**, incluyendo los fotogramas intermedios de cada entrada, salida o movimiento. No alterar intersecciones anatómicas reales para cumplir esta regla.

- Definir anclas anatómicas verificadas antes de ubicar textos. Distribuir rótulos por bandas libres siguiendo el orden de las estructuras; elegir rutas cortas, suaves y separadas. Trazos nítidos, suficientemente gruesos para móvil, con contraste acorde a la identidad. Evitar recorrer textos, zonas focales y firma. No utilizar corchetes opuestos ni marcos de cuatro esquinas descartados.
- Estructura puntual: conector con extremo exacto. Región: contorno o máscara focal ajustada. Trayecto: revelación progresiva siguiendo su recorrido. Concepto teórico: rótulo sin ancla ficticia, con acento discreto si corresponde.
- El conector debe dibujarse hacia el objetivo y revelarse en coherencia con la voz. Los rótulos, anclas y máscaras deben acompañar a su anatomía durante traslaciones y zooms. Si se cruzan rutas, recolocar rótulos o dividir la revelación en etapas; nunca apuntar a una estructura distinta para evitar un cruce.
- Iluminar la estructura o región mencionada, no aplicar manchas brillantes genéricas. Mantener textura, color y detalles internos reconocibles. Usar iluminación regional cuando no pueda verificarse un límite puntual; no inventar fronteras.

## 6. Animación, ritmo y sincronización

- Toda imagen nueva tiene una entrada animada propia con función narrativa: revelación, escala, desplazamiento, zoom o transición orientadora. No reiniciar una imagen persistente por cada cambio de rótulo. No deformar anatomía ni usar rebotes o movimientos gratuitos.
- Construir movimientos anatómicos plausibles. Explicar trayectorias, flujos, relaciones, cambios y mecanismos mediante capas, máscaras y animaciones propias o fuentes verificadas. No convertir variantes de individuos distintos en una evolución temporal ficticia.
- Mantener tiempo suficiente para observar, leer y entender. Conservar la duración original del audio; no acelerar o recortar la voz para acomodar una edición. No imponer duración fija a todas las escenas.
- Preparar una hoja de tiempos por bloque y término: inicio/fin, imagen, rótulo, ancla, acción, persistencia y sonido. Cotejar con escucha o alineación forzada revisada. Si solo se dispone de pausas y estimaciones, marcar sincronización ESTIMADA y no certificarla como exacta. Revisar especialmente los límites entre escenas para que ningún rótulo o resaltado quede sobre otra estructura.
- Efectos sonoros selectivos, sincronizados con acciones relevantes y subordinados a la voz. Respetar catálogo individual aprobado. No colocar SFX por cada término, trazo o imagen. Mantener pistas editables cuando sea posible; comprobar mezcla y clipping.

## 7. Lupa protagonista y enseñanza iterativa

Secuencia adaptable: orientación de región → localización → focalización → explicación de relaciones/mecanismo → correlato → continuidad.

- Mostrar primero la vista general reconocible; si hace falta, marcar la zona exacta y animar el acercamiento. Reducir o desplazar la vista general y dar protagonismo al detalle ampliado, que debe ser suficientemente grande y nítido. Señalar las estructuras directamente sobre él.
- Como referencia no rígida, el detalle puede ocupar 55–70 % del ancho útil y la vista general 20–30 % cuando coexistan. La ampliación tiene que mejorar efectivamente la lectura, sin inventar detalle ni magnificar píxeles inútiles. No forzar una lupa decorativa.
- Si la vista general ya muestra bien la estructura, señalizar allí. Volver a orientar cuando cambien región o perspectiva. No confundir lateralidades.

## 8. TC, RM, comparaciones y variantes

- La anatomía reconocible protagoniza la enseñanza; la imagen diagnóstica complementa, salvo que sea directamente comprensible y esté orientada. Preferir vistas compatibles; mostrar diferencias entre pacientes cuando correspondan.
- Mantener la imagen diagnóstica original y añadir señalización externa diferenciable. Orientar el plano y anterior/posterior o lateralidad si ayuda a interpretar. Aplicar resaltado homogéneo y estético sin ocultar hallazgos ni modificar intensidades diagnósticas.
- No señalar una estructura pequeña cuyo límite no se pueda comprobar. Utilizar indicación regional o una referencia adicional. No trasladar coordenadas de una TC a otra sin verificación. Conservar fuentes, atribuciones y anonimización.
- Para variantes anatómicas, comparar ejemplos distintos mediante vistas coherentes y señales equivalentes. No animarlos como crecimiento del mismo paciente ni atribuir hallazgos no documentados.

## 9. Caso clínico

Construir la secuencia según el guion: paciente → región → estructura → mecanismo → manifestación → correlato diagnóstico → aplicación clínica cuando corresponda. Evitar añadir etapas que el texto no contempla.

Usar un único paciente reconocible cuando sea suficiente. Evitar alternar retratos o dibujos redundantes. La anatomía interna debe aparecer mediante transición de orientación, no como una sucesión desconectada. Animar el mecanismo sin inventar deformaciones, síntomas ni resultados. Rotular «Paciente» cuando haga falta identificarlo. Si la RM o TC corresponde a otro caso, no presentarla como estudio del personaje. Mantener procedencia en el registro técnico. No añadir diagnósticos, tratamientos ni desenlaces ausentes de la narración.

## 10. Renderizado y reducción de iteraciones

1. Mantener proyecto editable, originales y versiones anteriores intactos. Organizar por cliente, tema, bloques y capas; no sobrescribir archivos de otro chat.
2. Preparar máscaras, imágenes, trazos, textos y capas de iluminación una sola vez y almacenarlos para reutilización. Invalidar el caché solo cuando cambien las dependencias correspondientes.
3. Renderizar por bloques desde el principio. Fijar inicio y fin en fotogramas enteros, mantener parámetros uniformes y documentar cortes. Priorizar herramientas de composición y codificación eficientes; evitar recodificar fotograma a fotograma todo el video si no es necesario.
4. Comprobar cada bloque antes de ensamblar. En revisiones, procesar únicamente los bloques modificados; copiar segmentos intactos sin recodificación cuando el códec, los GOP y cortes lo permitan. Si no es seguro, usar el método compatible preservando calidad y sincronía. No bajar la resolución ni FPS para superar límites de ejecución.
5. Conservar audio original y mezcla aprobada, duración y alineación. Ensamblar, comprobar uniones y decodificar el archivo final completo. Validar resolución, FPS, fotogramas, duración, PTS y audio mediante herramientas disponibles.
6. Si un procesamiento falla, conservar avance verificable, identificar la causa y corregir el procedimiento. No declarar terminado un archivo inexistente, incompleto o no reproducible. Entregar el MP4 real y evidencias; diferenciar pruebas visuales de edición efectiva.

## 11. Puertas de control antes de presentar la primera versión

| ID | Control | Evidencia mínima |
|---|---|---|
| Q01 | Guion íntegro, voz y cobertura de conceptos relevantes | Hoja de bloques y tiempos |
| Q02 | Banco exclusivo y fuentes verificadas | Inventario y permisos |
| Q03 | Identidad, fondo, firma y sonido correctos | Fotogramas y mezcla |
| Q04 | Máscaras homogéneas, sin baches ni halos | Comparación original/recorte a escala final |
| Q05 | Integridad anatómica de bordes y estructuras | Inspección contra fuente |
| Q06 | Composición grande, limpia y legible en móvil | Fotogramas representativos de cada bloque |
| Q07 | Rótulos directos, sin subtítulos ni redundancias | Inventario de textos y revisión visual |
| Q08 | Anclas correctas y cero cruces durante todo el movimiento | Fotogramas antes/durante/después y revisión de rutas |
| Q09 | Iluminación focal precisa, homogénea y no destructiva | Evidencia de resaltado |
| Q10 | Entrada de cada imagen y persistencia selectiva | Revisión audiovisual de transiciones |
| Q11 | Sincronización de términos, voz, trazos y SFX | Cues y escucha; indicar si es estimada |
| Q12 | Lupa útil, detalle protagonista y continuidad | Secuencia de ampliación |
| Q13 | TC/RM orientada y sin hallazgos inventados | Fuentes, comparación y señalización |
| Q14 | Caso clínico coherente y no redundante | Secuencia completa según guion |
| Q15 | Renderizado por bloques y conservación del audio | Registro de cortes y comprobación de uniones |
| Q16 | Exportación reproducible, FHD, 24 FPS y duración correcta | Metadatos y decodificación completa |
| Q17 | Derechos, atribución y anonimización | Registro legal de recursos |

Estados permitidos: PENDIENTE, CONFORME, NO CONFORME, NO APLICA (justificado). Comenzar todos los controles en PENDIENTE. Corregir las no conformidades antes de presentar el montaje como primera versión de calidad. Cuando exista un bloqueo real, informarlo y no certificar la puerta afectada. Revisar todas las escenas, no solo una muestra de portada. No declarar G6 cerrado sin aprobación explícita y controles aplicables completados; una revisión privada no equivale a entrega definitiva con derechos resueltos.

## 13. Transferencia y aprendizaje operativo

Registrar los defectos encontrados y su causa, la corrección aplicada, el criterio que previene su repetición y la evidencia de aceptación. Compartir únicamente aprendizajes transversales con los demás chats, conservando expedientes e identidades separados. No confundir este registro de aprendizaje con una modificación del entrenamiento del modelo.

La regla general es trabajar desde la primera iteración con criterios de acabado final. La revisión interna forma parte de producir bien; la revisión del usuario debe centrarse en decisiones de enseñanza y preferencias, no en repetir correcciones de bordes, rótulos, trazos o sincronización que ya se conocen.


Fuente: estándar R03 original, secciones universales 0–11 y 13. Los pendientes históricos de Diego V01 no son instrucciones activas.
