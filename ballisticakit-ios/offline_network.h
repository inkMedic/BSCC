// Released under the MIT License. See LICENSE for details.
#ifndef BALLISTICA_COMMUNITY_IOS_OFFLINE_NETWORK_H_
#define BALLISTICA_COMMUNITY_IOS_OFFLINE_NETWORK_H_

#include <Python.h>
#include <cstring>

#include "ballistica/shared/networking/lan_address.h"

// Installed before interpreter initialization, independent of environment or
// saved account settings. Covers Python's REST, WebSocket and UDP transports.
inline auto CommunityOfflineAudit(const char* event, PyObject* args, void*) -> int {
  PyObject* host = nullptr;
  bool blocked = false;
  if (!std::strcmp(event, "socket.connect")
      || !std::strcmp(event, "socket.sendto")
      || !std::strcmp(event, "socket.sendmsg")) {
    PyObject* address = PyTuple_GetItem(args, 1);
    // Only explicit IP peers are accepted. asyncio's wakeup socketpair
    // does not issue connect/sendto audit events and remains available.
    if (address && PyTuple_Check(address) && PyTuple_Size(address) >= 2) {
      host = PyTuple_GetItem(address, 0);
    } else {
      blocked = true;
    }
  } else if (!std::strcmp(event, "socket.getaddrinfo")
             || !std::strcmp(event, "socket.gethostbyname")) {
    host = PyTuple_GetItem(args, 0);
  } else if (!std::strcmp(event, "socket.gethostbyaddr")
             || !std::strcmp(event, "socket.getnameinfo")
             || !std::strcmp(event, "http.client.connect")
             || !std::strcmp(event, "urllib.Request")) {
    blocked = true;
  } else {
    return 0;
  }
  if (host) {
    const char* text = PyUnicode_Check(host) ? PyUnicode_AsUTF8(host)
                      : PyBytes_Check(host) ? PyBytes_AsString(host) : nullptr;
    blocked = !text || !ballistica::IsLANAddressString(text);
  } else {
    blocked = true;
  }
  if (blocked) {
    PyErr_SetString(PyExc_PermissionError,
                    "Offline edition permits numeric LAN addresses only; "
                    "Internet, DNS and HTTP services are disabled.");
    return -1;
  }
  return 0;
}

#endif  // BALLISTICA_COMMUNITY_IOS_OFFLINE_NETWORK_H_
