#!/usr/bin/env python3
"""Build the profile dashboard.

Fetches public data from the GitHub REST and GraphQL APIs, renders every panel
to assets/generated/, writes stats.json (the source of every number shown),
and regenerates README.md from scripts/readme_template.md.

Each section is independent: if its data cannot be fetched, the last good SVG
is kept and a clear error is logged. A placeholder (showing N/A) is written
only when no previous file exists. Exit code is 1 if any section failed, so
the workflow run shows a warning, but successful sections are still committed.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import shutil
import sys
from pathlib import Path

import panels
from github_api import GitHub, GitHubError
from svgkit import fmt_int, write_svg

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
OUT = REPO / "assets" / "generated"
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("build")
logging.getLogger("fontTools").setLevel(logging.WARNING)

CAL_QUERY = """
query($login:String!){ user(login:$login){ createdAt
  contributionsCollection{ contributionCalendar{ totalContributions
    weeks{ contributionDays{ date contributionCount contributionLevel } } } } } }"""
YEAR_QUERY = """
query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
  contributionsCollection(from:$from,to:$to){ contributionCalendar{ totalContributions } } } }"""


def streaks(weeks: list) -> tuple[int, int]:
    days = [d for w in weeks for d in w["contributionDays"]]
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        longest = max(longest, run)
    cur, i = 0, len(days) - 1
    if i >= 0 and days[i]["contributionCount"] == 0:  # today may not have started yet
        i -= 1
    while i >= 0 and days[i]["contributionCount"] > 0:
        cur += 1
        i -= 1
    return cur, longest


class Builder:
    def __init__(self):
        self.cfg = json.loads((SCRIPTS / "config.json").read_text(encoding="utf-8"))
        self.icons = json.loads((SCRIPTS / "data" / "tech_icons.json").read_text(encoding="utf-8"))
        self.gh = GitHub()
        self.gh.offline = "--offline" in sys.argv
        self.user = self.cfg["username"]
        self.failed: list[str] = []
        self.stats: dict = {"user": self.user, "sources": {}}
        self.alts: dict[str, str] = {}

    # ------------------------------------------------------------ output
    def emit(self, name: str, svg_fn, required_ok: bool = True):
        """Render desktop + mobile. If the section's data failed, keep old files."""
        for suffix, mobile in (("", False), ("-mobile", True)):
            path = OUT / f"{name}{suffix}.svg"
            if not required_ok and path.exists():
                log.error("%s: data unavailable, keeping last good %s", name, path.name)
                continue
            try:
                write_svg(path, svg_fn(mobile))
            except Exception as e:  # rendering bug: keep old file
                log.exception("%s: render failed (%s); keeping previous file", name, e)
                self.failed.append(name)

    def section(self, name: str, fn):
        try:
            return fn()
        except (GitHubError, KeyError, TypeError, ValueError) as e:
            log.error("%s: %s", name, e)
            self.failed.append(name)
            return None

    # ------------------------------------------------------------- data
    def fetch_repos(self):
        repos = self.gh.paginate(f"/users/{self.user}/repos", type="owner", sort="pushed")
        self.stats["sources"]["repos"] = f"GET /users/{self.user}/repos?type=owner (paginated)"
        return repos

    def fetch_languages(self, own):
        totals, partial = {}, []
        for r in own:
            data = self.gh.get(f"/repos/{r['full_name']}/languages")
            if data is None:
                partial.append(r["name"])
                continue
            for lang, b in data.items():
                totals[lang] = totals.get(lang, 0) + b
        self.stats["sources"]["languages"] = "sum of GET /repos/{owner}/{repo}/languages bytes"
        return sorted(totals.items(), key=lambda kv: -kv[1]), partial

    def fetch_calendar(self):
        data = self.gh.graphql(CAL_QUERY, login=self.user)["user"]
        cal = data["contributionsCollection"]["contributionCalendar"]
        cur, lng = streaks(cal["weeks"])
        all_time, partial = 0, False
        start = int(data["createdAt"][:4])
        for y in range(start, dt.date.today().year + 1):
            try:
                d = self.gh.graphql(YEAR_QUERY, login=self.user,
                                    **{"from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"})
                all_time += d["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
            except GitHubError as e:
                log.error("all-time contributions, year %s: %s", y, e)
                partial = True
        self.stats["sources"]["contributions"] = "GraphQL user.contributionsCollection.contributionCalendar"
        return cal, {"total": cal["totalContributions"], "current_streak": cur, "longest_streak": lng,
                     "all_time": all_time, "all_time_partial": partial}

    # ------------------------------------------------------------- run
    def run(self):
        OUT.mkdir(parents=True, exist_ok=True)
        cfg = self.cfg
        repos = self.section("repos", self.fetch_repos)
        by_name = {r["name"].lower(): r for r in repos or []}
        own = [r for r in repos or [] if not r["fork"]
               and r["name"].lower() != cfg["profile_repo"].lower()]
        if repos is not None:
            self.stats["repos_counted"] = sorted(r["name"] for r in own)

        # hero carries live readouts from the repo list
        hs = {}
        if repos is not None:
            pushes = [r["pushed_at"][:10] for r in own if r.get("pushed_at")]
            hs = {"public_repos": sum(1 for r in repos if not r.get("private")),
                  "last_push": max(pushes) if pushes else None}
        self.emit("hero", lambda m: panels.hero(cfg, hs, m), required_ok=repos is not None)
        self.emit("capabilities", lambda m: panels.capabilities(cfg, m))
        self.emit("stack", lambda m: panels.stack(cfg, self.icons, m))

        # projects
        metas = {}
        for idx, p in enumerate(cfg["projects"], 1):
            r = by_name.get(p["repo"].lower())
            meta = {"full_name": f"{self.user}/{p['repo']}",
                    "stars": r["stargazers_count"] if r else None,
                    "language": r["language"] if r else None,
                    "pushed": r["pushed_at"][:10] if r and r.get("pushed_at") else None}
            metas[p["key"]] = (meta, r)
            self.emit(f"project-{p['key']}", lambda m, p=p, meta=meta, idx=idx: panels.project_card(p, meta, idx, m),
                      required_ok=repos is not None)

        # more builds: only repos that exist, are public and not forks
        more = []
        for name in cfg.get("more_builds_candidates", []):
            r = by_name.get(name.lower())
            if r and not r["fork"]:
                more.append({"name": r["name"], "full_name": r["full_name"], "description": r["description"],
                             "language": r["language"], "url": r["html_url"]})
                write_svg(OUT / f"build-{r['name'].lower()}.svg", panels.small_build_card(more[-1]))
            elif repos is not None:
                log.warning("more builds: %s not found as a public non-fork repo; skipped", name)
        self.stats["more_builds"] = [m["name"] for m in more]

        # contributions
        res = self.section("contributions", self.fetch_calendar) if self.gh.authed else None
        if not self.gh.authed and "contributions" not in self.failed:
            log.error("contributions: no token, GraphQL skipped")
            self.failed.append("contributions")
        cal, cstats = res if res else (None, {})
        self.stats["contributions"] = cstats or None
        self.emit("contributions", lambda m: panels.contributions(cal, cstats, m), required_ok=bool(res))

        # languages
        langs, partial = (None, [])
        if repos is not None:
            out = self.section("languages", lambda: self.fetch_languages(own))
            if out:
                langs, partial = out
        note = (f"{len(own)} public non-fork repos, archived included, profile repo excluded. "
                "Percentages computed from summed bytes (Languages API).")
        if partial:
            note += f" Partial: {len(partial)} repo(s) returned no data."
        self.stats["languages"] = {"bytes": dict(langs) if langs else None, "partial_repos": partial}
        self.emit("languages", lambda m: panels.languages(langs, note, m), required_ok=bool(langs))

        # activity
        user = self.section("user", lambda: self.gh.get(f"/users/{self.user}")) if repos is not None else None
        a = {
            "public_repos": user.get("public_repos") if user else None,
            "stars": sum(r["stargazers_count"] for r in own) if repos is not None else None,
            "forks": sum(r["forks_count"] for r in own) if repos is not None else None,
            "commits": self.gh.search_total("commits", f"author:{self.user}"),
            "prs": self.gh.search_total("issues", f"author:{self.user} type:pr"),
            "issues": self.gh.search_total("issues", f"author:{self.user} type:issue"),
            "contrib_all": cstats.get("all_time"),
            "contrib_all_partial": cstats.get("all_time_partial"),
            "contrib_year": cstats.get("total"),
        }
        rows = []
        for p in cfg["projects"]:
            meta, r = metas[p["key"]]
            commits = None
            if r:
                commits = self.gh.count(f"/repos/{r['full_name']}/commits", author=self.user,
                                        sha=r["default_branch"])
            rows.append({"name": p["name"], "commits": commits, "stars": meta["stars"],
                         "pushed": r["pushed_at"][:10] if r and r.get("pushed_at") else None})
        self.stats["activity"] = {"totals": a, "projects": rows}
        self.stats["sources"]["activity"] = (
            "GET /users/{u}; /search/commits q=author; /search/issues q=author type:pr|issue; "
            "GET /repos/{r}/commits?author=&sha=<default branch> (Link header count)")
        have_any = any(v is not None for k, v in a.items() if k != "contrib_all_partial")
        self.emit("activity", lambda m: panels.activity(a, rows, m), required_ok=have_any)

        (OUT / "stats.json").write_text(json.dumps(self.stats, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self.write_readme(a, cstats, langs, rows, more)
        if self.failed:
            log.error("sections with errors: %s", ", ".join(sorted(set(self.failed))))
            return 1
        log.info("all sections built")
        return 0

    # ------------------------------------------------------------ readme
    def write_readme(self, a, cstats, langs, rows, more):
        readme = REPO / "README.md"
        backup = REPO / "README.backup.md"
        if readme.exists() and not backup.exists() and "mission-control:generated" not in readme.read_text(encoding="utf-8"):
            shutil.copy2(readme, backup)
            log.info("backed up original README to %s", backup.name)

        def pic(name, alt, width="100%"):
            return (f'<picture><source media="(max-width: 600px)" srcset="assets/generated/{name}-mobile.svg">'
                    f'<img src="assets/generated/{name}.svg" width="{width}" alt="{alt}"></picture>')

        total = sum(b for _, b in langs) if langs else 0
        lang_alt = ("Languages by bytes: " + ", ".join(f"{n} {b / total * 100:.1f}%" for n, b in langs[:6])
                    if total else "Languages by bytes")
        contrib_alt = (f"Contributions in the last 12 months: {fmt_int(cstats.get('total'))}; current streak "
                       f"{fmt_int(cstats.get('current_streak'))} days; longest {fmt_int(cstats.get('longest_streak'))} days")
        act_alt = (f"Activity: {fmt_int(a['public_repos'])} public repos, {fmt_int(a['stars'])} stars received, "
                   f"{fmt_int(a['forks'])} forks, {fmt_int(a['commits'])} public commits, {fmt_int(a['prs'])} pull requests, "
                   f"{fmt_int(a['issues'])} issues")
        cards = []
        for p in self.cfg["projects"]:
            repo_url = f"https://github.com/{self.user}/{p['repo']}"
            links = f'<a href="{repo_url}">Repository</a>'
            if p.get("live"):
                links += f' · <a href="{p["live"]}">Live</a>'
            cards.append(f'<a href="{repo_url}">{pic("project-" + p["key"], p["name"] + ": " + p["description"])}</a>\n'
                         f'<p align="right"><sub>{links}</sub></p>')
        more_html = ""
        if more:
            imgs = "\n".join(f'<a href="{m["url"]}"><img src="assets/generated/build-{m["name"].lower()}.svg" '
                             f'width="32%" alt="{m["name"]}: {(m["description"] or "no description").replace(chr(34), "")}"></a>'
                             for m in more)
            more_html = f"\n<h3>More builds</h3>\n\n{imgs}\n"
        tpl = (SCRIPTS / "readme_template.md").read_text(encoding="utf-8")
        out = (tpl.replace("{{HERO}}", pic("hero", "I turn ideas into shipped software."))
               .replace("{{CAPABILITIES}}", pic("capabilities", "Capabilities: plan, orchestrate multiple AI agents, "
                        "build with vibe coding, design premium UI/UX, ship with testing and deployment"))
               .replace("{{STACK}}", pic("stack", "Tech stack: " + "; ".join(
                   f"{g['group']}: {', '.join(g['items'])}" for g in self.cfg["stack"])))
               .replace("{{PROJECTS}}", "\n\n".join(cards))
               .replace("{{MORE_BUILDS}}", more_html)
               .replace("{{CONTRIBUTIONS}}", pic("contributions", contrib_alt))
               .replace("{{LANGUAGES}}", pic("languages", lang_alt))
               .replace("{{ACTIVITY}}", pic("activity", act_alt)))
        readme.write_text(out, encoding="utf-8")
        log.info("README.md regenerated")


if __name__ == "__main__":
    sys.exit(Builder().run())
