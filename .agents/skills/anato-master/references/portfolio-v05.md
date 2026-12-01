# Portfolio v0.5 — gestión privada de producción multicliente

## Propósito
El repositorio público contiene habilidad, código, documentación y pruebas. El espacio de trabajo privado contiene proyectos y materiales autorizados. No es una base de datos de pagos ni se importan automáticamente clientes o videos históricos. Usar IDs ASCII minúsculos, máximo 64 caracteres, y rutas locales. Trabajar con un solo escritor por espacio; no usar transferencias para publicar datos.

```text
proyectos/gestion/
  clientes/
    joemi/
      vigente.json
      perfiles/<sha256>/perfil.json
      banco/<sha256>/recurso
      banco/<sha256>/registro.json
      proyectos/v01-r01/
        proyecto.json
        identidad/perfil.json
        recursos.json
        escenas.json
        cues.json
        originales/
        clips/
        evidencias/
        output/
```

## Comandos
Todos se ejecutan con `python scripts/portfolio.py WORKSPACE COMANDO ...` desde la carpeta de la habilidad, o desde la raíz con `make portfolio WORKSPACE=proyectos/gestion ARGS='COMANDO ...'`.

| Comando | Operación |
|---|---|
| profile CLIENTE ARCHIVO_JSON | Guarda una versión del perfil por hash y la selecciona como vigente. |
| new CLIENTE VIDEO TEMA | Inicializa un proyecto independiente usando snapshot vigente; no sobrescribe. |
| bank CLIENTE ARCHIVO PROCEDENCIA | Copia al banco del cliente, registra procedencia declarada y derechos PENDIENTE, devuelve hash y duplicado. |
| use CLIENTE VIDEO SHA256 | Copia al directorio originales desde el banco propio; no añade al inventario ni valida licencia. |
| status | Lista proyectos, estado y si el snapshot coincide con el perfil vigente. |
| close CLIENTE VIDEO APROBACION_RELATIVA | Reejecuta auditoría y requiere aprobación del candidato exacto. |
| export CLIENTE VIDEO ZIP_DESTINO | Escribe ZIP privado nuevo con inventario y hashes; nunca sobrescribe ZIP. |
| restore CLIENTE VIDEO ZIP_ORIGEN | Restaura tras verificar identidad, rutas, hashes y estado en destino inexistente. |

## Perfiles e identidad
El JSON requiere id coincidente y lista sfx_aprobados. Registrar una nueva versión no cambia los proyectos previos; su hash queda en proyecto.json. El init conserva los recursos de identidad ya distribuidos por la habilidad cuando existan. Registrar un perfil no copia fondos personalizados ni kits externos automáticamente: incorporar esos archivos autorizados al proyecto y verificar su correspondencia con la identidad. Mantener firma, fondo y paleta aprobados en sus rutas reales. Nunca inferir aprobación gráfica de un perfil provisional. La skill incluye perfil Joemí con cuatro sonidos, identidad gráfica aún provisional. No usar un perfil de otro cliente.

## Banco y versiones
La deduplicación es exacta por bytes dentro del cliente, no una comparación visual. Un mismo archivo en clientes distintos permanece separado. Los derechos quedan pendientes hasta revisión; use no asigna el recurso a escena. La revisión de fuentes, licencias y anclas es obligatoria. Los archivos de un proyecto son copias, no enlaces a banco. Para versiones posteriores usar un ID nuevo (v01-r02, etc.) y trabajar con recursos autorizados; no se clona automáticamente una edición anterior. Nunca reabrir un proyecto cerrado sin autorización.

## Cierre
Solo después de la revisión del usuario, conservar una constancia real en el proyecto vinculada al hash del candidato. Ejemplo de estructura, NO aprobación real:
```json
{"estado":"APROBADO_USUARIO","candidate_sha256":"HASH_SHA256_DEL_CANDIDATO","constancia":"Referencia verificable de la aprobación explícita del usuario"}
```
No fabricar esta ficha. Ejecutar close con su ruta relativa. El motor reejecuta audit, que debe devolver éxito; comprueba el hash y registra inventario de archivos (excepto cachés, .git y marcador). El estado CERRADO se verifica por hash. Las CLI de anato, studio, planner, preproduce y quality rechazan un proyecto marcado como cerrado. Las escrituras externas/directas no están impedidas por el sistema operativo: las alteraciones del inventario se detectan al consultar estado o exportar. No editar el marcador para reabrir; no equivale a firma digital, prueba legal de aprobación ni almacenamiento inmutable. Comprobar también entrega comprimida y sus permisos antes de cerrar.

## Transferencia entre chats
Exportar solo con autorización. ZIP incluye originales, perfiles, manifests, clips, evidencia y output presentes; excluye caché regenerable y metadatos Git. Puede contener información privada, por lo que nunca se publica en el repositorio. Se limita a 8 GiB sin comprimir y 20 000 archivos; no incluye todo el banco central ni perfil vigente del destino. La restauración exige registrar un perfil del mismo cliente, verifica el snapshot histórico del proyecto, rechaza rutas inseguras, enlaces, duplicados de nombres, hashes incorrectos y destino existente; usa directorio temporal antes de mover al destino. No valida autenticidad de un ZIP que alguien haya recompuesto con otros hashes; verificar procedencia de confianza y no ejecutar código ajeno. No cifra el contenido. Conservar copia del ZIP y trabajar en una única ubicación activa; no hay sincronización concurrente ni reconciliación automática. Tras importar, status informa si el perfil del proyecto ya no es el vigente; una versión antigua se mantiene, no se reemplaza automáticamente.

## Límites y validación
Las pruebas usan clientes sintéticos. El cierre de prueba utiliza un retorno de auditoría simulado; el comando real ejecuta audit. El sistema no sustituye la verificación anatómica, de derechos y de identidad. La v0.5 no migra proyectos históricos ni publica un inventario de personas, pagos o entregas reales. Ver PRUEBAS.md.
