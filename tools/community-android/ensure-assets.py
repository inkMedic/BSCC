"""Reuse matching community bundles and reassemble after upstream pin changes."""
import argparse
from pathlib import Path
import hashlib
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'tools'))
from batools._bundlestage import (
    assetdata_blob_path, collect_bundle_hashes, verify_bundle_assembled_for_project,
    _verify_builtin_package_bundled,
)
from batools.assetbundleprofiles import (
    NATIVE_TEXTURE_PROFILE_BY_FORM_FACTOR, all_bundle_languages, current_scanned_apvernums,
)
from efro.error import CleanError


def ensure_assets(form_factor: str) -> None:
    profile = f'store-{form_factor}'
    manifest_path = root / '.cache/asset_bundle' / profile / 'manifest.json'
    expected = set(current_scanned_apvernums(str(root)))
    texture = NATIVE_TEXTURE_PROFILE_BY_FORM_FACTOR[form_factor]
    coords = {f'language/{language}' for language in all_bundle_languages()}
    coords.add(f'textures/{texture}.gamma.regular')

    def matches() -> bool:
        if not manifest_path.is_file():
            return False
        packages = json.loads(manifest_path.read_text())['asset_package_versions']
        if set(packages) != expected or not all(
            coords.issubset(pkg['flavor_manifests']) for pkg in packages.values()
        ):
            return False
        verify_bundle_assembled_for_project(str(root), profile)
        _verify_builtin_package_bundled(str(root), profile, str(manifest_path))
        return True

    try:
        cached = matches()
    except CleanError:
        cached = False
    if not cached:
        subprocess.run(
            [str(root / 'tools/pcommand'), 'asset_bundle_build', 'store',
             '--form-factor', form_factor], cwd=root, check=True,
        )
        if not matches():
            raise RuntimeError(f'Assembled {profile} does not match the required resources')
    hashes = collect_bundle_hashes(str(root), str(manifest_path))
    for digest in hashes:
        path = root / assetdata_blob_path(digest)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f'Missing or corrupt pinned resource: {path}')
    print(f'PASS: {profile}, {len(expected)} fixed resource packages, {len(hashes)} verified blobs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--form-factor', choices=('mobile', 'headless'), default='mobile')
    ensure_assets(parser.parse_args().form_factor)
