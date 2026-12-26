#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt -r requirements-mcp.txt
.venv/bin/python -B -c 'import recovery_mcp, artwork, studio_case; print("Local MCP command:", recovery_mcp.Path("recovery-mcp").resolve())'
