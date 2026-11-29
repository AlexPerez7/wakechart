from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from wakechart import cli


def run_git(repo: Path, *args: str, date: str | None = None) -> None:
    env = dict(os.environ, GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="t@example.invalid")
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def commit(repo: Path, path: str, text: str, msg: str, date: str) -> None:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    run_git(repo, "add", "-A")
    run_git(repo, "commit", "-q", "-m", msg, date=date)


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


if __name__ == "__main__":
    unittest.main()
