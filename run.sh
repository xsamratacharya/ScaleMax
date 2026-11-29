#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"

for python in python3.12 python3.11 python3.13 python3.10 python3; do
  if command -v "$python" >/dev/null 2>&1 &&
     "$python" -c 'import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 13)))'; then
    exec "$python" bootstrap.py "$@"
  fi
done

echo "ScaleMax needs Python 3.10 to 3.13 with venv support. Python 3.12 is recommended." >&2
exit 1
