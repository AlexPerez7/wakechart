# Mejoras de wakechart

Análisis del código al 2026-11-30 (commit `cfef502`, versión 0.1.1). Ordenado por prioridad dentro de cada sección.

Cada hallazgo conserva el diagnóstico original y muestra su estado en el [roadmap de wakechart](../.wakechart/projects/wakechart/roadmap.json).

Los 24 hallazgos de esta revisión están marcados como resueltos. Las mejoras posteriores y el trabajo pendiente se mantienen en el roadmap. T011 (importación de issues e hitos de GitHub) y T007 (mantenimiento del propio roadmap) están terminados.

Los puntos 25-41 vienen de una revisión de diseño y UX del visor (2026-11-30, sobre una captura del propio roadmap) y están resueltos en la fase F6 (T022-T027).

Los puntos 42-57 vienen de una revisión de la presentación pública y la calidad (2026-12-12) y están resueltos en la fase F7 (T028-T032).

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

## Experiencia del visor (revisión de UX)

Revisión hecha sobre una captura del roadmap de wakechart a 1914 px de ancho, escala de 1 semana y tema oscuro. Ordenada por impacto.

### 25. La escala no se ajusta a los datos

**Resuelto en T023 (`2d28729`).** Escala «Ajustar» por defecto, Ctrl+rueda para zoom, arrastre para desplazar y doble clic en una fase para ampliarla. Las estimaciones de trabajo planificado también cuentan en la ventana.

Casi todo el trabajo ocurrió en unas horas del 30 de noviembre, pero la escala de 1 semana muestra de sábado a miércoles: las barras miden de 1 a 3 px y la mitad derecha del Gantt queda vacía. `SCALES` solo tiene ventanas fijas (`renderGantt`, `ppm = viewW / sc.win`).
**Arreglo:** escala «Ajustar» (por defecto) que calcula `win` con el rango de los entregables visibles; doble clic en una fase amplía su rango; Ctrl+rueda para zoom y arrastre del fondo para desplazar.

### 26. Las flechas de dependencia tapan los títulos

**Resuelto en T022 (`0311b2b`).** Las etiquetas de barra tienen fondo y quedan por encima de las flechas.

En T008-T010 la flecha cruza «Publicación en GitHub…». El SVG `.dependencies` se dibuja encima de `.blabel`.
**Arreglo:** fondo del color del panel (o `text-shadow`) en `.blabel` y etiquetas por encima del SVG.

### 27. Las dependencias no se pueden seguir

**Resuelto en T026 (`4d0a3a5`).** Las flechas se atenúan por defecto; al pasar el cursor o enfocar un entregable con vínculos se resalta su cadena anterior y posterior y se atenúa el resto.

Todas las flechas tienen el mismo peso. Con muchos entregables se mezclan.
**Arreglo:** flechas atenuadas por defecto; al pasar el cursor o seleccionar un entregable se resalta su cadena anterior y posterior y se atenúa el resto.

### 28. Duraciones de «1 min» parecen un error

**Resuelto en T024 (`71e365f`).** Los segmentos menores de 10 px se dibujan como marcadores (uno por commit) y se omiten las duraciones menores de 5 min.

Un entregable con un commit aislado dura minutos y se dibuja con el mínimo de 3 px (`bars()`), con la etiqueta «· 1 min».
**Arreglo:** cuando la barra mida menos de unos píxeles, mostrar un marcador (rombo o punto) por commit en lugar de la barra y de la duración.

### 29. Las barras de fase son cuadraditos

**Resuelto en T024 (`71e365f`).** Cada fase es un corchete continuo con relleno proporcional a los entregables terminados.

La fila de la fase repite los segmentos de sus entregables, que a esta escala son puntos sueltos.
**Arreglo:** corchete continuo desde el primer inicio hasta el último fin de la fase, con relleno proporcional a lo terminado.

### 30. Espacio vacío en la cabecera

**Resuelto en T025 (`49c95b3`).** Barra segmentada por fases, siguiente entregable (o «Proyecto completado») en la cabecera y una gráfica de commits por día en el KPI de commits.

El panel principal se estira hasta la altura de «Actividad reciente» y la mitad inferior queda vacía.
**Arreglo:** barra segmentada por fases, siguiente entregable comprometido (o estado «Proyecto completado») y una línea de commits por día.

### 31. Solo el primer KPI tiene indicador visual

**Resuelto en T025 (`49c95b3`).** Todos los KPIs tienen indicador (avance, estados apilados, bloques por fase y commits por día) y el 100 % se muestra en verde.

Únicamente «Progreso» tiene barra; al 100 % se ve igual que al 40 %.
**Arreglo:** indicadores en todos los KPIs (por ejemplo, 5/5 fases como 5 bloques) y un estado visual de proyecto completado.

### 32. La actividad reciente no lleva a ninguna parte

**Resuelto en T025 (`49c95b3`).** Cada commit lleva un chip que abre su entregable, tiempo relativo (con la fecha completa al pasar el cursor) y enlace al commit cuando hay `repo_url`.

Cada fila muestra hora, hash, asunto y `+8 −9`, pero no a qué entregable pertenece aunque el dato existe (`_commits`).
**Arreglo:** chip del entregable que abre su detalle, tiempo relativo («hace 20 min»), enlace al commit cuando haya URL del repositorio y `+/−` más discreto.

### 33. Los filtros de estado no parecen filtros

**Resuelto en T022 (`0311b2b`).** Los filtros son chips con contador en la barra de herramientas; la leyenda ya no es interactiva.

Son botones dentro de la leyenda inferior (`#legend`) y no se descubren.
**Arreglo:** chips con contador en la barra de herramientas («Terminado 21 · En curso 0 …»); la leyenda queda solo como leyenda.

### 34. Las pestañas «Equipos / Entregables» no describen lo que hacen

**Resuelto en T022 (`0311b2b`).** Control «Agrupar por: Fases | Equipos».

Cambian la agrupación (`ui.group`), pero «Entregables» sugiere otra vista.
**Arreglo:** control segmentado «Agrupar: Fases | Equipos».

### 35. Botones de icono sin etiqueta

**Ya resuelto (`0311b2b`).** Los botones ya tenían `title` y `aria-label` en ambos idiomas; el diagnóstico original era incorrecto.

`#expandAll` y `#collapseAll` solo tienen un icono: sin `title` ni `aria-label`.
**Arreglo:** `aria-label` y `title` en ambos idiomas.

### 36. Sin atajos de teclado

**Resuelto en T026 (`4d0a3a5`).** Atajos `/`, `+`, `-`, `T`, `←`, `→`, `E` y `C`, ignorados al escribir en un campo y listados bajo el Gantt.

Solo Enter y Espacio sobre las filas.
**Arreglo:** `/` busca, `+`/`-` cambian la escala, `T` va a «Ahora», `←`/`→` desplazan, `E`/`C` expanden y contraen. Ignorarlos mientras se escribe en un campo.

### 37. Los títulos se cortan aunque sobra espacio

**Resuelto en T026 (`4d0a3a5`).** La columna de títulos se redimensiona arrastrando su borde o con las flechas del teclado (160 a 600 px) y el ancho se recuerda.

La columna de títulos tiene ancho fijo (`labw()`): «Extracción de Git y generación …» se corta a 1914 px.
**Arreglo:** columna redimensionable arrastrando su borde, con el ancho guardado como la escala y la vista.

### 38. Texto pequeño y de poco contraste

**Resuelto en T022 (`0311b2b`).** Texto mínimo de 12 px y color tenue más claro en el tema oscuro.

Las etiquetas en mayúsculas espaciadas de la barra lateral, los KPIs, la cabecera del Gantt y la leyenda rondan los 9 px con un gris azulado de poco contraste.
**Arreglo:** mínimo de 11 px y contraste WCAG AA en ambos temas.

### 39. El tema no se puede elegir

**Resuelto en T027 (`c970bfc`).** Botón de tema en la barra lateral: automático, claro u oscuro, con la elección guardada.

Existe el tema claro (`prefers-color-scheme`), pero solo sigue al sistema.
**Arreglo:** selector claro / oscuro / sistema junto a EN · ES, guardado en `store`.

### 40. El nombre del proyecto aparece dos veces

**Resuelto en T027 (`c970bfc`).** La barra lateral muestra un monograma con las iniciales del proyecto; el nombre queda en el título y como `aria-label`.

La barra lateral (`#brand`) y el título (`#pname`) muestran el mismo nombre.
**Arreglo:** logotipo o monograma en la barra lateral.

### 41. El detalle del entregable tapa el Gantt

**Resuelto en T027 (`c970bfc`).** El detalle es un panel lateral: el Gantt se ajusta al ancho restante, marca la fila abierta y permite cambiar de entregable. En pantallas estrechas sigue siendo un diálogo con foco atrapado.

`openItem` abre un modal; para ver otro entregable hay que cerrarlo.
**Arreglo:** panel lateral que deja el Gantt visible y permite pasar de un entregable a otro.

## Presentación pública y calidad (revisión general)

Revisión del 2026-12-12 (commit `d695da9`, versión 0.3.0) del README, `pyproject.toml`, la Action, el CI y el visor publicado. Resueltos en la fase F7 (T028-T032). Ordenada por impacto.

### 42. El README no plantea el problema

**Resuelto en T028 (`0663307`).** Frase sobre el problema antes de «What you get» en los dos README.

El titular dice qué hace la herramienta, pero no para quién ni por qué. El visitante tiene que deducirlo.
**Arreglo:** una frase antes de «What you get» / «Qué incluye». Por ejemplo: «Your Git history already records what shipped; wakechart turns it into a roadmap you don't have to keep in sync by hand, and your AI agent keeps it current.»

### 43. Sin badges

**Resuelto en T028 (`0663307`).** Fila de badges (PyPI, CI, versiones de Python y licencia) en los dos README.

No hay indicadores de versión en PyPI, estado del CI, licencia ni versiones de Python.
**Arreglo:** una fila de badges bajo los enlaces de la cabecera, en los dos README.

### 44. Viñetas repetidas en «What you get»

**Resuelto en T028 (`0663307`).** Las dos viñetas se fusionaron en «Ready to share».

«Ready to share» y «A portable result» dicen casi lo mismo (igual en el README en español).
**Arreglo:** fusionarlas y dejar 6 viñetas.

### 45. La Action se recomienda con `@main`

**Resuelto en T028 (`0663307`).** El README recomienda `@v0.3.0` y explica por qué fijar la versión. Una etiqueta móvil `v0` queda como opción futura.

El README usa `uses: AlexPerez7/wakechart@main`, así que cualquier cambio en `main` llega a los usuarios sin aviso.
**Arreglo:** recomendar `@v0.3.0` o mantener una etiqueta móvil `v0` que se actualice en cada versión (puede hacerlo `publish.yml`).

### 46. El README en español está incompleto y desordenado

**Resuelto en T031 (`1542cac`).** El README en español es un resumen con inicio rápido, «antes y después», ejemplo y enlaces a la referencia. Los párrafos técnicos que repetía quedaron solo en `docs/reference.md`.

Remite al inglés para comandos, Action y agentes, pero incluye párrafos técnicos sueltos (`merges`, `session_scope`, ruta crítica, versiones) antes del ejemplo.
**Arreglo:** traducirlo entero o reducirlo a propuesta + instalación + inicio rápido + ejemplo, y llevar los detalles a la referencia (punto 47).

### 47. El README en inglés mezcla guía y referencia

**Resuelto en T031 (`1542cac`).** Comandos, archivos, importación de GitHub y reconstrucción de fechas pasaron a `docs/reference.md`. El README bajó de 222 a 152 líneas.

Tiene 222 líneas. Comandos, formato de archivos, merges, importación de GitHub y reconstrucción de fechas son referencia.
**Arreglo:** dejar en el README la propuesta, la demo, la instalación, el inicio rápido y los agentes. Mover la referencia a `docs/` con enlaces desde el README.

### 48. Falta el «antes y después» en el inicio rápido

**Resuelto en T031 (`1542cac`).** El inicio rápido explica qué cambia cuando el agente escribe el roadmap y enlaza a la demo.

El inicio rápido termina con todos los commits en «Unsorted history» y la petición al agente, sin mostrar el resultado.
**Arreglo:** una línea o captura que muestre el roadmap ya organizado por el agente.

### 49. Metadatos de PyPI incompletos

**Resuelto en T029 (`e1ff6a7`).** Descripción alineada con el titular, classifiers de Python 3.9-3.13 y de sistema operativo, y URLs `Documentation` y `Demo`. El `Changelog` queda para T031.

La `description` de `pyproject.toml` no coincide con el titular del README. Faltan los classifiers de versiones de Python y `Operating System :: OS Independent`, y las URLs `Documentation`/`Demo` y `Changelog`.
**Arreglo:** alinear la descripción con el titular y añadir los classifiers y las URLs.

### 50. La página publicada no tiene metadatos

**Resuelto en T029 (`e1ff6a7`).** La página lleva título, `meta description`, Open Graph, `twitter:card` y favicon SVG en línea, con valores escapados.

`template.html` no tiene favicon, `meta description` ni etiquetas Open Graph. Un enlace de Pages (incluida la demo) se comparte sin vista previa.
**Arreglo:** favicon en línea (SVG del logo), `meta description` y `og:title`/`og:description` generados con el nombre del proyecto. Los valores deben pasar por el escapado.

### 51. Faltan archivos habituales del repositorio

**Resuelto en T031 (`1542cac`).** Se añadieron `CHANGELOG.md` (versiones 0.1.0-0.3.0), `.github/ISSUE_TEMPLATE/` y la URL `Changelog` de PyPI. Este archivo está ahora en `docs/`.

No hay `CHANGELOG.md` (ya hay cuatro versiones) ni plantillas de issues. Este archivo está en la raíz, en español, y casi todo está resuelto.
**Arreglo:** `CHANGELOG.md` con las versiones 0.1.0–0.3.0, `.github/ISSUE_TEMPLATE/` y mover `mejoras.md` a `docs/` actualizando la referencia de `AGENTS.md`.

### 52. `GH_TOKEN` no está documentado

**Resuelto en T028 (`0663307`).** El README menciona `GITHUB_TOKEN` y `GH_TOKEN`.

`github_get` acepta `GITHUB_TOKEN` o `GH_TOKEN`, pero el README solo menciona el primero.
**Arreglo:** mencionar los dos.

### 53. Las comprobaciones del visor no corren en CI

**Resuelto en T030 (`469b29f`).** En el job de Ubuntu del CI, `viewer_checks.js` se ejecuta con el Chrome del runner (`WAKECHART_TEST_CHROMIUM`, y `--no-sandbox` solo en el CI). Verificado: el test pasa en el CI.

`tests/viewer_checks.js` necesita `WAKECHART_TEST_CHROMIUM`. El CI no la define, así que el test se omite y solo se comprueba que el script parsea.
**Arreglo:** en el job de Ubuntu, apuntar `WAKECHART_TEST_CHROMIUM` al Chrome preinstalado del runner y ejecutar la suite.

### 54. La importación de GitHub se corta en silencio

**Resuelto en T030 (`469b29f`).** `github_items` avisa con un `warning` al alcanzar el límite de páginas. No se usa la cabecera `Link`.

`GITHUB_MAX_PAGES = 10` limita a 1000 milestones o issues sin avisar, y el final se detecta con `len(chunk) < 100`.
**Arreglo:** warning al llegar al tope. Opcionalmente, seguir la cabecera `Link`.

### 55. Python 3.9 no se prueba en Linux

**Resuelto en T030 (`64c378c`).** Se mantiene Python 3.9. El job `test-python39-linux` lo prueba en Linux con la imagen oficial `python:3.9`.

La matriz excluye 3.9 en `ubuntu-latest`, y 3.9 ya no tiene soporte oficial.
**Arreglo:** subir el mínimo a 3.10, o probar 3.9 en Linux con un contenedor.

### 56. Comando de diagnóstico

**Resuelto en T032 (`a57285c`).** `wakechart status [id]` informa de progreso, extracción desactualizada, commits sin clasificar y estimaciones vencidas, sin escribir ni usar la red. Admite `--strict` y `--json`, y las instrucciones para agentes lo usan como primer paso.

Idea de producto. Un `wakechart status` (o `doctor`) que resuma los commits sin clasificar, los entregables planificados con la estimación vencida y si la extracción está desactualizada. Útil para personas y agentes.

### 57. La demo muestra un solo proyecto

**Resuelto en T032 (`a0be513`).** La demo publica el ejemplo de Spoon-Knife en `/examples/spoon-knife/`, construido en el CI a partir de otro repositorio. La portada sigue siendo el roadmap de wakechart, así que no se usó `--index`.

La demo en vivo solo enseña el roadmap de wakechart, hecho por una persona.
**Arreglo:** publicar también Spoon-Knife o un ejemplo con varios equipos, enlazados desde el índice (`--index`).
