# Engineering Mission Control: setup

Everything in this folder goes into the root of the profile repo
`github.com/Alshahriar-07/Alshahriar-07` (the repo name must match the username,
and it must be public).

## 1. Install
1. Create the public repo `Alshahriar-07/Alshahriar-07` if it does not exist.
2. Copy every file and folder from this zip into its root, including the hidden
   `.github/` folder. If the repo already has a README.md, the first build saves
   it as `README.backup.md` before replacing it.
3. Commit and push.

## 2. Allow the workflow to commit
Repo → Settings → Actions → General → Workflow permissions →
"Read and write permissions" → Save.

## 3. First run
Actions → "Refresh profile dashboard" → Run workflow. It then runs daily at
08:23 Dhaka time, and again whenever `scripts/**` or the workflow file is pushed.
A build that cannot fetch a figure **fails the run and commits nothing**: a
placeholder is never written and `N/A` never reaches the README. Numbers are
printed in the Build panels log and written to `assets/generated/stats.json`.

## 4. Secrets
None are required: the built-in `GITHUB_TOKEN` can read public REST, Search and
GraphQL data. Optional: if the run log shows rate limits or GraphQL permission
errors, create a fine-grained token with **read-only public repository access**
and no other permissions, and add it as the repo secret `PROFILE_READ_TOKEN`.
Never commit a token.

## Local preview
```
pip install -r scripts/requirements.txt
GH_TOKEN=<read-only token> python scripts/build.py   # required for real data
python scripts/build.py --offline                    # design slices only, into .preview/
```
A token is required: contributions use GraphQL, activity uses Search, and unauthenticated REST is rate-limited. Without `GH_TOKEN`/`GITHUB_TOKEN` the build now stops before writing anything instead of publishing `N/A`.
Exit codes: `0` built, `1` a slice failed but its previous file was kept, `2` a
slice has no file at all.

## Editing content
- Headline, tagline, projects, capabilities and stack: `scripts/config.json`
- README layout: `scripts/readme_template.md` (README.md is regenerated)
- `assets/generated/` is owned by the automation and is overwritten.
- `assets/generated/stats.json` records every number shown and its API source.

## How numbers are computed
| Figure | Source |
|---|---|
| Languages | Sum of bytes from `/repos/{repo}/languages` over all public non-fork repos (archived included, profile repo excluded); percentages from the totals |
| Contributions, 12 months + streaks | GraphQL `contributionCalendar` (may include private contributions if you show them on your profile) |
| Contributions, all time | GraphQL `contributionsCollection`, one query per year since account creation; marked partial if any year fails |
| Commits / PRs / issues | Search API, public only |
| My commits per project | `/repos/{repo}/commits?author=Alshahriar-07&sha=<default branch>`; commits whose email is not linked to the account are not counted |
| Stars / forks received | Sum over public non-fork repos |

## Credits
Tech icons: Simple Icons (CC0, see `scripts/data/SIMPLE_ICONS_LICENSE.md`). Interface icons: Lucide (ISC, see `scripts/data/LUCIDE_LICENSE.txt`), stored in `scripts/data/ui_icons.json`.
Fonts: Fraunces, Manrope and JetBrains Mono (SIL OFL, see `scripts/fonts/FRAUNCES_LICENSE.txt`, `scripts/fonts/MANROPE_LICENSE.txt` and `scripts/fonts/JETBRAINS_MONO_LICENSE.txt`), embedded as subsets.
Project icons: taken from each project's own repo (`assets/icon.png` / `assets/logo.png`; `assets/icon-256.png` for COLUM). A project whose icon file is missing fails the build instead of being dropped.
Tools with an official Simple Icons mark show it; practices and tools without one (for example VPS, Groq API, API Integration, Prompt Engineering) show a text chip.
