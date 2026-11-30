# Mejoras de wakechart

Análisis del código al 2026-11-30 (commit `cfef502`, versión 0.1.1). Ordenado por prioridad dentro de cada sección.

Cada hallazgo conserva el diagnóstico original y muestra su estado en el [roadmap de wakechart](.wakechart/projects/wakechart/roadmap.json).

Los 24 hallazgos de esta revisión están marcados como resueltos. Las mejoras posteriores y el trabajo pendiente se mantienen en el roadmap. A la fecha de esta actualización no quedan entregables pendientes: T011 (importación de issues e hitos de GitHub) y T007 (mantenimiento del propio roadmap) están terminados.

## Bugs (reproducidos)

### 1. Los commits se ordenan como texto, no por instante real

**Resuelto en T015 (`c879beb`).** Orden por instante real en commits y tags.

`cli.py:134` (`commits.sort(key=lambda c: c["date"])`) y `cli.py:141` (tags).
Compara strings ISO con zonas horarias distintas. Prueba: un commit a las 12:30Z y otro 30 min después a las 10:00-03:00 (13:00Z) quedaron en orden inverso, y el segundo recibió el *lead-in* de 20 min en vez de unirse a la sesión.
Afecta a repos con autores en varias zonas y a los cambios de horario de verano.
**Arreglo:** ordenar con `parse(c["date"])` (y `parse(t["date"])` en tags).

### 2. Un `roadmap.json` mal formado da un traceback

**Resuelto en T016 (`ffc4af3`).** El error de lectura identifica archivo, línea y columna. Las fechas inválidas se reportan durante la validación.

`load_json` no captura `json.JSONDecodeError`: el agente ve el stack completo en vez de `wakechart: error: roadmap.json línea 2 columna 1: …`.
Lo mismo en `validate`/`resolve`: una fase sin `id` da `KeyError`; una fecha inválida en `match.from`/`to` da `ValueError`; una fecha inválida en `estimate` pasa sin error y en el visor da `NaN`, lo que deja el Gantt en blanco.
**Arreglo:** envolver la lectura en `WakeError` con archivo/línea/columna y validar las fechas.

### 17. Rutas con caracteres no ASCII se clasifican mal

**Resuelto en T015 (`c879beb`).** La extracción desactiva `core.quotePath` para conservar las rutas no ASCII.

`git log --numstat` entrega `"docs/a\303\261o.md"` (entre comillas y con escapes octales) porque `core.quotePath` está activo por defecto. Prueba: `docs/año.md` quedó como **Code** en vez de **Docs**. Afecta a cualquier repo con nombres en español, acentos, eñes, etc.
**Arreglo:** `git -c core.quotePath=false log …`, o mejor `-z` para que tampoco haya problemas con tabs o saltos de línea en los nombres.

### 18. El dogfood del CI va a fallar en todo pull request

**Resuelto en T015 y T017 (`c879beb`, `b1263a3`).** Una prueba cubre la alternativa `origin/<ref>`. Otra verifica que el modo estricto funciona con el merge omitido en un checkout separado que simula un PR.

`.wakechart/projects/wakechart/project.json` usa `refs: ["main"]`. En un PR, `actions/checkout` deja HEAD separado y solo existe `origin/main`, no `main`. Simulado localmente: `fatal: ambiguous argument 'main': unknown revision`. Todavía no se notó porque no ha habido PRs.
Además, con `--strict`, el commit de merge que crea GitHub para el PR quedaría sin clasificar.
**Arreglo:** que `extract` pruebe `origin/<ref>` cuando `<ref>` no existe, o usar `refs: ["HEAD"]` en el dogfood; y decidir qué hacer con los merges (ver 20).

### 19. Commits con el mismo timestamp quedan en orden inverso

**Resuelto en T015 (`c879beb`).** Se invierte el historial de Git antes de ordenar por fecha, de modo que los empates quedan del commit más antiguo al más reciente.

`git log` entrega del más nuevo al más viejo y el `sort` es estable, así que los commits del mismo segundo (rebases, scripts, merges) quedan al revés. Prueba: `Merge branch feat` quedó antes de `init` y de `feat`.
**Arreglo:** `git log --reverse` o romper el empate por posición. Se arregla junto con el 1.

## Robustez y validación

### 20. Los commits de merge no se tratan aparte

**Resuelto en T017 (`b1263a3`).** `project.json` admite `skip` (predeterminado), `follow-parent` y `classify`.

Se guarda `"merge": true` pero nadie lo usa. Los merges tienen 0 archivos y 0 líneas, ocupan barras y en flujos con PR aparecen como "sin clasificar" en cada merge.
**Arreglo:** opción en `project.json` (`"merges": "skip" | "follow-parent" | "classify"`) o `--no-merges` por defecto con la posibilidad de incluirlos.

### 21. `refs` se pasan a git sin `--` ni `--end-of-options`

**Resuelto en T015 (`c879beb`).** Se rechazan refs que empiezan con `-`, se delimita la lista de refs y los errores omiten los caracteres de control del formato.

Un ref como `--output=archivo` en `project.json` se interpretaría como opción de `git log` (que escribe archivos), lo que contradice la regla "el repo objetivo es de solo lectura". En CI, un PR puede cambiar `project.json`. Además, sin `--`, un ref con el mismo nombre que un archivo es ambiguo.
**Arreglo:** validar que los refs no empiecen con `-` y agregar `--` después de los refs. De paso, el mensaje de error muestra los caracteres de control `\x1e`/`\x1f` del formato; conviene recortarlo.

### 22. Reglas de disciplina sensibles a mayúsculas y solo en la raíz

**Resuelto en T017 (`b1263a3`).** Las reglas ignoran mayúsculas y minúsculas y la plantilla usa `**/` para rutas anidadas.

`fnmatchcase`: `README.MD`, `Docs/`, `*.PNG` caen en **Code** (comprobado con `README.MD`). Las reglas de la plantilla (`tests/*`, `Dockerfile`, `docs/*`) solo coinciden en la raíz: `pkg/tests/x.py` o `api/Dockerfile` no.
**Arreglo:** comparar sin mayúsculas en las extensiones y agregar `**/tests/*`, `**/Dockerfile`, etc. a la plantilla, o soportar `**` explícito.

### 3. `validate` no aplica todo el esquema y corta en el primer error

**Resuelto en T016 (`ffc4af3`).** `validation_errors` acumula los errores de IDs, fechas, estimaciones y dependencias.

No revisa: patrón de ID `T###`, IDs de fase duplicados, `priority`, fechas de `estimate` y `match`, `estimate.start <= end`, ciclos en `depends`. Como se detiene en el primer error, el agente itera uno por uno.
**Arreglo:** juntar todos los errores y reportarlos de una vez.

### 4. IDs sin escapar en el HTML del visor

**Resuelto en T016 (`ffc4af3`).** Se validan los IDs en Python, se escapan al mostrarlos y se restringen los enlaces del repositorio a HTTP(S).

`data-id="${it.id}"` en `bars()` y en las filas, `idList`, `blocks` en `openItem`. Los IDs no se validan en Python y el visor importa bundles ajenos (que además quedan guardados en localStorage). `repo_url` acepta `javascript:`.
**Arreglo:** validar el patrón en Python, usar `esc()` en todos los IDs y aceptar solo `http(s)://` en `repo_url`.

### 5. El JSON embebido solo escapa `</`

**Resuelto en T016 (`ffc4af3`).** El JSON embebido escapa cada `<` como `\u003c`.

`cli.py:303`. Dentro de `<script>`, `<!--` también altera el parseo del HTML. Los asuntos de commit son texto arbitrario.
**Arreglo:** reemplazar cada `<` por `\u003c`.

### 6. Prefijos de hash ambiguos se asignan en silencio

**Resuelto en T016 (`ffc4af3`).** Los prefijos ambiguos generan un aviso y quedan sin asignar por ese prefijo.

`resolve` usa `setdefault` por prefijo: si un prefijo de 7 caracteres coincide con dos commits, gana el primero sin aviso. Además genera 34 entradas por commit.
**Arreglo:** buscar por prefijo bajo demanda y avisar cuando haya ambigüedad.

## Rendimiento

### 7. La extracción "incremental" no lo es

**Resuelto en T018 (`9e070ff`).** Git calcula `numstat` solo para commits sin caché. En un repositorio sintético de 5.000 commits, la mediana fue de 2,955 s sin caché y 0,921 s con caché.

`extract` corre `git log --numstat` sobre todo el historial cada vez; solo se salta el parseo de commits conocidos. El numstat es lo caro.
**Arreglo:** listar hashes (`--format=%H`) y pedir numstat solo de los nuevos (`git log --no-walk --stdin --numstat`).

### 8. Fechas parseadas de nuevo por cada regla `match`

**Resuelto en T018 (`9e070ff`).** `resolve` reutiliza la fecha analizada de cada commit al aplicar reglas y calcular intervalos.

`resolve` llama a `parse(c["date"])` por regla y por commit: O(reglas × commits).
**Arreglo:** parsear una sola vez.

## Producto / UX

### 9. Workspace con varios proyectos: sin `index.html` en Pages

**Resuelto en T019 (`8c3d63d`).** Con `--index`, la portada enlaza todos los proyectos. Se verificaron la raíz y los dos enlaces por HTTP en una compilación local con las opciones de Pages.

`--index` se ignora si hay más de un proyecto (`a.index and len(ids) == 1`), así que la Action deja `_site/` sin `index.html` y la raíz da 404.
**Arreglo:** generar un índice que enlace los proyectos.

### 10. Salida legible por máquina para agentes

**Resuelto en T019 (`8c3d63d`).** `build --json` y `all --json` entregan la lista completa de commits sin clasificar por proyecto, incluso cuando `--strict` devuelve un error.

Los agentes parsean texto y solo ven 20 commits sin clasificar.
**Arreglo:** `wakechart build --json` o un comando `unclassified <id>`.

### 11. Sesiones globales, no por autor

**Resuelto en T019 (`8c3d63d`).** `"session_scope": "author"` calcula las sesiones por autor. La prueba distingue dos autores con el mismo nombre.

Con dos personas trabajando en paralelo, la barra de una arranca en el commit de la otra.
**Arreglo:** opción `session_scope: "author"`.

### 12. Enlaces profundos y accesibilidad del modal

**Resuelto en T020 (`faedb77`).** El modal refleja el ID en la URL, mantiene el foco con Tab y Shift+Tab y lo devuelve al cerrar. El visor oculta Equipos si ningún entregable está asignado a un equipo.

El visor lee `#T001` pero no lo escribe al abrir un entregable (no se puede copiar el link). El modal no atrapa el foco ni lo devuelve al cerrar. Sin `teams`, la pestaña Equipos muestra "sin resultados" en vez de ocultarse.

### 13. Bundles importados en localStorage sin control de cuota

**Resuelto en T020 (`faedb77`).** Si el navegador rechaza el guardado, el visor muestra un aviso y mantiene el proyecto que estaba abierto. Verificado en Chromium con una cuota agotada simulada.

Si se excede la cuota, `store.set` falla en silencio y aun así se muestra el toast "importado"; al recargar, el bundle desapareció.

### 23. Las fechas del visor no muestran el año

**Resuelto en T020 (`faedb77`).** El visor incluye el año cuando difiere del año de «Ahora». Verificado en Chromium y en el modal en español.

`dshort`/`dfull` dan "3 ene, 10:00". En proyectos de más de un año son ambiguas: en el modal (periodo, commits), las tarjetas de versiones, la tabla de sin clasificar, la actividad reciente y el Markdown exportado. Solo la escala de 1 mes muestra el año.
**Arreglo:** agregar el año cuando no es el año de "Ahora", o siempre en el modal y en el Markdown.

### 24. La versión de un entregable se deduce por fecha, no por ascendencia

**Resuelto en T020 (`faedb77`).** El visor usa la primera etiqueta que contiene todos los commits del entregable. La prueba cubre etiquetas en ramas separadas, una versión común y cambios de etiquetas con caché.

El visor asigna a un entregable el primer tag con fecha posterior a su último commit. Si un tag se crea en otra rama, o un tag anotado se crea tarde, la versión queda mal.
**Arreglo:** calcular en `extract` qué tag contiene cada commit (`git tag --contains` o `git name-rev --tags`), que sigue siendo de solo lectura.

## Tests y desarrollo

### 14. Los tests no corren sin instalar el paquete

**Resuelto en T021 (`c879beb`).** Los tests agregan `src/` a la ruta de importación y se ejecutan desde un checkout sin instalar el paquete.

`python -m unittest discover -s tests` falla con `ModuleNotFoundError` si no se hizo `pip install`.
**Arreglo:** que `tests/` agregue `src` al path, o documentar `pip install -e .` en `AGENTS.md`.

### 15. Faltan tests

**Resuelto en T021 (`6839801`).** Las pruebas cubren zonas horarias mixtas, JSON mal formado, prefijos ambiguos, build con varios proyectos, límites `from`/`to` y precedencia del hash explícito.

Zonas horarias mixtas (bug 1), `match` con `from`/`to`, hash explícito que le gana a una regla, JSON mal formado, build con varios proyectos, prefijos ambiguos.

### 16. Publicar en PyPI

**Resuelto en T010 (`8db3721`, `de75532`).** Publicada la versión 0.2.0 mediante Trusted Publishing. Una instalación aislada con `pipx install wakechart` obtuvo la versión 0.2.0 y ejecutó correctamente el comando.

Hoy se instala desde git `main`. Con tags y PyPI: `pipx install wakechart`.
