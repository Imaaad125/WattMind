# WattMind | Capture Wi-Fi Wokwi du 21 decembre 2026

[I] Simulation IEEE 802.11, duree 1965,5 s sur l'horloge Wokwi. Le fichier comprend 34518 trames, aucune tronquee. Les 19656 balises Wi-Fi sont exclues du calcul par port.

Filtre Wireshark : tcp.port == 8883. Ce port correspond au trafic attendu du courtier. 10789 trames, dont 4593 vers le serveur (1418038 octets) et 6196 vers le simulateur (724004 octets). Total 2142042 octets, soit 65389.2 octets par minute sur la capture entiere. Somme des longueurs originales des trames selectionnees, en incluant les en-tetes, les confirmations TCP et les retransmissions eventuelles. Le volume differe de l'estimation JSON et MQTT seule.

Ces trames ne constituent pas un comptage des publications MQTT ou des confirmations applicatives. La capture seule ne mesure pas le delai publication-confirmation de l'ESP32. Conserver les resultats du banc Docker separement.
