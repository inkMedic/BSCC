#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
# Reuse the existing resource cache and Python 3.14 toolchain.
work="$HOME/bscn-android-d89c2d90"
bash "$repo/scripts/sync-community-source.sh"
cd "$work"
export PATH="$work/.bootstrap/bin:$PATH"
make codegen VENV_LOCK=pconfig/requirements_build_lock.txt
.venv/bin/python tools/community-android/ensure-assets.py --form-factor headless
cmake -S ballisticakit-cmake -B build/community-headless -DHEADLESS=ON -DCOMMUNITY_PLUS=ON -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=g++
cmake --build build/community-headless --target ballisticakitbin -j "${BA_BUILD_JOBS:-6}"
runtime="$repo/artifacts/community/headless"
mkdir -p "$runtime/ba_data/python" "$runtime/python-site-packages"
cp build/community-headless/ballisticakit_headless "$runtime/ballisticakit_headless.new"
mv -f "$runtime/ballisticakit_headless.new" "$runtime/ballisticakit_headless"
# Use this checkout's wrappers and locked dependencies, even when the last
# Android stage predates the asset package changes or is absent entirely.
PYTHONPATH=tools .venv/bin/python -c 'import sys; from batools._bundlestage import sync_asset_bundle; sync_asset_bundle(".", sys.argv[1], "store-headless")' "$runtime"
rsync -a --delete --exclude=__pycache__ src/assets/ba_data/python/ "$runtime/ba_data/python/"
for package in bacommon efro; do
  rsync -a --exclude=__pycache__ "tools/$package/" "$runtime/ba_data/python/$package/"
done
site=.venv/lib/python3.14/site-packages
for package in urllib3 requests certifi idna charset_normalizer websockets; do
  rsync -a --delete --exclude=__pycache__ "$site/$package/" "$runtime/python-site-packages/$package/"
done
cp "$site/typing_extensions.py" "$runtime/python-site-packages/"
