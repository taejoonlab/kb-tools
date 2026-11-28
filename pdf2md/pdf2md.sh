#!/usr/bin/env bash
# pdf2md.sh - Linux / WSL2 wrapper for pdf2md.py
# Usage: bash pdf2md.sh [DIR] [-o OUT_DIR] [--format jpg|png] [--dpi 150] [--min-size 300] [--lite] [--force]
# Python selection: $PDF2MD_PYTHON, else ./.venv/bin/python (next to this script), else python3.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -n "${PDF2MD_PYTHON:-}" ]; then
  PY="$PDF2MD_PYTHON"
elif [ -x "$here/.venv/bin/python" ]; then
  PY="$here/.venv/bin/python"
else
  PY="$(command -v python3 || command -v python || true)"
fi

if [ -z "$PY" ]; then
  echo "error: python3 not found (Ubuntu: sudo apt install python3 python3-venv)" >&2
  exit 1
fi

if ! "$PY" -c 'import pymupdf4llm' 2>/dev/null; then
  cat >&2 <<EOF
error: pymupdf4llm is not installed for $PY

Recent Ubuntu/Debian block system-wide pip installs (PEP 668), so use a venv next to this script
(needs: sudo apt install python3-venv  -- or use uv: https://docs.astral.sh/uv/):
  python3 -m venv "$here/.venv"
  "$here/.venv/bin/pip" install pymupdf4llm
  # optional, for scanned PDFs:
  "$here/.venv/bin/pip" install rapidocr
EOF
  exit 1
fi

# -I: isolated mode (do not import code from the PDF folder); -X utf8: UTF-8 I/O regardless of locale
exec "$PY" -I -X utf8 "$here/pdf2md.py" "$@"
