<p align="center">
  <img src="https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/logo.svg" alt="wakechart" width="440">
</p>

<h1 align="center">Roadmaps built from your Git history</h1>

<p align="center">Turn commits into a clear, interactive timeline of what shipped and what comes next.</p>

<p align="center">
  <a href="https://pypi.org/project/wakechart/">PyPI</a> ·
  <a href="https://alexperez7.github.io/wakechart/">Live demo</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="#quick-start">Quick start</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/wakechart/"><img src="https://img.shields.io/pypi/v/wakechart" alt="PyPI version"></a>
  <a href="https://github.com/AlexPerez7/wakechart/actions/workflows/ci.yml"><img src="https://github.com/AlexPerez7/wakechart/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="https://pypi.org/project/wakechart/"><img src="https://img.shields.io/pypi/pyversions/wakechart" alt="Supported Python versions"></a>
  <a href="LICENSE"><img src="https://img.shields.io/pypi/l/wakechart" alt="MIT license"></a>
</p>

Your Git history already records what shipped. wakechart turns it into a roadmap you don't have to keep in sync by hand, and your AI agent keeps it current.

wakechart reads your repository’s commits, tags and branches and combines them with a roadmap you maintain in JSON. It produces an interactive Gantt chart in a single HTML file that you can open locally or publish on GitHub Pages.

![wakechart viewer showing the weekly Gantt, phase progress and recent commits](https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/screenshots/gantt.png)

## What you get

- **A roadmap grounded in Git.** Group commits into phases and deliverables, with links to the underlying history.
- **A timeline for completed and planned work.** Explore reconstructed commit sessions, estimates, dependencies and progress in an interactive Gantt chart.
- **A clear view of change.** Browse teams, releases and notes, filter deliverables and inspect unclassified commits.
- **Ready to share.** Send one standalone HTML page or publish it automatically with the included GitHub Action. The viewer follows your system's light or dark setting and can print a concise project summary.
- **An agent-friendly workflow.** Use the included prompts with Codex, Claude Code, Gemini CLI or edit the roadmap yourself.
- **English and Spanish.** Switch languages in the viewer. Python 3.9+ and Git are the only runtime requirements.

## Install

Requires **Python 3.9 or later** and **Git**. Install with [pipx](https://pipx.pypa.io/) or pip.

```sh
pipx install wakechart
# or
pip install wakechart
```

PyPI provides version 0.3.0. To use the unreleased development version from GitHub `main`:

```sh
pipx install git+https://github.com/AlexPerez7/wakechart.git
```

## Quick start

**A separate workspace for all your projects** (keeps the roadmaps out of the repositories):

```sh
mkdir roadmaps && cd roadmaps
wakechart new my-app ../my-app --lang en
wakechart all my-app          # dist/my-app.html
```

**Inside the repository** (good for GitHub Pages):

```sh
cd my-app
wakechart init
wakechart -w .wakechart all
```

At first every commit sits in one "Unsorted history" deliverable. Ask your agent to write the real roadmap:

> Write the wakechart roadmap of this project. Run `wakechart prompt new` and follow it.

and after each work session:

> Update the wakechart roadmap. Run `wakechart prompt agent` and follow it.

**Before and after.** Your first page has one phase and one deliverable, "Unsorted history", holding every commit. After the agent writes the roadmap, the same commits are grouped into phases and deliverables (for example `T012 · Offline mode`) with status, scope, "done when", dependencies and linked commits, as in the [live demo](https://alexperez7.github.io/wakechart/). Planned work shows up next to what already shipped.

## Sample roadmap

Try the included roadmap for [octocat/Spoon-Knife](https://github.com/octocat/Spoon-Knife). It groups three commits into two phases and pins the Git history to a known revision, so strict builds stay reproducible.

From a wakechart checkout, with wakechart installed, run these commands in a POSIX shell or Git Bash.

```sh
git clone https://github.com/octocat/Spoon-Knife.git ../Spoon-Knife
cp -R docs/spoon-knife ../spoon-knife-roadmap
wakechart -w ../spoon-knife-roadmap all --strict
```

Open `../spoon-knife-roadmap/dist/spoon-knife.html#T002` in a browser to see the stylesheet deliverable. The same roadmap is published at [alexperez7.github.io/wakechart/examples/spoon-knife](https://alexperez7.github.io/wakechart/examples/spoon-knife/), so you can try it without installing anything.

![Spoon-Knife deliverable detail showing its dependency, linked commit and changes by discipline](https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/screenshots/deliverable.png)

## Reference

Command options, the files wakechart reads and writes, GitHub issues and milestones, merge policy and how dates are reconstructed are documented in [docs/reference.md](docs/reference.md).

## Sharing the page

The page is one HTML file with the data inside: open it locally, send it, or host it anywhere.

- **Claude artifact:** in Claude Code, ask Claude to publish `dist/<id>.fragment.html` as an artifact. You get a private claude.ai link you can share and update in place after each `wakechart all`.
- **GitHub Pages:** see the action below.

## GitHub Action

Publish the roadmap to GitHub Pages on every push. Run `wakechart init`, commit `.wakechart/projects/*/roadmap.json` and `project.json`, enable Pages (source: GitHub Actions) and add:

```yaml
name: Roadmap
on:
  push:
    branches: [main]
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  roadmap:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deploy.outputs.page_url }}
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0        # the full history, not the last commit
      - uses: AlexPerez7/wakechart@v0.3.0
      - uses: actions/upload-pages-artifact@v3
        with:
          path: _site
      - id: deploy
        uses: actions/deploy-pages@v4
```

Pin a release tag as above so changes on `main` never reach your workflow unannounced. Inputs: `workspace` (default `.wakechart`), `project`, `out` (default `_site`), `strict`, `python-version`.

## AI agents

wakechart does not call any AI service. The agent you already use edits `roadmap.json` and runs the command:

- **Any agent:** `wakechart prompt` prints the rules (stable IDs, never invent dates, verification only with evidence…).
- **Claude Code:** copy [`integrations/claude-code/skills/wakechart`](integrations/claude-code/skills/wakechart) to `~/.claude/skills/` and ask for "the roadmap".
- **Codex / Gemini CLI:** add a line to your `AGENTS.md` or `GEMINI.md`: *"For roadmap work, run `wakechart prompt` and follow it."*

## License

MIT
