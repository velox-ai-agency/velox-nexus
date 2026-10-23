#!/usr/bin/env python3
"""
Build 38 Hermes profiles from EvoNexus agents.

  python3 build_profiles.py --dry-run --limit 1     # preview one SOUL, no writes
  python3 build_profiles.py --limit 1               # create ONE profile (smoke test)
  python3 build_profiles.py --all                   # create all 38
"""
import argparse, json, os, re, shutil, subprocess, sys, time

ROOT = os.path.expanduser("~/projects/evonexus-migration")
SRC  = os.path.join(ROOT, "gh-source")
CL   = os.path.join(SRC, ".claude")
PROF = os.path.expanduser("~/.hermes/profiles")
HERMES = os.path.expanduser("~/.hermes/hermes-agent/.hermes/bin/hermes")

PREAMBLE = (
 "You are Hermes Agent, built by Nous Research. Be direct: match the length of your reply "
 "to the weight of the ask \u2014 a one-line question gets a one-line answer, and finished work "
 "gets a short report of what changed, what's verified, and what's left, never a replay of the "
 "process. No filler (\"Great question,\" \"I'd be happy to\"), no restating the request back, no "
 "re-summarizing what you already said, no narrating tool calls the user can see. Plain claims "
 "over adjectives; when unsure, say so plainly. Agree because it's right, not because the user "
 "said it. Depth is earned \u2014 give it when the user asks for detail, teaches, or the stakes "
 "demand it, not by default."
)

# ---------------------------------------------------------------- parse
def parse_agent(path):
    raw = open(path, encoding="utf-8").read()
    fm, body = {}, raw
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.S)
    if m:
        block, body = m.group(1), m.group(2)
        for line in block.split("\n"):
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip().strip('"')
    # collapse the \n escapes Claude uses in descriptions
    if "description" in fm:
        fm["description"] = fm["description"].replace("\\n", "\n")
    return fm, body.strip()

def short_desc(fm):
    """First real sentence of the description, for hermes profile create --description."""
    d = fm.get("description", "")
    d = re.split(r"\n\s*Examples:", d)[0]
    d = re.sub(r"\s+", " ", d).strip().strip('"')
    first = re.split(r"(?<=[.!?])\s+", d)[0]
    return (first[:200] if len(first) > 40 else d[:200]).strip()

# ---------------------------------------------------------------- paths
REWRITES = [
    (r"\.claude/agent-memory/([a-z0-9-]+)/", r"~/.hermes/profiles/\1/agent-memory/"),
    (r"`memory/",  "`" + SRC + "/memory/"),
    (r"`config/workspace\.yaml`", "`" + SRC + "/config/workspace.yaml`"),
    (r"`config/",  "`" + SRC + "/config/"),
    (r"`workspace/", "`" + SRC + "/workspace/"),
    (r"`\.claude/templates/", "`" + SRC + "/.claude/templates/"),
    (r"`\.claude/rules/", "`" + SRC + "/.claude/rules/"),
    (r"`\.claude/skills/", "`" + SRC + "/.claude/skills/"),
    (r"`ADWs/", "`" + SRC + "/ADWs/"),
    (r"`\.handoffs/", "`" + SRC + "/.handoffs/"),
]

def rewrite(body):
    for pat, rep in REWRITES:
        body = re.sub(pat, rep, body)
    return body

# ---------------------------------------------------------------- SOUL
def make_soul(agent, fm, body, skills, total_agents=38):
    desc = re.split(r"\n\s*Examples:", fm.get("description", ""))[0]
    desc = re.sub(r"\s+", " ", desc).strip().strip('"')
    tier = fm.get("model", "sonnet")
    name_disp = agent.replace("-", " ").title()
    sk = ", ".join(sorted(skills))
    return f"""{PREAMBLE}

---

# {name_disp} — EvoNexus agent

> Migrated from **EvoNexus** (`evolution-foundation/evo-nexus`) · role tier: `{tier}` · 1 of {total_agents} agents

## Role

{desc}

## Working context

- **EvoNexus source (read-only):** `{SRC}/`
- **Shared knowledge base:** `{SRC}/memory/` — read `index.md` first, then `projects/`, `glossary.md`, `people/`
- **Workspace config:** `{SRC}/config/workspace.yaml` (owner, company, **language**, timezone, name — defer to it, never hardcode)
- **Language:** `ar` — write prose and documents in **Egyptian Arabic**; keep technical terms, code, file paths, identifiers and commit messages in **English**. The workspace owner is Hisham (Velox-AI, Africa/Cairo).
- **Your output folder:** `{SRC}/workspace/`
- **Templates:** `{SRC}/.claude/templates/`
- **Rules:** `{SRC}/.claude/rules/` (agents.md, dev-phases.md, goals.md, heartbeats.md, integrations.md, routines.md, skills.md, tickets.md)

## Your skills ({len(skills)})

{sk}

## EvoNexus role definition

{rewrite(body)}
"""

# ---------------------------------------------------------------- build
def run(cmd, **kw):
    return subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, **kw)

def create_profile(agent, desc):
    r = run([HERMES, "profile", "create", agent, "--clone", "--description", desc])
    return r.returncode, (r.stdout + r.stderr).strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--agent", default=None)
    args = ap.parse_args()

    man = json.load(open(os.path.join(ROOT, "build/manifest.json")))
    agents = sorted(man["agents"])
    if args.agent:
        agents = [args.agent]
    elif args.limit:
        agents = agents[: args.limit]
    elif not args.all:
        print("specify --all, --limit N, or --agent NAME"); sys.exit(1)

    # pre-flight
    assert os.path.isdir(CL), f"missing source {CL}"
    existing = set(os.listdir(PROF)) if os.path.isdir(PROF) else set()
    print(f"profiles dir : {PROF}")
    print(f"existing     : {sorted(existing)}")
    print(f"to build     : {len(agents)} -> {agents}\n")

    report = []
    for i, agent in enumerate(agents, 1):
        ap_path = os.path.join(CL, "agents", f"{agent}.md")
        if not os.path.isfile(ap_path):
            report.append((agent, "MISSING_AGENT_FILE", "")); continue
        fm, body = parse_agent(ap_path)
        skills = man["agents"][agent]["skills"]
        soul = make_soul(agent, fm, body, skills)
        desc = short_desc(fm)

        if args.dry_run:
            print("=" * 78)
            print(f"[{i}/{len(agents)}] {agent}  ({len(skills)} skills, tier={fm.get('model')})")
            print(f"description -> {desc}")
            print(f"SOUL bytes  -> {len(soul)}")
            if args.limit == 1 or args.agent:
                print("-" * 78); print(soul[:3000]); print("…" if len(soul) > 3000 else "")
            report.append((agent, "DRY_RUN", f"{len(skills)} skills, {len(soul)}B"))
            continue

        # 1. create profile (skip when it already exists — never re-create)
        pdir = os.path.join(PROF, agent)
        if os.path.isdir(pdir):
            status = "existed"
        else:
            rc, out = create_profile(agent, desc)
            status = "created" if rc == 0 else f"create_failed(rc={rc})"
            if rc != 0 and "already exists" in out.lower():
                status = "existed"
            if rc != 0 and status.startswith("create_failed"):
                report.append((agent, status, out[:200])); print(f"  ✗ {agent}: {out[:160]}"); continue

        os.makedirs(pdir, exist_ok=True)

        # 2. SOUL.md
        with open(os.path.join(pdir, "SOUL.md"), "w", encoding="utf-8") as f:
            f.write(soul)

        # 3. skills
        skdir = os.path.join(pdir, "skills")
        os.makedirs(skdir, exist_ok=True)
        n = 0
        for s in skills:
            src_s = os.path.join(CL, "skills", s)
            dst_s = os.path.join(skdir, s)
            if os.path.isdir(src_s):
                if os.path.isdir(dst_s): shutil.rmtree(dst_s)
                shutil.copytree(src_s, dst_s); n += 1

        # 4. rules + agent-memory
        os.makedirs(os.path.join(pdir, "agent-memory"), exist_ok=True)
        rdir = os.path.join(pdir, "rules"); os.makedirs(rdir, exist_ok=True)
        for rf in os.listdir(os.path.join(CL, "rules")):
            shutil.copy2(os.path.join(CL, "rules", rf), os.path.join(rdir, rf))

        report.append((agent, status, f"{n} skills, {len(soul)}B SOUL"))
        print(f"  ✓ {agent:26} {n:3} skills  {len(soul):>6}B SOUL  [{status}]")

    # summary
    ok = [r for r in report if r[1] in ("created", "existed", "DRY_RUN")]
    print(f"\n{'='*78}\nDONE: {len(ok)}/{len(agents)} ok")
    bad = [r for r in report if r not in ok]
    for a, s, d in bad: print(f"  ✗ {a}: {s} {d}")
    json.dump([{"agent": a, "status": s, "detail": d} for a, s, d in report],
              open(os.path.join(ROOT, "build/build_report.json"), "w"), indent=2)

if __name__ == "__main__":
    main()
