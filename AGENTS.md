# Working on wakechart

Instructions for AI agents (Codex, Claude Code, Gemini CLI) and people contributing to this repository. To *use* wakechart on another project, run `wakechart prompt` instead.

## Layout

- `src/wakechart/cli.py`: the whole command line (extract, build, new, init, prompt). Standard library only.
- `src/wakechart/viewer/template.html`: the viewer. One file, no build step, no dependencies besides Google Fonts. `/*__WAKECHART_DATA__*/null` is replaced with the bundle.
- `src/wakechart/schema/roadmap.schema.json`: roadmap format v1. Changing it in a way that breaks old files means `SCHEMA_VERSION` 2 and a migration.
- `src/wakechart/prompts/`: instructions shown by `wakechart prompt`.
- `action.yml`: the GitHub Action.
- `.wakechart/`: wakechart's own roadmap (dogfooding, published as the demo). It is the planner for this project: phase F5 "Hardening" tracks the findings of `mejoras.md`.
- `mejoras.md`: code-review findings (in Spanish), numbered 1-24. Each deliverable of F5 (T015-T021) cites the item numbers it fixes.

## Rules

- No runtime dependencies. Python 3.9+.
- The target repository is read-only: only `git log`, `git tag`, `git branch`, `git rev-parse` and `git status`.
- Every user-facing string of the viewer goes in both `I18N.en` and `I18N.es`.
- Run `python -m unittest discover -s tests` before committing (no `pip install` needed: the tests add `src/` to the path), and keep the viewer script parsing (CI checks it with Node).
- Every bug fix comes with a test that fails without it.
- IDs and URLs that reach the viewer go through `esc()` / `safeUrl()`; the embedded JSON escapes every `<`.
- `validate` reports all problems at once (`validation_errors`); add new checks there, not as early `raise`s.
- After finishing work, update `.wakechart/projects/wakechart/roadmap.json` (`wakechart prompt agent`).

## Working from the planner

This repository is managed with its own tool. To continue the improvement work:

1. Open `.wakechart/dist/wakechart.html` (build it with `wakechart -w .wakechart all`, or `PYTHONPATH=src python -m wakechart -w .wakechart all` from a checkout) and pick the next `committed` deliverable.
2. Fix it, add tests, commit the code.
3. Set the deliverable to `done` (or `in_progress` if part is left), remove its `estimate`, add the commit hash and the tests as `verification`, and commit the roadmap (`Roadmap: ...`).
4. Run `wakechart -w .wakechart all --strict`: every commit must be classified.
