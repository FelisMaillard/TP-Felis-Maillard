#include <iostream>
#include "User.h"
#include "Workstation.h"

int main() {
    Workstation ws1(1, "PC-BUREAU-01", "192.168.1.10", "Ubuntu 22.04", "AA:BB:CC:DD:EE:01");
    Workstation ws2(2, "PC-SALLE-42",  "192.168.1.42", "Windows 11",   "AA:BB:CC:DD:EE:02");

    User alice(1, "alice.martin", "s3cr3t!", "Alice", "Martin",
               "alice.martin@entreprise.fr", "admin");

    alice.addWorkstation(&ws1);
    alice.addWorkstation(&ws2);

    std::cout << alice << std::endl;
    for (Workstation* ws : alice.getWorkstations()) {
        std::cout << " -> " << *ws << std::endl;
    }

    return 0;
}
