---
name: wakechart
description: Create or update a project's wakechart roadmap (phases and deliverables reconstructed from git history, with an interactive Gantt viewer). Use when the user asks to plan a project by phases, build or refresh its roadmap, classify recent commits, or see what is left to do.
---

# wakechart

wakechart turns a repository's git history into a phase roadmap and renders it as an interactive Gantt page. You write `roadmap.json`; the `wakechart` command reads git and builds the page.

1. Check that the command exists: `wakechart --version`. If it does not, install it with `pipx install git+https://github.com/AlexPerez7/wakechart` (or `pip install` with the same URL).
2. Find the workspace: a `.wakechart/` folder in the repository (use `-w .wakechart`), or the folder the user keeps their roadmaps in (it has a `projects/` folder). If there is none, ask the user which one they want: `wakechart init` inside the repository (good for GitHub Pages) or a separate workspace with `wakechart -w <folder> new <id> <repo>`.
3. Read the instructions and follow them exactly:
   - first roadmap of a project: `wakechart prompt new`
   - update after new work: `wakechart prompt agent`
4. Never modify the project repository while doing this, apart from the `.wakechart/` folder when the user chose that layout.
5. Build with `wakechart -w <workspace> all <id>` and give the user the path of the generated page (`dist/<id>.html`, or the `--out` folder). If the Artifact tool is available and the user wants a shareable page, publish `dist/<id>.fragment.html`.
