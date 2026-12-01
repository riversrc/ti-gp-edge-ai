#!/bin/bash
# Board setup: checks the python packages and installs the systemd service.
# ./setup.sh               packages + service
# ./setup.sh --no-service  packages only
# Missing packages: tries opkg, then wheels/, then pip.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SERVICE=gp-edge-ai.service
log() { echo "[setup] $*"; }

have() { python3 -c "import $1" >/dev/null 2>&1; }

install_pkg() {  # import name, opkg name, pip name
    if have "$1"; then
        log "$1: already installed"
        return
    fi
    if command -v opkg >/dev/null 2>&1; then
        log "$1: trying opkg ($2)"
        opkg install "$2" >/dev/null 2>&1 || true
        have "$1" && return
    fi
    if ls "$ROOT"/wheels/*.whl >/dev/null 2>&1; then
        log "$1: trying wheels/"
        pip3 install --no-index --find-links "$ROOT/wheels" "$3" || true
        have "$1" && return
    fi
    log "$1: trying pip (needs internet)"
    pip3 install "$3" || true
    have "$1" || { log "ERROR: could not install $3"; exit 1; }
}

log "Python: $(python3 --version)"
install_pkg numpy python3-numpy numpy
install_pkg yaml python3-pyyaml pyyaml
install_pkg onnxruntime onnxruntime onnxruntime

python3 - <<'EOF'
import numpy, onnxruntime, yaml
print("[setup] numpy", numpy.__version__, "| onnxruntime", onnxruntime.__version__,
      "| providers", onnxruntime.get_available_providers(), "| pyyaml", yaml.__version__)
EOF

if [ "${1:-}" = "--no-service" ]; then
    log "Skipping the service. Start by hand with ./run.sh"
    exit 0
fi

if ! command -v systemctl >/dev/null 2>&1; then
    log "No systemd here. Start by hand with ./run.sh"
    exit 0
fi

sed "s#{{ROOT}}#$ROOT#g" "$ROOT/scripts/systemd/$SERVICE.template" > "/etc/systemd/system/$SERVICE"
systemctl daemon-reload
systemctl enable --now "$SERVICE"
log "Service installed and started. Logs: journalctl -u $SERVICE -f"
log "Open http://<board-ip>:8080 in a browser."
