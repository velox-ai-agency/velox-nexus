#!/usr/bin/env python3
"""Build the EvoNexus agent -> Hermes profile + skills mapping manifest."""
import json, os, re, sys

ROOT = os.path.expanduser("~/projects/velox-hermes-nexus")
SRC  = os.path.join(ROOT, "gh-source/.claude")
OUT  = os.path.join(ROOT, "build")

# ---------------------------------------------------------------- skills
def all_skills():
    d = os.path.join(SRC, "skills")
    return sorted(x for x in os.listdir(d) if os.path.isfile(os.path.join(d, x, "SKILL.md")))

ALL = all_skills()

# ---------------------------------------------------------------- mapping
# agent -> list of skill dirs it owns
M = {
 "apex-architect":  ["dev-deep-dive","dev-deep-interview","dev-plan","dev-trace","dev-verify",
                     "dev-visual-verdict","dev-external-context","dev-ask","obs-obsidian-cli",
                     "dev-sciomc"],
 "aria-hr":         [f"hr-{s}" for s in ["comp-analysis","draft-offer","interview-prep","onboarding",
                     "org-planning","people-report","performance-review","policy-lookup","recruiting-pipeline"]],
 "atlas-project":   [f"pm-{s}" for s in ["metrics-review","product-brainstorming","roadmap-update",
                     "stakeholder-update","synthesize-research","write-spec"]] + ["prod-review-todoist"],
 "bolt-executor":   ["dev-autopilot","dev-ralph","dev-ralplan","dev-learner","dev-remember",
                     "dev-sciomc","dev-cancel","dev-deepinit"],
 "canvas-designer": ["ai-image-creator","dev-visual-verdict","dev-skillify","obs-json-canvas"],
 "clawdia-assistant": [f"ops-{s}" for s in ["capacity-plan","change-request","compliance-tracking",
                     "process-doc","process-optimization","risk-assessment","runbook","status-report",
                     "vendor-review"]] + ["gog-calendar","gog-tasks","gog-followups","int-telegram",
                     "int-fathom","int-sync-meetings","salve","prod-good-morning","prod-end-of-day",
                     "prod-review-todoist","prod-memory-management","prod-trends"],
 "compass-planner": ["dev-plan","dev-ralplan","dev-deep-interview","pm-write-spec",
                     "pm-synthesize-research","dev-ask"],
 "dex-data":        [f"data-{s}" for s in ["analyze","build-dashboard","create-viz","explore",
                     "statistical-analysis","validate","write-query"]] + [f"db-{s}" for s in ["mongo","mysql","postgres","redis"]],
 "echo-analyst":    ["pm-synthesize-research","pm-metrics-review","prod-trends","dev-deep-interview",
                     "data-explore"],
 "flow-git":        ["dev-release","dev-trace","int-github-review","int-linear-review","dev-project-session-manager"],
 "flux-finance":    [f"fin-{s}" for s in ["audit-support","close-management","daily-pulse",
                     "financial-statements","journal-entry","journal-entry-prep","monthly-close-kickoff",
                     "reconciliation","sox-testing","variance-analysis","weekly-report"]],
 "grid-tester":     ["dev-ultraqa","dev-verify","dev-autopilot","dev-deepinit","dev-visual-verdict"],
 "hawk-debugger":   ["dev-deep-dive","dev-deep-interview","dev-trace","dev-verify","dev-ask"],
 "helm-conductor":  ["dev-team","dev-autopilot","dev-configure-notifications","manage-heartbeats",
                     "dev-project-session-manager","prod-dashboard","create-heartbeat"],
 "kai-personal-assistant": [f"gog-{s}" for s in ["calendar","email-draft","email-send","email-triage",
                     "followups","tasks"]] + ["int-todoist","int-telegram","int-sync-meetings",
                     "pulse-daily","prod-good-morning","prod-end-of-day"],
 "lens-reviewer":   ["dev-verify","dev-visual-verdict","dev-ccg","dev-ask","int-github-review","int-linear-review"],
 "lex-legal":       [f"legal-{s}" for s in ["brief","compliance-check","meeting-briefing","response",
                     "review-contract","risk-assessment","signature-request","triage-nda","vendor-check"]],
 "lumen-learning":  [f"learn-{s}" for s in ["capture","quiz","review","stats"]] +
                    [f"knowledge-{s}" for s in ["admin","browse","ingest","organize","query","summarize"]] +
                    [f"obs-{s}" for s in ["defuddle","json-canvas","obsidian-bases","obsidian-cli","obsidian-markdown"]],
 "mako-marketing":  [f"mkt-{s}" for s in ["autoresearch","brand-review","campaign-plan","competitive-brief",
                     "content-creation","draft-content","email-sequence","experiment","performance-report",
                     "quality-gate","seo-audit","seo-ops"]] + ["social-context","social-content-strategy",
                     "int-instagram","int-linkedin","int-youtube"],
 "mentor-courses":  ["learn-capture","learn-review","knowledge-organize","knowledge-summarize",
                     "dev-skillify","create-goal"],
 "mirror-retro":    ["pm-metrics-review","dev-remember","dev-trace","pm-stakeholder-update"],
 "nex-sales":       ["mkt-competitive-brief","mkt-campaign-plan","mkt-autoresearch","mkt-email-sequence",
                     "int-evo-crm","int-asaas","int-stripe","int-omie","int-bling","int-evolution-api"],
 "nova-product":    [f"prod-{s}" for s in ["activation-plan","dashboard","end-of-day","good-morning",
                     "memory-management","review-todoist","trends"]] +
                    ["pm-product-brainstorming","pm-write-spec","pm-roadmap-update","pm-metrics-review"],
 "oath-verifier":   ["dev-verify","dev-visual-verdict","dev-ask","dev-ultraqa"],
 "oracle":          [f"create-{s}" for s in ["agent","command","goal","heartbeat","integration","routine","ticket"]] +
                    [f"plugin-{s}" for s in ["health","install","list","marketplace","security-scan","uninstall","update"]] +
                    ["initial-setup","workspace-share","salve","trigger-registry","schedule-task",
                     "manage-heartbeats","dev-team","dev-mcp-setup","int-evolution-go"],
 "pixel-social-media": [f"social-{s}" for s in ["analytics-report","audience-growth-tracker","carousel-writer",
                     "content-calendar","content-pattern-analyzer","content-repurposer","content-strategy",
                     "context","hook-writer","instagram-report","linkedin-report","optimization-advisor",
                     "performance-analyzer","platform-strategy","post-writer","thread-writer","x-longform",
                     "youtube-report","yt-competitive"]] + ["int-instagram","int-linkedin","int-youtube"],
 "prism-scientist": [f"data-{s}" for s in ["analyze","build-dashboard","create-viz","explore",
                     "statistical-analysis","validate","write-query"]] + ["db-postgres","db-mysql"],
 "probe-qa":        ["dev-ultraqa","dev-verify","dev-deepinit","dev-visual-verdict","dev-ask"],
 "pulse-community": [f"pulse-{s}" for s in ["daily","faq-sync","monthly","weekly"]] +
                    [f"discord-{s}" for s in ["create-channel","get-messages","list-channels",
                     "manage-channel","send-message"]] + ["social-audience-growth-tracker"],
 "quill-writer":    ["knowledge-summarize","knowledge-organize","knowledge-query","dev-skillify",
                     "obs-obsidian-markdown","obs-json-canvas","obs-defuddle","create-ticket"],
 "raven-critic":    ["dev-verify","dev-visual-verdict","mkt-quality-gate","prod-review-todoist",
                     "dev-ask","dev-ccg"],
 "sage-strategy":   [f"sage-{s}" for s in ["competitive-analysis","okr-review","strategy-digest"]] +
                    ["pm-roadmap-update","pm-synthesize-research","mkt-competitive-brief","create-goal"],
 "scout-explorer":  ["dev-external-context","dev-deep-dive","dev-ask","dev-deepinit"],
 "scroll-docs":     ["dev-external-context","int-github-review","dev-ask","knowledge-query"],
 "trail-tracer":    ["dev-trace","dev-deep-interview","dev-deep-dive","dev-remember"],
 "vault-security":  ["dev-ccg","dev-verify","plugin-security-scan","dev-mcp-setup","dev-ask"],
 "zara-cs":         [f"cs-{s}" for s in ["customer-escalation","customer-research","draft-response",
                     "kb-article","ticket-triage"]] + ["int-telegram","create-ticket"],
 "zen-simplifier":  ["dev-ai-slop-cleaner","dev-verify","dev-visual-verdict"],
}

# ---------------------------------------------------------------- validate
bad = {}
for agent, skills in M.items():
    miss = [s for s in skills if s not in ALL]
    if miss: bad[agent] = miss
assigned = sorted({s for v in M.values() for s in v})
unassigned = [s for s in ALL if s not in assigned]
dup = {s: [a for a, v in M.items() if s in v] for s in assigned}
shared = {s: a for s, a in dup.items() if len(a) > 1}

print(f"agents defined      : {len(M)}")
print(f"total skills        : {len(ALL)}")
print(f"assigned (unique)   : {len(assigned)}")
print(f"UNASSIGNED          : {len(unassigned)}")
if unassigned: print("   ", unassigned)
print(f"BAD NAMES           : {len(bad)}")
for a, m in bad.items(): print(f"    {a}: {m}")
print()
print(f"shared across agents: {len(shared)}")
print()

# coverage per agent
print("── per-agent skill counts ──")
for a in sorted(M, key=lambda x: -len(set(M[x]))):
    print(f"  {a:26} {len(set(M[a])):3}")

# ---------------------------------------------------------------- manifest
manifest = {
  "source": {"repo": "https://github.com/evolution-foundation/evo-nexus",
             "commit": None, "local": SRC},
  "counts": {"agents": len(M), "skills": len(ALL), "assigned": len(assigned),
             "unassigned": len(unassigned), "shared": len(shared)},
  "unassigned": unassigned,
  "bad_names": bad,
  "agents": {a: {"skills": sorted(set(v)), "skill_count": len(set(v))} for a, v in M.items()},
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=2)
print(f"\n✓ manifest -> {OUT}/manifest.json")
