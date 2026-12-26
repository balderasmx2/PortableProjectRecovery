#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case "${1-}" in
  panel) shift; exec /usr/bin/python3 -I -B panel.py "$@";;
  rc-*) exec /usr/bin/python3 -I -B recovery.py "$@";;
  *) exec .venv/bin/python -EsB recovery.py "$@";;
esac
