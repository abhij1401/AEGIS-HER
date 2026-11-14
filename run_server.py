"""
AEGIS-HER Dashboard Entrypoint
Runs the live edge server and web dashboard.
"""

import sys
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import AlertConfig
from aegis.responder.app import run_dashboard_server

if __name__ == "__main__":
    host = AlertConfig.DASHBOARD_HOST
    port = AlertConfig.DASHBOARD_PORT
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    run_dashboard_server(host=host, port=port)
