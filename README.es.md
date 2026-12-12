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

**Antes y después.** Tu primera página tiene una fase y un entregable, «Unsorted history», con todos los commits. Cuando el agente escribe el roadmap, esos commits se agrupan en fases y entregables (por ejemplo `T012 · Offline mode`) con estado, alcance, criterio de terminado, dependencias y commits enlazados, como en la [demo en vivo](https://alexperez7.github.io/wakechart/). El trabajo planificado aparece junto a lo ya entregado.

## Más información

La referencia técnica está en inglés en [docs/reference.md](docs/reference.md):

- [Comandos](docs/reference.md#commands) y sus opciones, como `--index`, `--json` y `--strict`.
- [Archivos](docs/reference.md#files): `project.json`, `roadmap.json`, política de merges (`merges`) y reglas de disciplina.
- [Issues e hitos de GitHub](docs/reference.md#github-issues-and-milestones) como trabajo planificado, y cómo se calcula el progreso.
- [Cómo se reconstruyen las fechas](docs/reference.md#how-dates-are-reconstructed), las sesiones por autor (`session_scope`), las versiones de cada entregable y la ruta crítica.

La GitHub Action y la integración con agentes están en el [README en inglés](README.md#github-action).

## Ejemplo de roadmap

El ejemplo de Spoon-Knife agrupa tres commits reales en dos fases. Las instrucciones generan el visor en un espacio de trabajo separado. [Pasos para probar el ejemplo](README.md#sample-roadmap) o [ábrelo en vivo](https://alexperez7.github.io/wakechart/examples/spoon-knife/).

![Detalle de un entregable de Spoon-Knife con su dependencia, el commit enlazado y los cambios por disciplina](https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/screenshots/deliverable.png)

## Licencia

MIT
