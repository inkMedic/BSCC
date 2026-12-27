"""Exercise lobby name selection without starting native scenes or assets."""

import ast
import logging
from pathlib import Path
import sys
import types
from unittest.mock import Mock

import pytest


@pytest.fixture
def chooser(monkeypatch):
    # Run the actual chooser methods with lightweight engine dependencies.
    path = Path(__file__).resolve().parents[1] / 'src/assets/ba_data/python/bascenev1/_lobby.py'
    tree = ast.parse(path.read_text())
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Chooser')
    methods = [node for node in cls.body if isinstance(node, ast.FunctionDef)
               and node.name in ('reload_profiles', '_select_initial_profile', '_getname')]
    plus = types.SimpleNamespace(
        community_online=True, get_v1_account_state=lambda: 'signed_out',
        get_v1_account_display_string=lambda full: '真实昵称',
    )
    stored = {'__account__': {'character': 'Spaz'}, '旧昵称': {'character': 'Spaz'}}
    app = types.SimpleNamespace(
        plus=plus, config={'Player Profiles': stored},
        classic=types.SimpleNamespace(
            spaz_appearances={'Spaz': object()},
            lobby_account_profile_device_id=None, lobby_random_profile_index=0,
        ),
        env=types.SimpleNamespace(variant=types.SimpleNamespace()),
    )
    class Variant:
        ARCADE = object()
        DEMO = object()
    app.env.variant = Variant()
    scene = types.ModuleType('bascenev1')
    scene._commonassets = scene._classicassets = None
    monkeypatch.setitem(sys.modules, 'bascenev1', scene)
    namespace = {'babase': types.SimpleNamespace(app=app, shorten_name_text=lambda name, limit: name),
                 'logging': logging, 'bdep': types.SimpleNamespace(IN_GAME_NAME_MAX_CHARS=10)}
    exec(compile(ast.Module(body=methods, type_ignores=[]), str(path), 'exec'), namespace)
    device = types.SimpleNamespace(
        is_remote_client=False, is_test_input=False, is_controller_app=False,
        name='Touch', unique_identifier='1', id=1,
        get_default_player_name=lambda: '随机名字',
        get_v1_account_name=Mock(return_value='localhost'),
    )
    obj = types.SimpleNamespace(
        _sessionplayer=types.SimpleNamespace(inputdevice=device),
        lobby=types.SimpleNamespace(character_names_local_unlocked=['Spaz'],
                                    fixed_profiles=None),
        _apply_cloud_profiles=lambda *args, **kwargs: None,
        _profilename='__account__', _sanitize_name=lambda name: name,
    )
    for name in ('reload_profiles', '_select_initial_profile', '_getname'):
        setattr(obj, name, types.MethodType(namespace[name], obj))
    return obj, app, device, stored


def test_guest_only_offers_random_name_without_deleting_saved_profiles(chooser):
    obj, app, device, stored = chooser
    app.config['Default Player Profiles'] = {'Touch 1': '__account__'}
    obj.reload_profiles()
    assert obj._profilenames == ['_random']
    obj._profileindex = obj._select_initial_profile()
    assert obj._getname() == '随机名字'
    assert set(stored) == {'__account__', '旧昵称'}
    device.get_v1_account_name.assert_not_called()


def test_signed_in_account_uses_current_nickname(chooser):
    obj, app, device, _ = chooser
    app.plus.get_v1_account_state = lambda: 'signed_in'
    obj.reload_profiles()
    obj._profileindex = obj._select_initial_profile()
    assert obj._profilenames[obj._profileindex] == '__account__'
    assert obj._getname() == '真实昵称'
    assert obj._getname(full=True) == '真实昵称'
    device.get_v1_account_name.assert_not_called()
    # Logging out after selection must not reveal a device name either.
    app.plus.get_v1_account_state = lambda: 'signed_out'
    assert obj._getname() == '随机名字'
    obj.reload_profiles()
    assert obj._profilenames == ['_random']


def test_remote_account_name_is_not_replaced_by_host_identity(chooser):
    obj, _, device, stored = chooser
    device.is_remote_client = True
    device.get_player_profiles = lambda: stored.copy()
    device.get_classic_purchases = lambda: None
    device.get_v1_account_name.return_value = '远程昵称'
    obj.reload_profiles()
    obj._profileindex = obj._select_initial_profile()
    assert obj._getname() == '远程昵称'
