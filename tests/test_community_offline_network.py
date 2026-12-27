"""Exercise the native offline policy with real Python UDP sockets."""

from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    sys.platform in ('darwin', 'linux') and shutil.which('c++')
    and (Path(sysconfig.get_path('include')) / 'Python.h').is_file(),
    'Native policy tests need POSIX sockets, a C++ compiler and Python headers',
)
class OfflineNetworkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        source = cls.directory / 'policy.cc'
        source.write_text('''
#include "offline_network.h"
static PyObject* allowed(PyObject*, PyObject* host) {
  return PyBool_FromLong(ballistica::IsLANAddressString(PyUnicode_AsUTF8(host)));
}
static PyMethodDef methods[] = {{"allowed", allowed, METH_O, nullptr}, {nullptr}};
extern "C" PyObject* PyInit__offline_policy() {
  static PyModuleDef module = {PyModuleDef_HEAD_INIT, "_offline_policy", nullptr, -1, methods};
  if (PySys_AddAuditHook(CommunityOfflineAudit, nullptr) < 0) return nullptr;
  return PyModule_Create(&module);
}
''')
        subprocess.run([
            'c++', '-std=c++17', '-shared', '-fPIC',
            *(['-undefined', 'dynamic_lookup'] if sys.platform == 'darwin' else []),
            '-I' + sysconfig.get_path('include'), '-I' + str(ROOT / 'src'),
            '-I' + str(ROOT / 'ballisticakit-ios'), str(source),
            '-o', str(cls.directory / ('_offline_policy' + sysconfig.get_config_var('EXT_SUFFIX'))),
        ], check=True, capture_output=True, text=True)

    def run_policy(self, script):
        result = subprocess.run(
            [sys.executable, '-c', 'import _offline_policy\n' + script],
            cwd=self.directory, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_native_address_boundaries_and_ipv4_mapped_ipv6(self):
        self.run_policy('''
for host in ('10.0.0.1', '172.16.0.1', '172.31.255.254', '192.168.50.1',
             '169.254.1.1', '127.0.0.1', '255.255.255.255', '::1',
             'fc00::1', 'fdff::1', 'fe80::1', 'fe80::1%en0', 'fe80::2%3',
             'ff02::1', '::ffff:192.168.1.1'):
    assert _offline_policy.allowed(host), host
for host in ('8.8.8.8', '1.1.1.1', '172.15.255.255', '172.32.0.1', '192.0.0.1',
             '100.64.0.1', '0.0.0.0', '::', '2001:4860:4860::8888',
             '::ffff:8.8.8.8', 'ff0e::1', 'example.com', 'localhost',
             'fe80::1%', 'fe80::1%a%b', '2001:db8::1%en0', 'example.com%1'):
    assert not _offline_policy.allowed(host), host
''')

    def test_real_lan_udp_round_trip_and_asyncio_wakeup(self):
        self.run_policy('''
import asyncio, socket
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as host:
    host.bind(('127.0.0.1', 0))
    host.settimeout(2)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        client.settimeout(2)
        target = host.getsockname()
        socket.getaddrinfo(target[0], target[1], type=socket.SOCK_DGRAM)
        client.connect(target)
        client.send(b'lan-party')
        data, sender = host.recvfrom(1024)
        assert data == b'lan-party'
        host.sendto(b'joined', sender)
        assert client.recv(1024) == b'joined'
async def wakeup():
    assert await asyncio.to_thread(lambda: 'local') == 'local'
asyncio.run(wakeup())
''')

    def test_public_udp_tcp_dns_and_http_fail_before_network_io(self):
        self.run_policy('''
import http.client, socket, urllib.request
def denied(call):
    try:
        call()
    except PermissionError:
        return
    raise AssertionError('network operation was permitted')
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    denied(lambda: sock.sendto(b'blocked', ('8.8.8.8', 53)))
    denied(lambda: sock.connect(('1.1.1.1', 43210)))
    denied(lambda: sock.sendmsg([b'blocked'], [], 0, ('8.8.8.8', 53)))
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    denied(lambda: sock.connect(('1.1.1.1', 443)))
for host in ('example.com', '8.8.8.8', '::ffff:8.8.8.8'):
    denied(lambda: socket.getaddrinfo(host, 443))
denied(lambda: socket.gethostbyname('example.com'))
denied(lambda: socket.gethostbyaddr('8.8.8.8'))
denied(lambda: socket.getnameinfo(('8.8.8.8', 53), 0))
denied(lambda: http.client.HTTPConnection('127.0.0.1', 8000).connect())
denied(lambda: urllib.request.urlopen('http://127.0.0.1:8000'))
''')


if __name__ == '__main__':
    unittest.main()
