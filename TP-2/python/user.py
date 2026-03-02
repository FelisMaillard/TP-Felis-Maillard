class Workstation:
    """Représente un poste de travail du système d'information."""

    def __init__(self, id: int, hostname: str, ip_address: str,
                 operating_system: str, mac_address: str) -> None:
        self.__id = id
        self.__hostname = hostname
        self.__ip_address = ip_address
        self.__operating_system = operating_system
        self.__mac_address = mac_address

    # --- Getters ---

    def get_id(self) -> int:
        return self.__id

    def get_hostname(self) -> str:
        return self.__hostname

    def get_ip_address(self) -> str:
        return self.__ip_address

    def get_operating_system(self) -> str:
        return self.__operating_system

    def get_mac_address(self) -> str:
        return self.__mac_address

    # --- Setters ---

    def set_hostname(self, hostname: str) -> None:
        self.__hostname = hostname

    def set_ip_address(self, ip_address: str) -> None:
        self.__ip_address = ip_address

    def __str__(self) -> str:
        return (f"Workstation(id={self.__id}, hostname='{self.__hostname}', "
                f"ip='{self.__ip_address}', os='{self.__operating_system}', "
                f"mac='{self.__mac_address}')")


class User:
    """Représente un utilisateur du système d'information."""

    def __init__(self, id: int, login: str, password: str,
                 first_name: str, last_name: str,
                 email: str, role: str) -> None:
        self.__id = id
        self.__login = login
        self.__password = password
        self.__first_name = first_name
        self.__last_name = last_name
        self.__email = email
        self.__role = role
        self.__workstations: list[Workstation] = []

    # --- Getters ---

    def get_id(self) -> int:
        return self.__id

    def get_login(self) -> str:
        return self.__login

    def get_password(self) -> str:
        return self.__password

    def get_first_name(self) -> str:
        return self.__first_name

    def get_last_name(self) -> str:
        return self.__last_name

    def get_email(self) -> str:
        return self.__email

    def get_role(self) -> str:
        return self.__role

    def get_workstations(self) -> list:
        return list(self.__workstations)

    # --- Setters ---

    def set_password(self, password: str) -> None:
        self.__password = password

    def set_email(self, email: str) -> None:
        self.__email = email

    def set_role(self, role: str) -> None:
        self.__role = role

    # --- Gestion de l'association ---

    def add_workstation(self, workstation: Workstation) -> None:
        """Associe un poste de travail à cet utilisateur."""
        if workstation not in self.__workstations:
            self.__workstations.append(workstation)

    def remove_workstation(self, workstation: Workstation) -> None:
        """Supprime l'association avec un poste de travail."""
        if workstation in self.__workstations:
            self.__workstations.remove(workstation)

    def __str__(self) -> str:
        return (f"User(id={self.__id}, login='{self.__login}', "
                f"name='{self.__first_name} {self.__last_name}', "
                f"email='{self.__email}', role='{self.__role}', "
                f"workstations={len(self.__workstations)})")


# --- Programme principal de démonstration ---

if __name__ == "__main__":
    ws1 = Workstation(1, "PC-BUREAU-01", "192.168.1.10", "Ubuntu 22.04", "AA:BB:CC:DD:EE:01")
    ws2 = Workstation(2, "PC-SALLE-42",  "192.168.1.42", "Windows 11",   "AA:BB:CC:DD:EE:02")

    alice = User(1, "alice.martin", "s3cr3t!", "Alice", "Martin",
                 "alice.martin@entreprise.fr", "admin")

    alice.add_workstation(ws1)
    alice.add_workstation(ws2)

    print(alice)
    for ws in alice.get_workstations():
        print(" ->", ws)
