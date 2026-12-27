"""Check which routes reach the pre-join probe without opening sockets."""

import ast
import logging
from pathlib import Path
from types import SimpleNamespace
from typing import Sequence
import unittest
from unittest.mock import Mock


class JoinRoutesTest(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / (
            'src/assets/ba_data/python/bascenev1/_net.py'
        )
        # Load only the join entry points. The full module requires the engine.
        tree = ast.parse(path.read_text(encoding='utf-8'))
        tree.body = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name in ('connect_to_party', '_is_lan_address', '_is_join_pending')
        ]
        self.plus = SimpleNamespace(community_offline=True)
        self.probe = Mock()
        self.message = Mock()
        scope = dict(
            Sequence=Sequence,
            babase=SimpleNamespace(
                in_logic_thread=lambda: True,
                app=SimpleNamespace(plus=self.plus, create_async_task=Mock()),
                screenmessage=self.message,
            ),
            _bascenev1=SimpleNamespace(get_connection_to_host_info_2=lambda: None),
            netlog=logging.getLogger(__name__),
            _g_prejoin_task=None,
            _g_prejoin_target=None,
            _g_next_prejoin_id=0,
            _prejoin_and_connect=self.probe,
        )
        exec(compile(tree, str(path), 'exec'), scope)
        self.connect = scope['connect_to_party']

    def test_offline_races_only_lan_routes_and_deduplicates(self):
        local = ('fe80::1%en0', '192.168.1.2', '::ffff:10.0.0.2')
        addresses = ['example.org', *local, '::ffff:8.8.8.8', '2001:db8::1']
        self.assertTrue(self.connect(addresses, print_progress=False))
        self.assertFalse(self.connect('192.168.1.2', print_progress=False))
        self.probe.assert_called_once_with(local, ', '.join(local), 43210, False, 0)

    def test_denied_addresses_never_start_a_probe(self):
        for address in ('example.org', ['8.8.8.8', 'fd00::1%en0', '100.64.0.1']):
            self.assertFalse(self.connect(address, print_progress=False))
        self.probe.assert_not_called()
        self.assertEqual(self.message.call_count, 2)
        with self.assertRaises(ValueError):
            self.connect([], print_progress=False)

    def test_online_keeps_hostnames_and_route_order(self):
        self.plus.community_offline = False
        routes = ('example.org', '192.168.1.3')
        self.assertTrue(self.connect(routes, port=12345, print_progress=False))
        self.probe.assert_called_once_with(routes, ', '.join(routes), 12345, False, 0)
