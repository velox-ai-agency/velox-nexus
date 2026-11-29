#!/usr/bin/env bash
# =============================================================================
#  Velox-Hermes-Nexus installer — deploys the 38-agent Velox-Hermes-Nexus roster into Hermes.
#
#  Usage:
#     ./install-nexus.sh                 # install from the package/ next to this script
#     ./install-nexus.sh --prefix DIR    # install from a custom package dir
#     ./install-nexus.sh --dry-run       # show what would happen, change nothing
#     ./install-nexus.sh --force         # overwrite existing profiles
#
#  Layout it produces:
#     ~/.hermes/profiles/<agent>/   SOUL.md + skills/ + rules/ + agent-memory/
#     ~/.hermes/nexus/              config/ rules/ templates/ ADWs/ skills/ workspace/
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKG="$SCRIPT_DIR"
DRY=0
FORCE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --prefix) PKG="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option: $1"; exit 1 ;;
  esac
done

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
PROFILES="$HERMES_HOME/profiles"
NEXUS="$HERMES_HOME/nexus"

c_ok()   { printf '\033[32m✓\033[0m %s\n' "$1"; }
c_info() { printf '\033[36m·\033[0m %s\n' "$1"; }
c_warn() { printf '\033[33m!\033[0m %s\n' "$1"; }
c_err()  { printf '\033[31m✗\033[0m %s\n' "$1"; }
run()    { if [[ $DRY -eq 1 ]]; then echo "  [dry] $*"; else "$@"; fi; }

# Merge shipped kanban defaults into an existing profile config without
# clobbering the user's settings. Copy wholesale only when no config exists.
install_profile_config() {
  local src="$1" dst="$2"
  [[ -f "$src" ]] || return 0
  if [[ $DRY -eq 1 ]]; then echo "  [dry] merge $src -> $dst"; return 0; fi
  "$PY" - "$src" "$dst" <<'PYEOF'
import re, sys
src, dst = sys.argv[1], sys.argv[2]
shipped = open(src).read()
try:
    current = open(dst).read()
except FileNotFoundError:
    open(dst, "w").write(shipped)
    sys.exit(0)
if re.search(r"(?m)^kanban:", current):
    for key, val in (("dispatch_in_gateway", "true"), ("auto_decompose", "true")):
        pattern = r"(?m)^(\s*" + key + r"\s*:).*$"
        if re.search(pattern, current):
            current = re.sub(pattern, r"\1 " + val, current, count=1)
        else:
            current = re.sub(r"(?m)^(kanban:.*)$", lambda m: m.group(1) + "\n  " + key + ": " + val, current, count=1)
else:
    current += "\nkanban:\n  dispatch_in_gateway: true\n  auto_decompose: true\n"
open(dst, "w").write(current)
PYEOF
}

echo
echo "════════════════════════════════════════════════"
echo "  Velox-Hermes-Nexus installer — 38-agent Velox-Hermes-Nexus roster for Hermes"
echo "════════════════════════════════════════════════"
echo

# ---------------------------------------------------------------- preflight
[[ -d "$PKG/profiles" ]] || { c_err "package not found at $PKG/profiles"; exit 1; }
[[ -f "$PKG/meta/skill-map.json" ]] || { c_err "missing $PKG/meta/skill-map.json"; exit 1; }

VERSION="$(cat "$PKG/meta/VERSION" 2>/dev/null || echo unknown)"
c_info "package version : $VERSION"
c_info "hermes home     : $HERMES_HOME"

HERMES_BIN="$(command -v hermes || true)"
if [[ -z "$HERMES_BIN" ]]; then
  c_warn "hermes CLI not on PATH — profiles will be laid down as files only"
else
  c_info "hermes CLI      : $HERMES_BIN ($($HERMES_BIN --version 2>/dev/null | head -1 || echo '?'))"
fi

# python is required for the skill materialisation step
PY="$(command -v python3 || true)"
[[ -n "$PY" ]] || { c_err "python3 is required"; exit 1; }

AGENT_COUNT="$(ls -1 "$PKG/profiles" | wc -l | tr -d ' ')"
c_info "agents to deploy: $AGENT_COUNT"
echo

# ---------------------------------------------------------------- 1. nexus home
echo "── 1/5  Nexus home ($NEXUS)"
run mkdir -p "$NEXUS"
# Preserve an existing workspace.yaml (it holds the user's business info) BEFORE
# copying, otherwise the copy clobbers it and the guard below always fires.
if [[ -f "$NEXUS/config/workspace.yaml" && $DRY -eq 0 ]]; then
  cp "$NEXUS/config/workspace.yaml" "$NEXUS/config/workspace.yaml.bak"
  c_warn "existing workspace.yaml backed up to workspace.yaml.bak"
fi
for sub in config rules templates ADWs skills workspace memory handoffs agent-memory; do
  [[ -d "$PKG/nexus/$sub" ]] && run cp -R "$PKG/nexus/$sub" "$NEXUS/"
done
if [[ -f "$NEXUS/config/workspace.yaml.bak" && $DRY -eq 0 ]]; then
  cp "$NEXUS/config/workspace.yaml.bak" "$NEXUS/config/workspace.yaml"
  c_ok "your workspace.yaml restored (package default at workspace.yaml.new)"
  cp "$PKG/nexus/config/workspace.yaml" "$NEXUS/config/workspace.yaml.new"
fi
c_ok "nexus home ready"

# ---------------------------------------------------------------- 2. profiles
echo
echo "── 2/5  Profiles ($PROFILES)"
run mkdir -p "$PROFILES"
created=0; skipped=0

for pdir in "$PKG"/profiles/*/; do
  agent="$(basename "$pdir")"
  dest="$PROFILES/$agent"

  if [[ -d "$dest" && $FORCE -eq 0 ]]; then
    skipped=$((skipped+1))
    # still refresh SOUL + rules so upgrades land
    run cp "$pdir/SOUL.md" "$dest/SOUL.md" 2>/dev/null || true
    [[ -d "$pdir/rules" ]] && run cp -R "$pdir/rules" "$dest/" 2>/dev/null || true
    [[ -f "$pdir/profile.yaml" ]] && run cp "$pdir/profile.yaml" "$dest/profile.yaml" 2>/dev/null || true
    install_profile_config "$pdir/config.yaml" "$dest/config.yaml"
    continue
  fi

  # description: prefer profile.yaml (single source of truth); fall back to SOUL head only if missing
  if [[ -f "$pdir/profile.yaml" ]]; then
    desc="$(sed -n 's/^description:[[:space:]]*//p' "$pdir/profile.yaml" | head -n 1)"
    [[ "$desc" == \"*\" ]] && desc="${desc:1:${#desc}-2}"
  else
    desc="$(head -c 180 "$pdir/SOUL.md" | tr '\n' ' ')"
  fi

  # create via CLI when available (seeds Hermes built-in skills), else raw mkdir
  if [[ -n "$HERMES_BIN" ]]; then
    if [[ $DRY -eq 1 ]]; then
      echo "  [dry] hermes profile create $agent --clone"
    else
      "$HERMES_BIN" profile create "$agent" --clone --description \
        "$desc" >/dev/null 2>&1 || true
    fi
  fi
  run mkdir -p "$dest" "$dest/skills" "$dest/agent-memory"

  run cp "$pdir/SOUL.md" "$dest/SOUL.md"
  [[ -d "$pdir/rules" ]] && run cp -R "$pdir/rules" "$dest/"
  [[ -d "$pdir/agent-memory" ]] && run cp -R "$pdir/agent-memory" "$dest/" 2>/dev/null || true
  [[ -f "$pdir/profile.yaml" ]] && run cp "$pdir/profile.yaml" "$dest/profile.yaml" 2>/dev/null || true
  install_profile_config "$pdir/config.yaml" "$dest/config.yaml"

  created=$((created+1))
done
c_ok "profiles: $created created/refreshed, $skipped already present"

# ---------------------------------------------------------------- 3. skills
echo
echo "── 3/5  Materialising Velox-Hermes-Nexus skills from the shared library"
if [[ $DRY -eq 1 ]]; then
  echo "  [dry] python3 materialise_skills.py"
else
  "$PY" - "$PKG" "$PROFILES" "$NEXUS" <<'PYEOF'
import json, os, shutil, sys
pkg, profiles, nexus = sys.argv[1], sys.argv[2], sys.argv[3]
sm = json.load(open(os.path.join(pkg, "meta", "skill-map.json")))
lib = os.path.join(nexus, "skills")
placed = missing = 0
for agent, skills in sm.items():
    dst_root = os.path.join(profiles, agent, "skills")
    os.makedirs(dst_root, exist_ok=True)
    for s in skills:
        src = os.path.join(lib, s)
        dst = os.path.join(dst_root, s)
        if not os.path.isdir(src):
            missing += 1; continue
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        placed += 1
print(f"  placed {placed} skill copies ({missing} missing from library)")
PYEOF
fi
c_ok "skills materialised"

# ---------------------------------------------------------------- 4. dashboard
echo
echo "── 4/5  Nexus dashboard plugin"
if [[ -d "$PKG/nexus/dashboard-plugin/nexus" ]]; then
  run mkdir -p "$HERMES_HOME/plugins/nexus"
  run cp -R "$PKG/nexus/dashboard-plugin/nexus/." "$HERMES_HOME/plugins/nexus/"
  c_ok "plugin files copied to $HERMES_HOME/plugins/nexus"
  c_warn "enable it: add 'nexus' under plugins.enabled in $HERMES_HOME/config.yaml"
else
  c_warn "no dashboard plugin in package — skipped"
fi

# ---------------------------------------------------------------- 5. kanban
echo
echo "── 5/5  Kanban board"
if [[ -n "$HERMES_BIN" ]]; then
  if [[ $DRY -eq 1 ]]; then
    echo "  [dry] hermes kanban create velox-nexus"
  else
    "$HERMES_BIN" kanban create velox-nexus --name "Velox-Nexus Work" >/dev/null 2>&1 \
      && c_ok "board 'velox-nexus' ready" \
      || c_info "board 'velox-nexus' already exists"
  fi
else
  c_info "skipped (no hermes CLI)"
fi

# ---------------------------------------------------------------- done
echo
echo "════════════════════════════════════════════════"
c_ok "Velox-Hermes-Nexus installed"
echo "════════════════════════════════════════════════"
echo
echo "  Next:"
echo "    1. Edit  $NEXUS/config/workspace.yaml   (owner, company, language, timezone)"
echo "    2. Enable the dashboard tab:  add 'nexus' to plugins.enabled in $HERMES_HOME/config.yaml"
echo "    3. Start Hermes and talk to Oracle — it runs the onboarding:"
echo "         hermes --profile oracle"
echo
echo "  Update later:  re-run this script (existing profiles are preserved)"
echo
