# wakechart: write the first roadmap of a project

Follow the rules in `wakechart prompt agent` as well. This is the one-time pass that turns raw history into phases.

## Steps

1. `wakechart new <id> <path-to-repo> --lang en|es` (or `wakechart init` inside the repository), then `wakechart extract <id>`.
2. Read, in this order: README, docs/, CHANGELOG, ROADMAP or TODO files, the tag list (`git tag --sort=creatordate`) and the history (`git log --reverse --format="%h %ad %s" --date=iso`).
3. Check `project.json`: pick the `refs` (usually the main branch; leave out backup or rewritten branches) and adjust the discipline rules to the real folder layout. The first rule that matches a path wins, so put specific rules before generic ones.
4. Propose **5 to 15 phases**. Phases are themes that follow the project's real chronology (foundations, a big feature, a platform, a release push...), not one phase per tag.
5. Split every commit into **deliverables of about 1 to 15 commits**. Each deliverable has a clear title, `scope` (what it includes), `done_when`, and `verification` with evidence that exists. Use `commits` for exact assignment and `match` rules for recurring subjects (for example `^docs:` within a date range).
6. Add the pending work from the planning documents as `committed` or `provisional` deliverables with an `estimate` that respects their `depends` order and the project's real pace (look at how long similar finished deliverables took). Name the source document in `source`.
7. Define 3 to 6 `teams` (areas of work) and give each deliverable one.
8. Add notes: how the roadmap was built, branches left out and why, the main risk.
9. Run `wakechart build <id>` until there are 0 unclassified commits, then show the person the result and the open questions.
