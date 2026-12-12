"""wakechart: phase roadmaps reconstructed from git history, with an interactive Gantt viewer.

The target repository is only read: `git log`, `git tag`, `git branch`, `git rev-parse`
and `git status`. Everything wakechart writes goes to the workspace directory.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import fnmatch
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from importlib import resources
from pathlib import Path

from . import __version__

SCHEMA_VERSION = 1
EXTRACT_CACHE_VERSION = 2
SEP = "\x1e"  # between commits
FS = "\x1f"   # between header fields
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
GITHUB_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
GITHUB_API = "https://api.github.com"
GITHUB_MAX_PAGES = 10  # 100 items per page


class WakeError(Exception):
    pass


# ---------------------------------------------------------------- io helpers

def load_json(p: Path):
    try:
        with p.open(encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise WakeError(f"{p.name} is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}")


def save_json(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def write_text(p: Path, text: str) -> None:
    with p.open("w", encoding="utf-8", newline="\n") as f:  # Path.write_text(newline=) needs 3.10
        f.write(text)


def asset(*parts: str) -> str:
    return resources.files("wakechart").joinpath(*parts).read_text(encoding="utf-8")


def git(repo: Path, *args: str, stdin: str | None = None) -> str:
    try:
        r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false", *args],
                           input=stdin, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise WakeError("git is not installed or not in PATH")
    if r.returncode != 0:
        shown = " ".join(a for a in args if SEP not in a and FS not in a)
        raise WakeError(f"git {shown} failed in {repo}: {r.stderr.strip()}")
    return r.stdout


class Workspace:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def project_dir(self, pid: str) -> Path:
        if not ID_RE.match(pid):
            raise WakeError(f"invalid project id {pid!r}: use lowercase letters, digits and dashes")
        return self.root / "projects" / pid

    def files(self, pid: str):
        d = self.project_dir(pid)
        return d / "project.json", d / "git.json", d / "roadmap.json"

    def repo_path(self, cfg: dict) -> Path:
        p = Path(cfg["repo"])
        return p if p.is_absolute() else (self.root / p).resolve()

    def projects(self) -> list[str]:
        d = self.root / "projects"
        return sorted(p.name for p in d.iterdir() if (p / "roadmap.json").exists()) if d.exists() else []


# ---------------------------------------------------------------- extract

def match_discipline_path(path: str, pattern: str) -> bool:
    """Like fnmatch, with a whole **/ segment matching zero or more directories."""
    recursive = re.search(r"(?:^|(?<=/))\*\*/", pattern)
    if recursive is None:
        return fnmatch.fnmatchcase(path, pattern)
    prefix, rest = pattern[:recursive.start()], pattern[recursive.end():]
    for end in range(len(path) + 1):
        if end and path[end - 1] != "/":
            continue
        if fnmatch.fnmatchcase(path[:end], prefix + "*") and match_discipline_path(path[end:], rest):
            return True
    return False


def classify(path: str, rules: list[dict]) -> str:
    path = path.casefold()
    for rule in rules:
        for pat in rule["paths"]:
            if match_discipline_path(path, pat.casefold()):
                return rule["name"]
    return "Other"


def commit_hash(repo: Path, ref: str) -> str | None:
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet",
                        f"{ref}^{{commit}}"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def resolve_ref(repo: Path, ref: str) -> str:
    """A ref must not look like an option; in CI checkouts only origin/<ref> may exist."""
    if not isinstance(ref, str) or not ref or ref.startswith("-"):
        raise WakeError(f"invalid ref {ref!r} in project.json (refs cannot start with '-')")
    for cand in (ref, f"origin/{ref}"):
        if commit_hash(repo, cand):
            return cand
    raise WakeError(f"ref {ref!r} not found in {repo} (nor origin/{ref})")


def tag_reachability(repo: Path, tags: list[dict], commit_tips: set[str], selected: set[str]) -> dict[str, str]:
    """Record which tags reach each selected commit in a single ancestry walk."""
    pending: dict[str, int] = {}
    for i, tag in enumerate(tags):
        tip = tag["commit"]
        if tip in commit_tips:
            pending[tip] = pending.get(tip, 0) | (1 << i)
    if not pending:
        return {}
    history = git(repo, "log", "--topo-order", "--no-patch", "--stdin", f"--format=%H{FS}%P", "--",
                  stdin="\n".join(pending) + "\n")
    contained = {}
    # Topological order puts every child before its parents, even with skewed dates.
    for line in history.splitlines():
        h, parents = line.split(FS)
        mask = pending.pop(h)
        if h in selected:
            contained[h] = format(mask, "x")
        for parent in parents.split():
            pending[parent] = pending.get(parent, 0) | mask
    return contained


def checklist_suggestions(repo: Path) -> list[dict]:
    """Read unchecked Markdown tasks in the root planning files."""
    suggestions = []
    for name in ("TODO.md", "ROADMAP.md"):
        path = repo / name
        if not path.is_file():
            continue
        try:
            with path.open(encoding="utf-8-sig") as source:
                fence = None
                for line_number, line in enumerate(source, 1):
                    marker = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
                    if marker:
                        token = marker.group(1)
                        if fence is None:
                            fence = token
                        elif token[0] == fence[0] and len(token) >= len(fence):
                            fence = None
                        continue
                    if fence is not None:
                        continue
                    task = re.match(r"^\s*(?:[-+*]|\d+[.)])\s+\[ \]\s+(.+?)\s*$", line)
                    if task:
                        suggestions.append({"source": name, "line": line_number, "text": task.group(1)})
        except (OSError, UnicodeError) as error:
            raise WakeError(f"cannot read {path}: {error}")
    return suggestions


def github_get(path: str) -> list:
    """GET one page of the GitHub REST API (always api.github.com; token only from the environment)."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "wakechart"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(GITHUB_API + path, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def github_items(path: str, out=print) -> list[dict]:
    items: list[dict] = []
    for page in range(1, GITHUB_MAX_PAGES + 1):
        chunk = github_get(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        items.extend(chunk)
        if len(chunk) < 100:
            break
    else:
        out(f"  warning: GitHub import stopped after {len(items)} items from {path.split('?')[0]}; later ones are not imported")
    return items


def github_snapshot(repo: str, out=print) -> dict:
    """Open milestones and open issues (pull requests excluded) of a GitHub repository."""
    milestones = [{"number": m["number"], "title": m["title"], "description": m.get("description") or "",
                   "due_on": m.get("due_on"), "url": m.get("html_url", "")}
                  for m in github_items(f"/repos/{repo}/milestones?state=open&sort=due_on", out)]
    issues = []
    for i in github_items(f"/repos/{repo}/issues?state=open", out):
        if "pull_request" in i:
            continue
        milestone = i.get("milestone") or {}
        issues.append({"number": i["number"], "title": i["title"], "url": i.get("html_url", ""),
                       "milestone": milestone.get("number"),
                       "labels": [l["name"] for l in i.get("labels", []) if isinstance(l, dict)]})
    return {"repo": repo, "fetched_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "milestones": milestones, "issues": issues}


def import_github(roadmap: dict, snapshot: dict | None) -> int:
    """Add open milestones as phases and open issues as deliverables, in memory only.

    Issues already linked by a deliverable's `issue` number are not duplicated; they only
    receive their link. Returns the number of imported deliverables."""
    if not snapshot:
        return 0
    issues = {i["number"]: i for i in snapshot.get("issues", [])}
    linked = set()
    for it in roadmap["deliverables"]:
        number = it.get("issue")
        if number in issues:
            linked.add(number)
            it["_issue"] = {"number": number, "url": issues[number]["url"]}
    es = roadmap["project"].get("lang") == "es"
    milestones = {m["number"]: m for m in snapshot.get("milestones", [])}
    phase_ids = {p["id"] for p in roadmap["phases"]}
    groups: dict = {}
    for number in sorted(issues):
        if number not in linked:
            issue = issues[number]
            groups.setdefault(issue["milestone"] if issue["milestone"] in milestones else None, []).append(issue)
    order = sorted((n for n in groups if n is not None),
                   key=lambda n: (milestones[n].get("due_on") or "9999", n))
    added = 0
    for key in order + ([None] if None in groups else []):
        if key is None:
            phase = {"id": "gh-backlog", "name": "Issues sin hito" if es else "Issues without milestone", "goal": ""}
            status = "provisional"
        else:
            m = milestones[key]
            phase = {"id": f"gh-m{key}", "name": m["title"], "goal": m.get("description", "")}
            status = "committed"
        if phase["id"] in phase_ids:
            continue  # a hand-written phase with that id wins
        roadmap["phases"].append(phase)
        for issue in groups[key]:
            item = {"id": f"GH{issue['number']}", "phase": phase["id"], "status": status,
                    "title": issue["title"], "source": f"GitHub #{issue['number']}",
                    "_issue": {"number": issue["number"], "url": issue["url"]}, "_imported": True}
            if issue["labels"]:
                item["scope"] = ", ".join(issue["labels"])
            roadmap["deliverables"].append(item)
            added += 1
    return added


def extract(ws: Workspace, pid: str, out=print) -> dict:
    pj, gj, _ = ws.files(pid)
    if not pj.exists():
        raise WakeError(f"{pj} does not exist (run: wakechart new {pid} <repo>)")
    cfg = load_json(pj)
    merges = cfg.get("merges", "skip")
    if merges not in ("skip", "follow-parent", "classify"):
        raise WakeError("merges in project.json must be skip, follow-parent or classify")
    repo = ws.repo_path(cfg)
    refs = [resolve_ref(repo, r) for r in cfg.get("refs") or ["HEAD"]]
    rules = cfg.get("disciplines", [])

    old = load_json(gj) if gj.exists() else {}
    reusable = old.get("cache_version") == EXTRACT_CACHE_VERSION and old.get("rules") == rules
    known = {c["hash"]: c for c in old.get("commits", [])} if reusable else {}

    fmt = FS.join(["%H", "%h", "%aI", "%an", "%s", "%P", "%ae"])
    merge_args = ["--no-merges"] if merges == "skip" else []
    stats_args = ["--no-renames", "--numstat", "--no-color", f"--format={SEP}{fmt}"]
    if known:
        hashes = git(repo, "log", "--no-patch", "--format=%H", *merge_args, *refs, "--").splitlines()
        missing = [h for h in hashes if h not in known]
        log = ""
        if missing:
            log = git(repo, "log", "--no-walk=unsorted", "--stdin", *stats_args, "--",
                      stdin="\n".join(missing) + "\n")
    else:
        # With nothing to reuse, collect hashes and stats in one Git call.
        hashes = []
        log = git(repo, "log", *stats_args, *merge_args, *refs, "--")

    fresh = {}
    for chunk in log.split(SEP)[1:]:
        head, _, body = chunk.partition("\n")
        h, short, date, author, subject, parents, email = head.split(FS)
        disc: dict[str, list[int]] = {}
        files = 0
        for line in body.strip().splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            a, d, path = parts
            cur = disc.setdefault(classify(path, rules), [0, 0])
            cur[0] += 0 if a == "-" else int(a)
            cur[1] += 0 if d == "-" else int(d)
            files += 1
        parents = parents.split()
        commit = {"hash": h, "short": short, "date": date, "author": author,
                  "subject": subject, "merge": len(parents) > 1,
                  "files": files, "disciplines": disc}
        if email:
            commit["author_id"] = hashlib.sha256(email.casefold().encode("utf-8")).hexdigest()
        if commit["merge"]:
            commit["first_parent"] = parents[0]
        fresh[h] = commit
    known.update(fresh)
    # Reverse the current Git order so equal timestamps retain the same order
    # whether their records came from the cache or from the numstat query.
    commits = [known[h] for h in reversed(hashes or list(fresh))]
    commits.sort(key=lambda c: parse(c["date"]))  # stable: compares the instant, not the text

    tags, commit_tips = [], set()
    tag_fmt = FS.join(["%(refname:lstrip=2)", "%(creatordate:iso-strict)", "%(*objectname)",
                       "%(objectname)", "%(*objecttype)", "%(objecttype)"])
    for line in git(repo, "tag", f"--format={tag_fmt}").splitlines():
        name, date, peeled, obj, peeled_type, obj_type = line.split(FS)
        if peeled_type == "tag":
            # Nested tags can ultimately point at trees or blobs as well.
            target = commit_hash(repo, f"refs/tags/{name}")
            if target:
                peeled, peeled_type = target, "commit"
        if not date:
            continue  # Lightweight tags on trees or blobs have no creation date.
        if (peeled_type or obj_type) == "commit":
            commit_tips.add(peeled or obj)
        tags.append({"name": name, "date": date, "commit": peeled or obj})
    tags.sort(key=lambda t: parse(t["date"]))

    branches = []
    br_fmt = FS.join(["%(refname:short)", "%(objectname:short)", "%(committerdate:iso-strict)", "%(HEAD)"])
    for line in git(repo, "branch", f"--format={br_fmt}").splitlines():
        name, obj, date, cur = line.split(FS)
        branches.append({"name": name, "commit": obj, "date": date, "current": cur == "*"})

    github = None
    github_cfg = cfg.get("github")
    if github_cfg:
        repo_name = github_cfg.get("repo") if isinstance(github_cfg, dict) else github_cfg
        if not isinstance(repo_name, str) or not GITHUB_REPO_RE.match(repo_name):
            raise WakeError("github.repo in project.json must look like owner/name")
        try:
            github = github_snapshot(repo_name, out)
        except (urllib.error.URLError, OSError, ValueError, KeyError) as error:
            out(f"  warning: GitHub issues not refreshed ({error})")
            previous = old.get("github")
            github = previous if previous and previous.get("repo") == repo_name else None

    data = {
        "schema": SCHEMA_VERSION,
        "cache_version": EXTRACT_CACHE_VERSION,
        "project": pid,
        "extracted_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "refs": refs,
        "rules": rules,
        "merges": merges,
        "head": git(repo, "rev-parse", "--short", "HEAD").strip(),
        "dirty_files": len(git(repo, "status", "--porcelain").splitlines()),
        "branches": branches,
        "tags": tags,
        "suggestions": checklist_suggestions(repo),
        "github": github,
        "tag_reachability": tag_reachability(repo, tags, commit_tips, {c["hash"] for c in commits}),
        "commits": commits,
    }
    save_json(gj, data)
    out(f"{pid}: {len(commits)} commits ({len(fresh)} new), {len(tags)} tags, {len(branches)} branches")
    return data


# ---------------------------------------------------------------- build

def parse(d: str) -> dt.datetime:
    v = dt.datetime.fromisoformat(d.replace("Z", "+00:00"))
    return v if v.tzinfo else v.astimezone()


ITEM_ID_RE = re.compile(r"^T[0-9]{3,}$")
STATUSES = ("done", "in_progress", "committed", "provisional")
PRIORITIES = ("high", "medium", "low")


def _date_ok(v) -> bool:
    try:
        parse(v)
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def validation_errors(roadmap) -> list[str]:
    """Every problem of a roadmap, so an agent can fix them all in one pass."""
    if not isinstance(roadmap, dict):
        return ["roadmap must be a JSON object"]
    errs: list[str] = []
    if roadmap.get("schema") != SCHEMA_VERSION:
        errs.append(f"schema is {roadmap.get('schema')!r}, expected {SCHEMA_VERSION}")
    if roadmap.get("session_scope", "global") not in ("global", "author"):
        errs.append("session_scope must be global or author")
    for key in ("project", "phases", "deliverables"):
        if key not in roadmap:
            errs.append(f"missing {key!r}")
    project = roadmap.get("project")
    if isinstance(project, dict):
        url = project.get("repo_url")
        if url and not re.match(r"^https?://", str(url)):
            errs.append(f"project.repo_url must start with http:// or https:// (got {url!r})")
    phases_l = roadmap.get("phases") if isinstance(roadmap.get("phases"), list) else []
    items = roadmap.get("deliverables") if isinstance(roadmap.get("deliverables"), list) else []
    phase_ids = [p.get("id") if isinstance(p, dict) else None for p in phases_l]
    for i, pid in enumerate(phase_ids):
        if not pid:
            errs.append(f"phases[{i}]: missing 'id'")
    dup_p = sorted({x for x in phase_ids if x and phase_ids.count(x) > 1})
    if dup_p:
        errs.append(f"duplicate phase ids: {dup_p}")
    ids = [it.get("id") if isinstance(it, dict) else None for it in items]
    dup = sorted({x for x in ids if x and ids.count(x) > 1})
    if dup:
        errs.append(f"duplicate deliverable ids: {dup}")
    teams = {t.get("id") for t in roadmap.get("teams", []) if isinstance(t, dict)}
    for n, it in enumerate(items):
        if not isinstance(it, dict):
            errs.append(f"deliverables[{n}]: must be an object")
            continue
        where = it.get("id") or f"deliverables[{n}]"
        for k in ("id", "phase", "status", "title"):
            if not it.get(k):
                errs.append(f"{where}: missing {k!r}")
        if it.get("id") and not ITEM_ID_RE.match(str(it["id"])):
            errs.append(f"{where}: id must look like T001")
        if it.get("phase") and it["phase"] not in phase_ids:
            errs.append(f"{where}: unknown phase {it['phase']!r}")
        if it.get("team") and teams and it["team"] not in teams:
            errs.append(f"{where}: unknown team {it['team']!r}")
        if it.get("status") and it["status"] not in STATUSES:
            errs.append(f"{where}: status must be one of {sorted(STATUSES)}")
        if it.get("priority") and it["priority"] not in PRIORITIES:
            errs.append(f"{where}: priority must be one of {list(PRIORITIES)}")
        if "issue" in it and (type(it["issue"]) is not int or it["issue"] < 1):
            errs.append(f"{where}: issue must be a positive GitHub issue number")
        for dep in it.get("depends", []):
            if dep not in ids:
                errs.append(f"{where}: unknown dependency {dep!r}")
        m = it.get("match")
        if m:
            if m.get("subject"):
                try:
                    re.compile(m["subject"])
                except re.error as e:
                    errs.append(f"{where}: bad match.subject regex: {e}")
            for k in ("from", "to"):
                if m.get(k) and not _date_ok(m[k]):
                    errs.append(f"{where}: match.{k} is not an ISO date ({m[k]!r})")
        est = it.get("estimate")
        if est:
            ok = True
            for k in ("start", "end"):
                if not est.get(k) or not _date_ok(est[k]):
                    errs.append(f"{where}: estimate.{k} is not an ISO date ({est.get(k)!r})")
                    ok = False
            if ok and parse(est["start"]) > parse(est["end"]):
                errs.append(f"{where}: estimate.start is after estimate.end")
    graph = {it["id"]: [d for d in it.get("depends", []) if d in ids]
             for it in items if isinstance(it, dict) and it.get("id")}
    state: dict[str, int] = {}
    cycles: list[str] = []

    def visit(node: str, trail: list[str]) -> None:
        state[node] = 1
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                cycles.append(" -> ".join(trail[trail.index(nxt):] + [nxt]))
            elif nxt not in state:
                visit(nxt, trail + [nxt])
        state[node] = 2

    for node in graph:
        if node not in state:
            visit(node, [node])
    errs.extend(f"dependency cycle: {c}" for c in cycles)
    return errs


def validate(roadmap) -> None:
    errs = validation_errors(roadmap)
    if errs:
        raise WakeError(f"roadmap has {len(errs)} problem(s):\n  - " + "\n  - ".join(errs))


def resolve(roadmap: dict, gitdata: dict, out=print) -> dict:
    """Attach commits to deliverables and derive dates. Mutates roadmap; returns stats."""
    commits = gitdata.get("commits", [])
    when = {c["hash"]: parse(c["date"]) for c in commits}  # parse every date once

    owner: dict[str, str] = {}
    items = roadmap["deliverables"]
    for it in items:  # 1) explicit hashes win
        for h in it.get("commits", []):
            hits = [c for c in commits if c["hash"].startswith(str(h).lower())] if len(str(h)) >= 4 else []
            if not hits:
                out(f"  warning: {it['id']} lists unknown commit {h}")
            elif len(hits) > 1:
                out(f"  warning: {it['id']} lists ambiguous commit prefix {h} ({len(hits)} matches); use more characters")
            else:
                owner.setdefault(hits[0]["hash"], it["id"])
    for it in items:  # 2) match rules, in roadmap order
        m = it.get("match")
        if not m:
            continue
        rx = re.compile(m["subject"], re.I) if m.get("subject") else None
        lo = parse(m["from"]) if m.get("from") else None
        hi = parse(m["to"]) if m.get("to") else None
        for c in commits:
            if c["hash"] in owner:
                continue
            d = when[c["hash"]]
            if (lo and d < lo) or (hi and d > hi) or (rx and not rx.search(c["subject"])):
                continue
            owner[c["hash"]] = it["id"]

    if gitdata.get("merges") == "follow-parent":
        # Walk first parents independently of author-date order. Explicit hashes
        # and match rules already assigned above take precedence.
        first_parent = {c["hash"]: c["first_parent"] for c in commits if c.get("first_parent")}
        for h, parent in first_parent.items():
            if h in owner:
                continue
            while parent in first_parent and parent not in owner:
                parent = first_parent[parent]
            if parent in owner:
                owner[h] = owner[parent]

    # Reconstructed interval of each commit: from the previous commit when the gap is short
    # (same work session), otherwise a fixed lead-in. An approximation, not effort.
    gap_max = dt.timedelta(minutes=roadmap.get("session_gap_minutes", 90))
    lead = dt.timedelta(minutes=roadmap.get("lead_in_minutes", 20))
    by_author = roadmap.get("session_scope") == "author"
    span, last_commit = {}, {}
    for c in commits:
        d = when[c["hash"]]
        key = None
        if by_author:
            key = c.get("author_id") or ("name", c.get("author"))
        prev = last_commit.get(key)
        start = prev if prev is not None and dt.timedelta(0) <= d - prev <= gap_max else d - lead
        span[c["hash"]] = (start, d)
        last_commit[key] = d

    per_item: dict[str, list[dict]] = {}
    for c in commits:
        if c["hash"] in owner:
            per_item.setdefault(owner[c["hash"]], []).append(c)

    for it in items:
        cs = per_item.get(it["id"], [])
        it.pop("_version", None)
        if cs and it["status"] == "done" and "tag_reachability" in gitdata:
            reach = gitdata["tag_reachability"]
            common = int(reach.get(cs[0]["hash"], "0"), 16)
            for c in cs[1:]:
                common &= int(reach.get(c["hash"], "0"), 16)
            # Tags were indexed by date; the lowest common bit is the first release.
            it["_version"] = gitdata["tags"][(common & -common).bit_length() - 1]["name"] if common else None
        it["_commits"] = [{"hash": c["short"], "date": c["date"], "subject": c["subject"],
                           "author": c.get("author"), "start": span[c["hash"]][0].isoformat(),
                           "disciplines": c["disciplines"]} for c in cs]
        if cs:
            tot: dict[str, list[int]] = {}
            for c in cs:
                for k, (a, dl) in c["disciplines"].items():
                    t = tot.setdefault(k, [0, 0])
                    t[0] += a
                    t[1] += dl
            it["_lines"] = tot
            it["_dates"] = {"kind": "reconstructed",
                            "start": min(span[c["hash"]][0] for c in cs).isoformat(),
                            "end": max(when[c["hash"]] for c in cs).isoformat(),
                            "first_commit": cs[0]["date"], "last_commit": cs[-1]["date"]}
        elif it.get("estimate"):
            it["_dates"] = {"kind": "estimate", "start": it["estimate"]["start"], "end": it["estimate"]["end"]}
        else:
            it["_dates"] = {"kind": "unknown"}

    unclassified = [{"hash": c["short"], "date": c["date"], "subject": c["subject"]}
                    for c in commits if c["hash"] not in owner]
    return {"classified": len(owner), "total": len(commits), "unclassified": unclassified}


FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 144 144'%3E"
           "%3Crect x='4' y='4' width='136' height='136' rx='32' fill='%230b1723'/%3E"
           "%3Cpath d='M31 44h52M50 72h61M31 100h43' fill='none' stroke='%237cc6f2' stroke-width='12' stroke-linecap='round'/%3E"
           "%3Cpath d='M94 24v96' fill='none' stroke='%23ff6b38' stroke-width='5' stroke-linecap='round'/%3E%3C/svg%3E")
DESCRIPTION_MAX = 200
VIEWER_TITLE = "<title>wakechart</title>\n"  # first line of the viewer, kept in the fragment


def standalone_head(project: dict, lang: str) -> str:
    """Head of the standalone page. Every value from the roadmap is escaped."""
    name = str(project.get("name") or "wakechart")
    title = html.escape(f"{name} · roadmap")
    desc = " ".join(str(project.get("summary") or project.get("subtitle") or "").split())
    if len(desc) > DESCRIPTION_MAX:
        desc = desc[:DESCRIPTION_MAX - 1].rstrip() + "…"
    desc = html.escape(desc)
    tags = [f"<title>{title}</title>", f'<meta property="og:title" content="{title}">',
            '<meta property="og:type" content="website">', '<meta name="twitter:card" content="summary">']
    if desc:
        tags += [f'<meta name="description" content="{desc}">', f'<meta property="og:description" content="{desc}">']
    tags.append(f'<link rel="icon" href="{FAVICON}">')
    return (f'<!doctype html>\n<html lang="{html.escape(lang)}">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + "\n".join(tags) +
            '\n<style>body{margin:0}[hidden]{display:none!important}</style>\n</head>\n<body>\n')


def build(ws: Workspace, pid: str, out_dir: Path | None = None, index: bool = False, out=print) -> dict:
    _, gj, rj = ws.files(pid)
    if not rj.exists():
        raise WakeError(f"{rj} does not exist")
    roadmap = load_json(rj)
    validate(roadmap)
    gitdata = load_json(gj) if gj.exists() else {}
    imported = import_github(roadmap, gitdata.get("github"))
    stats = resolve(roadmap, gitdata, out)
    if imported:
        out(f"  {imported} GitHub issues imported from {gitdata['github']['repo']}")
    bundle = {
        "wakechart": __version__,
        "roadmap": roadmap,
        "git": {k: gitdata.get(k) for k in ("extracted_at", "head", "dirty_files", "branches", "tags", "refs")},
        "stats": stats,
        "suggestions": gitdata.get("suggestions", []),
        "built_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    payload = json.dumps(bundle, ensure_ascii=False).replace("<", "\\u003c")
    page = asset("viewer", "template.html").replace("/*__WAKECHART_DATA__*/null", payload)
    dest = (out_dir or ws.root / "dist").resolve()
    dest.mkdir(parents=True, exist_ok=True)
    lang = roadmap["project"].get("lang", "en")
    name = "index" if index else pid
    body = page.replace(VIEWER_TITLE, "", 1)  # the standalone head already has the title
    write_text(dest / f"{name}.html", standalone_head(roadmap["project"], lang) + body + "\n</body>\n</html>\n")
    write_text(dest / f"{pid}.fragment.html", page)
    save_json(dest / f"{pid}.bundle.json", bundle)
    out(f"{pid}: {stats['classified']}/{stats['total']} commits classified -> {dest / (name + '.html')}")
    if stats["unclassified"]:
        out(f"  {len(stats['unclassified'])} unclassified commits:")
        for u in stats["unclassified"][:20]:
            out(f"  ? {u['hash']} {u['date'][:16]} {u['subject'][:90]}")
        if len(stats["unclassified"]) > 20:
            out(f"  ... and {len(stats['unclassified']) - 20} more (see the Notes view)")
    return bundle


def project_status(ws: Workspace, pid: str) -> dict:
    """Read-only health report of a project: progress, extraction freshness, unclassified commits
    and unfinished deliverables whose estimate has already ended."""
    pj, gj, rj = ws.files(pid)
    if not rj.exists():
        raise WakeError(f"{rj} does not exist")
    roadmap = load_json(rj)
    validate(roadmap)
    gitdata = load_json(gj) if gj.exists() else None
    extraction, unclassified = "missing", None
    if gitdata is not None:
        extraction = "unknown"
        try:
            head = git(ws.repo_path(load_json(pj)), "rev-parse", "--short", "HEAD").strip()
            extraction = "current" if head == gitdata.get("head") else "outdated"
        except (WakeError, KeyError, OSError):
            pass
        probe = copy.deepcopy(roadmap)
        import_github(probe, gitdata.get("github"))
        unclassified = len(resolve(probe, gitdata, lambda _: None)["unclassified"])
        roadmap = probe
    now_text = roadmap["project"].get("now")
    now = parse(now_text) if now_text else dt.datetime.now().astimezone()
    items = roadmap["deliverables"]
    overdue = [it["id"] for it in items
               if it["status"] != "done" and it.get("estimate") and parse(it["estimate"]["end"]) < now]
    done = sum(1 for it in items if it["status"] == "done")
    return {"done": done, "total": len(items), "extraction": extraction,
            "unclassified": unclassified, "overdue": overdue}


def status_needs_attention(info: dict) -> bool:
    return info["extraction"] != "current" or bool(info["unclassified"]) or bool(info["overdue"])


def print_status(pid: str, info: dict) -> None:
    pct = round(info["done"] / info["total"] * 100) if info["total"] else 0
    print(f"{pid}: {info['done']}/{info['total']} deliverables done ({pct}%)")
    extraction = {"current": "up to date", "outdated": "outdated, run: wakechart all",
                  "missing": "missing, run: wakechart all", "unknown": "could not compare with the repository"}
    print(f"  extraction: {extraction[info['extraction']]}")
    if info["unclassified"] is not None:
        print(f"  unclassified commits: {info['unclassified']}")
    print("  overdue estimates: " + (", ".join(info["overdue"]) or "none"))


def write_workspace_index(dest: Path, pages: list[tuple[str, dict]]) -> None:
    lang = "es" if pages[0][1].get("lang") == "es" else "en"
    title = "Proyectos de wakechart" if lang == "es" else "wakechart projects"
    links = []
    for href, project in pages:
        name = project.get("name") or Path(href).stem
        links.append(f'<li><a href="{html.escape(href)}">{html.escape(str(name))}</a></li>')
    entries = "\n".join(links)
    write_text(dest / "index.html", f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ color-scheme: light dark; font: 1rem system-ui, sans-serif; }}
  main {{ max-width: 42rem; margin: 3rem auto; padding: 0 1.25rem; }}
  ul {{ padding-inline-start: 1.25rem; }}
  li {{ margin-block: .75rem; overflow-wrap: anywhere; }}
</style>
</head>
<body>
<main>
<h1>{title}</h1>
<ul>
{entries}
</ul>
</main>
</body>
</html>
""")


# ---------------------------------------------------------------- scaffolding

def new(ws: Workspace, pid: str, repo: str, name: str | None = None, lang: str = "en", out=print) -> None:
    pj, _, rj = ws.files(pid)
    if pj.exists():
        raise WakeError(f"{pj} already exists")
    repo_p = Path(repo)
    abs_repo = repo_p if repo_p.is_absolute() else (Path.cwd() / repo_p).resolve()
    git(abs_repo, "rev-parse", "--git-dir")  # fails early if it is not a repository
    try:  # store the path relative to the workspace when possible (portable, no personal paths)
        stored = Path(abs_repo).relative_to(ws.root).as_posix() or "."
    except ValueError:
        import os
        try:
            stored = Path(os.path.relpath(abs_repo, ws.root)).as_posix()
        except ValueError:  # different drive on Windows
            stored = str(abs_repo)
    cfg = json.loads(asset("templates", "project.json"))
    cfg["id"], cfg["repo"] = pid, stored
    save_json(pj, cfg)
    if not rj.exists():
        r = json.loads(asset("templates", "roadmap.json"))
        r["project"].update({"id": pid, "name": name or pid, "lang": lang})
        save_json(rj, r)
    out(f"created {pj.parent}")
    out(f"next: wakechart -w {ws.root} all {pid}")


def init(repo: Path, lang: str, out=print) -> None:
    """Set up a .wakechart workspace inside the current repository (for CI / GitHub Pages)."""
    top = Path(git(repo, "rev-parse", "--show-toplevel").strip())
    ws = Workspace(top / ".wakechart")
    pid = re.sub(r"[^a-z0-9-]+", "-", top.name.lower()).strip("-") or "project"
    new(ws, pid, str(top), name=top.name, lang=lang, out=out)
    gi = ws.root / ".gitignore"
    if not gi.exists():
        gi.write_text("dist/\nprojects/*/git.json\n", encoding="utf-8")
    out(f"commit .wakechart/projects/{pid}/roadmap.json; git.json and dist/ are rebuilt")


def prompt(kind: str) -> str:
    return asset("prompts", "AGENT.md") if kind == "agent" else asset("prompts", "NEW_PROJECT.md")


# ---------------------------------------------------------------- cli

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wakechart", description=__doc__.splitlines()[0])
    ap.add_argument("--version", action="version", version=f"wakechart {__version__}")
    ap.add_argument("-w", "--workspace", default=".", help="folder with projects/ and dist/ (default: current)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("new", help="create projects/<id> for a repository")
    s.add_argument("id"); s.add_argument("repo")
    s.add_argument("--name"); s.add_argument("--lang", default="en", choices=["en", "es"])
    s = sub.add_parser("init", help="create a .wakechart workspace inside the current repository")
    s.add_argument("--lang", default="en", choices=["en", "es"])
    for c in ("extract", "build", "all"):
        s = sub.add_parser(c, help={"extract": "read git history (read-only) into git.json",
                                     "build": "roadmap.json + git.json -> dist/<id>.html",
                                     "all": "extract + build"}[c])
        s.add_argument("id", nargs="?", help="project id (default: every project in the workspace)")
        if c != "extract":
            s.add_argument("--out", type=Path, help="output folder (default: <workspace>/dist)")
            s.add_argument("--index", action="store_true", help="write index.html for a project or the workspace")
            s.add_argument("--strict", action="store_true", help="fail if any commit is unclassified")
            s.add_argument("--json", action="store_true", help="print classification stats as JSON to stdout")
    s = sub.add_parser("status", help="report progress, stale extraction, unclassified commits and overdue estimates")
    s.add_argument("id", nargs="?", help="project id (default: every project in the workspace)")
    s.add_argument("--strict", action="store_true", help="exit 1 if anything needs attention")
    s.add_argument("--json", action="store_true", help="print the report as JSON")
    sub.add_parser("list", help="list projects in the workspace")
    s = sub.add_parser("prompt", help="print the instructions for an AI agent")
    s.add_argument("kind", nargs="?", default="agent", choices=["agent", "new"])

    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # commit subjects may hold any character
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ws = Workspace(Path(a.workspace))
    try:
        if a.cmd == "new":
            new(ws, a.id, a.repo, a.name, a.lang)
        elif a.cmd == "init":
            init(Path.cwd(), a.lang)
        elif a.cmd == "list":
            for p in ws.projects():
                print(p)
        elif a.cmd == "prompt":
            sys.stdout.write(prompt(a.kind))
        elif a.cmd == "status":
            ids = [a.id] if a.id else ws.projects()
            if not ids:
                raise WakeError(f"no projects in {ws.root / 'projects'}")
            report = {pid: project_status(ws, pid) for pid in ids}
            if a.json:
                print(json.dumps({"projects": report}))
            else:
                for pid, info in report.items():
                    print_status(pid, info)
            if a.strict and any(status_needs_attention(i) for i in report.values()):
                raise WakeError("something needs attention (--strict)")
        else:
            ids = [a.id] if a.id else ws.projects()
            if not ids:
                raise WakeError(f"no projects in {ws.root / 'projects'}")
            if a.cmd == "extract":
                for pid in ids:
                    extract(ws, pid)
            else:
                out = (lambda line: print(line, file=sys.stderr)) if a.json else print
                dest = (a.out or ws.root / "dist").resolve()
                multi_index = a.index and len(ids) > 1
                pages, stats = [], {}
                for pid in ids:
                    if a.cmd == "all":
                        extract(ws, pid, out=out)
                    # Reserve workspace index.html even if a project is named "index".
                    page = Path("index/index.html") if multi_index and pid == "index" else Path(f"{pid}.html")
                    b = build(ws, pid, dest / page.parent, a.index and not multi_index, out=out)
                    pages.append((page.as_posix(), b["roadmap"]["project"]))
                    stats[pid] = b["stats"]
                if multi_index:
                    write_workspace_index(dest, pages)
                    out(f"workspace index -> {dest / 'index.html'}")
                if a.json:
                    print(json.dumps({"projects": stats}))
                if a.strict and any(s["unclassified"] for s in stats.values()):
                    raise WakeError("unclassified commits (--strict)")
    except WakeError as e:
        print(f"wakechart: error: {e}", file=sys.stderr)
        return 1
    return 0
