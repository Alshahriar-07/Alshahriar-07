#!/usr/bin/env python3
"""Build the profile dashboard.

Fetches public data from the GitHub REST and GraphQL APIs, renders every slice
to assets/generated/, writes stats.json (the source of every number shown), and
regenerates README.md from scripts/readme_template.md.

Rules:
* A slice whose data could not be fetched keeps its last good SVG and is
  reported as a failure. A placeholder is never written.
* README.md and stats.json are written only after a completely clean run, so
  "N/A" can never reach the published card.
* Exit code 0 = everything built, 1 = a slice failed but its previous file was
  kept (the workflow shows the warning), 2 = a slice has no file at all.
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
from svgkit import fmt_int, wrap, write_svg

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
OUT = REPO / "assets" / "generated"
PREVIEW = REPO / ".preview"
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


def card_height(p: dict, mobile: bool) -> int:
    pad = 14 if mobile else 20
    width = (panels.CARD_MW if mobile else panels.CARD_W) - 2 * pad
    n = min(3, max(1, len(wrap(p["description"], 10.5 if mobile else 12.5, width))))
    return (74 if mobile else 92) + (14 if mobile else 17) * (n - 1) + (34 if mobile else 38)


class Builder:
    def __init__(self):
        self.cfg = json.loads((SCRIPTS / "config.json").read_text(encoding="utf-8"))
        self.icons = json.loads((SCRIPTS / "data" / "tech_icons.json").read_text(encoding="utf-8"))
        self.gh = GitHub()
        self.offline = "--offline" in sys.argv
        self.gh.offline = self.offline
        self.out = PREVIEW if self.offline else OUT
        self.user = self.cfg["username"]
        self.failed: list[str] = []
        self.missing: list[str] = []
        self.expected: list[str] = []
        self.stats: dict = {"user": self.user, "sources": {}}
        self.num = 2  # hero carries no header, so sections start at 02

    # ------------------------------------------------------------ output
    def index(self) -> str:
        n = f"0{self.num}"
        self.num += 1
        return n

    def emit(self, name: str, svg_fn, ok: bool = True):
        """Render desktop + mobile. `ok=False` keeps the last good files and
        never writes a placeholder."""
        self.expected.append(name)
        if not ok:
            for suffix in ("", "-mobile"):
                path = self.out / f"{name}{suffix}.svg"
                if path.exists():
                    log.error("%s: data unavailable, keeping last good %s", name, path.name)
                else:
                    log.error("%s: data unavailable and there is no previous file", name)
                    self.missing.append(path.name)
            self.failed.append(name)
            return
        for suffix, mobile in (("", False), ("-mobile", True)):
            path = self.out / f"{name}{suffix}.svg"
            try:
                svg = svg_fn(mobile)
            except FileNotFoundError as e:
                log.error("%s: required asset missing (%s)", name, e.filename)
                self.failed.append(name)
                self.missing.append(path.name)
                continue
            except Exception as e:  # rendering bug: keep the old file
                log.exception("%s: render failed (%s)", name, e)
                self.failed.append(name)
                self.missing.append(path.name)
                continue
            if not write_svg(path, svg):
                self.failed.append(name)
                self.missing.append(path.name)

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
            try:
                data = self.gh.get(f"/repos/{r['full_name']}/languages")
            except GitHubError as e:
                log.warning("languages: %s failed (%s); counted as partial", r["name"], e)
                partial.append(r["name"])
                continue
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
        cfg = self.cfg
        if len(cfg["projects"]) > 5:
            log.error("the hero constellation has 5 slots but config.json lists %d projects; "
                      "add slots in scripts/panels.py or remove projects", len(cfg["projects"]))
            return 2
        for p in cfg["projects"]:
            icon = SCRIPTS / p["icon"]
            if not icon.exists():
                log.error("project %s: icon %s is missing. Add the icon from %s "
                          "(the build will not invent one or drop the project).",
                          p["name"], p["icon"], p.get("icon_source", "the project repo"))
                return 2
        self.out.mkdir(parents=True, exist_ok=True)

        repos = self.section("repos", self.fetch_repos)
        by_name = {r["name"].lower(): r for r in repos or []}
        own = [r for r in repos or [] if not r["fork"]
               and r["name"].lower() != cfg["profile_repo"].lower()]
        if repos is not None:
            self.stats["repos_counted"] = sorted(r["name"] for r in own)

        hs = {}
        if repos is not None:
            pushes = [r["pushed_at"][:10] for r in own if r.get("pushed_at")]
            hs = {"public_repos": sum(1 for r in repos if not r.get("private")),
                  "last_push": max(pushes) if pushes else None}
        self.emit("hero", lambda m: panels.hero(cfg, hs, m), repos is not None)
        self.emit("capabilities", lambda m: panels.capabilities(cfg, self.index(), m))
        self.emit("stack", lambda m: panels.stack(cfg, self.icons, self.index(), m))

        # projects: two per row, every card in a row shares one height so the
        # card edges stay straight, and the row is completed with a filler.
        self.emit("projects-band", lambda m: panels.band(self.index(), "Projects",
                                                        f"{len(cfg['projects'])} shipped", m))
        metas = {}
        for p in cfg["projects"]:
            r = by_name.get(p["repo"].lower())
            metas[p["key"]] = {"full_name": f"{self.user}/{p['repo']}",
                               "stars": r["stargazers_count"] if r else None,
                               "language": r["language"] if r else None,
                               "pushed": r["pushed_at"][:10] if r and r.get("pushed_at") else None}
        projs = cfg["projects"]
        filler_text = f"More builds and every repository on github.com/{self.user}"
        slots, col = [], 0
        for p in projs:
            slots.append(p)
            col += 1
            if col == 2:
                col = 0
        if col:  # last row has one card: fill the empty slot
            slots.append(None)
        for pair_start in range(0, len(slots), 2):
            pair = slots[pair_start:pair_start + 2]
            h = {m: max(card_height(x, m) for x in pair if x is not None) for m in (False, True)}
            for c, p in enumerate(pair):
                if p is None:
                    self.emit("project-filler",
                              lambda m, hh=h, c=c: panels.project_filler(filler_text, m, c, hh[m]),
                              repos is not None)
                else:
                    self.emit(f"project-{p['key']}",
                              lambda m, p=p, c=c, hh=h: panels.project_card(p, metas[p["key"]], m, c, hh[m]),
                              repos is not None)

        # more builds: only repos that exist, are public and not forks
        more = []
        for name in cfg.get("more_builds_candidates", []):
            r = by_name.get(name.lower())
            if r and not r["fork"]:
                more.append({"name": r["name"], "full_name": r["full_name"], "description": r["description"],
                             "language": r["language"], "url": r["html_url"]})
            elif repos is not None:
                log.warning("more builds: %s not found as a public non-fork repo; skipped", name)
        self.stats["more_builds"] = [m["name"] for m in more]
        if more:
            self.emit("builds-band", lambda m: panels.band(self.index(), "More builds", "", m),
                      repos is not None)
            for b in more:
                self.emit(f"build-{b['name'].lower()}",
                          lambda m, b=b: panels.build_row(b, m), repos is not None)

        # contributions
        res = self.section("contributions", self.fetch_calendar) if self.gh.authed else None
        if not self.gh.authed and "contributions" not in self.failed:
            log.error("contributions: no token, GraphQL skipped (set GH_TOKEN or GITHUB_TOKEN)")
            self.failed.append("contributions")
        cal, cstats = res if res else (None, {})
        self.stats["contributions"] = cstats or None
        self.emit("contributions", lambda m: panels.contributions(cal, cstats, self.index(), m), bool(res))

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
        self.emit("languages", lambda m: panels.languages(langs, note, self.index(), m), bool(langs))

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
            meta = metas[p["key"]]
            r = by_name.get(p["repo"].lower())
            commits = None
            if r:
                commits = self.gh.count(f"/repos/{r['full_name']}/commits", author=self.user,
                                        sha=r["default_branch"])
            rows.append({"name": p["name"], "commits": commits, "stars": meta["stars"],
                         "pushed": meta["pushed"]})
        self.stats["activity"] = {"totals": a, "projects": rows}
        self.stats["sources"]["activity"] = (
            "GET /users/{u}; /search/commits q=author; /search/issues q=author type:pr|issue; "
            "GET /repos/{r}/commits?author=&sha=<default branch> (Link header count)")
        for k, v in a.items():  # never publish a half-empty panel
            if k != "contrib_all_partial" and v is None:
                log.error("activity: %s missing; the panel will not be rewritten", k)
                self.failed.append("activity")
        ok_activity = not any(k != "contrib_all_partial" and v is None for k, v in a.items())
        self.emit("activity", lambda m: panels.activity(a, rows, self.index(), m), ok_activity)

        self.report(a, langs, rows, cstats)
        if self.failed or self.missing:
            log.error("build incomplete. failed: %s; missing files: %s",
                      ", ".join(sorted(set(self.failed))) or "none",
                      ", ".join(sorted(set(self.missing))) or "none")
            return 2 if self.missing else 1

        if self.offline:
            log.info("offline preview written to %s (data panels and README untouched)", self.out)
            return 0

        (OUT / "stats.json").write_text(json.dumps(self.stats, indent=2, sort_keys=True) + "\n",
                                        encoding="utf-8")
        self.write_readme(a, cstats, langs, more)
        log.info("all sections built")
        return 0

    # ------------------------------------------------------------ report
    def report(self, a, langs, rows, cstats):
        if cstats:
            log.info("contributions: 12 months=%s current streak=%s longest=%s all time=%s%s",
                     fmt_int(cstats.get("total")), fmt_int(cstats.get("current_streak")),
                     fmt_int(cstats.get("longest_streak")), fmt_int(cstats.get("all_time")),
                     " (partial)" if cstats.get("all_time_partial") else "")
        if langs:
            total = sum(b for _, b in langs)
            top = ", ".join(f"{n} {b / total * 100:.1f}%" for n, b in langs[:5])
            log.info("languages: %d total, %s", len(langs), top)
        log.info("activity: repos=%s stars=%s forks=%s commits=%s prs=%s issues=%s",
                 a.get("public_repos"), a["stars"], a["forks"], a["commits"], a["prs"], a["issues"])
        for r in rows:
            log.info("project %s: commits=%s stars=%s last push=%s",
                     r["name"], fmt_int(r["commits"]), fmt_int(r["stars"]), r["pushed"])

    # ------------------------------------------------------------ readme
    def pic(self, name: str, alt: str, width: str = "100%") -> str:
        # align="left" floats the image: inline images sit on the text baseline
        # and leave a full line-height seam (24px) between slices, floats do not.
        return (f'<picture><source media="(max-width:600px)" '
                f'srcset="assets/generated/{name}-mobile.svg">'
                f'<img src="assets/generated/{name}.svg" width="{width}" align="left" alt="{alt}">'
                f'</picture>')

    def write_readme(self, a, cstats, langs, more):
        if self.offline:
            return
        readme = REPO / "README.md"
        backup = REPO / "README.backup.md"
        if readme.exists() and not backup.exists() and \
                "mission-control:generated" not in readme.read_text(encoding="utf-8"):
            shutil.copy2(readme, backup)
            log.info("backed up original README to %s", backup.name)

        total = sum(b for _, b in langs) if langs else 0
        lang_alt = ("Languages by bytes: " + ", ".join(f"{n} {b / total * 100:.1f}%" for n, b in langs[:6])
                    if total else "Languages by bytes")
        contrib_alt = (f"Contributions in the last 12 months: {fmt_int(cstats.get('total'))}; current streak "
                       f"{fmt_int(cstats.get('current_streak'))} days; longest {fmt_int(cstats.get('longest_streak'))} days")
        act_alt = (f"Activity: {fmt_int(a['public_repos'])} public repos, {fmt_int(a['stars'])} stars received, "
                   f"{fmt_int(a['forks'])} forks, {fmt_int(a['commits'])} public commits, {fmt_int(a['prs'])} pull "
                   f"requests, {fmt_int(a['issues'])} issues")

        # every tag is adjacent: no whitespace, so the slices read as one card
        card = [self.pic("hero", "I turn ideas into shipped software. AI-assisted engineering, "
                                 "multi-agent workflows, premium UI/UX."),
                self.pic("capabilities", "Capabilities: plan, orchestrate multiple AI agents, build with vibe "
                                         "coding, design premium UI/UX, ship with testing and deployment"),
                self.pic("stack", "Tech stack: " + "; ".join(
                    f"{g['group']}: {', '.join(g['items'])}" for g in self.cfg["stack"])),
                self.pic("projects-band", f"Projects: {len(self.cfg['projects'])} shipped")]
        slots = [p["key"] for p in self.cfg["projects"]]
        if len(slots) % 2:
            slots.append(None)
        for p in self.cfg["projects"]:
            card.append(f'<a href="https://github.com/{self.user}/{p["repo"]}">'
                        f'{self.pic("project-" + p["key"], p["name"] + ": " + p["description"], "50%")}</a>')
        if slots and slots[-1] is None:
            card.append(self.pic("project-filler",
                                 f"More builds and every repository on github.com/{self.user}", "50%"))
        if more:
            card.append(self.pic("builds-band", "More builds"))
            for m in more:
                card.append(f'<a href="{m["url"]}">'
                            f'{self.pic("build-" + m["name"].lower(), m["name"] + ": " + (m["description"] or ""))}'
                            f'</a>')
        card += [self.pic("contributions", contrib_alt),
                 self.pic("languages", lang_alt),
                 self.pic("activity", act_alt)]
        tpl = (SCRIPTS / "readme_template.md").read_text(encoding="utf-8")
        readme.write_text(tpl.replace("{{CARD}}", "".join(card)), encoding="utf-8")
        log.info("README.md regenerated")


if __name__ == "__main__":
    sys.exit(Builder().run())
