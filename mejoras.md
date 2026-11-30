# Mejoras de wakechart

Análisis del código al 2026-11-30 (commit `cfef502`, versión 0.1.1). Ordenado por prioridad dentro de cada sección.

## Bugs (reproducidos)

### 1. Los commits se ordenan como texto, no por instante real
`cli.py:134` (`commits.sort(key=lambda c: c["date"])`) y `cli.py:141` (tags).
Compara strings ISO con zonas horarias distintas. Prueba: un commit a las 12:30Z y otro 30 min después a las 10:00-03:00 (13:00Z) quedaron en orden inverso, y el segundo recibió el *lead-in* de 20 min en vez de unirse a la sesión.
Afecta a repos con autores en varias zonas y a los cambios de horario de verano.
**Arreglo:** ordenar con `parse(c["date"])` (y `parse(t["date"])` en tags).

### 2. Un `roadmap.json` mal formado da un traceback
`load_json` no captura `json.JSONDecodeError`: el agente ve el stack completo en vez de `wakechart: error: roadmap.json línea 2 columna 1: …`.
Lo mismo en `validate`/`resolve`: una fase sin `id` da `KeyError`; una fecha inválida en `match.from`/`to` da `ValueError`; una fecha inválida en `estimate` pasa sin error y en el visor da `NaN`, lo que deja el Gantt en blanco.
**Arreglo:** envolver la lectura en `WakeError` con archivo/línea/columna y validar las fechas.

### 17. Rutas con caracteres no ASCII se clasifican mal
`git log --numstat` entrega `"docs/a\303\261o.md"` (entre comillas y con escapes octales) porque `core.quotePath` está activo por defecto. Prueba: `docs/año.md` quedó como **Code** en vez de **Docs**. Afecta a cualquier repo con nombres en español, acentos, eñes, etc.
**Arreglo:** `git -c core.quotePath=false log …`, o mejor `-z` para que tampoco haya problemas con tabs o saltos de línea en los nombres.

### 18. El dogfood del CI va a fallar en todo pull request
`.wakechart/projects/wakechart/project.json` usa `refs: ["main"]`. En un PR, `actions/checkout` deja HEAD separado y solo existe `origin/main`, no `main`. Simulado localmente: `fatal: ambiguous argument 'main': unknown revision`. Todavía no se notó porque no ha habido PRs.
Además, con `--strict`, el commit de merge que crea GitHub para el PR quedaría sin clasificar.
**Arreglo:** que `extract` pruebe `origin/<ref>` cuando `<ref>` no existe, o usar `refs: ["HEAD"]` en el dogfood; y decidir qué hacer con los merges (ver 20).

### 19. Commits con el mismo timestamp quedan en orden inverso
`git log` entrega del más nuevo al más viejo y el `sort` es estable, así que los commits del mismo segundo (rebases, scripts, merges) quedan al revés. Prueba: `Merge branch feat` quedó antes de `init` y de `feat`.
**Arreglo:** `git log --reverse` o romper el empate por posición. Se arregla junto con el 1.

## Robustez y validación

### 20. Los commits de merge no se tratan aparte
Se guarda `"merge": true` pero nadie lo usa. Los merges tienen 0 archivos y 0 líneas, ocupan barras y en flujos con PR aparecen como "sin clasificar" en cada merge.
**Arreglo:** opción en `project.json` (`"merges": "skip" | "follow-parent" | "classify"`) o `--no-merges` por defecto con la posibilidad de incluirlos.

### 21. `refs` se pasan a git sin `--` ni `--end-of-options`
Un ref como `--output=archivo` en `project.json` se interpretaría como opción de `git log` (que escribe archivos), lo que contradice la regla "el repo objetivo es de solo lectura". En CI, un PR puede cambiar `project.json`. Además, sin `--`, un ref con el mismo nombre que un archivo es ambiguo.
**Arreglo:** validar que los refs no empiecen con `-` y agregar `--` después de los refs. De paso, el mensaje de error muestra los caracteres de control `\x1e`/`\x1f` del formato; conviene recortarlo.

### 22. Reglas de disciplina sensibles a mayúsculas y solo en la raíz
`fnmatchcase`: `README.MD`, `Docs/`, `*.PNG` caen en **Code** (comprobado con `README.MD`). Las reglas de la plantilla (`tests/*`, `Dockerfile`, `docs/*`) solo coinciden en la raíz: `pkg/tests/x.py` o `api/Dockerfile` no.
**Arreglo:** comparar sin mayúsculas en las extensiones y agregar `**/tests/*`, `**/Dockerfile`, etc. a la plantilla, o soportar `**` explícito.

### 3. `validate` no aplica todo el esquema y corta en el primer error
No revisa: patrón de ID `T###`, IDs de fase duplicados, `priority`, fechas de `estimate` y `match`, `estimate.start <= end`, ciclos en `depends`. Como se detiene en el primer error, el agente itera uno por uno.
**Arreglo:** juntar todos los errores y reportarlos de una vez.

### 4. IDs sin escapar en el HTML del visor
`data-id="${it.id}"` en `bars()` y en las filas, `idList`, `blocks` en `openItem`. Los IDs no se validan en Python y el visor importa bundles ajenos (que además quedan guardados en localStorage). `repo_url` acepta `javascript:`.
**Arreglo:** validar el patrón en Python, usar `esc()` en todos los IDs y aceptar solo `http(s)://` en `repo_url`.

### 5. El JSON embebido solo escapa `</`
`cli.py:303`. Dentro de `<script>`, `<!--` también altera el parseo del HTML. Los asuntos de commit son texto arbitrario.
**Arreglo:** reemplazar todo `<` por `<`.

### 6. Prefijos de hash ambiguos se asignan en silencio
`resolve` usa `setdefault` por prefijo: si un prefijo de 7 caracteres coincide con dos commits, gana el primero sin aviso. Además genera 34 entradas por commit.
**Arreglo:** buscar por prefijo bajo demanda y avisar cuando haya ambigüedad.

## Rendimiento

### 7. La extracción "incremental" no lo es
`extract` corre `git log --numstat` sobre todo el historial cada vez; solo se salta el parseo de commits conocidos. El numstat es lo caro.
**Arreglo:** listar hashes (`--format=%H`) y pedir numstat solo de los nuevos (`git log --no-walk --stdin --numstat`).

### 8. Fechas parseadas de nuevo por cada regla `match`
`resolve` llama a `parse(c["date"])` por regla y por commit: O(reglas × commits).
**Arreglo:** parsear una sola vez.

## Producto / UX

### 9. Workspace con varios proyectos: sin `index.html` en Pages
`--index` se ignora si hay más de un proyecto (`a.index and len(ids) == 1`), así que la Action deja `_site/` sin `index.html` y la raíz da 404.
**Arreglo:** generar un índice que enlace los proyectos.

### 10. Salida legible por máquina para agentes
Los agentes parsean texto y solo ven 20 commits sin clasificar.
**Arreglo:** `wakechart build --json` o un comando `unclassified <id>`.

### 11. Sesiones globales, no por autor
Con dos personas trabajando en paralelo, la barra de una arranca en el commit de la otra.
**Arreglo:** opción `session_scope: "author"`.

### 12. Enlaces profundos y accesibilidad del modal
El visor lee `#T001` pero no lo escribe al abrir un entregable (no se puede copiar el link). El modal no atrapa el foco ni lo devuelve al cerrar. Sin `teams`, la pestaña Equipos muestra "sin resultados" en vez de ocultarse.

### 13. Bundles importados en localStorage sin control de cuota
Si se excede la cuota, `store.set` falla en silencio y aun así se muestra el toast "importado"; al recargar, el bundle desapareció.

### 23. Las fechas del visor no muestran el año
`dshort`/`dfull` dan "3 ene, 10:00". En proyectos de más de un año son ambiguas: en el modal (periodo, commits), las tarjetas de versiones, la tabla de sin clasificar, la actividad reciente y el Markdown exportado. Solo la escala de 1 mes muestra el año.
**Arreglo:** agregar el año cuando no es el año de "Ahora", o siempre en el modal y en el Markdown.

### 24. La versión de un entregable se deduce por fecha, no por ascendencia
El visor asigna a un entregable el primer tag con fecha posterior a su último commit. Si un tag se crea en otra rama, o un tag anotado se crea tarde, la versión queda mal.
**Arreglo:** calcular en `extract` qué tag contiene cada commit (`git tag --contains` o `git name-rev --tags`), que sigue siendo de solo lectura.

## Tests y desarrollo

### 14. Los tests no corren sin instalar el paquete
`python -m unittest discover -s tests` falla con `ModuleNotFoundError` si no se hizo `pip install`.
**Arreglo:** que `tests/` agregue `src` al path, o documentar `pip install -e .` en `AGENTS.md`.

### 15. Faltan tests
Zonas horarias mixtas (bug 1), `match` con `from`/`to`, hash explícito que le gana a una regla, JSON mal formado, build con varios proyectos, prefijos ambiguos.

### 16. Publicar en PyPI
Hoy se instala desde git `main`. Con tags y PyPI: `pipx install wakechart`.
