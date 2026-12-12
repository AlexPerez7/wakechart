# Changelog

Notable changes to wakechart, newest first. Versions follow the Git tags and PyPI releases. Details of each deliverable live in the project [roadmap](https://alexperez7.github.io/wakechart/).

## 0.4.0 (2026-12-12)

- README: states the problem, shows badges, recommends pinning the GitHub Action to a release tag and documents `GH_TOKEN`.
- README restructured: command, file and date-reconstruction reference moved to [docs/reference.md](docs/reference.md); the Spanish README is now a short summary.
- Pages carry a title, description, Open Graph tags and a favicon, built from the escaped roadmap values.
- PyPI metadata: description, Python and OS classifiers, and documentation and demo URLs.
- The GitHub import warns when it stops at the page limit (1000 items per list).
- CI runs the browser checks of the viewer on Ubuntu and tests Python 3.9 on Linux.
- Issue templates for bug reports and feature requests.
- The live demo also publishes the Spoon-Knife sample roadmap, built in CI from another repository, at `/examples/spoon-knife/`.
- `wakechart status`: read-only report of progress, stale extraction, unclassified commits and overdue estimates, with `--strict` and `--json`.
- Fix: the standalone page no longer has two `<title>` elements.

## 0.3.0 (2026-11-30)

- Dependency arrows with the chain of the selected deliverable highlighted, and an estimated critical path.
- Suggestions from unchecked items in `TODO.md` and `ROADMAP.md`.
- Open GitHub milestones and issues imported as planned work.
- Light theme (system or manual), printable summary and a monogram instead of the repeated project name.
- Viewer: "Fit" scale, Ctrl+wheel zoom, drag to pan, phase brackets, commit markers, status chips, group-by control, keyboard shortcuts, resizable title column, linked recent activity and a side panel for deliverable details.
- Logo and refreshed READMEs.

## 0.2.0 (2026-11-30)

- Extraction fixes: commits ordered by real instant, non-ASCII paths, safe refs, merge commits by policy (`merges`), nested discipline paths and incremental `numstat` reads.
- `validate` reports every roadmap problem at once; IDs and URLs are escaped in the viewer and the embedded JSON is safe.
- `wakechart all --index` for multi-project workspaces, `--json` build reports and per-author sessions (`session_scope`).
- Viewer: deep links, accessible dialog, years in dates and release attribution by Git ancestry.
- Tests run without installing the package. Screenshots and a reproducible sample roadmap.
- Publication to PyPI with Trusted Publishing.

## 0.1.1 (2026-11-29)

- Fix: Python 3.9 compatibility when writing pages.

## 0.1.0 (2026-11-29)

- First release: command line (`extract`, `build`, `new`, `init`, `prompt`), roadmap schema v1, interactive Gantt viewer in English and Spanish, GitHub Action, instructions for AI agents and CI on Linux, Windows and macOS.
