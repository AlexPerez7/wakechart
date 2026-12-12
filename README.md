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

## Sample roadmap

Try the included roadmap for [octocat/Spoon-Knife](https://github.com/octocat/Spoon-Knife). It groups three commits into two phases and pins the Git history to a known revision, so strict builds stay reproducible.

From a wakechart checkout, with wakechart installed, run these commands in a POSIX shell or Git Bash.

```sh
git clone https://github.com/octocat/Spoon-Knife.git ../Spoon-Knife
cp -R docs/spoon-knife ../spoon-knife-roadmap
wakechart -w ../spoon-knife-roadmap all --strict
```

Open `../spoon-knife-roadmap/dist/spoon-knife.html#T002` in a browser to see the stylesheet deliverable.

![Spoon-Knife deliverable detail showing its dependency, linked commit and changes by discipline](https://raw.githubusercontent.com/AlexPerez7/wakechart/main/docs/screenshots/deliverable.png)

## Commands

| Command | What it does |
|---|---|
| `wakechart new <id> <repo>` | Create `projects/<id>/` for a repository (`--lang en\|es`, `--name`) |
| `wakechart init` | Create a `.wakechart/` workspace inside the current repository |
| `wakechart extract [id]` | Read git history into `git.json` (reuses what it already read) |
| `wakechart build [id]` | `roadmap.json` + `git.json` → `dist/<id>.html` (`--out`, `--index`, `--strict`, `--json`) |
| `wakechart all [id]` | `extract` + `build`; without an id, every project |
| `wakechart list` | List the workspace's projects |
| `wakechart prompt [agent\|new]` | Print the instructions for an AI agent |

Every command takes `-w <workspace>` (default: the current folder).

Use `wakechart all --index` to generate an `index.html` that links to each project in a multi-project workspace. A project whose ID is `index` gets its own `index/index.html` in that layout. With a single selected project, `index.html` opens that roadmap directly.

Use `wakechart build --json` or `wakechart all --json` to get a JSON object on stdout. Each entry under `projects` is keyed by project ID and contains `classified`, `total` and the complete `unclassified` list. Diagnostics go to stderr. With `--strict`, unclassified commits still produce a report and exit code 1.

During extraction, wakechart reads unchecked Markdown checklist items from `TODO.md` and `ROADMAP.md` in the repository root. The Notes view lists them with their file and line as suggestions for review. Checklists in fenced code blocks and checked items are ignored. Run `wakechart all` to refresh them after editing the files. Suggestions do not change `roadmap.json` or its progress.

## GitHub issues and milestones

Optionally import open GitHub work as planned deliverables. Add the repository to `project.json`:

```json
{ "github": { "repo": "owner/name" } }
```

`wakechart extract` (and `all`) then reads open milestones and open issues (pull requests excluded) from the GitHub REST API using only the standard library. Public repositories need no token; set `GITHUB_TOKEN` (or `GH_TOKEN`) for private ones or higher rate limits. The token is only sent to `api.github.com`.

At build time each milestone becomes a phase (`gh-m<number>`) and each of its issues a `committed` deliverable `GH<number>`. Issues without a milestone go to a `gh-backlog` phase as `provisional`. Nothing is written to `roadmap.json`, and imports count in the progress total. To track an issue yourself, set `"issue": 12` on a deliverable: it gets a link to the issue and is not imported twice. If GitHub cannot be reached, extraction warns and keeps the previous snapshot.

The viewer's progress percentage is the number of deliverables marked `done` divided by all deliverables, including provisional work. Adding planned work therefore updates the percentage. The language switch translates viewer controls; roadmap text and Git subjects appear in their original language.

## Files

```
<workspace>/
  projects/<id>/project.json   repository path, refs, merge policy and discipline rules
  projects/<id>/roadmap.json   phases, deliverables, notes (written by the agent)
  projects/<id>/git.json       generated by extract
  dist/<id>.html               the page (open it in a browser)
  dist/<id>.bundle.json        data only; the viewer can import it next to other projects
  dist/<id>.fragment.html      the page without <html>/<head>, for hosts that add their own
```

In `project.json`, discipline patterns ignore case and the first matching discipline wins. A `**/` segment matches zero or more directories, so `**/tests/*` matches both `tests/test_app.py` and `pkg/tests/test_app.py`.

The `merges` setting controls how the roadmap handles merge commits.

| Value | Behavior |
|---|---|
| `skip` (default) | Omits merge commits while keeping the commits brought in by the merge. |
| `follow-parent` | Assigns a merge to the same deliverable as its first parent if no hash or rule assigns it directly. A merge whose first-parent chain leads to an unclassified commit stays unclassified. |
| `classify` | Includes merge commits and applies the same hash and subject rules as for other commits. Use this to preserve explicit merge assignments in an existing roadmap. |

Run `wakechart all` after changing the merge policy or discipline rules.

The roadmap format is documented in [`roadmap.schema.json`](src/wakechart/schema/roadmap.schema.json). A deliverable gets its commits from a list of hashes, from a `match` rule (regex on the subject plus optional dates), or from both:

```json
{"id": "T012", "phase": "F3", "team": "core", "status": "done",
 "title": "Offline mode", "scope": "Service worker and local cache.",
 "done_when": "The app opens without network.", "verification": "e2e test offline.spec.ts",
 "commits": ["3fe2301"], "match": {"subject": "^offline:"}}
```

Planned work has no commits yet, so it takes an `estimate`:

```json
{"id": "T020", "phase": "F4", "status": "committed", "title": "Release 1.0",
 "depends": ["T012"], "estimate": {"start": "2026-12-12T10:00:00-03:00", "end": "2026-12-13T20:00:00-03:00"}}
```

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

## How dates are reconstructed

Each commit becomes a bar from the previous commit, if that one is close enough to be part of the same work session (`session_gap_minutes`, default 90), or from `lead_in_minutes` (default 20) before it. A deliverable's bars are its commits' bars merged. This shows *when* work happened, not *how long it took*: the viewer says so wherever it shows a duration.

Set `"session_scope": "author"` in `roadmap.json` to reconstruct sessions separately for each Git author. Wakechart uses the commit email to distinguish authors with the same display name and publishes the display name in the bundle. Run `wakechart all` to refresh an older extraction cache. The default scope is `global`.

The Gantt draws dependency arrows between visible, expanded deliverables. It highlights the longest chain of planned items by estimated duration, including ties. Completed dependencies are treated as satisfied. Planned items with missing or invalid estimates, missing dependencies, or dependency cycles are excluded, as are items depending on them. The calculation uses estimated durations and dependency links and does not reschedule dates or account for resource constraints.

For a completed deliverable, the viewer uses the earliest Git tag whose history contains all assigned commits. `target_version` can set the version explicitly. Run `wakechart all` to add Git ancestry data when regenerating an older bundle.

## License

MIT
