# Working on wakechart

Instructions for AI agents (Codex, Claude Code, Gemini CLI) and people contributing to this repository. To *use* wakechart on another project, run `wakechart prompt` instead.

## Layout

- `src/wakechart/cli.py`: the whole command line (extract, build, new, init, prompt). Standard library only.
- `src/wakechart/viewer/template.html`: the viewer. One file, no build step, no dependencies besides Google Fonts. `/*__WAKECHART_DATA__*/null` is replaced with the bundle.
- `src/wakechart/schema/roadmap.schema.json`: roadmap format v1. Changing it in a way that breaks old files means `SCHEMA_VERSION` 2 and a migration.
- `src/wakechart/prompts/`: instructions shown by `wakechart prompt`.
- `action.yml`: the GitHub Action.
- `.wakechart/`: wakechart's own roadmap (dogfooding, published as the demo).

## Rules

- No runtime dependencies. Python 3.9+.
- The target repository is read-only: only `git log`, `git tag`, `git branch`, `git rev-parse` and `git status`.
- Every user-facing string of the viewer goes in both `I18N.en` and `I18N.es`.
- Run `python -m unittest discover -s tests` before committing, and keep the viewer script parsing (CI checks it with Node).
- After finishing work, update `.wakechart/projects/wakechart/roadmap.json` (`wakechart prompt agent`).
