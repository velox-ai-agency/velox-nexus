# Velox-Hermes-Nexus

**Portable 38-agent EvoNexus roster for [Hermes Agent](https://hermes-agent.nousresearch.com).**

Drop-in install of the complete EvoNexus cognitive business operating system — 38 specialized agents, 193 skills, routines, heartbeats, dashboard plugin — onto any clean Hermes installation. Oracle agent runs the `initial-setup` onboarding flow (Hermes built-in) to configure your workspace.

## Quick start (client)

```bash
# After cloning:
./package/install-nexus.sh
```

Then:
1. Edit `~/.hermes/nexus/config/workspace.yaml` — your owner/company/language/timezone
2. Add `nexus` to `plugins.enabled` in `~/.hermes/config.yaml`
3. `hermes --profile oracle` and say hello 👋

Oracle is the single entry point: it onboards new users, interviews about their business, maps capabilities, and delivers a phased implementation plan.

## What lands where

```
~/.hermes/
├── profiles/<agent>/      # 38 agent SOUL.md + rules/ + agent-memory/
│                           # skills materialized at install from shared library
├── plugins/nexus/         # dashboard plugin (tab at /nexus)
└── nexus/                 # shared workspace
    ├── config/            # workspace.yaml (client's business info)
    ├── rules/             # 8 shared rule files
    ├── templates/         # 20 doc templates
    ├── ADWs/              # routines + scripts
    ├── skills/            # 193 shared EvoNexus skills
    ├── workspace/         # client's business data (gitignored, personal)
    └── memory/            # shared knowledge base (seeded empty)
```

## Structure of this repo

| Dir | Purpose |
|---|---|
| `package/` | Complete distributable (38 portable profiles + nexus home + installer) |
| `package/install-nexus.sh` | Installer — idempotent, dry-run, force-overwrite |
| `nexus-package.tar.gz` | Pre-built tarball (**stale** — rebuild after changes) |
| `build/` | Build scripts — `build_profiles.py`, `build_package.py`, `manifest.json`, `skill-map.json` |
| `gh-source/` | Original upstream source (git submodule, reference only) |
| `dashboard-plugin/` | Dashboard plugin source (build scripts, vendor, installer) |
| `source/` | Working source tree |
| `reference/` | Hermes plugin examples (reference only) |

## Rebuilding the package

```bash
cd build
python3 build_package.py      # reads ~/.hermes/profiles + gh-source, writes package/
cd ../package && tar -czf ../nexus-package.tar.gz .
```

## Updating an existing install

On each host that has a `~/velox-nexus` clone:

```bash
cd ~/velox-nexus
git fetch origin
git checkout -B fix/hermes-alignment origin/fix/hermes-alignment
cp -n ~/.hermes/profiles/helm-conductor/config.yaml \
      ~/.hermes/profiles/helm-conductor/config.yaml.bak
bash package/install-nexus.sh --dry-run
bash package/install-nexus.sh
```

The VPS clones on `oci1` and `oci2` also keep a helper script, `update-velox-nexus.sh`, which runs the same steps with a dirty-tree guard (untracked files are ignored; modified tracked files abort the run). Run it with `./update-velox-nexus.sh`.

The installer refreshes `SOUL.md` and `rules/` for the 38 shipped profiles, leaves extra local profiles alone, and **merges** the `kanban:` defaults into any existing `config.yaml` instead of overwriting your settings. Restart Hermes sessions on that host after installing.

## Execution modes

`helm-conductor` picks the mode before starting any project and writes the choice + reason at the top of the project's `RUN-LOG.md`.

- **Default — sequential `delegate_task`:** small/medium projects that fit in one session with dependent steps. Order: `echo-analyst` → `compass-planner` → `canvas-designer` → `bolt-executor` → `grid-tester` and `probe-qa` → `lens-reviewer` → `raven-critic` → `oath-verifier`. Each step starts only after the previous one has finished and its output was checked. If unsure, use `delegate_task`; never switch mode mid-project without telling Hisham.
- **Exception — Hermes Kanban:** only for large projects, work spanning multiple sessions, or independent parts that can run in parallel. Cards are linked with `kanban_link`, end with `kanban_complete(summary=...)`, and failures use `kanban_block(reason=...)` with the exact reason.

Kanban uses Hermes' normal dispatcher: ready cards start automatically in the gateway (roughly every 60s). You can also dispatch manually with `/kanban dispatch --max 3` in chat or `hermes kanban dispatch` in the terminal, and check first with `--dry-run`. The defaults (`dispatch_in_gateway: true`, `auto_decompose: true`) are declared in `package/profiles/helm-conductor/config.yaml`; there is no built-in approval gate, so the mode choice and RUN-LOG govern when work starts.

After every step, `helm-conductor` appends one entry to `RUN-LOG.md` in the project folder: role, status (`done` or `failed`), what was done, files changed, how it was verified, and the exact reason if it failed. A failure stops the run and asks Hisham before continuing.

## Disabled skills

Seven skills were moved out of the active library to `package/nexus/disabled-skills/`: `plugin-install`, `plugin-uninstall`, `plugin-update`, `plugin-list`, `plugin-health`, `plugin-marketplace`, and `plugin-security-scan`.

They call EvoNexus `/api/plugins` endpoints, which do not exist in this Hermes distribution. With them no longer in `skills/`, the installer's skill materialiser skips them. The skill map still lists them, so the installer reports them as missing — that is expected, not an error.

## License

The original EvoNexus project is licensed under the Apache License, Version 2.0 by its original authors (EvoNexus / Evo Foundation). A copy of the license is available at http://www.apache.org/licenses/LICENSE-2.0.

This repository redistributes that work with the EvoNexus-specific additional conditions recorded in `LICENSE`: the LOGO and copyright information in EvoNexus frontend components may not be removed or modified, and a clear notification that EvoNexus is in use must be displayed when it is part of any project (including closed-source systems). This repository also adds Velox-AI modifications and packaging.

See `LICENSE` for the full terms and conditions.