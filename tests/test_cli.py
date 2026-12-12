from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # run without pip install

from wakechart import cli  # noqa: E402


def run_git(repo: Path, *args: str, date: str | None = None, author_email: str = "t@example.invalid") -> None:
    env = dict(os.environ, GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL=author_email,
               GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="t@example.invalid")
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def commit(repo: Path, path: str, text: str, msg: str, date: str, *,
           author_email: str = "t@example.invalid") -> None:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    run_git(repo, "add", "-A")
    run_git(repo, "commit", "-q", "-m", msg, date=date, author_email=author_email)


def wake(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(args))
    return code, out.getvalue(), err.getvalue()


class WakechartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo = root / "repo"
        self.ws = root / "ws"
        self.repo.mkdir()
        run_git(self.repo, "init", "-q", "-b", "main")
        commit(self.repo, "src/a.py", "a\n", "feat: first", "2026-01-01T10:00:00+00:00")
        commit(self.repo, "src/a.py", "a\nb\n", "feat: second", "2026-01-01T10:30:00+00:00")
        commit(self.repo, "README.md", "# r\n", "docs: readme", "2026-01-03T09:00:00+00:00")
        run_git(self.repo, "tag", "v0.1")

    def tearDown(self):
        self.tmp.cleanup()

    def roadmap_path(self):
        return self.ws / "projects" / "demo" / "roadmap.json"

    def test_page_has_escaped_metadata(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        rp = self.roadmap_path()
        rm = json.loads(rp.read_text(encoding="utf-8"))
        rm["project"]["name"] = 'A "quoted" <b>name</b>'
        rm["project"]["summary"] = 'Tracks <script>alert(1)</script> & "more". ' + "x" * 400
        rp.write_text(json.dumps(rm), encoding="utf-8")
        code, _, err = wake("-w", str(self.ws), "all", "demo")
        self.assertEqual(code, 0, err)
        page = (self.ws / "dist" / "demo.html").read_text(encoding="utf-8")
        head = page.split("</head>")[0]
        self.assertIn("<title>A &quot;quoted&quot; &lt;b&gt;name&lt;/b&gt; · roadmap</title>", head)
        self.assertIn('<meta property="og:title" content="A &quot;quoted&quot;', head)
        self.assertIn('<meta name="description" content="Tracks &lt;script&gt;alert(1)&lt;/script&gt; &amp;', head)
        self.assertIn('<meta property="og:description"', head)
        self.assertIn('<link rel="icon" href="data:image/svg+xml,', head)
        self.assertNotIn("<script>alert(1)", head)
        self.assertEqual(page.count("<title>"), 1, "the standalone page has a single title")
        fragment = (self.ws / "dist" / "demo.fragment.html").read_text(encoding="utf-8")
        self.assertTrue(fragment.startswith("<title>wakechart</title>"), "the fragment keeps its fallback title")
        desc = head.split('<meta name="description" content="')[1].split('"')[0]
        self.assertLessEqual(len(desc), 400)
        self.assertTrue(desc.endswith("…"))

    def test_new_extract_build(self):
        self.assertEqual(wake("-w", str(self.ws), "new", "demo", str(self.repo))[0], 0)
        cfg = json.loads((self.ws / "projects" / "demo" / "project.json").read_text(encoding="utf-8"))
        self.assertFalse(Path(cfg["repo"]).is_absolute(), "repo path should be stored relative")
        code, out, err = wake("-w", str(self.ws), "all", "demo")
        self.assertEqual(code, 0, err)
        self.assertIn("3 commits (3 new)", out)
        self.assertIn("3/3 commits classified", out)
        html = (self.ws / "dist" / "demo.html").read_text(encoding="utf-8")
        self.assertTrue(html.startswith("<!doctype html>"))
        self.assertNotIn("__WAKECHART_DATA__", html)
        bundle = json.loads((self.ws / "dist" / "demo.bundle.json").read_text(encoding="utf-8"))
        self.assertEqual([t["name"] for t in bundle["git"]["tags"]], ["v0.1"])
        disc = {k for c in bundle["roadmap"]["deliverables"][0]["_commits"] for k in c["disciplines"]}
        self.assertEqual(disc, {"Code", "Docs"})

    def test_planning_checklists_refresh_without_changing_roadmap(self):
        (self.repo / "TODO.md").write_text(
            "# Ideas\n- [ ] Primer paso\n- [x] Terminado\n"
            "  * [ ] Anidado <script>alert(1)</script>\n"
            "```md\n- [ ] Ejemplo de código\n```\n",
            encoding="utf-8",
        )
        (self.repo / "ROADMAP.md").write_text("1. [ ] Próximo\n- [X] Listo\n", encoding="utf-8")
        self.assertEqual(wake("-w", str(self.ws), "new", "demo", str(self.repo))[0], 0)
        original = self.roadmap_path().read_bytes()
        code, _, err = wake("-w", str(self.ws), "all", "demo", "--strict")
        self.assertEqual(code, 0, err)
        bundle = cli.load_json(self.ws / "dist" / "demo.bundle.json")
        self.assertEqual([(s["source"], s["line"]) for s in bundle["suggestions"]],
                         [("TODO.md", 2), ("TODO.md", 4), ("ROADMAP.md", 1)])
        self.assertEqual(self.roadmap_path().read_bytes(), original)
        html = (self.ws / "dist" / "demo.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)</script>", html)
        (self.repo / "TODO.md").write_text("- [x] Primer paso\n", encoding="utf-8")
        self.assertEqual(wake("-w", str(self.ws), "all", "demo", "--strict")[0], 0)
        bundle = cli.load_json(self.ws / "dist" / "demo.bundle.json")
        self.assertEqual([s["text"] for s in bundle["suggestions"]], ["Próximo"])
        self.assertEqual(self.roadmap_path().read_bytes(), original)

    def extract_demo(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        code, _, err = wake("-w", str(self.ws), "extract", "demo")
        self.assertEqual(code, 0, err)
        return json.loads((self.ws / "projects" / "demo" / "git.json").read_text(encoding="utf-8"))

    def github_fixture(self, path):
        if "/milestones" in path:
            return [{"number": 2, "title": "v1.0", "description": "Primera versión", "due_on": "2026-12-31T00:00:00Z",
                     "html_url": "https://github.com/o/r/milestone/2"},
                    {"number": 1, "title": "v0.9", "description": "", "due_on": "2026-12-01T00:00:00Z",
                     "html_url": "https://github.com/o/r/milestone/1"}]
        return [{"number": 5, "title": "Con hito", "html_url": "https://github.com/o/r/issues/5",
                 "milestone": {"number": 2}, "labels": [{"name": "bug"}]},
                {"number": 6, "title": "<b>Sin hito</b>", "html_url": "https://github.com/o/r/issues/6",
                 "milestone": None, "labels": []},
                {"number": 7, "title": "Un pull request", "html_url": "https://github.com/o/r/pull/7",
                 "pull_request": {}, "milestone": {"number": 2}, "labels": []},
                {"number": 8, "title": "Ya enlazado", "html_url": "https://github.com/o/r/issues/8",
                 "milestone": {"number": 1}, "labels": []}]

    def test_github_milestones_become_phases_without_touching_roadmap(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        pj = self.ws / "projects" / "demo" / "project.json"
        cfg = json.loads(pj.read_text(encoding="utf-8"))
        cfg["github"] = {"repo": "o/r"}
        pj.write_text(json.dumps(cfg), encoding="utf-8")
        r = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        r["deliverables"][0]["issue"] = 8
        self.roadmap_path().write_text(json.dumps(r), encoding="utf-8")
        original = self.roadmap_path().read_bytes()
        with patch.object(cli, "github_get", side_effect=self.github_fixture):
            code, out, err = wake("-w", str(self.ws), "all", "demo", "--strict")
        self.assertEqual(code, 0, err)
        self.assertIn("2 GitHub issues imported from o/r", out)
        self.assertEqual(self.roadmap_path().read_bytes(), original)
        bundle = json.loads((self.ws / "dist" / "demo.bundle.json").read_text(encoding="utf-8"))
        phases = {p["id"]: p for p in bundle["roadmap"]["phases"]}
        self.assertEqual(phases["gh-m2"]["name"], "v1.0")
        self.assertEqual(phases["gh-m2"]["goal"], "Primera versión")
        self.assertNotIn("gh-m1", phases, "milestone whose only issue is linked adds no phase")
        items = {d["id"]: d for d in bundle["roadmap"]["deliverables"]}
        self.assertEqual((items["GH5"]["phase"], items["GH5"]["status"]), ("gh-m2", "committed"))
        self.assertEqual((items["GH6"]["phase"], items["GH6"]["status"]), ("gh-backlog", "provisional"))
        self.assertNotIn("GH7", items, "pull requests are not issues")
        self.assertNotIn("GH8", items, "an issue linked by a deliverable is not imported twice")
        self.assertEqual(items["T001"]["_issue"], {"number": 8, "url": "https://github.com/o/r/issues/8"})
        self.assertEqual(items["GH5"]["_issue"]["url"], "https://github.com/o/r/issues/5")
        html = (self.ws / "dist" / "demo.html").read_text(encoding="utf-8")
        self.assertNotIn("<b>Sin hito</b>", html)

    def test_status_reports_without_writing_and_strict_fails_on_problems(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        code, out, _ = wake("-w", str(self.ws), "status", "demo")
        self.assertEqual(code, 0)
        self.assertIn("extraction: missing", out)
        self.assertEqual(wake("-w", str(self.ws), "status", "demo", "--strict")[0], 1)
        self.assertEqual(wake("-w", str(self.ws), "all", "demo")[0], 0)

        code, out, _ = wake("-w", str(self.ws), "status", "demo", "--strict")
        self.assertEqual(code, 0, out)
        self.assertIn("demo: 1/1 deliverables done (100%)", out)
        self.assertIn("extraction: up to date", out)
        self.assertIn("unclassified commits: 0", out)
        self.assertIn("overdue estimates: none", out)

        rm = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        rm["deliverables"][0]["match"] = {"subject": "^feat:"}
        rm["deliverables"] += [
            {"id": "T002", "phase": "F1", "status": "committed", "title": "Late",
             "estimate": {"start": "2020-01-01T00:00:00Z", "end": "2020-01-02T00:00:00Z"}},
            {"id": "T003", "phase": "F1", "status": "done", "title": "Old but done",
             "estimate": {"start": "2020-01-01T00:00:00Z", "end": "2020-01-02T00:00:00Z"}},
            {"id": "T004", "phase": "F1", "status": "committed", "title": "Future",
             "estimate": {"start": "2999-01-01T00:00:00Z", "end": "2999-01-02T00:00:00Z"}},
        ]
        self.roadmap_path().write_text(json.dumps(rm), encoding="utf-8")
        git_json = self.ws / "projects" / "demo" / "git.json"
        before = (self.roadmap_path().read_bytes(), git_json.read_bytes())
        code, out, _ = wake("-w", str(self.ws), "status", "demo", "--strict")
        self.assertEqual(code, 1)
        self.assertIn("demo: 2/4 deliverables done (50%)", out)
        self.assertIn("unclassified commits: 1", out)
        self.assertIn("overdue estimates: T002\n", out)
        self.assertEqual((self.roadmap_path().read_bytes(), git_json.read_bytes()), before, "status writes nothing")

        commit(self.repo, "src/b.py", "b\n", "feat: third", "2026-01-04T10:00:00+00:00")
        code, out, _ = wake("-w", str(self.ws), "status", "demo", "--json")
        report = json.loads(out)["projects"]["demo"]
        self.assertEqual(code, 0)
        self.assertEqual((report["extraction"], report["unclassified"], report["overdue"]), ("outdated", 1, ["T002"]))
        self.assertEqual((report["done"], report["total"]), (2, 4))

    def test_github_import_warns_when_it_reaches_the_page_limit(self):
        def full_pages(path):
            if "/milestones" in path:
                return [{"number": n, "title": f"m{n}"} for n in range(100)]
            return []
        messages = []
        with patch.object(cli, "github_get", side_effect=full_pages), patch.object(cli, "GITHUB_MAX_PAGES", 2):
            snapshot = cli.github_snapshot("o/r", messages.append)
        self.assertEqual(len(snapshot["milestones"]), 200)
        self.assertEqual(len(messages), 1)
        self.assertIn("stopped after 200 items", messages[0])
        self.assertIn("/repos/o/r/milestones", messages[0])
        messages.clear()
        with patch.object(cli, "github_get", side_effect=self.github_fixture):
            cli.github_snapshot("o/r", messages.append)
        self.assertEqual(messages, [])

    def test_github_failure_keeps_previous_snapshot_and_bad_repo_is_rejected(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        pj = self.ws / "projects" / "demo" / "project.json"
        cfg = json.loads(pj.read_text(encoding="utf-8"))
        cfg["github"] = {"repo": "o/r"}
        pj.write_text(json.dumps(cfg), encoding="utf-8")
        with patch.object(cli, "github_get", side_effect=self.github_fixture):
            self.assertEqual(wake("-w", str(self.ws), "extract", "demo")[0], 0)
        with patch.object(cli, "github_get", side_effect=OSError("offline")):
            code, out, err = wake("-w", str(self.ws), "extract", "demo")
        self.assertEqual(code, 0, err)
        self.assertIn("GitHub issues not refreshed", out)
        saved = json.loads((self.ws / "projects" / "demo" / "git.json").read_text(encoding="utf-8"))
        self.assertEqual(len(saved["github"]["issues"]), 3)
        cfg["github"] = {"repo": "not a repo"}
        pj.write_text(json.dumps(cfg), encoding="utf-8")
        code, _, err = wake("-w", str(self.ws), "extract", "demo")
        self.assertEqual(code, 1)
        self.assertIn("owner/name", err)

    def test_issue_number_must_be_positive_integer(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        r = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        r["deliverables"][0]["issue"] = "12"
        self.assertTrue(any("issue must be" in e for e in cli.validation_errors(r)))

    def test_incremental_numstat_only_reads_uncached_commits(self):
        initial = self.extract_demo()
        ws = cli.Workspace(self.ws)
        pj, gj, _ = ws.files("demo")
        with patch.object(cli, "git", wraps=cli.git) as git:
            warm = cli.extract(ws, "demo", out=lambda _: None)
        self.assertEqual(warm["commits"], initial["commits"])
        self.assertFalse(any("--numstat" in call.args for call in git.call_args_list))

        # Use the same author date as the previous commit to exercise the stable
        # ordering between cached and freshly read commits.
        commit(self.repo, "docs/new.md", "docs\n", "docs: new", "2026-01-03T09:00:00+00:00")
        commit(self.repo, "src/new.py", "code\n", "feat: new", "2026-01-03T09:00:00+00:00")
        with patch.object(cli, "git", wraps=cli.git) as git:
            updated = cli.extract(ws, "demo", out=lambda _: None)
        calls = [call for call in git.call_args_list if "--numstat" in call.args]
        new = updated["commits"][len(initial["commits"]):]
        self.assertEqual([c["subject"] for c in new], ["docs: new", "feat: new"])
        self.assertEqual([c["disciplines"] for c in new], [{"Docs": [1, 0]}, {"Code": [1, 0]}])
        self.assertEqual(len(calls), 1)
        self.assertIn("--no-walk=unsorted", calls[0].args)
        self.assertEqual(calls[0].kwargs["stdin"].splitlines(), [c["hash"] for c in reversed(new)])

        gj.unlink()
        cold = cli.extract(ws, "demo", out=lambda _: None)
        self.assertEqual(cold["commits"], updated["commits"])

        cfg = cli.load_json(pj)
        cfg["refs"] = ["v0.1"]
        cli.save_json(pj, cfg)
        with patch.object(cli, "git", wraps=cli.git) as git:
            narrowed = cli.extract(ws, "demo", out=lambda _: None)
        self.assertEqual(narrowed["commits"], initial["commits"])
        self.assertFalse(any("--numstat" in call.args for call in git.call_args_list))

    def test_resolve_parses_each_commit_date_once(self):
        data = self.extract_demo()
        roadmap = cli.load_json(self.roadmap_path())
        with patch.object(cli, "parse", wraps=cli.parse) as parse:
            stats = cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual(stats["classified"], len(data["commits"]))
        self.assertEqual([call.args[0] for call in parse.call_args_list], [c["date"] for c in data["commits"]])
        self.assertEqual(cli.parse(roadmap["deliverables"][0]["_dates"]["end"]),
                         cli.parse(data["commits"][-1]["date"]))

    def test_mixed_timezones_sorted_by_instant(self):
        commit(self.repo, "src/b.py", "b\n", "feat: utc", "2026-02-01T12:30:00+00:00")
        commit(self.repo, "src/c.py", "c\n", "feat: later", "2026-02-01T10:00:00-03:00")  # 13:00Z
        subjects = [c["subject"] for c in self.extract_demo()["commits"]][-2:]
        self.assertEqual(subjects, ["feat: utc", "feat: later"])

    def test_same_timestamp_keeps_commit_order(self):
        for n in ("x", "y"):
            commit(self.repo, f"src/{n}.py", n, f"feat: {n}", "2026-03-01T10:00:00+00:00")
        self.assertEqual([c["subject"] for c in self.extract_demo()["commits"]][-2:],
                         ["feat: x", "feat: y"])

    def test_releases_use_earliest_tag_containing_all_deliverable_commits(self):
        run_git(self.repo, "checkout", "-q", "-b", "side")
        commit(self.repo, "side.txt", "side\n", "work: side", "2026-01-05T10:00:00Z")
        run_git(self.repo, "tag", "-a", "side-only", "-m", "side", date="2026-01-06T10:00:00Z")
        run_git(self.repo, "checkout", "-q", "main")
        commit(self.repo, "main.txt", "main\n", "work: main", "2026-01-04T10:00:00Z")
        run_git(self.repo, "tag", "-a", "main-only", "-m", "main", date="2026-01-07T10:00:00Z")
        run_git(self.repo, "merge", "--no-ff", "-m", "Merge side", "side", date="2026-01-08T10:00:00Z")
        run_git(self.repo, "tag", "-a", "release", "-m", "release", date="2026-01-09T10:00:00Z")
        commit(self.repo, "next.txt", "next\n", "next: change", "2026-01-10T10:00:00Z")
        data = self.extract_demo()
        roadmap = cli.load_json(self.roadmap_path())
        items = roadmap["deliverables"]
        items[0]["match"] = {"subject": "^work:"}
        items.append({"id": "T002", "phase": "F1", "status": "done", "title": "Next",
                      "match": {"subject": "^next:"}})
        cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual(items[0]["_version"], "release")
        self.assertIsNone(items[1]["_version"])

        items[0]["match"]["subject"] = "^work: main$"
        cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual(items[0]["_version"], "main-only")
        items[0]["match"]["subject"] = "^work: side$"
        cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual(items[0]["_version"], "side-only")

        # A second extraction must still use current tags with its commit cache.
        run_git(self.repo, "tag", "-d", "side-only")
        data = cli.extract(cli.Workspace(self.ws), "demo", out=lambda _: None)
        cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual(items[0]["_version"], "release")

    def test_non_ascii_path_is_classified(self):
        commit(self.repo, "docs/año.md", "x\n", "docs: year", "2026-03-02T10:00:00+00:00")
        c = self.extract_demo()["commits"][-1]
        self.assertEqual(list(c["disciplines"]), ["Docs"])

    def test_default_disciplines_cover_case_and_nested_paths(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        ws = cli.Workspace(self.ws)
        pj, _, _ = ws.files("demo")
        rules = cli.load_json(pj)["disciplines"]
        for path, expected in (
            ("README.MD", "Docs"),
            ("pkg/tests/x.py", "Tests"),
            ("pkg/sub/Tests/README.MD", "Tests"),
            ("tests/x.py", "Tests"),
            ("pkg/api/Dockerfile", "CI & packaging"),
            ("pkg/Docs/index.html", "Docs"),
            ("pkg/logo.PNG", "Assets"),
            ("pkg/src/x.py", "Code"),
        ):
            with self.subTest(path=path):
                self.assertEqual(cli.classify(path, rules), expected)

    def test_extract_refreshes_legacy_discipline_cache(self):
        commit(self.repo, "guide.MD", "x\n", "docs: guide", "2026-03-02T10:00:00+00:00")
        self.extract_demo()
        ws = cli.Workspace(self.ws)
        _, gj, _ = ws.files("demo")
        cached = cli.load_json(gj)
        cached.pop("cache_version", None)
        cached["commits"][-1]["disciplines"] = {"Code": [1, 0]}
        cli.save_json(gj, cached)
        lines = []
        fresh = cli.extract(ws, "demo", out=lines.append)
        self.assertEqual(fresh["commits"][-1]["disciplines"], {"Docs": [1, 0]})
        cli.extract(ws, "demo", out=lines.append)
        self.assertIn("0 new", lines[-1])

    def test_merge_policies_on_detached_pr_checkout(self):
        run_git(self.repo, "checkout", "-q", "-b", "feature")
        commit(self.repo, "src/pr.py", "x\n", "feat: PR", "2026-01-05T10:00:00+00:00")
        run_git(self.repo, "checkout", "--detach", "main")
        run_git(self.repo, "merge", "--no-ff", "-m", "Merge PR #1", "feature",
                date="2026-01-05T11:00:00+00:00")
        ws = cli.Workspace(self.ws)
        self.assertEqual(wake("-w", str(self.ws), "new", "demo", str(self.repo))[0], 0)
        pj, gj, rj = ws.files("demo")
        cfg = cli.load_json(pj)
        rm = cli.load_json(rj)
        rm["deliverables"][0]["match"] = {"subject": "^docs:"}
        rm["deliverables"].append({"id": "T002", "phase": "F1", "status": "done",
                                   "title": "Features", "match": {"subject": "^feat:"}})
        cli.save_json(rj, rm)
        cfg.pop("merges", None)
        cli.save_json(pj, cfg)
        args = ("-w", str(self.ws), "all", "demo", "--strict")
        code, out, err = wake(*args)
        self.assertEqual(code, 0, err)
        self.assertIn("4/4 commits classified", out)
        self.assertFalse(any(c["merge"] for c in cli.load_json(gj)["commits"]))

        cfg["merges"] = "follow-parent"
        cli.save_json(pj, cfg)
        code, out, err = wake(*args)
        self.assertEqual(code, 0, err)
        self.assertIn("5/5 commits classified", out)
        bundle = self.ws / "dist" / "demo.bundle.json"
        items = cli.load_json(bundle)["roadmap"]["deliverables"]
        self.assertEqual([c["subject"] for c in items[0]["_commits"]], ["docs: readme", "Merge PR #1"])
        merge_hash = items[0]["_commits"][-1]["hash"]
        rm["deliverables"][1]["commits"] = [merge_hash]
        cli.save_json(rj, rm)
        self.assertEqual(wake("-w", str(self.ws), "build", "demo", "--strict")[0], 0)
        items = cli.load_json(bundle)["roadmap"]["deliverables"]
        self.assertEqual(items[1]["_commits"][-1]["hash"], merge_hash)

        rm["deliverables"][1].pop("commits")
        cli.save_json(rj, rm)
        cfg["merges"] = "classify"
        cli.save_json(pj, cfg)
        code, out, err = wake(*args)
        self.assertEqual(code, 1)
        self.assertIn("Merge PR #1", out)
        self.assertIn("unclassified", err)
        rm["deliverables"][1]["match"]["subject"] = "^feat:|^Merge PR"
        cli.save_json(rj, rm)
        self.assertEqual(wake("-w", str(self.ws), "build", "demo", "--strict")[0], 0)

        cfg["merges"] = "invalid"
        cli.save_json(pj, cfg)
        code, _, err = wake(*args)
        self.assertEqual(code, 1)
        self.assertIn("merges", err)

    def test_refs_cannot_be_options(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        pj = self.ws / "projects" / "demo" / "project.json"
        cfg = json.loads(pj.read_text(encoding="utf-8"))
        cfg["refs"] = ["--output=pwned.txt"]
        pj.write_text(json.dumps(cfg), encoding="utf-8")
        code, _, err = wake("-w", str(self.ws), "extract", "demo")
        self.assertNotEqual(code, 0)
        self.assertIn("invalid ref", err)

    def test_falls_back_to_origin_ref(self):
        run_git(self.repo, "update-ref", "refs/remotes/origin/feature", "HEAD")
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        pj = self.ws / "projects" / "demo" / "project.json"
        cfg = json.loads(pj.read_text(encoding="utf-8"))
        cfg["refs"] = ["feature"]
        pj.write_text(json.dumps(cfg), encoding="utf-8")
        code, _, err = wake("-w", str(self.ws), "extract", "demo")
        self.assertEqual(code, 0, err)

    def test_bad_json_reports_position(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        self.roadmap_path().write_text('{\n "schema": 1,\n oops}', encoding="utf-8")
        code, _, err = wake("-w", str(self.ws), "all", "demo")
        self.assertNotEqual(code, 0)
        self.assertIn("roadmap.json is not valid JSON (line 3", err)

    def test_validation_lists_every_problem(self):
        item = {"id": "X1", "phase": "F9", "status": "done", "title": "t", "priority": "urgent",
                "depends": ["T002"], "match": {"from": "not-a-date"},
                "estimate": {"start": "2026-02-01T00:00:00+00:00", "end": "2026-01-01T00:00:00+00:00"}}
        other = {"id": "T002", "phase": "F1", "status": "done", "title": "u", "depends": ["T003"]}
        third = {"id": "T003", "phase": "F1", "status": "done", "title": "v", "depends": ["T002"]}
        rm = {"schema": 1, "project": {"id": "d", "name": "d", "repo_url": "javascript:alert(1)"},
              "phases": [{"id": "F1"}, {"id": "F1"}, {"name": "no id"}],
              "deliverables": [item, other, third]}
        text = "\n".join(cli.validation_errors(rm))
        for expected in ("duplicate phase ids", "missing 'id'", "id must look like T001", "unknown phase 'F9'",
                         "priority must be one of", "dependency cycle",
                         "match.from is not an ISO date", "estimate.start is after estimate.end",
                         "repo_url must start with http"):
            self.assertIn(expected, text)

    def test_valid_roadmap_has_no_errors(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        rm = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        self.assertEqual(cli.validation_errors(rm), [])

    def test_embedded_json_cannot_break_out_of_script(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        commit(self.repo, "src/z.py", "z", "feat: <!-- </script><script>alert(1)</script>", "2026-04-01T10:00:00+00:00")
        wake("-w", str(self.ws), "all", "demo")
        html = (self.ws / "dist" / "demo.html").read_text(encoding="utf-8")
        self.assertNotIn("<!-- </script>", html)
        self.assertNotIn("<script>alert(1)", html)

    def test_ambiguous_hash_prefix_warns(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        wake("-w", str(self.ws), "extract", "demo")
        gj = self.ws / "projects" / "demo" / "git.json"
        data = json.loads(gj.read_text(encoding="utf-8"))
        for c in data["commits"][:2]:  # force a shared prefix
            c["hash"] = "abcd" + c["hash"][4:]
        gj.write_text(json.dumps(data), encoding="utf-8")
        rm = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        rm["deliverables"][0]["commits"] = ["abcd"]
        lines = []
        cli.resolve(rm, data, out=lines.append)
        self.assertTrue(any("ambiguous" in l for l in lines), lines)

    def test_incremental_and_unclassified(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        r = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        d = r["deliverables"][0]
        d.pop("match")
        d["commits"] = []
        r["deliverables"].append({"id": "T002", "phase": "F1", "status": "done", "title": "Features",
                                  "match": {"subject": "^feat:"}})
        self.roadmap_path().write_text(json.dumps(r), encoding="utf-8")
        wake("-w", str(self.ws), "all", "demo")
        commit(self.repo, "src/b.py", "b\n", "chore: new file", "2026-01-04T09:00:00+00:00")
        code, out, _ = wake("-w", str(self.ws), "all", "demo")
        self.assertEqual(code, 0)
        self.assertIn("4 commits (1 new)", out)
        self.assertIn("2/4 commits classified", out)
        self.assertIn("docs: readme", out)
        code, _, err = wake("-w", str(self.ws), "build", "demo", "--strict")
        self.assertEqual(code, 1)
        self.assertIn("unclassified", err)

    def test_match_date_bounds_are_inclusive_across_timezones(self):
        data = self.extract_demo()
        roadmap = cli.load_json(self.roadmap_path())
        roadmap["deliverables"][0]["match"] = {
            "subject": "^feat:",
            "from": "2026-01-01T07:00:00-03:00",
            "to": "2026-01-01T11:30:00+01:00",
        }
        stats = cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual([c["subject"] for c in roadmap["deliverables"][0]["_commits"]],
                         ["feat: first", "feat: second"])
        self.assertEqual([c["subject"] for c in stats["unclassified"]], ["docs: readme"])
        roadmap["deliverables"][0]["match"]["from"] = "2026-01-01T10:00:01Z"
        roadmap["deliverables"][0]["match"]["to"] = "2026-01-01T10:29:59Z"
        stats = cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual(stats["classified"], 0)

    def test_explicit_hash_takes_precedence_over_earlier_match_rule(self):
        data = self.extract_demo()
        roadmap = cli.load_json(self.roadmap_path())
        roadmap["deliverables"][0]["match"] = {"subject": "^feat:"}
        roadmap["deliverables"].append({
            "id": "T002", "phase": "F1", "status": "done", "title": "Explicit",
            "commits": [data["commits"][0]["hash"][:12]],
        })
        cli.resolve(roadmap, data, out=lambda _: None)
        self.assertEqual([c["subject"] for c in roadmap["deliverables"][0]["_commits"]],
                         ["feat: second"])
        self.assertEqual([c["subject"] for c in roadmap["deliverables"][1]["_commits"]],
                         ["feat: first"])

    def test_reconstructed_dates(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        wake("-w", str(self.ws), "all", "demo")
        b = json.loads((self.ws / "dist" / "demo.bundle.json").read_text(encoding="utf-8"))
        cs = b["roadmap"]["deliverables"][0]["_commits"]
        # first commit of a session: 20 min lead-in; second: starts at the previous commit
        self.assertTrue(cs[0]["start"].startswith("2026-01-01T09:40"))
        self.assertTrue(cs[1]["start"].startswith("2026-01-01T10:00"))
        self.assertTrue(cs[2]["start"].startswith("2026-01-03T08:40"))
        self.assertEqual(b["roadmap"]["deliverables"][0]["_dates"]["kind"], "reconstructed")

    def test_author_sessions_keep_same_name_authors_separate(self):
        commit(self.repo, "src/b.py", "b\n", "feat: other author", "2026-01-03T09:10:00Z",
               author_email="other@example.invalid")
        commit(self.repo, "src/c.py", "c\n", "feat: original author", "2026-01-03T09:20:00Z")
        data = self.extract_demo()
        roadmap = cli.load_json(self.roadmap_path())
        item = roadmap["deliverables"][0]
        cli.resolve(roadmap, data, out=lambda _: None)
        self.assertTrue(item["_commits"][-1]["start"].startswith("2026-01-03T09:10"))
        roadmap["session_scope"] = "author"
        self.assertEqual(cli.validation_errors(roadmap), [])
        cli.resolve(roadmap, data, out=lambda _: None)
        self.assertTrue(item["_commits"][-2]["start"].startswith("2026-01-03T08:50"))
        self.assertTrue(item["_commits"][-1]["start"].startswith("2026-01-03T09:00"))
        self.assertNotIn("@example.invalid", json.dumps(roadmap))
        self.assertNotIn("author_id", item["_commits"][-1])
        roadmap["session_scope"] = "invalid"
        self.assertTrue(any("session_scope" in error for error in cli.validation_errors(roadmap)))

    def test_multi_project_pages_index(self):
        site = Path(self.tmp.name) / "site"
        for pid, name in (("demo", "Demo & notes"), ("index", "Another project")):
            self.assertEqual(wake("-w", str(self.ws), "new", pid, str(self.repo), "--name", name)[0], 0)
        code, out, err = wake("-w", str(self.ws), "all", "--out", str(site), "--index", "--strict", "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(set(json.loads(out)["projects"]), {"demo", "index"})
        home = (site / "index.html").read_text(encoding="utf-8")
        self.assertIn('<a href="demo.html">Demo &amp; notes</a>', home)
        self.assertIn('<a href="index/index.html">Another project</a>', home)
        for pid, directory in (("demo", site), ("index", site / "index")):
            html = (directory / f"{pid}.html").read_text(encoding="utf-8")
            self.assertIn("<script>", html)
            bundle = cli.load_json(directory / f"{pid}.bundle.json")
            self.assertEqual(bundle["stats"]["classified"], 3)

    def test_json_build_reports_every_unclassified_commit_in_strict_mode(self):
        data = self.extract_demo()
        ws = cli.Workspace(self.ws)
        _, gj, rj = ws.files("demo")
        original = data["commits"][0]
        data["commits"] = [dict(original, hash=f"{i:040x}", short=f"{i:07x}", subject=f"cambio {i} — árbol")
                           for i in range(24)]
        cli.save_json(gj, data)
        roadmap = cli.load_json(rj)
        roadmap["deliverables"][0].pop("match")
        cli.save_json(rj, roadmap)
        code, out, err = wake("-w", str(self.ws), "build", "--json", "--strict")
        self.assertEqual(code, 1)
        self.assertIn("unclassified commits (--strict)", err)
        stats = json.loads(out)["projects"]["demo"]
        self.assertEqual((stats["classified"], stats["total"]), (0, 24))
        self.assertEqual(len(stats["unclassified"]), 24)
        self.assertEqual(stats["unclassified"][-1]["subject"], "cambio 23 — árbol")

    def test_validation_errors(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        r = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        r["deliverables"].append({"id": "T002", "phase": "F9", "status": "done", "title": "x"})
        self.roadmap_path().write_text(json.dumps(r), encoding="utf-8")
        code, _, err = wake("-w", str(self.ws), "build", "demo")
        self.assertEqual(code, 1)
        self.assertIn("unknown phase", err)
        r["deliverables"][-1].update(phase="F1", depends=["T999"])
        self.roadmap_path().write_text(json.dumps(r), encoding="utf-8")
        self.assertIn("unknown dependency", wake("-w", str(self.ws), "build", "demo")[2])

    def test_estimate_and_index(self):
        wake("-w", str(self.ws), "new", "demo", str(self.repo))
        r = json.loads(self.roadmap_path().read_text(encoding="utf-8"))
        r["deliverables"].append({"id": "T002", "phase": "F1", "status": "provisional", "title": "Later",
                                  "estimate": {"start": "2026-02-01T10:00:00+00:00", "end": "2026-02-03T10:00:00+00:00"}})
        self.roadmap_path().write_text(json.dumps(r), encoding="utf-8")
        site = Path(self.tmp.name) / "site"
        code, _, err = wake("-w", str(self.ws), "all", "demo", "--out", str(site), "--index")
        self.assertEqual(code, 0, err)
        self.assertTrue((site / "index.html").exists())
        b = json.loads((site / "demo.bundle.json").read_text(encoding="utf-8"))
        self.assertEqual(b["roadmap"]["deliverables"][1]["_dates"]["kind"], "estimate")

    def test_init_inside_repo(self):
        cwd = os.getcwd()
        try:
            os.chdir(self.repo)
            self.assertEqual(wake("init")[0], 0)
        finally:
            os.chdir(cwd)
        pdir = self.repo / ".wakechart" / "projects" / "repo"
        self.assertEqual(json.loads((pdir / "project.json").read_text(encoding="utf-8"))["repo"], "..")
        code, out, err = wake("-w", str(self.repo / ".wakechart"), "all")
        self.assertEqual(code, 0, err)
        self.assertIn("3/3", out)

    def test_bad_project_id(self):
        code, _, err = wake("-w", str(self.ws), "new", "Bad Id", str(self.repo))
        self.assertEqual(code, 1)
        self.assertIn("invalid project id", err)

    def test_template_placeholder_and_script(self):
        from importlib import resources
        tpl = resources.files("wakechart").joinpath("viewer", "template.html").read_text(encoding="utf-8")
        self.assertEqual(tpl.count("/*__WAKECHART_DATA__*/null"), 1)
        self.assertEqual(len(re.findall(r"<script>", tpl)), 1)

    @unittest.skipUnless(os.environ.get("WAKECHART_TEST_CHROMIUM"), "set WAKECHART_TEST_CHROMIUM to run browser checks")
    def test_viewer_navigation_storage_and_dates(self):
        self.extract_demo()
        ws = cli.Workspace(self.ws)
        _, gj, _ = ws.files("demo")
        data = cli.load_json(gj)
        data["suggestions"] = [{"source": "TODO.md", "line": 2, "text": "<img src=x onerror=alert(1)>"}]
        cli.save_json(gj, data)
        roadmap = cli.load_json(self.roadmap_path())
        roadmap["project"]["now"] = "2027-06-01T10:00:00Z"
        roadmap["project"]["repo_url"] = "https://example.invalid/demo"
        roadmap["teams"] = []
        for item in (
            {"id": "T002", "title": "A", "start": "2027-06-01T00:00:00Z", "end": "2027-06-03T00:00:00Z"},
            {"id": "T003", "title": "B", "start": "2027-06-03T00:00:00Z", "end": "2027-06-06T00:00:00Z", "depends": ["T002"]},
            {"id": "T004", "title": "C", "start": "2027-06-01T00:00:00Z", "end": "2027-06-02T00:00:00Z"},
        ):
            start, end = item.pop("start"), item.pop("end")
            item.update(phase="F1", status="provisional", estimate={"start": start, "end": end})
            roadmap["deliverables"].append(item)
        cli.save_json(self.roadmap_path(), roadmap)
        cli.build(ws, "demo", out=lambda _: None)
        page = self.ws / "dist" / "demo.html"
        html = page.read_text(encoding="utf-8")
        setup = """<script>localStorage.setItem("wakechart:group", '"team"');</script>"""
        html = html.replace("<script>", setup + "<script>", 1)
        script = Path(__file__).with_name("viewer_checks.js").read_text(encoding="utf-8")
        page.write_text(html.replace("</body>", f"<script>{script}</script></body>"), encoding="utf-8")
        result = subprocess.run(
            [os.environ["WAKECHART_TEST_CHROMIUM"], "--headless", "--disable-gpu", "--disable-background-networking",
             *(["--no-sandbox"] if os.environ.get("WAKECHART_TEST_NO_SANDBOX") else []),
             f"--user-data-dir={self.ws / 'chromium'}", "--window-size=1400,900", "--virtual-time-budget=1500", "--dump-dom",
             page.as_uri() + "#T001"],
            capture_output=True, check=True, timeout=30, encoding="utf-8", errors="replace",
        )
        status = re.search(r'<body[^>]*data-viewer-check="([^"]+)"', result.stdout)
        self.assertIsNotNone(status, result.stderr[-500:])
        self.assertEqual(status[1], "passed")


if __name__ == "__main__":
    unittest.main()
