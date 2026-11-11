#!/usr/bin/env python3
"""
Fidelity audit: prove each Hermes profile is a faithful copy of its EvoNexus agent.

Checks per profile:
  1. SOUL completeness  — every line of the source agent body survives (after path rewrites)
  2. SOUL identity      — the agent's own name/role statement is present
  3. Skills exactness   — profile skills == manifest skills (no missing, no extra)
  4. Rules              — all 8 EvoNexus rules present and byte-identical
  5. agent-memory       — directory exists
  6. Shared context     — the preamble + language convention + working-context block present
"""
import hashlib, json, os, re, sys

ROOT = os.path.expanduser("~/projects/velox-hermes-nexus")
SRC  = os.path.join(ROOT, "gh-source")
CL   = os.path.join(SRC, ".claude")
PROF = os.path.expanduser("~/.hermes/profiles")

sys.path.insert(0, os.path.join(ROOT, "build"))
from build_profiles import parse_agent, rewrite, PREAMBLE   # reuse the exact same converter

def norm(s):
    return re.sub(r"\s+", " ", s).strip()

def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()

man   = json.load(open(os.path.join(ROOT, "build/manifest.json")))
agents = sorted(man["agents"])
evo_all = {x for v in man["agents"].values() for x in v["skills"]}

# rules baseline
rule_src = {f: md5(os.path.join(CL, "rules", f)) for f in os.listdir(os.path.join(CL, "rules"))}

rows = []
for agent in agents:
    fm, body = parse_agent(os.path.join(CL, "agents", f"{agent}.md"))
    soul_path = os.path.join(PROF, agent, "SOUL.md")
    r = {"agent": agent, "problems": []}

    if not os.path.isfile(soul_path):
        r["problems"].append("SOUL.md missing"); rows.append(r); continue
    soul = read(soul_path)
    soul_n = norm(soul)

    # ---- 1. SOUL completeness: every source line survives
    expected = rewrite(body)
    src_lines = [l for l in expected.split("\n") if len(norm(l)) >= 12]
    missing = [l for l in src_lines if norm(l) not in soul_n]
    r["src_lines"] = len(src_lines)
    r["missing_lines"] = len(missing)
    r["coverage"] = round(100 * (1 - len(missing) / max(len(src_lines), 1)), 2)
    if missing:
        r["problems"].append(f"{len(missing)} source lines dropped")
        r["sample_missing"] = [norm(l)[:90] for l in missing[:3]]

    # ---- 2. identity: the agent names itself
    m = re.search(r"You are \*\*([A-Za-z]+)\*\*", body)
    ident = m.group(1) if m else None
    r["identity"] = ident
    if ident and ident.lower() not in soul_n.lower():
        r["problems"].append(f"identity '{ident}' not found in SOUL")

    # ---- 3. skills exactness
    skd = os.path.join(PROF, agent, "skills")
    actual = set(os.listdir(skd)) if os.path.isdir(skd) else set()
    actual_evo = actual & evo_all
    want = set(man["agents"][agent]["skills"])
    miss_sk = want - actual_evo
    extra_sk = actual_evo - want
    r["skills_want"] = len(want)
    r["skills_have"] = len(actual_evo)
    if miss_sk: r["problems"].append(f"missing skills: {sorted(miss_sk)}")
    if extra_sk: r["problems"].append(f"extra skills: {sorted(extra_sk)}")

    # ---- 4. rules byte-identical
    rd = os.path.join(PROF, agent, "rules")
    if not os.path.isdir(rd):
        r["problems"].append("rules/ missing")
    else:
        bad_rules = [f for f, h in rule_src.items()
                     if not os.path.isfile(os.path.join(rd, f))
                     or md5(os.path.join(rd, f)) != h]
        if bad_rules: r["problems"].append(f"rules differ: {bad_rules}")

    # ---- 5. agent-memory
    if not os.path.isdir(os.path.join(PROF, agent, "agent-memory")):
        r["problems"].append("agent-memory/ missing")

    # ---- 6. shared blocks
    for label, needle in [
        ("preamble",   norm(PREAMBLE)[:80]),
        ("language",   "Egyptian Arabic"),
        ("context",    "EvoNexus source (read-only)"),
        ("skillslist", "Your skills ("),
    ]:
        if needle not in soul_n:
            r["problems"].append(f"missing shared block: {label}")

    rows.append(r)

# ---------------------------------------------------------------- report
clean = [r for r in rows if not r["problems"]]
dirty = [r for r in rows if r["problems"]]

print("=" * 78)
print("EVONEXUS -> HERMES  FIDELITY AUDIT")
print("=" * 78)
print(f"profiles audited        : {len(rows)}")
print(f"faithful (zero problems): {len(clean)}")
print(f"with problems           : {len(dirty)}")
print()
if rows:
    cov = [r.get("coverage", 0) for r in rows if "coverage" in r]
    print(f"SOUL source-line coverage: min {min(cov):.2f}%  avg {sum(cov)/len(cov):.2f}%  max {max(cov):.2f}%")
    tot_src = sum(r.get("src_lines", 0) for r in rows)
    tot_mis = sum(r.get("missing_lines", 0) for r in rows)
    print(f"source lines total       : {tot_src}   dropped: {tot_mis}")
print()

if dirty:
    print("── PROBLEMS ──")
    for r in dirty:
        print(f"  ✗ {r['agent']}")
        for p in r["problems"]:
            print(f"      - {p}")
        if r.get("sample_missing"):
            for s in r["sample_missing"]:
                print(f"        e.g. {s}")
else:
    print("✓ every profile is a faithful copy of its EvoNexus agent")

print()
print(f"{'agent':26} {'cov%':>6} {'src':>5} {'drop':>5} {'skills':>7} {'id':>10}  status")
for r in sorted(rows, key=lambda x: (x.get("coverage", 0), x["agent"])):
    st = "OK" if not r["problems"] else "PROBLEM"
    print(f"{r['agent']:26} {r.get('coverage',0):>6.2f} {r.get('src_lines',0):>5} "
          f"{r.get('missing_lines',0):>5} {r.get('skills_have',0):>3}/{r.get('skills_want',0):<3} "
          f"{str(r.get('identity'))[:10]:>10}  {st}")

json.dump(rows, open(os.path.join(ROOT, "build/fidelity_audit.json"), "w"), indent=2)
print(f"\n✓ audit -> {ROOT}/build/fidelity_audit.json")
