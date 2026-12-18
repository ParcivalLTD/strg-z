#!/usr/bin/env bash
# Between judges: clear the timeline. Real-account cleanup is added here as each wrapper lands.
set -euo pipefail
curl -fsS -X POST http://localhost:8000/api/reset && echo " journal cleared"
