#!/usr/bin/env python3
"""
Build the portable Nexus package (deduplicated).

Design:
  - Hermes built-in skills are NOT shipped — `hermes profile create` provides them.
  - EvoNexus skills ship ONCE in nexus/skills/ and are mapped per-agent via
    meta/skill-map.json; the installer materializes them into each profile.
  - Per-profile payload = SOUL.md + rules/ + agent-memory/ only.

Produces:
  package/
  ├── profiles/<agent>/{SOUL.md, rules/, agent-memory/}
  ├── nexus/{skills/, rules/, templates/, ADWs/, config/, dashboard-plugin/, memory/}
  └── meta/{manifest.json, skill-map.json, VERSION}
"""
import json, os, shutil, time

BUILD = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BUILD)
SRC_REPO = os.path.join(ROOT, "gh-source")
PKG = os.path.join(ROOT, "package")
HERMES_PROFILES = os.path.expanduser("~/.hermes/profiles")

def copytree(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

def main():
    man = json.load(open(os.path.join(BUILD, "manifest.json")))
    agents = sorted(man["agents"])
    print(f"agents: {len(agents)}")

    # ---- profiles: SOUL + rules + agent-memory only (no skills) ----
    print("\n== profiles (dedup) ==")
    ok = 0
    for a in agents:
        s = os.path.join(HERMES_PROFILES, a)
        d = os.path.join(PKG, "profiles", a)
        if not os.path.isdir(s):
            print(f"  MISSING {a}"); continue
        os.makedirs(d, exist_ok=True)
        shutil.copy2(os.path.join(s, "SOUL.md"), os.path.join(d, "SOUL.md"))
        for sub in ("rules", "agent-memory"):
            ss = os.path.join(s, sub)
            if os.path.isdir(ss):
                copytree(ss, os.path.join(d, sub))
        os.makedirs(os.path.join(d, "skills"), exist_ok=True)  # filled by installer
        ok += 1
    print(f"  {ok}/{len(agents)} profiles")

    # ---- skill map: agent -> evonexus skills ----
    print("\n== skill map ==")
    skill_map = {a: sorted(man["agents"][a]["skills"]) for a in agents}
    meta = os.path.join(PKG, "meta"); os.makedirs(meta, exist_ok=True)
    json.dump(skill_map, open(os.path.join(meta, "skill-map.json"), "w"), indent=2)
    allsk = sorted({s for v in skill_map.values() for s in v})
    print(f"  agents: {len(skill_map)}  unique skills: {len(allsk)}")

    # ---- nexus home ----
    print("\n== nexus home ==")
    n = os.path.join(PKG, "nexus"); os.makedirs(n, exist_ok=True)

    sk_src = os.path.join(SRC_REPO, ".claude", "skills")
    if os.path.isdir(sk_src):
        os.makedirs(os.path.join(n, "skills"), exist_ok=True)
        missing = []
        for s in allsk:
            ss = os.path.join(sk_src, s)
            if os.path.isdir(ss):
                copytree(ss, os.path.join(n, "skills", s))
            else:
                missing.append(s)
        print(f"  skills shipped: {len(os.listdir(os.path.join(n,'skills')))}")
        if missing:
            print(f"  NOT in repo: {missing}")

    for sub, srcsub in (("rules", ".claude/rules"), ("templates", ".claude/templates")):
        src = os.path.join(SRC_REPO, srcsub)
        if os.path.isdir(src):
            os.makedirs(os.path.join(n, sub), exist_ok=True)
            for f in os.listdir(src):
                s = os.path.join(src, f); d = os.path.join(n, sub, f)
                copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)
            print(f"  {sub}: {len(os.listdir(src))}")

    ad = os.path.join(SRC_REPO, "ADWs")
    if os.path.isdir(ad):
        copytree(ad, os.path.join(n, "ADWs"))
        print(f"  ADWs: {sum(len(f) for _,_,f in os.walk(os.path.join(n,'ADWs')))} files")

    cfg = os.path.join(SRC_REPO, "config")
    os.makedirs(os.path.join(n, "config"), exist_ok=True)
    if os.path.isdir(cfg):
        for f in os.listdir(cfg):
            shutil.copy2(os.path.join(cfg, f), os.path.join(n, "config", f))
        print(f"  config: {sorted(os.listdir(os.path.join(n,'config')))}")

    dp = os.path.join(ROOT, "dashboard-plugin")
    if os.path.isdir(dp):
        copytree(dp, os.path.join(n, "dashboard-plugin"))
        print("  dashboard-plugin copied")

    # ---- avatars ----
    av_src = os.path.join(ROOT, "dashboard-plugin/avatar")
    if os.path.isdir(av_src):
        copytree(av_src, os.path.join(n, "dashboard-plugin/avatar"))
        print(f"  avatars: {len(os.listdir(av_src))}")

    mem = os.path.join(SRC_REPO, "memory")
    if os.path.isdir(mem):
        copytree(mem, os.path.join(n, "memory"))
        print("  memory seed copied")

    # ---- meta ----
    shutil.copy2(os.path.join(BUILD, "manifest.json"), os.path.join(meta, "manifest.json"))
    v = time.strftime("%Y.%m.%d")
    open(os.path.join(meta, "VERSION"), "w").write(v + "\n")
    print(f"\n  VERSION {v}")

    for base, dirs, _ in os.walk(PKG):
        for d in list(dirs):
            if d == "__pycache__":
                shutil.rmtree(os.path.join(base, d)); dirs.remove(d)

    total = sum(len(f) for _, _, f in os.walk(PKG))
    print(f"\n== DONE ==\n  files: {total}\n  path:  {PKG}")

if __name__ == "__main__":
    main()
