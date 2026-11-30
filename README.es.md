# wakechart

**Roadmaps por fases reconstruidos a partir del historial de git, con un Gantt interactivo que tu agente de IA mantiene al día.**

[English](README.md) · [Demo](https://alexperez7.github.io/wakechart/) (el roadmap del propio wakechart)

wakechart lee los commits, etiquetas y ramas de un repositorio. Un agente de IA (Claude Code, Codex, Gemini CLI, o tú a mano) los agrupa en fases y entregables en un único JSON, y wakechart genera una página HTML autónoma:

- **Gantt** con escalas de 6 h / 1 día / 3 días / 1 semana / 1 mes, fases desplegables, marcador *Ahora*, búsqueda y filtros.
- **Entregables con ID** (`T001`…) y vista de detalle: alcance, criterios de aceptación, verificación, dependencias, fechas, commits y líneas cambiadas por disciplina.
- Vistas de **Equipos, Versiones (etiquetas de git) y Notas**. Interfaz en inglés y español.
- **Fechas honestas.** Cada fecha dice de dónde sale: timestamp *real* de un commit, intervalo *reconstruido* por sesiones (no es tiempo efectivo), *estimación IA* para lo planificado o *desconocido*.
- **Incremental.** Los commits nuevos que no casan con ningún entregable aparecen como *sin clasificar* para que el agente los ordene.
- **Sin dependencias.** Biblioteca estándar de Python 3.9+ y `git`. El repositorio del proyecto solo se lee.

![Visor de wakechart con el Gantt semanal, el progreso por fases y los commits recientes](docs/screenshots/gantt.png)

## Instalación

```sh
pipx install git+https://github.com/AlexPerez7/wakechart
```

## Inicio rápido

Un espacio de trabajo aparte para todos tus proyectos:

```sh
mkdir roadmaps && cd roadmaps
wakechart new mi-app ../mi-app --lang es
wakechart all mi-app          # dist/mi-app.html
```

O dentro del repositorio (para GitHub Pages): `wakechart init` y `wakechart -w .wakechart all`.

Al principio todos los commits están en un entregable «Unsorted history». Pídele a tu agente:

> Escribe el roadmap de wakechart de este proyecto. Ejecuta `wakechart prompt new` y síguelo.

y después de cada sesión de trabajo:

> Actualiza el roadmap de wakechart. Ejecuta `wakechart prompt agent` y síguelo.

Los comandos, el formato de los ficheros, la GitHub Action y la integración con agentes están en el [README en inglés](README.md).

En `project.json`, las reglas de disciplina ignoran mayúsculas y minúsculas. El patrón `**/tests/*` cubre tanto la carpeta `tests` de la raíz como las carpetas anidadas. La opción `merges` permite omitir los commits de merge (`skip`, por defecto), heredar el entregable del primer padre (`follow-parent`) o clasificarlos con las reglas habituales (`classify`). Usa `classify` si tu roadmap ya asigna merges por hash.

`wakechart all --index` crea una portada con enlaces cuando el espacio de trabajo tiene varios proyectos. Usa `wakechart build --json` para obtener todos los commits sin clasificar en JSON por proyecto. Si el proyecto tiene autores que trabajan en paralelo, agrega `"session_scope": "author"` a `roadmap.json` y ejecuta `wakechart all` para reconstruir las sesiones por autor.

El visor asigna al entregable terminado la primera etiqueta de Git que contiene todos sus commits. Puedes indicar la versión directamente con `target_version`. Si tienes un bundle anterior, vuelve a generarlo con `wakechart all` para incorporar la ascendencia de Git.

## Ejemplo de roadmap

El ejemplo de Spoon-Knife agrupa tres commits reales en dos fases. Las instrucciones generan el visor en un espacio de trabajo separado. [Pasos para probar el ejemplo](README.md#sample-roadmap).

![Detalle de un entregable de Spoon-Knife con su dependencia, el commit enlazado y los cambios por disciplina](docs/screenshots/deliverable.png)

## Licencia

MIT
