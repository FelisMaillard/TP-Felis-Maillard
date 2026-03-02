#ifndef WORKSTATION_H
#define WORKSTATION_H

#include <string>
#include <iostream>

class Workstation {
private:
    int         id;
    std::string hostname;
    std::string ipAddress;
    std::string operatingSystem;
    std::string macAddress;

public:
    // Constructeur
    Workstation(int id, const std::string& hostname, const std::string& ipAddress,
                const std::string& operatingSystem, const std::string& macAddress);

    // Getters
    int         getId()              const;
    std::string getHostname()        const;
    std::string getIpAddress()       const;
    std::string getOperatingSystem() const;
    std::string getMacAddress()      const;

    // Setters
    void setHostname(const std::string& hostname);
    void setIpAddress(const std::string& ipAddress);

    // Affichage
    friend std::ostream& operator<<(std::ostream& os, const Workstation& ws);
};

#endif // WORKSTATION_H
