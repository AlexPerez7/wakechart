<p align="center">
  <img src="https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/logo.svg" alt="wakechart" width="440">
</p>

<h1 align="center">Roadmaps construidos desde tu historial de Git</h1>

<p align="center">Convierte tus commits en una línea de tiempo interactiva de lo entregado y lo que viene.</p>

<p align="center">
  <a href="https://pypi.org/project/wakechart/">PyPI</a> ·
  <a href="https://alexperez7.github.io/wakechart/">Demo en vivo</a> ·
  <a href="README.md">English</a> ·
  <a href="#inicio-rápido">Inicio rápido</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/wakechart/"><img src="https://img.shields.io/pypi/v/wakechart" alt="PyPI version"></a>
  <a href="https://github.com/AlexPerez7/wakechart/actions/workflows/ci.yml"><img src="https://github.com/AlexPerez7/wakechart/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="https://pypi.org/project/wakechart/"><img src="https://img.shields.io/pypi/pyversions/wakechart" alt="Supported Python versions"></a>
  <a href="LICENSE"><img src="https://img.shields.io/pypi/l/wakechart" alt="MIT license"></a>
</p>

Tu historial de Git ya registra lo que se entregó. wakechart lo convierte en un roadmap que no tienes que sincronizar a mano, y tu agente de IA lo mantiene al día.

wakechart combina los commits, etiquetas y ramas de un repositorio con un roadmap en JSON. El resultado es un Gantt interactivo en un archivo HTML que puedes abrir localmente o publicar en GitHub Pages.

![Visor de wakechart con el Gantt semanal, el progreso por fases y los commits recientes](https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/screenshots/gantt.png)

## Qué incluye

- **Un roadmap basado en Git.** Organiza los commits en fases y entregables con enlaces al historial.
- **Una línea de tiempo para lo terminado y lo planificado.** Consulta sesiones reconstruidas, estimaciones, dependencias y progreso.
- **Distintas vistas del proyecto.** Explora equipos, versiones y notas, filtra entregables y revisa los commits sin clasificar.
- **Listo para compartir.** Envía un único HTML autónomo o publícalo con la GitHub Action incluida. El visor sigue el tema claro u oscuro del sistema y permite imprimir un resumen del proyecto.
- **Un flujo compatible con agentes.** Usa las instrucciones incluidas con Codex, Claude Code o Gemini CLI, o edita el roadmap a mano.
- **Español e inglés.** Cambia el idioma desde el visor. Solo necesitas Python 3.9+ y Git para ejecutar la herramienta.

## Instalación

Necesitas **Python 3.9 o posterior** y **Git**. Puedes instalar wakechart con [pipx](https://pipx.pypa.io/) o pip.

```sh
pipx install wakechart
# o
pip install wakechart
```

PyPI ofrece la versión 0.3.0. Para usar la versión de desarrollo aún sin publicar de la rama `main` de GitHub:

```sh
pipx install git+https://github.com/AlexPerez7/wakechart.git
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

Al extraer, wakechart lee las casillas pendientes de `TODO.md` y `ROADMAP.md` en la raíz del repositorio. La vista Notas las muestra con su archivo y línea como sugerencias para revisar. Se omiten las tareas completadas y las listas dentro de bloques de código. Ejecuta `wakechart all` para actualizarlas después de editar los archivos.

El porcentaje de progreso divide los entregables con estado `done` por el total, incluidos los provisionales. Por eso cambia cuando se agrega trabajo planificado. El selector de idioma traduce los controles del visor. El contenido del roadmap y los mensajes de Git se muestran en su idioma original.

El visor asigna al entregable terminado la primera etiqueta de Git que contiene todos sus commits. Puedes indicar la versión directamente con `target_version`. Si tienes un bundle anterior, vuelve a generarlo con `wakechart all` para incorporar la ascendencia de Git.

El Gantt dibuja flechas entre entregables visibles y desplegados. Resalta las cadenas planificadas más largas según sus duraciones estimadas, incluidos los empates. Las dependencias terminadas se consideran satisfechas. Se excluyen las tareas con estimaciones inválidas o ausentes, dependencias ausentes o ciclos, junto con las tareas que dependen de ellas. El cálculo usa duraciones y dependencias, sin reprogramar fechas ni considerar restricciones de recursos.

## Ejemplo de roadmap

El ejemplo de Spoon-Knife agrupa tres commits reales en dos fases. Las instrucciones generan el visor en un espacio de trabajo separado. [Pasos para probar el ejemplo](README.md#sample-roadmap).

![Detalle de un entregable de Spoon-Knife con su dependencia, el commit enlazado y los cambios por disciplina](https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/screenshots/deliverable.png)

## Licencia

MIT
