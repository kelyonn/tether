<p align="center">
  <img src="docs/readme/banner.svg" width="100%" alt="Tether: five surfaces, code, desktop, cowork, chat and design, all feeding one shared ledger.">
</p>

<p align="center">
  <b>Ideate once. Never re-explain.</b><br>
  <sub>A local project ledger shared by Claude Code, Claude Desktop, Cowork, Chat and Design. It records what was decided, what is done, what is next, and who has the ball, so every new session starts already knowing.</sub>
</p>

<p align="center">
  <a href="https://tether-iota-brown.vercel.app"><b>tether-iota-brown.vercel.app</b></a>
</p>

<p align="center">
  <sub>
    <a href="#overview">OVERVIEW</a> &nbsp;·&nbsp;
    <a href="#quick-start">QUICK START</a> &nbsp;·&nbsp;
    <a href="#the-context-pack">THE CONTEXT PACK</a> &nbsp;·&nbsp;
    <a href="#install">INSTALL</a> &nbsp;·&nbsp;
    <a href="#use">USE</a> &nbsp;·&nbsp;
    <a href="#live-view">LIVE VIEW</a> &nbsp;·&nbsp;
    <a href="#auto-archive">AUTO-ARCHIVE</a> &nbsp;·&nbsp;
    <a href="#health-and-backups">HEALTH</a> &nbsp;·&nbsp;
    <a href="#surfaces-without-mcp">SURFACES WITHOUT MCP</a> &nbsp;·&nbsp;
    <a href="#two-macs">TWO MACS</a>
  </sub>
</p>

<br>

<table>
  <tr>
    <td><sub>TO RESUME A PROJECT</sub><br><b>~1.2k tokens, not ~48k</b></td>
    <td><sub>STORAGE</sub><br><b>Local, on your machine</b></td>
    <td><sub>INTERFACE</sub><br><b>MCP server + CLI</b></td>
    <td><sub>SECRETS</sub><br><b>Refused on every write</b></td>
    <td><sub>TESTS</sub><br><b>329</b></td>
  </tr>
</table>

## Overview

Every new AI session starts from zero, and you end up re-explaining the project each time. Tether fixes that with a small local ledger that every surface reads and writes: what was decided, what is done, what is next, and who has the ball.

> [!TIP]
> Run `tether doctor --deep` after installing. It starts the real server against a temporary store and drives it end to end, without touching your data.

## Quick start

```bash
uv tool install -e .
tether install                                     # registers the MCP server and hook
tether init --goal "Sell mugs online by December"  # in your project folder
```

## How it works

```mermaid
flowchart LR
    code["Claude Code"] <--> mcp
    desk["Claude Desktop"] <--> mcp
    cw["Cowork"] <--> mcp
    mcp["Tether<br/>MCP server"] <--> db[("local ledger<br/>decisions · tasks<br/>handoffs · ideas")]
    chat["Chat · Design"] -- "tether ctx / apply" --> db
    db -- "one context pack<br/>~1.2k tokens" --> code
    db <-. "journal per Mac<br/>iCloud" .-> mac2[("second Mac")]
```


## The context pack

Every session opens with one compact pack: the goal, the status, what was handed to you, what changed since you were last here, open tasks, and active decisions. On a synthetic three-month project it is about 1.2k tokens, against about 48k for the full history ([`scripts/measure_context.py`](scripts/measure_context.py) reproduces both numbers). Closed tasks and superseded decisions are never re-read; they stay searchable.

```
# Shop · tether [shop]
Goal: Sell mugs online by December
Status: Product page designed; cart next (2h ago)
You are: code.

## Handed to you (1)
- h3 from design (2h ago): Product page mockup
  Hero, gallery, reviews. Final copy in link.        tasks: t4

## Since code was last here
- 2h ago design: decided: Serif headings, mono prices
- 3h ago chat: added task: Annual pricing toggle

## Open tasks (5 open, 12 closed and hidden)
- t4 P1 Build product page
- t7 [blocked] Stripe webhook — waiting on account approval
- t9 (design) Empty cart state

## Decisions (6 active, newest first)
- d8 Shopify Storefront API, not custom backend — why: ship in weeks
```

## Install

```bash
uv tool install -e .        # from this folder
tether install              # registers the MCP server and hook
tether doctor --deep        # an end-to-end self-test in a temporary store; every line should say ok
```

`tether install` merges only its own keys into your config files and backs each one up first. `--dry-run` previews the change, `--uninstall` removes it. `doctor --deep` never touches your real data.

## Use

```bash
cd ~/code/shop
tether init --goal "Sell mugs online by December"     # binds this folder to a project
```

From there the bookkeeping happens as you work. The server ships its own rules: record decisions as they are settled, add and close tasks tagged with the surface that should do them, hand work across surfaces, and update the status at milestones. Nothing ever guesses which project it is in.

<details>
<summary><b>The CLI</b></summary>
<br>

| | |
|---|---|
| `tether ls` | projects |
| `tether ctx [--for code\|chat\|design]` | the context pack |
| `tether tasks` · `tether add "title" --for code -P 1` | tasks |
| `tether start\|done\|block\|drop t12` | task status |
| `tether decide "text" --why "…" [--replaces d3]` | a decision |
| `tether handoff design "title" --body "…" --task t4` | hand work across |
| `tether inbox` · `accept h3` · `deliver h3` | handoffs and unfiled ideas |
| `tether search stripe` · `show d3` · `log` | history |
| `tether remember` · `recall` · `attach` · `promote` | ideas, with or without a project |
| `tether git install` | "fixes t12" in a commit closes the task |
| `tether ui` · `watch -p shop` | the live view, in the browser or the terminal |
| `tether sweep [--dry-run]` | archive what has gone unused |
| `tether github [--dry-run]` | read GitHub and update every project's status, branch state, issues and PRs |
| `tether archived` · `restore m12` | see what is archived, bring it back |
| `tether doctor [--deep] [--fix]` | check the install and the ledger, repair what can be |
| `tether export [file]` · `import file` | back up everything, restore into an empty store |

</details>

## Live view

```bash
tether ui                 # an editable live view on localhost
tether watch -p shop      # the same in the terminal, read-only, for one project
```

Press `?` for the keyboard shortcuts: `/` search, `c` capture an idea, `g` then `o` / `i` / `a` to go to the overview, ideas or archive, and `f` to focus.

Tether keeps itself accurate against GitHub: the live view reads your repositories (through the `gh` CLI you are already logged in with) 30 seconds after it starts and then every 3 hours, and updates each project's status, branch state, issues and pull requests. The sidebar shows when it last synced, and clicking it syncs now. Change the interval with `github_sync_hours` in `~/.tether/config.json` (0 turns it off); `tether github` does the same thing by hand.

The overview shows every active project, with what each surface is doing right now. When you want one project only, press **Focus on this** on its page: the sidebar and the overview narrow to it, and the choice is remembered in your browser. **Focused · show all** in the sidebar brings the rest back. `tether watch` shows every project unless you pass `-p`.

## Auto-archive

```bash
tether sweep --dry-run    # see what would be archived, change nothing
```

Ideas and projects nobody has touched for 30 days are archived, so lists and the context pack stay small. Nothing is deleted. Ask for one again (`recall`, `show`, naming the project, or working in its folder) and it comes back; if it then sits unused for 7 days it is archived again. Archiving by hand is never undone automatically.

<details>
<summary><b>Details</b></summary>
<br>

- The check runs when Tether opens, at most every 12 hours, or whenever you run `tether sweep`.
- A project counts as in use while any task, handoff, idea or event in it is recent.
- Last-use times are kept per Mac and are not synced. If one Mac archives something the other still uses, the next lookup on either Mac restores it.
- Change the limits with `archive_after_days` and `rearchive_after_days` in the config. Set `archive_after_days` to `0` to turn it off.

</details>

## Health and backups

```bash
tether doctor --fix       # checks the database, references, search index and sync journal
tether export             # one private JSON file with everything
tether import backup.json # restore into an empty store
```

`doctor` only reads; `--fix` rebuilds things that can be derived (the search index, this Mac's sync journal) and never touches your notes. `import` refuses a store that already has data, because combining two Macs is what sync is for.

Search is ranked full-text (SQLite FTS5): every word must match, as the start of a word, best matches first. The [tool reference](docs/TOOLS.md) lists every MCP tool and its parameters, generated from the code.

## Surfaces without MCP

For Chat and Design, copy the pack in and the update out:

```bash
tether ctx --for chat --copy      # paste it into the conversation
tether apply --paste              # the conversation ends with an update block; apply it
```

`tether mirror --dir <folder>` writes every project as markdown into a folder those surfaces can read, such as Google Drive.

## Two Macs

```bash
tether sync setup        # on each Mac; iCloud Drive by default
```

Each Mac keeps its own database and appends only to its own journal in the shared folder. Nothing writes the same file from two machines, so iCloud never sees a conflict. Changes merge field by field, newest edit wins per field, so finishing a task on one Mac and renaming it on the other both survive.

## Development

```bash
uv pip install -e ".[dev,e2e]"   # or: python -m pip install -e ".[dev,e2e]"
ruff check src tests scripts     # lint
mypy                             # types
python -m pytest --cov           # tests, with a coverage floor
python -m pytest tests/e2e       # the live view in a real browser (needs Chrome or `playwright install chromium`)
python scripts/gen_tool_docs.py  # after changing an MCP tool
```

CI runs all of these. See [SECURITY.md](SECURITY.md) to report a vulnerability and to verify a release.

<sub>Copyright (c) 2026 Kalyan. Licensed under the [GNU AGPL-3.0](LICENSE) or later: you may use and modify Tether, but anything built on it must keep this credit and be released under the same license, including when it is offered as a hosted service.</sub>
