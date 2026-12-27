#!/usr/bin/env bash
# Sync the WSL build copy shared by Android and the community server.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$HOME/bscn-android-d89c2d90"
mkdir -p "$work/build"
test ! "$repo" -ef "$work"
scripts=src/assets/ba_data/python
rsync -a --checksum --no-times --exclude=.git --exclude=build --exclude=.cache --exclude=.venv --exclude=.bootstrap \
  --exclude=artifacts --exclude=.gradle --exclude=.cxx --exclude="/$scripts" "$repo/" "$work/"
# A stale asset wrapper would add its old package to the next build.
# Preserve generated files and back up displaced scripts outside the scan.
rsync -a --checksum --no-times --exclude=_generated --exclude=__pycache__ \
  --delete --backup --backup-dir="$work/build/previous-scripts" \
  "$repo/$scripts/" "$work/$scripts/"
