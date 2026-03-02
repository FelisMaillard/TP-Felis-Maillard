"""
TP-1 — Modélisation et implémentation des Switchs L2 et L3
===========================================================
Principes appliqués :

SOLID
  S — Single Responsibility  : chaque classe a une seule raison de changer
  O — Open / Closed          : L2Switch étendu sans modification
  L — Liskov Substitution    : L3Switch remplace L2Switch sans casser le code
  I — Interface Segregation  : interfaces séparées (forwarder, learner, router)
  D — Dependency Inversion   : dépendances sur des interfaces abstraites

GRASP
  Information Expert   : chaque classe gère ses propres données
  Controller           : L2/L3 orchestrent les décisions de commutation
  Low Coupling         : couplage minimal entre les couches
  High Cohesion        : chaque classe groupe des responsabilités proches
  Polymorphism         : forward() redéfini selon la couche (L2 vs L3)
  Protected Variations : le routage IP est isolé de la commutation L2
"""

from __future__ import annotations

import ipaddress
import zlib
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple


# ═══════════════════════════════════════════════════════════════════════════════
#  STRUCTURES DE DONNÉES — Trame Ethernet & Paquet IP
# ═══════════════════════════════════════════════════════════════════════════════

class EthernetFrame:
    """
    Trame Ethernet IEEE 802.3.

    Structure (en octets) :
      Préambule (7) | SFD (1) | MAC dest (6) | MAC src (6)
      EtherType (2) | Payload (46–1500) | FCS/CRC-32 (4)
    """

    ETHER_IPV4 = 0x0800
    ETHER_ARP  = 0x0806
    ETHER_BROADCAST = "FF:FF:FF:FF:FF:FF"

    def __init__(self, src_mac: str, dest_mac: str,
                 ether_type: int, payload: bytes) -> None:
        self.preamble:   bytes = b"\xAA" * 7
        self.sfd:        bytes = b"\xAB"
        self.src_mac:    str   = src_mac.upper()
        self.dest_mac:   str   = dest_mac.upper()
        self.ether_type: int   = ether_type
        self.payload:    bytes = payload
        self.fcs:        int   = self._compute_fcs()

    # ── GRASP Information Expert : calcul du FCS sur ses propres données ──
    def _compute_fcs(self) -> int:
        """Calcule le FCS (CRC-32) sur les champs MAC + payload."""
        data = (self.dest_mac + self.src_mac).encode() + self.payload
        return zlib.crc32(data) & 0xFFFFFFFF

    def get_dest_mac(self)   -> str:  return self.dest_mac
    def get_src_mac(self)    -> str:  return self.src_mac
    def get_ether_type(self) -> int:  return self.ether_type
    def get_payload(self)    -> bytes: return self.payload

    def __repr__(self) -> str:
        return (f"EthernetFrame(src={self.src_mac}, dest={self.dest_mac}, "
                f"type=0x{self.ether_type:04X}, fcs=0x{self.fcs:08X})")


# ───────────────────────────────────────────────────────────────────────────────

class IPPacket:
    """
    Paquet IPv4 (RFC 791).

    En-tête :
      Version(4b) | IHL(4b) | DSCP(6b) | ECN(2b) | Longueur totale(16b)
      Identification(16b) | Flags(3b) | Fragment Offset(13b)
      TTL(8b) | Protocole(8b) | Checksum(16b)
      IP source(32b) | IP destination(32b)
    """

    PROTO_ICMP = 1
    PROTO_TCP  = 6
    PROTO_UDP  = 17

    def __init__(self, src_ip: str, dest_ip: str,
                 ttl: int, protocol: int, data: bytes) -> None:
        self.version:         int   = 4
        self.ihl:             int   = 5        # en mots de 32 bits (sans options)
        self.dscp:            int   = 0
        self.ecn:             int   = 0
        self.total_length:    int   = self.ihl * 4 + len(data)
        self.identification:  int   = 0
        self.flags:           int   = 0
        self.fragment_offset: int   = 0
        self.ttl:             int   = ttl
        self.protocol:        int   = protocol
        self.src_ip:          str   = src_ip
        self.dest_ip:         str   = dest_ip
        self.data:            bytes = data
        self.header_checksum: int   = self._compute_checksum()

    # ── GRASP Information Expert : checksum calculé sur ses propres champs ──
    def _compute_checksum(self) -> int:
        """Checksum simplifié (hash des champs clefs de l'en-tête)."""
        return hash((self.src_ip, self.dest_ip, self.ttl, self.protocol)) & 0xFFFF

    def get_src_ip(self)  -> str: return self.src_ip
    def get_dest_ip(self) -> str: return self.dest_ip
    def get_ttl(self)     -> int: return self.ttl

    def decrement_ttl(self) -> None:
        """Décrémente le TTL (opération effectuée par chaque routeur/switch L3)."""
        if self.ttl > 0:
            self.ttl -= 1

    def compute_checksum(self) -> int:
        """Recalcule le checksum (utile après modification du TTL)."""
        self.header_checksum = self._compute_checksum()
        return self.header_checksum

    def __repr__(self) -> str:
        return (f"IPPacket(src={self.src_ip}, dest={self.dest_ip}, "
                f"ttl={self.ttl}, proto={self.protocol})")


# ───────────────────────────────────────────────────────────────────────────────

class Port:
    """
    Port physique d'un switch.

    GRASP — Low Coupling : ne connaît que les trames, pas la logique de commutation.
    """

    def __init__(self, port_id: int, vlan: int = 1) -> None:
        self.port_id: int               = port_id
        self.mac:     Optional[str]     = None
        self.vlan:    int               = vlan
        self.is_up:   bool              = True
        self._buffer: List[EthernetFrame] = []

    def send(self, frame: EthernetFrame) -> None:
        if self.is_up:
            print(f"    [Port {self.port_id}] ← envoi : {frame}")

    def receive(self, frame: EthernetFrame) -> None:
        self._buffer.append(frame)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Port) and self.port_id == other.port_id

    def __repr__(self) -> str:
        return f"Port(id={self.port_id}, vlan={self.vlan}, up={self.is_up})"


# ═══════════════════════════════════════════════════════════════════════════════
#  INTERFACES ABSTRAITES — SOLID (Ségrégation des interfaces)
# ═══════════════════════════════════════════════════════════════════════════════

class IFrameForwarder(ABC):
    """Interface de commutation de trames Ethernet (couche 2)."""

    @abstractmethod
    def forward(self, frame: EthernetFrame, in_port: Port) -> None:
        """Achemine une trame vers le port de sortie approprié."""

    @abstractmethod
    def flood(self, frame: EthernetFrame, in_port: Port) -> None:
        """Diffuse une trame sur tous les ports sauf le port entrant."""


class IMacLearner(ABC):
    """Interface d'apprentissage des adresses MAC."""

    @abstractmethod
    def learn(self, mac: str, port: Port) -> None:
        """Associe une adresse MAC à un port dans la table CAM."""


class IPacketRouter(ABC):
    """Interface de routage de paquets IP (couche 3)."""

    @abstractmethod
    def route(self, packet: IPPacket) -> None:
        """Route un paquet IP vers le prochain saut."""

    @abstractmethod
    def add_route(self, network: str, next_hop: str, out_port: Port) -> None:
        """Ajoute une route statique à la table de routage."""


# ═══════════════════════════════════════════════════════════════════════════════
#  L2SWITCH — Commutateur de couche 2 (liaison de données)
# ═══════════════════════════════════════════════════════════════════════════════

class L2Switch(IFrameForwarder, IMacLearner):
    """
    Switch L2 — opère à la couche Liaison de données (OSI couche 2).

    Fonctionnement :
      - Apprentissage dynamique des adresses MAC (table CAM)
      - Commutation de trames basée sur les adresses MAC
      - Inondation sur destination inconnue
      - Isolation VLAN

    Principes :
      SOLID-S — responsabilité unique : commutation L2 uniquement
      SOLID-O — ouvert à l'extension (L3Switch hérite sans le modifier)
      GRASP-Controller — orchestre les décisions de commutation
      GRASP-Information Expert — gère sa propre table MAC
    """

    def __init__(self, name: str, num_ports: int) -> None:
        self.name:       str                    = name
        self.ports:      List[Port]             = [Port(i) for i in range(num_ports)]
        self.mac_table:  Dict[str, Port]        = {}   # adresse MAC → Port
        self.vlan_table: Dict[int, List[Port]]  = {1: list(self.ports)}

    # ── GRASP Information Expert : l'expert de la table MAC ─────────────────
    def learn(self, mac: str, port: Port) -> None:
        """
        Apprentissage dynamique : associe une MAC au port source de la trame.
        """
        mac = mac.upper()
        if mac not in self.mac_table:
            print(f"  [{self.name}] Apprentissage : {mac} → Port {port.port_id}")
        self.mac_table[mac] = port

    # ── GRASP Controller + Polymorphisme L2 ─────────────────────────────────
    def forward(self, frame: EthernetFrame, in_port: Port) -> None:
        """
        Commutation L2 : apprend la source, cherche la destination, inonde si inconnue.

        GRASP-Controller : prend la décision de commutation.
        SOLID-O : cette méthode peut être surchargée (cf. L3Switch.forward).
        """
        self.learn(frame.src_mac, in_port)

        dest = frame.dest_mac.upper()

        # Diffusion (broadcast)
        if dest == EthernetFrame.ETHER_BROADCAST:
            self.flood(frame, in_port)
            return

        # Destination connue
        if dest in self.mac_table:
            out_port = self.mac_table[dest]
            if out_port == in_port:
                print(f"  [{self.name}] Filtrage : source et destination sur Port {in_port.port_id}")
                return
            print(f"  [{self.name}] Commutation L2 : {dest} → Port {out_port.port_id}")
            out_port.send(frame)
        else:
            # Destination inconnue → inondation
            self.flood(frame, in_port)

    def flood(self, frame: EthernetFrame, in_port: Port) -> None:
        """
        Inondation : envoie la trame sur tous les ports actifs du même VLAN,
        sauf le port entrant.

        GRASP-Polymorphisme : comportement propre à la couche L2.
        """
        print(f"  [{self.name}] Inondation (destination inconnue) sur VLAN {in_port.vlan}")
        for port in self.ports:
            if port != in_port and port.vlan == in_port.vlan and port.is_up:
                port.send(frame)

    def filter(self, frame: EthernetFrame, in_port: Port) -> bool:
        """Retourne True si la trame doit être filtrée (src == dest sur même port)."""
        dest = frame.dest_mac.upper()
        return dest in self.mac_table and self.mac_table[dest] == in_port

    def add_port(self, port: Port) -> None:
        self.ports.append(port)

    def show_mac_table(self) -> None:
        print(f"\n  [{self.name}] Table CAM (MAC → Port):")
        if not self.mac_table:
            print("    (vide)")
        for mac, port in self.mac_table.items():
            print(f"    {mac}  →  Port {port.port_id}")

    def __repr__(self) -> str:
        return f"L2Switch(name={self.name!r}, ports={len(self.ports)})"


# ═══════════════════════════════════════════════════════════════════════════════
#  L3SWITCH — Commutateur de couche 3 (réseau)
# ═══════════════════════════════════════════════════════════════════════════════

class L3Switch(L2Switch, IPacketRouter):
    """
    Switch L3 — opère aux couches 2 ET 3 (liaison + réseau).

    En plus des capacités L2 héritées, le switch L3 peut :
      - Routage inter-VLAN (via SVI — Switched Virtual Interfaces)
      - Routage IP avec table de routage et correspondance longest-prefix
      - Résolution ARP (IP → MAC)
      - Décrémentation du TTL (comportement routeur)

    Principes :
      SOLID-L — Liskov : remplace un L2Switch sans casser le code appelant
      SOLID-O — Open/Closed : L2Switch étendu sans le modifier
      GRASP-Polymorphisme : forward() redéfini selon le type de trame
      GRASP-Protected Variations : la logique de routage est isolée
    """

    def __init__(self, name: str, num_ports: int) -> None:
        super().__init__(name, num_ports)
        # Table de routage : réseau CIDR → (next_hop IP, port de sortie)
        self.routing_table:  Dict[str, Tuple[str, Port]] = {}
        # Table ARP : IP → MAC
        self.arp_table:      Dict[str, str]              = {}
        # Interfaces SVI : port_id → adresse MAC de l'interface
        self.interface_macs: Dict[int, str]              = {}

    # ── Gestion des routes statiques ─────────────────────────────────────────

    def add_route(self, network: str, next_hop: str, out_port: Port) -> None:
        """
        Ajoute une route statique.

        GRASP-Information Expert : la table de routage est gérée ici.
        """
        self.routing_table[network] = (next_hop, out_port)
        print(f"  [{self.name}] Route ajoutée : {network} via {next_hop} "
              f"(Port {out_port.port_id})")

    def add_interface_mac(self, port: Port, mac: str) -> None:
        """Assigne une adresse MAC à un port SVI (Switched Virtual Interface)."""
        self.interface_macs[port.port_id] = mac.upper()
        print(f"  [{self.name}] Interface SVI : Port {port.port_id} = {mac.upper()}")

    # ── Résolution ARP ───────────────────────────────────────────────────────

    def arp_resolve(self, ip: str) -> Optional[str]:
        """
        Retourne le MAC correspondant à une IP (depuis la table ARP).

        GRASP-Information Expert : la table ARP est la source de vérité.
        """
        return self.arp_table.get(ip)

    def arp_learn(self, ip: str, mac: str) -> None:
        """Enregistre une correspondance IP ↔ MAC dans la table ARP."""
        self.arp_table[ip] = mac.upper()
        print(f"  [{self.name}] ARP appris : {ip}  →  {mac.upper()}")

    # ── Correspondance longest-prefix ────────────────────────────────────────

    def _find_route(self, dest_ip: str) -> Optional[Tuple[str, Port]]:
        """
        Recherche la route la plus spécifique (longest-prefix match).

        GRASP-Information Expert : l'algorithme exploite la table de routage locale.
        GRASP-Protected Variations : isole la logique de sélection de route.
        """
        dest       = ipaddress.ip_address(dest_ip)
        best_match : Optional[Tuple[str, Port]] = None
        best_prefix: int = -1

        for network_str, route_info in self.routing_table.items():
            try:
                network = ipaddress.ip_network(network_str, strict=False)
                if dest in network and network.prefixlen > best_prefix:
                    best_match  = route_info
                    best_prefix = network.prefixlen
            except ValueError:
                continue

        return best_match

    # ── Routage IP (comportement L3 spécifique) ──────────────────────────────

    def route(self, packet: IPPacket) -> None:
        """
        Route un paquet IP vers le prochain saut.

        Différences comportementales vs L2Switch.forward() :
          1. Décrémentation du TTL (comportement routeur obligatoire)
          2. Consultation de la table de routage (pas de la table CAM)
          3. Résolution ARP avant encapsulation dans une nouvelle trame Ethernet
          4. Re-encapsulation : nouvelle trame avec MAC du next-hop

        GRASP-Controller : orchestre la décision de routage.
        SOLID-S : responsabilité unique — routage IP.
        """
        print(f"  [{self.name}] [L3] Routage de {packet}")

        # 1. Vérification du TTL
        if packet.ttl <= 0:
            print(f"  [{self.name}] ✗ Paquet rejeté : TTL expiré")
            return

        # 2. Décrémentation du TTL (comportement obligatoire d'un routeur)
        packet.decrement_ttl()
        packet.compute_checksum()
        print(f"  [{self.name}] TTL décrémenté → {packet.ttl}")

        # 3. Recherche de route (longest-prefix match)
        route_info = self._find_route(packet.dest_ip)
        if route_info is None:
            print(f"  [{self.name}] ✗ Pas de route vers {packet.dest_ip}")
            return

        next_hop, out_port = route_info
        print(f"  [{self.name}] Route trouvée : {packet.dest_ip} via {next_hop} "
              f"→ Port {out_port.port_id}")

        # 4. Résolution ARP du next-hop
        dest_mac = self.arp_resolve(next_hop)
        if dest_mac is None:
            print(f"  [{self.name}] ✗ ARP manquant pour {next_hop} — "
                  "envoi d'une requête ARP (simulé)")
            return

        # 5. Re-encapsulation dans une nouvelle trame Ethernet
        src_mac = self.interface_macs.get(out_port.port_id, "00:00:00:00:00:00")
        frame = EthernetFrame(
            src_mac    = src_mac,
            dest_mac   = dest_mac,
            ether_type = EthernetFrame.ETHER_IPV4,
            payload    = packet.data,
        )
        print(f"  [{self.name}] Re-encapsulation : {frame}")
        out_port.send(frame)

    # ── Surcharge de forward() — GRASP Polymorphisme ─────────────────────────

    def forward(self, frame: EthernetFrame, in_port: Port) -> None:
        """
        Commutation intelligente L2/L3 selon l'EtherType de la trame.

        Comportement différent du L2Switch.forward() :
          • Si EtherType == IPv4 → comportement L3 (route le paquet IP)
          • Sinon               → comportement L2 hérité (table CAM)

        GRASP-Polymorphisme : même nom, comportement différent.
        SOLID-L (Liskov) : les appelants de L2Switch.forward() peuvent utiliser
                           L3Switch.forward() sans adaptation.
        SOLID-O (Open/Closed) : L2Switch n'est pas modifié.
        """
        if frame.ether_type == EthernetFrame.ETHER_IPV4:
            # ── Comportement L3 ──────────────────────────────────────────────
            print(f"  [{self.name}] [L3] Trame IPv4 détectée → routage activé")
            # En implémentation réelle : désérialisation du paquet IP depuis payload
            # Ici : simulation avec les champs extraits du contexte
            packet = IPPacket(
                src_ip   = "0.0.0.0",    # serait parsé depuis frame.payload
                dest_ip  = "0.0.0.0",    # idem
                ttl      = 64,
                protocol = IPPacket.PROTO_TCP,
                data     = frame.payload,
            )
            self.route(packet)
        else:
            # ── Comportement L2 hérité ────────────────────────────────────────
            print(f"  [{self.name}] [L2] EtherType 0x{frame.ether_type:04X} "
                  "→ commutation MAC standard")
            super().forward(frame, in_port)

    # ── Affichage des tables internes ─────────────────────────────────────────

    def show_routing_table(self) -> None:
        print(f"\n  [{self.name}] Table de routage :")
        if not self.routing_table:
            print("    (vide)")
        for network, (next_hop, port) in self.routing_table.items():
            print(f"    {network:<20}  via {next_hop:<16}  Port {port.port_id}")

    def show_arp_table(self) -> None:
        print(f"\n  [{self.name}] Table ARP :")
        if not self.arp_table:
            print("    (vide)")
        for ip, mac in self.arp_table.items():
            print(f"    {ip:<16}  →  {mac}")

    def __repr__(self) -> str:
        return (f"L3Switch(name={self.name!r}, ports={len(self.ports)}, "
                f"routes={len(self.routing_table)})")


# ═══════════════════════════════════════════════════════════════════════════════
#  DÉMONSTRATION
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":

    SEP = "─" * 60

    # ── Scénario 1 : Switch L2 ───────────────────────────────────────────────
    print(SEP)
    print("SCÉNARIO 1 — Commutation L2")
    print(SEP)

    sw2 = L2Switch(name="SW-L2-01", num_ports=4)

    port0 = sw2.ports[0]
    port1 = sw2.ports[1]
    port2 = sw2.ports[2]

    frame_a = EthernetFrame(
        src_mac    = "AA:BB:CC:DD:EE:01",
        dest_mac   = "AA:BB:CC:DD:EE:02",
        ether_type = 0x0800,
        payload    = b"Hello depuis PC-A",
    )

    print("\n[1] PC-A envoie une trame vers PC-B (destination inconnue) :")
    sw2.forward(frame_a, port0)          # flooding attendu

    print("\n[2] PC-B répond (apprentissage du MAC de PC-B) :")
    frame_b = EthernetFrame(
        src_mac    = "AA:BB:CC:DD:EE:02",
        dest_mac   = "AA:BB:CC:DD:EE:01",
        ether_type = 0x0800,
        payload    = b"Reponse de PC-B",
    )
    sw2.forward(frame_b, port1)

    print("\n[3] PC-A envoie à nouveau vers PC-B (destination maintenant connue) :")
    sw2.forward(frame_a, port0)          # commutation directe attendue

    sw2.show_mac_table()

    # ── Scénario 2 : Switch L3 ───────────────────────────────────────────────
    print(f"\n{SEP}")
    print("SCÉNARIO 2 — Routage L3 (inter-VLAN)")
    print(SEP)

    sw3 = L3Switch(name="SW-L3-01", num_ports=4)

    p0 = sw3.ports[0]   # VLAN 10 — réseau 192.168.10.0/24
    p1 = sw3.ports[1]   # VLAN 20 — réseau 192.168.20.0/24
    p2 = sw3.ports[2]   # Uplink vers routeur 10.0.0.1
    p3 = sw3.ports[3]

    # Configuration des interfaces SVI (MAC source pour la re-encapsulation)
    sw3.add_interface_mac(p0, "AA:00:00:00:10:01")
    sw3.add_interface_mac(p1, "AA:00:00:00:20:01")

    # Ajout de routes
    sw3.add_route("192.168.20.0/24", "192.168.20.254", p1)
    sw3.add_route("10.0.0.0/8",      "10.0.0.1",       p2)

    # Apprentissage ARP
    sw3.arp_learn("192.168.20.254", "BB:BB:BB:BB:BB:02")
    sw3.arp_learn("10.0.0.1",       "CC:CC:CC:CC:CC:03")

    print("\n[1] Trame IPv4 reçue sur Port 0 (L3 forward) :")
    frame_ip = EthernetFrame(
        src_mac    = "AA:BB:CC:DD:EE:10",
        dest_mac   = "AA:00:00:00:10:01",   # destination = SVI du switch
        ether_type = EthernetFrame.ETHER_IPV4,
        payload    = b"\x45\x00...",         # en-tête IP simulé
    )
    sw3.forward(frame_ip, p0)

    print("\n[2] Trame ARP reçue sur Port 1 (L2 forward hérité) :")
    frame_arp = EthernetFrame(
        src_mac    = "BB:BB:BB:BB:BB:10",
        dest_mac   = EthernetFrame.ETHER_BROADCAST,
        ether_type = EthernetFrame.ETHER_ARP,
        payload    = b"ARP Request",
    )
    sw3.forward(frame_arp, p1)

    sw3.show_mac_table()
    sw3.show_routing_table()
    sw3.show_arp_table()

    # ── Démonstration Liskov Substitution Principle ──────────────────────────
    print(f"\n{SEP}")
    print("SOLID-L — Principe de substitution de Liskov")
    print(SEP)

    def commuter(switch: L2Switch, frame: EthernetFrame, port: Port) -> None:
        """Fonction qui accepte n'importe quel L2Switch (ou sous-classe)."""
        print(f"\n  Appel via interface L2Switch sur {switch!r}")
        switch.forward(frame, port)

    print("\nL2Switch utilisé :")
    commuter(sw2, frame_a, port0)

    print("\nL3Switch utilisé à la place (substitution transparente) :")
    commuter(sw3, frame_arp, p1)   # L3Switch se comporte comme un L2Switch pour l'ARP
