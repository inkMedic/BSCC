"""Explicit engine/transport fixtures for worker scheduling and cancellation."""
import importlib.util
import queue
import re
import sys
import threading
import time
import types
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qsl, urlsplit

import pytest

from community_backend.schemas import Compatibility


PYTHON = Path(__file__).resolve().parents[2] / 'src/assets/ba_data/python'


@pytest.fixture(autouse=True)
def engine_build(monkeypatch):
    # The backend also supports Python 3.13, which cannot import the
    # engine's Python 3.14 modules with deferred type annotations.
    source = (PYTHON / 'baenv.py').read_text(encoding='utf-8')
    match = re.search(r'^TARGET_BALLISTICA_BUILD = (\d+)$', source, re.MULTILINE)
    assert match is not None
    env = types.SimpleNamespace(TARGET_BALLISTICA_BUILD=int(match[1]))
    monkeypatch.setitem(sys.modules, 'baenv', env)


def test_directory_join_and_account_ui():
    package = types.ModuleType('baplus')
    package.__path__ = [str(PYTHON / 'baplus')]
    native = Mock()
    classic = types.SimpleNamespace()
    app = types.SimpleNamespace(config={'Player Profiles': {}}, classic=classic)
    modules = {
        'babase': types.SimpleNamespace(app=app),
        '_baclassic': native,
        '_baplus': types.ModuleType('_baplus'),
        'baplus': package,
        'baplus._community': types.SimpleNamespace(
            CommunityPlusAppSubsystem=object, OfflineAccounts=object),
    }
    with patch.dict(sys.modules, modules):
        from baplus._community_online import CommunityOnlinePlus

        plus = CommunityOnlinePlus.__new__(CommunityOnlinePlus)
        plus._join_generation = 0
        plus.request = Mock()
        plus.query_servers(None)
        url = urlsplit(plus.request.call_args.args[1])
        assert url.path == '/v1/servers'
        compat = Compatibility().model_dump()
        assert dict(parse_qsl(url.query)) == {k: str(v) for k, v in compat.items()}
        plus.prepare_join(dict(server_id='server', instance_id='instance'), None)
        join = plus.request.call_args.args[2]
        assert {k: join[k] for k in compat} == compat

        plus.user = {'uid': 'test'}
        plus.apply_economy(dict(
            player_profiles={}, purchases=[],
            wallet=dict(tokens=3, tickets=4, gold_pass=False),
            league=dict(points=10, games=0),
        ))
        values = native.set_root_ui_account_values.call_args.kwargs
        assert values['tokens'] == 3 and 'store_style' not in values
        native.set_root_ui_store_decoration.assert_called_once_with(depiction='')
        native.set_have_live_account_values.assert_called_once_with(True)


@pytest.mark.parametrize(('host_present', 'capacity'), [(False, 8), (True, 7)])
def test_party_capacity_counts_only_playable_hosts(tmp_path, monkeypatch, host_present, capacity):
    package = types.ModuleType('baplus')
    package.__path__ = [str(PYTHON / 'baplus')]
    roster = [{'client_id': 5, 'players': [{}, {}]}]
    if host_present:
        roster.append({'client_id': -1})
    scene = Mock()
    scene.get_game_roster.return_value = roster
    scene.get_public_party_enabled.return_value = True
    native = Mock()
    native.party_state.return_value = (1, len(roster), 8, 2, 10, 'Test')
    monkeypatch.setenv('COMMUNITY_SERVER_ID', 'test')
    monkeypatch.setenv('COMMUNITY_CONFIG_DIR', str(tmp_path))
    with patch.dict(sys.modules, {
        'babase': types.ModuleType('babase'), '_baplus': native,
        'baplus': package, 'bascenev1': scene,
    }):
        from baplus._community_server import CommunityServer

        server = CommunityServer()
        server.snapshot()
        assert server._state['device_capacity'] == capacity
        assert server._state['devices'] == 1
        assert server._state['players'] == 2


def test_offline_startup_does_not_wait_for_session_restore():
    """A pending/failed restore cannot keep guests off the main menu."""
    logic, requests, completed = [], [], []
    config = type('Config', (dict,), {'commit': lambda self: None})()
    base = types.ModuleType('babase')
    base.pushcall = lambda call, **kw: logic.append(call)
    base.app = types.SimpleNamespace(
        config=config, on_initial_sign_in_complete=lambda: completed.append(True)
    )
    offline = types.ModuleType('baplus._community')
    offline.CommunityPlusAppSubsystem = type('Plus', (), {
        '__init__': lambda self: setattr(self, '_initial_notification_sent', False)
    })
    offline.OfflineAccounts = type('Accounts', (), {'primary': None})
    transport = types.ModuleType('baplus._community_http')
    transport.Transport = type('Transport', (), {})
    transport.CommunityError = type('Error', (Exception,), {})
    path = PYTHON / 'baplus/_community_online.py'
    package = types.ModuleType('baplus')
    package.__path__ = [str(path.parent)]
    modules = {'babase': base, '_baplus': types.ModuleType('_baplus'),
               'baplus': package, 'baplus._community': offline,
               'baplus._community_http': transport}
    with patch.dict(sys.modules, modules), patch.dict('os.environ', {
        'COMMUNITY_API_URL': 'https://unreachable.invalid',
        'COMMUNITY_SERVER_KEY': '',
    }):
        spec = importlib.util.spec_from_file_location('offline_startup_fixture', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        plus = module.CommunityOnlinePlus()
        plus._submit = lambda work, callback: requests.append((work, callback))
        try:
            plus.on_app_loading()
            assert plus.state == 'restoring'
            assert len(requests) == 1
            assert completed == []
            logic.pop(0)()
            assert completed == [True]  # No network response has arrived.
            assert plus.user is None
            assert plus.accounts.primary is None
            config['Campaigns']['Easy'] = {'Onslaught Training': {'Complete': True}}
            requests[0][1](OSError('network unavailable'))
            assert plus.state == 'signed_out'
            assert config['Campaigns']['Easy']['Onslaught Training']['Complete']
            assert not logic  # The restore must not complete startup twice.
        finally:
            plus._executor.shutdown(wait=True)


def test_client_single_flight_and_logout_cancellation():
    calls, logic = [], queue.Queue()
    identities, sign_in_states = [], []
    entered, release = threading.Event(), threading.Event()

    class Callbacks:
        def getcalls(self):
            return []

    class Accounts:
        def __init__(self):
            self.primary = None
            self.on_primary_account_changed_callbacks = Callbacks()

    class Plus:
        def __init__(self):
            self._initial_notification_sent = False

    class Transport:
        def request(self, method, path, body=None, token=None):
            calls.append(path)
            if path == '/v1/auth/refresh':
                entered.set()
                assert release.wait(3)
                return dict(access_token='new_access', refresh_token='new_refresh', expires_in=900)
            return {'ok': True}

    class Error(Exception):
        pass

    modules = {}
    for name, attrs in {
        'babase': dict(pushcall=lambda call, **kw: logic.put(call), in_logic_thread=lambda: False,
                       charstr=lambda value: '<google-play>',
                       SpecialChar=types.SimpleNamespace(GOOGLE_PLAY_GAMES_LOGO='google-play'),
                       app=types.SimpleNamespace(config=type('Config', (dict,), {'commit': lambda self: None})())),
        '_babase': dict(set_account_sign_in_state=lambda *args: sign_in_states.append(args)),
        '_baplus': dict(set_identity=lambda uid, name: identities.append((uid, name))),
        'baplus._community': dict(CommunityPlusAppSubsystem=Plus, OfflineAccounts=Accounts),
        'baplus._community_http': dict(Transport=Transport, CommunityError=Error),
    }.items():
        modules[name] = types.ModuleType(name)
        modules[name].__dict__.update(attrs)
    path = PYTHON / 'baplus/_community_online.py'
    modules['baplus'] = types.ModuleType('baplus')
    modules['baplus'].__path__ = [str(path.parent)]
    with patch.dict(sys.modules, modules), patch.dict('os.environ', {'BA_COMMUNITY_ANDROID': '0'}):
        spec = importlib.util.spec_from_file_location('community_online_fixture', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        plus = module.CommunityOnlinePlus()
        plus.refresh_economy = lambda: None
        observed = []
        plus.accounts.on_primary_account_changed_callbacks.getcalls = lambda: [observed.append]
        plus._accept(dict(access_token='verified_access', refresh_token='verified_refresh', expires_in=900,
            user=dict(uid='verified_uid', account_tag='c_verified', nickname='社区玩家', player_profiles={})))
        assert plus.accounts.primary.accountid == 'verified_uid'
        assert plus.accounts.primary.tag == '社区玩家'
        assert plus.accounts.primary.account_tag == 'c_verified'
        assert identities == [('verified_uid', '社区玩家')]
        assert sign_in_states == [(True, '社区玩家')]
        assert plus.get_v1_account_name() == '社区玩家'
        assert plus.get_v1_account_display_string() == '<google-play>社区玩家'
        assert plus.get_v1_account_display_string(full=False) == '社区玩家'
        assert plus.get_v1_account_public_login_id() == 'verified_uid'
        assert observed == [plus.accounts.primary]
        assert plus.state == 'signed_in'
        plus._refresh = 'refresh'
        plus._expires = 0
        results = []
        try:
            plus.request('GET', '/v1/me', None, results.append, True)
            assert entered.wait(2)
            plus.request('GET', '/v1/me', None, results.append, True)
            release.set()
            for _ in range(2):
                logic.get(timeout=2)()
            assert calls.count('/v1/auth/refresh') == 1
            assert results == [{'ok': True}, {'ok': True}]
            # A blocked network refresh must never block logic-thread logout.
            release.clear()
            entered.clear()
            plus._expires = 0
            plus.request('GET', '/v1/me', None, results.append, True)
            assert entered.wait(2)
            start = time.monotonic()
            plus.logout()
            assert time.monotonic() - start < .1
            release.set()
            plus._executor.shutdown(wait=True)
            while not logic.empty():
                logic.get()()
            assert len(results) == 2  # Old generation result was discarded.
            assert plus.user is None and plus._access is None
            assert plus.accounts.primary is None and observed[-1] is None
            assert identities[-1] == ('', '')
            assert sign_in_states[-1] == (False,)
            assert plus.get_v1_account_display_string() == ''
        finally:
            release.set()
            plus._executor.shutdown(wait=True)
