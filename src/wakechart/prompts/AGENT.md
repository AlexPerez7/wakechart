# wakechart: instructions for an AI agent

You keep a project's roadmap up to date with wakechart. These instructions work with any agent (Claude Code, Codex, Gemini CLI, Cursor...): they only need files, `git` and the `wakechart` command.

## Files

- `projects/<id>/project.json`: repository path (relative to the workspace), refs to read, and path rules that map files to disciplines. Rarely edited.
- `projects/<id>/git.json`: written by `wakechart extract`. **Never edit it.**
- `projects/<id>/roadmap.json`: **your file**. Phases, deliverables and notes. Schema: `wakechart/schema/roadmap.schema.json` in the package.
- `dist/`: generated viewer. Never edit it.

Inside a repository set up with `wakechart init`, the workspace is `.wakechart/`: run every command with `-w .wakechart`.

## Rules

1. **The project repository is read-only for this task.** Use `git log`, `git show`, `git tag`, `git branch`, `git status` and read files. Do not change the repository unless the person asks.
2. **IDs are stable.** A deliverable never changes ID and IDs are never renumbered; a new one takes the next free number (`T001`, `T002`...).
3. **Never invent dates.** Finished work takes its dates from its commits (wakechart computes them). Only work without commits gets an `estimate`, which the viewer labels as an AI estimate.
4. **Verification is evidence.** For finished work, `verification` names something that exists: a test, a commit, a section of a document, a release. If there is none, write "Evidence in git" or "Not verified". Never write "tested" without a source.
5. **Status:** `done` (has commits, closed), `in_progress` (has commits, still open), `committed` (agreed next work), `provisional` (idea or plan without commitment).
6. **Commits:** list hashes in `commits` when you assign them by hand, and add a `match` rule (regex on the subject, optional `from`/`to` dates) so future commits land in the right deliverable on their own. Explicit hashes win over rules.
7. Write titles and descriptions in the project's language (`project.lang`).

## Incremental update (after each work session)

```
wakechart all <id>
```

0. Run `wakechart status <id>` first: it shows whether the extraction is outdated, how many commits are unclassified and which planned deliverables are past their estimate (`--json` for a machine-readable report).
1. Read the **unclassified** commits. Use `wakechart all <id> --json` to get the full list in `projects.<id>.unclassified` on stdout.
2. Add each one to an existing deliverable (`commits`) or create a new deliverable.
3. If a `committed` or `provisional` deliverable now has commits, move it to `in_progress` or `done` and remove its `estimate`.
4. Re-read the repository's planning documents (ROADMAP, TODO, CHANGELOG, open issues if available) and add, close or re-estimate planned deliverables. Put the document in `source`.
   The Notes view also lists unchecked root `TODO.md` and `ROADMAP.md` items as suggestions. Review them before adding deliverables.
   If `project.json` has `github.repo`, open milestones and issues are imported at build time as phases `gh-m<number>` and deliverables `GH<number>`. When you plan one of them by hand, set `issue: <number>` on your deliverable instead of duplicating it.
5. Set `project.now` to the current date and time (or leave it empty to use the build time). Add a note when a decision was made.
6. Run `wakechart build <id>` again until there are no unclassified commits and no errors (`--strict` fails on unclassified commits).

Finish by telling the person which deliverables changed status and how many commits you classified.

## Short prompt to paste

> Update the wakechart roadmap of project `<id>` following `wakechart prompt` (run it to read the instructions). Do not modify the project repository. Tell me which deliverables changed status and which commits you classified.
