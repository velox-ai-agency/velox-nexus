# Velox Nexus

**A 38-agent business and engineering roster for [Hermes Agent](https://hermes-agent.nousresearch.com), built on EvoNexus.**

Velox Nexus installs 38 specialized Hermes profiles, a shared library of 186 skills, shared rules and templates, scheduled routines, and a dashboard plugin onto a clean Hermes installation. One agent, `oracle`, is the entry point. It onboards you, then work is routed to the right specialist.

> Maintained by Velox AI Agency. Derived from [EvoNexus](#license-and-attribution) (Apache License 2.0 with additional conditions).

## Contents

- [Features](#features)
- [Quick start](#quick-start)
- [The agents](#the-agents)
- [Execution modes](#execution-modes)
- [RUN-LOG](#run-log)
- [Git and approval rules](#git-and-approval-rules)
- [Design and implementation tools](#design-and-implementation-tools)
- [Skills](#skills)
- [Repository structure](#repository-structure)
- [What gets installed](#what-gets-installed)
- [Updating an existing install](#updating-an-existing-install)
- [Rebuilding the package](#rebuilding-the-package)
- [License and attribution](#license-and-attribution)

## Features

- 38 agent profiles, each with its own `SOUL.md`, rules and memory folder, grouped by function: product and engineering, quality, business, and personal productivity.
- Two orchestration modes chosen by `helm-conductor`: sequential `delegate_task` by default, Hermes Kanban for large or parallel work.
- A mandatory `RUN-LOG.md` per project, so every step is recorded and verifiable.
- Safe git defaults: feature branches only, and no push, merge or deploy without an explicit `/approve`.
- Design to code pipeline: `canvas-designer` generates screens in Stitch, `bolt-executor` implements them through `claude-code`.
- An idempotent installer with `--dry-run` and `--force`.

## Quick start

Requirements: a working Hermes installation (the `hermes` CLI on your `PATH`), `bash`, and `git`.

```bash
git clone https://github.com/velox-ai-agency/velox-nexus.git
cd velox-nexus
./package/install-nexus.sh --dry-run   # preview, changes nothing
./package/install-nexus.sh
```

Then:

1. Edit `~/.hermes/nexus/config/workspace.yaml` with your owner, company, language and timezone.
2. Add `nexus` to `plugins.enabled` in `~/.hermes/config.yaml`.
3. Start the entry point: `hermes --profile oracle` and say hello.

`oracle` interviews you about your business, maps capabilities, and delivers a phased implementation plan using Hermes' built-in `initial-setup` flow.

Installer options:

| Option | Effect |
|---|---|
| `--dry-run` | Show what would happen, change nothing |
| `--force` | Overwrite existing profiles |
| `--prefix DIR` | Install from a custom package directory |

The installer refreshes `SOUL.md` and `rules/` for the 38 shipped profiles, leaves any extra local profiles alone, and merges the `kanban:` defaults into an existing `config.yaml` instead of replacing your settings. Restart Hermes sessions after installing.

## The agents

Each profile has a one-line `description:` in `package/profiles/<name>/profile.yaml`. `helm-conductor` uses those descriptions to route work. Start any agent directly:

```bash
hermes --profile <agent>
```

Inside a session, route work with `delegate_task(profile="<agent>", ...)`.

### Orchestration and entry point

| Agent | Role |
|---|---|
| `oracle` | Single entry point to EvoNexus, onboarding |
| `helm-conductor` | Orchestration: mode choice, sequencing, routing |
| `atlas-project` | Project lifecycle, status, goals to tasks |

### Discovery, planning and design

| Agent | Role |
|---|---|
| `echo-analyst` | Discovery: gaps, assumptions, acceptance criteria |
| `compass-planner` | Planning: PRD and actionable steps |
| `canvas-designer` | UI/UX design via Stitch MCP, exports HTML/CSS for Bolt |
| `nova-product` | Product management |
| `sage-strategy` | Strategy, business analysis, decisions |
| `apex-architect` | Architecture analysis, tradeoffs, read-only debugging |

### Build

| Agent | Role |
|---|---|
| `bolt-executor` | Code implementation via the `claude-code` skill |
| `flow-git` | Git operations, atomic commits, rebase, history |
| `zen-simplifier` | Behavior-preserving code simplification |
| `quill-writer` | Technical documentation |
| `scroll-docs` | External SDK, API and framework docs lookup |
| `scout-explorer` | Fast parallel codebase searches |

### Quality and verification

| Agent | Role |
|---|---|
| `grid-tester` | Test strategy, TDD, e2e, flaky-test hardening |
| `probe-qa` | Interactive QA in tmux, pass/fail assertions |
| `lens-reviewer` | Code review: spec compliance, then quality |
| `raven-critic` | Final quality gate for plans, specs and reviews |
| `oath-verifier` | Verification with fresh evidence |
| `hawk-debugger` | Root-cause debugging and minimal fixes |
| `trail-tracer` | Evidence-driven causal investigation |
| `vault-security` | Security audits, OWASP, secrets, remediation |
| `prism-scientist` | Statistical analysis with CI, effect size and p-values |
| `dex-data` | Data analysis, SQL, dashboards, validation |
| `mirror-retro` | Retrospectives |

### Business operations

| Agent | Role |
|---|---|
| `flux-finance` | Cash flow, expenses, reports, invoicing |
| `aria-hr` | HR and People Operations |
| `lex-legal` | Legal and compliance |
| `nex-sales` | Sales and commercial work |
| `mako-marketing` | Marketing activities |
| `pixel-social-media` | Social content, campaigns, strategy |
| `pulse-community` | Community monitoring and engagement |
| `zara-cs` | Customer success |

### Personal productivity and learning

| Agent | Role |
|---|---|
| `clawdia-assistant` | Executive and ops support: agenda, email, research |
| `kai-personal-assistant` | Personal life, habits, routines |
| `lumen-learning` | Spaced repetition, quizzes, retention |
| `mentor-courses` | Course design, learning paths, study material |

## Execution modes

Before starting any project, `helm-conductor` picks a mode and records the choice and reason at the top of the project's `RUN-LOG.md`.

**Default: sequential `delegate_task`.** For small and medium projects that fit in one session with dependent steps. Typical order:

`echo-analyst` → `compass-planner` → `canvas-designer` → `bolt-executor` → `grid-tester` and `probe-qa` → `lens-reviewer` → `raven-critic` → `oath-verifier`

Each step starts only after the previous one finished and its output was checked. If unsure, use `delegate_task`. Never switch mode mid-project without telling the owner.

**Exception: Hermes Kanban.** Only for large projects, work spanning multiple sessions, or independent parts that can run in parallel. Cards are linked with `kanban_link`, finish with `kanban_complete(summary=...)`, and failures use `kanban_block(reason=...)` with the exact reason.

### Controlling when Kanban work starts

Per the [Hermes Kanban docs](https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban), a dispatcher starts ready cards. Defaults are declared in `package/profiles/helm-conductor/config.yaml`:

```yaml
kanban:
  dispatch_in_gateway: true   # gateway dispatcher starts ready cards (about every 60s)
  auto_decompose: true        # triage decomposer splits large tasks automatically
  review_dispatch: true
```

For manual control:

- Set `kanban.dispatch_in_gateway: false` so nothing starts on its own, then run `/kanban dispatch --max 3` in chat or `hermes kanban dispatch` in the terminal. Add `--dry-run` first to see what would start.
- Set `kanban.auto_decompose: false` to keep triage tasks in triage until you act.

Kanban has no built-in approval gate before a task starts. Control comes from the dispatcher setting and the mode choice.

## RUN-LOG

For every project, `helm-conductor` keeps `RUN-LOG.md` in the project folder:

- The top records the execution mode and why it was chosen.
- After every step, one entry is appended with: role, status (`done` or `failed`), what was done, files changed, how it was verified, and the exact reason if it failed.
- A failure stops the run and asks the owner before continuing.

## Git and approval rules

These rules are written into the profiles (including `flow-git`):

- Code work happens only on a feature branch (for example `fix/...` or `feat/...`). Never work or commit directly on `main`.
- Any push, merge or deploy requires an explicit `/approve` from the owner in Telegram first. No exceptions, no inferred approval.
- Destructive operations are avoided. If a force push is ever needed, use `--force-with-lease`, and only with approval.

## Design and implementation tools

- **`canvas-designer`** generates screens with the **Stitch MCP server**, commits to an aesthetic direction and typography in the design brief before generating, and exports HTML/CSS into `.stitch/designs/`. It does not hand-edit production code.
- **`bolt-executor`** implements the exported assets through the **`claude-code`** skill.

Stitch MCP must be configured in your Hermes environment for `canvas-designer` to work.

## Skills

The shared library in `package/nexus/skills/` holds 186 active skills, materialized into each profile at install time.

Seven further skills are parked in `package/nexus/disabled-skills/`: `plugin-install`, `plugin-uninstall`, `plugin-update`, `plugin-list`, `plugin-health`, `plugin-marketplace` and `plugin-security-scan`. They call EvoNexus `/api/plugins` endpoints that do not exist in this Hermes distribution. The skill map still lists them, so the installer reports them as missing. That is expected, not an error.

## Repository structure

| Path | Purpose |
|---|---|
| `package/` | Distributable: 38 profiles, the nexus home, and the installer |
| `package/install-nexus.sh` | Idempotent installer |
| `package/profiles/` | One folder per agent: `SOUL.md`, `profile.yaml`, rules |
| `package/nexus/` | Shared workspace: config, rules, templates, ADWs, skills, disabled-skills, memory, dashboard plugin |
| `build/` | Build scripts: `build_profiles.py`, `build_package.py`, `manifest.json`, `skill-map.json` |
| `dashboard-plugin/` | Dashboard plugin source and installer |
| `gh-source/` | Upstream EvoNexus source, reference only |
| `source/` | Working source tree |
| `reference/` | Hermes plugin examples, reference only |
| `nexus-package.tar.gz` | Pre-built tarball. Rebuild after changes |

## What gets installed

```
~/.hermes/
├── profiles/<agent>/      # 38 profiles: SOUL.md, rules/, agent-memory/, skills
├── plugins/nexus/         # dashboard plugin (tab at /nexus)
└── nexus/                 # shared workspace
    ├── config/            # workspace.yaml
    ├── rules/             # shared rules
    ├── templates/         # document templates
    ├── ADWs/              # routines and runner
    ├── skills/            # 186 shared skills
    ├── workspace/         # your business data (personal, not committed)
    └── memory/            # shared knowledge base, seeded empty
```

Routines in `ADWs/routines/` include `good_morning`, `end_of_day`, `weekly_review`, `memory_sync`, `memory_lint` and `backup`.

## Updating an existing install

```bash
cd ~/velox-nexus
git pull
cp -n ~/.hermes/profiles/helm-conductor/config.yaml \
      ~/.hermes/profiles/helm-conductor/config.yaml.bak
bash package/install-nexus.sh --dry-run
bash package/install-nexus.sh
```

Restart Hermes sessions on that host afterward.

## Rebuilding the package

```bash
cd build
python3 build_package.py      # reads ~/.hermes/profiles and gh-source, writes package/
cd ../package && tar -czf ../nexus-package.tar.gz .
```

## License and attribution

Velox Nexus is derived from **EvoNexus** by Evo Foundation, licensed under the **Apache License, Version 2.0**, with additional conditions. See [`LICENSE`](LICENSE) for the full terms. In summary:

- **Logo and copyright:** you may not remove or modify the EvoNexus logo or copyright information in its frontend components or console.
- **Usage notification:** if EvoNexus is part of a project, including closed-source systems, a clear notice that EvoNexus is in use must be visible to administrators and reachable from documentation or settings.
- Commercial licensing questions: suporte@evofoundation.com.br.

Apache License 2.0: <http://www.apache.org/licenses/LICENSE-2.0>.

Some agents also derive from [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) (MIT, Yeachan Heo), as noted in their `SOUL.md` files. Velox AI Agency's modifications and packaging are layered on top of these works.

This project runs on [Hermes Agent](https://hermes-agent.nousresearch.com) by Nous Research.
