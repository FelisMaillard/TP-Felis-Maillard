#include "Workstation.h"

Workstation::Workstation(int id, const std::string& hostname,
                         const std::string& ipAddress,
                         const std::string& operatingSystem,
                         const std::string& macAddress)
    : id(id), hostname(hostname), ipAddress(ipAddress),
      operatingSystem(operatingSystem), macAddress(macAddress) {}

int         Workstation::getId()              const { return id; }
std::string Workstation::getHostname()        const { return hostname; }
std::string Workstation::getIpAddress()       const { return ipAddress; }
std::string Workstation::getOperatingSystem() const { return operatingSystem; }
std::string Workstation::getMacAddress()      const { return macAddress; }

void Workstation::setHostname(const std::string& h)  { hostname  = h; }
void Workstation::setIpAddress(const std::string& ip) { ipAddress = ip; }

std::ostream& operator<<(std::ostream& os, const Workstation& ws) {
    os << "Workstation(id=" << ws.id
       << ", hostname='" << ws.hostname
       << "', ip='"     << ws.ipAddress
       << "', os='"     << ws.operatingSystem
       << "', mac='"    << ws.macAddress << "')";
    return os;
}
