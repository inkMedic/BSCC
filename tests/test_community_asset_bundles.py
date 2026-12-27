"""Offline checks for a community build upgrading cached resources."""

import hashlib
import importlib.util
import json
from pathlib import Path
from unittest.mock import Mock

import pytest


@pytest.fixture
def assets(tmp_path, monkeypatch):
    path = Path(__file__).resolve().parents[1] / 'tools/community-android/ensure-assets.py'
    spec = importlib.util.spec_from_file_location('community_assets', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.root = tmp_path
    monkeypatch.setattr(module, 'current_scanned_apvernums', lambda root: ['1345', '1828'])
    monkeypatch.setattr(module, 'all_bundle_languages', lambda: ('eng',))
    return module


@pytest.mark.parametrize('form_factor,texture', [('mobile', 'mobile_v1'), ('headless', 'null')])
def test_pin_change_refreshes_once_and_checks_cached_data(assets, form_factor, texture):
    manifest = assets.root / f'.cache/asset_bundle/store-{form_factor}/manifest.json'
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({'asset_package_versions': {'953': {}}}))
    bucket = b'{"e":{}}'
    digest = hashlib.sha256(bucket).hexdigest()
    blob = assets.root / assets.assetdata_blob_path(digest)
    blob.parent.mkdir(parents=True)
    blob.write_bytes(bucket)

    def assemble(command, **kwargs):
        assert command[-2:] == ['--form-factor', form_factor]
        coords = {'language/eng': digest, f'textures/{texture}.gamma.regular': digest}
        packages = {num: {'flavor_manifests': coords} for num in ('1345', '1828')}
        manifest.write_text(json.dumps({'asset_package_versions': packages}))

    run = Mock(side_effect=assemble)
    assets.subprocess = Mock(run=run)
    assets.ensure_assets(form_factor)
    assets.ensure_assets(form_factor)
    blob.write_bytes(b'{"e":{}} ')
    with pytest.raises(RuntimeError, match='corrupt pinned resource'):
        assets.ensure_assets(form_factor)
    run.assert_called_once()
