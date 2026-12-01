# Preproducción v0.4 — guion, escenas y recursos

## Requisitos
- Proyecto inicializado con anato.py, guion definitivo en texto plano o Markdown lineal y narración real; rutas relativas en proyecto.json, ambos archivos dentro del proyecto.
- Python y FFprobe; el motor usa duración real y 24 FPS. No corta ni reescribe el audio.
- Si se usan encabezados de Markdown, su texto se considera narrado. Retirar encabezados no narrados en una copia explícitamente revisada antes de ejecutar. Tablas, listas, enlaces, bloques de código y citas se rechazan: proporcionar texto narrado definitivo.
- Catálogo opcional de términos revisados por el agente y palabras temporizadas opcionales de una fuente externa. Sin marcas, se distribuye el tiempo proporcionalmente según palabras, de forma estimada. Incluso con marcas, revisar por escucha antes de cambiar el método de cue.

## Entradas opcionales

Ejemplo de catálogo JSON (sustituir por términos comprobados en el guion):
```json
[
  {"id":"lca","texto":"Ligamento cruzado anterior","alias":["ligamento cruzado anterior"]},
  {"id":"menisco_medial","texto":"Menisco medial"}
]
```

Las ocurrencias se comparan sin distinguir tildes ni mayúsculas, y se evita duplicar alias solapados del mismo término. Los términos compuestos del catálogo no se cortan por la mitad cuando hay un límite disponible. Si no existe catálogo, se sugieren candidatos léxicos de vocabulario limitado; no hay cues generados. El agente completa términos faltantes según la narración y fuentes fiables.

Palabras temporizadas: JSON con una fila por palabra del guion, en orden, incluyendo título si se narra. Ejemplo sintético:
```json
[
  {"palabra":"Ligamento","inicio_s":0.20,"fin_s":0.55},
  {"palabra":"cruzado","inicio_s":0.55,"fin_s":0.82},
  {"palabra":"anterior","inicio_s":0.82,"fin_s":1.17}
]
```
Se comprueba que la secuencia normalizada coincida íntegramente con el guion, que no existan solapes relevantes y que los tiempos estén dentro del audio. Si no coincide, resolver diferencias; no forzar alineación. Este módulo no transcribe voz.

Para recuperar candidatos del banco, los recursos inventariados pueden incluir una propiedad opcional `terminos` con IDs del catálogo, por ejemplo `["lca"]`. Solo se sugieren recursos del mismo cliente con derechos declarados AUTORIZADO y archivo disponible. Verificar las licencias, procedencia y anatomía antes de asignar; la declaración del manifiesto no es una verificación independiente. No se mezclan bancos.

## Ejecución

```bash
python scripts/preproduce.py PROYECTO --segundos 12
python scripts/preproduce.py PROYECTO --catalogo originales/catalogo.json --palabras originales/palabras.json
# Tras inspeccionar las propuestas, solo para timeline/cues vacíos:
python scripts/preproduce.py PROYECTO --catalogo originales/catalogo.json --palabras originales/palabras.json --apply
```

Se generan output/preproduccion.json (fichas completas), output/escenas.propuestas.json y output/cues.propuestos.json. Sin --apply no se alteran los manifiestos activos. Con --apply se regeneran las propuestas a partir de las entradas actuales y se inicializan total_frames, escenas.json y cues.json; si ya hay escenas o cues, se rechaza. No sobreescribir proyectos cerrados. Las escenas aplicadas contienen recursos vacíos y no pasan el preflight hasta completar la edición. No se aprueban perfiles ni cues automáticamente. Las huellas SHA-256 del guion, audio, inventario y catálogos incluidos registran las entradas de la propuesta.

Cada ficha incluye el texto narrado correspondiente, intervalo continuo, intención didáctica propuesta, tipos de recursos, candidatos de banco, términos del catálogo con ocurrencias, candidatos léxicos, sugerencia de composición y animación. La intención se propone por palabras clave: anatomía, orientación, movimiento, comparación o clínica. El objetivo de segundos es flexible (4–30); se favorecen límites de frases, se evita dividir términos del catálogo y se señalan bloques largos que requieren revisión. No se impone un número de escenas ni se omite texto para cumplir la duración.

## Continuar hacia edición

1. Revisar la cobertura del texto, tiempos reales y cortes; corregir la propuesta y completar escenas/cues según escucha. No convertir los rótulos en subtítulos.
2. Completar recursos, buscar únicamente lo necesario, registrar fuente, derechos y anclas verificadas. La ficha no es una lista definitiva de descargas ni un storyboard aprobado.
3. Crear planes.json según planner-v03.md; transformar cada ficha en capas reales, con la identidad aprobada, continuidad y animaciones que aporten.
4. Ejecutar máscaras, preflight, planificación, composición, render, muestras y auditoría según SKILL.md. Mantener la identidad individual y los cuatro sonidos aprobados cuando corresponda.
5. Comprobar la edición en movimiento y resolver controles pendientes. No entregar un informe en lugar del video cuando el usuario solicita edición.

## Límites
Heurísticas reproducibles, no comprensión clínica completa, no extracción semántica exhaustiva ni búsqueda automática de atlas. No se generan archivos visuales, planes renderizables ni anclas. El motor propone qué recursos y acciones revisar, y genera los manifiestos iniciales; la selección anatómica y la escucha siguen siendo necesarias. Los motores de composición/render conservan sus versiones v0.3.0. Ver PRUEBAS.md para resultados.
