#!/usr/bin/env bash
# Install the Nexus dashboard plugin into ~/.hermes/plugins/nexus/
# Usage: bash install-nexus-plugin.sh
# No root needed. Requires Hermes dashboard (port 9119).

set -euo pipefail

PLUGIN_SRC="$(cd "$(dirname "$0")/.." && pwd)"
PLUGIN_DST="${HOME}/.hermes/plugins/nexus"
HERMES_BIN="${HERMES_BIN:-${HOME}/.hermes/hermes-agent/.hermes/bin/hermes}"

echo "═══ Installing Nexus plugin ════"
echo "  source:  $PLUGIN_SRC"
echo "  dest:    $PLUGIN_DST"
echo "  hermes:  $HERMES_BIN"

# 1. Copy files (preserve the dashboard/ layout)
mkdir -p "$PLUGIN_DST"
cp -r "${PLUGIN_SRC}/dashboard/"* "$PLUGIN_DST/"
echo "✓ Files installed"

# 2. Enable the plugin in Hermes config (idempotent)
if [ -f "${HOME}/.hermes/config.yaml" ]; then
    # Add 'nexus' to plugins.enabled if not present
    if ! grep -qE "^\s*- nexus\s*$" "${HOME}/.hermes/config.yaml" 2>/dev/null; then
        # Use Python (Hermes's own interpreter) to edit the YAML safely
        HP=$(ls -d "${HOME}/.hermes/tools/python-3"*/bin/python3 2>/dev/null | head -1)
        if [ -n "$HP" ]; then
            "$HP" - << 'PYEOF'
import sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".hermes/hermes-agent"))
from hermes_cli.config import load_config, save_config
cfg = load_config()
enabled = cfg.setdefault("plugins", {}).setdefault("enabled", [])
if "nexus" not in enabled:
    enabled.append("nexus")
save_config(cfg)
print("✓ Plugin enabled in config.yaml")
PYEOF
        fi
    else
        echo "✓ Plugin already enabled in config.yaml"
    fi
fi

# 3. Prompt for dashboard auth setup
echo
read -rp "  Do you want to set up dashboard password auth now? [Y/n] " -n1 setup_auth
echo
if [[ ! "$setup_auth" =~ ^[Nn]$ ]]; then
    echo "  Running: hermes dashboard setup-auth"
    "$HERMES_BIN" dashboard setup-auth || echo "  ⚠ setup-auth failed — run it manually later"
fi

echo
echo "═══ Installation complete ════"
echo "  Restart the dashboard: hermes dashboard --insecure --skip-build"
echo "  Then open: http://127.0.0.1:9119/nexus"
