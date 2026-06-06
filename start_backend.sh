#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────
#  DONE App — Backend Starter
#  Run this from the project root: ./start_backend.sh
# ─────────────────────────────────────────────────────────

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/backend"

echo ""
echo "  ██████╗  ██████╗ ███╗   ██╗███████╗"
echo "  ██╔══██╗██╔═══██╗████╗  ██║██╔════╝"
echo "  ██║  ██║██║   ██║██╔██╗ ██║█████╗  "
echo "  ██║  ██║██║   ██║██║╚██╗██║██╔══╝  "
echo "  ██████╔╝╚██████╔╝██║ ╚████║███████╗"
echo "  ╚═════╝  ╚═════╝ ╚═╝  ╚═══╝╚══════╝"
echo ""
echo "  To-Do Card Management App"
echo "  ─────────────────────────────────────"

# Check Python3
if ! command -v python3 &>/dev/null; then
  echo "  ❌  python3 not found. Install it: sudo apt install python3"
  exit 1
fi

# Install deps if needed
echo "  📦  Checking Python dependencies…"
pip install --break-system-packages --quiet flask flask-jwt-extended flask-cors bcrypt 2>/dev/null || true

echo "  🗄️   Initialising database…"
echo "  🚀  Starting Flask on http://localhost:5000"
echo ""
echo "  Press Ctrl+C to stop the server."
echo ""

python3 app.py
