// Released under the MIT License. See LICENSE for details.

#ifndef BALLISTICA_SHARED_NETWORKING_LAN_ADDRESS_H_
#define BALLISTICA_SHARED_NETWORKING_LAN_ADDRESS_H_

#include <cstdint>
#include <cstring>

#include "ballistica/shared/networking/networking_sys.h"

namespace ballistica {

// Explicit LAN ranges; do not treat all non-global/reserved addresses as LAN.
inline auto IsLANAddress(const sockaddr* address) -> bool {
  if (address->sa_family == AF_INET) {
    auto ip = ntohl(reinterpret_cast<const sockaddr_in*>(address)->sin_addr.s_addr);
    return (ip >> 24) == 10 || (ip >> 24) == 127
           || (ip >> 20) == 0xac1 || (ip >> 16) == 0xc0a8
           || (ip >> 16) == 0xa9fe || ip == 0xffffffff;
  }
  if (address->sa_family == AF_INET6) {
    const auto& ip = reinterpret_cast<const sockaddr_in6*>(address)->sin6_addr;
    if (IN6_IS_ADDR_V4MAPPED(&ip)) {
      sockaddr_in v4{};
      v4.sin_family = AF_INET;
      std::memcpy(&v4.sin_addr, &ip.s6_addr[12], 4);
      return IsLANAddress(reinterpret_cast<const sockaddr*>(&v4));
    }
    return IN6_IS_ADDR_LOOPBACK(&ip) || (ip.s6_addr[0] & 0xfe) == 0xfc
           || (ip.s6_addr[0] == 0xfe && (ip.s6_addr[1] & 0xc0) == 0x80)
           || (ip.s6_addr[0] == 0xff && ip.s6_addr[1] == 0x02);
  }
  return false;
}

inline auto IsLANAddressString(const char* host) -> bool {
  sockaddr_in v4{};
  v4.sin_family = AF_INET;
  if (inet_pton(AF_INET, host, &v4.sin_addr) == 1) {
    return IsLANAddress(reinterpret_cast<const sockaddr*>(&v4));
  }
  sockaddr_in6 v6{};
  v6.sin6_family = AF_INET6;
  // DNS-SD and the host probe include the interface on link-local IPv6
  // routes (e.g. fe80::1%en0). inet_pton accepts the address part only.
  if (const char* scope = std::strchr(host, '%')) {
    char addr[INET6_ADDRSTRLEN]{};
    auto len = static_cast<size_t>(scope - host);
    if (len >= sizeof(addr) || scope[1] == '\0' || std::strchr(scope + 1, '%')) {
      return false;
    }
    std::memcpy(addr, host, len);
    return inet_pton(AF_INET6, addr, &v6.sin6_addr) == 1
           && IN6_IS_ADDR_LINKLOCAL(&v6.sin6_addr);
  }
  if (inet_pton(AF_INET6, host, &v6.sin6_addr) == 1) {
    return IsLANAddress(reinterpret_cast<const sockaddr*>(&v6));
  }
  return false;  // Host names must never trigger DNS in an offline build.
}

}  // namespace ballistica
#endif  // BALLISTICA_SHARED_NETWORKING_LAN_ADDRESS_H_
