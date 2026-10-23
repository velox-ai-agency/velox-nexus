# velox-ai-nexus

**Portable 38-agent EvoNexus roster for [Hermes Agent](https://hermes-agent.nousresearch.com).**

Drop-in install of the complete EvoNexus cognitive business operating system — 38 specialized agents, 193 skills, routines, heartbeats, dashboard plugin, and the `initial-setup` onboarding flow — onto any clean Hermes installation.

## Quick start (client)

```bash
curl -fsSL https://nexus.run/install | bash
# or, after cloning:
# ./package/install-nexus.sh
```

Then:
1. Edit `~/.hermes/nexus/config/workspace.yaml` — your owner/company/language/timezone
2. Add `nexus` to `plugins.enabled` in `~/.hermes/config.yaml`
3. `hermes --profile oracle` and say hello 👋

Oracle is the single entry point: it onboards new users, interviews about their business, maps capabilities, and delivers a phased implementation plan.

## What lands where

```
~/.hermes/
├── profiles/<agent>/      # 38 agent SOUL.md + skills + rules + memory
├── plugins/nexus/         # dashboard plugin (tab at /nexus)
└── nexus/                 # shared workspace
    ├── config/            # workspace.yaml (client's business info)
    ├── rules/             # 8 shared rule files
    ├── templates/         # 20 doc templates
    ├── ADWs/              # routines + scripts
    ├── skills/            # 193 shared EvoNexus skills
    ├── workspace/         # client's business data (gitignored, personal)
    └── memory/            # shared knowledge base
```

## Structure of this repo

| Dir | Purpose |
|---|---|
| `package/` | Complete distributable (38 portable profiles + nexus home + installer) |
| `package/install-nexus.sh` | Installer — idempotent, dry-run, force-overwrite |
| `nexus-package.tar.gz` | Pre-built tarball (latest) |
| `build/` | Build scripts — `build_profiles.py`, `build_package.py`, `manifest.json`, `skill-map.json` |
| `gh-source/` | Original upstream source (reference only, gitignored) |

## Rebuilding the package

```bash
cd build
python3 build_package.py      # reads ~/.hermes/profiles + gh-source, writes package/
cd ../package && tar -czf ../nexus-package.tar.gz .
```

## License

All 38 agent SOUL.md files, skills, routines, and rules are proprietary Velox-AI intellectual property. See `LICENSE`.
