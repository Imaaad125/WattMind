# WattMind | Test de coupure du 21 decembre 2026

[M] Banc local isole. Client Edge Python, courtier Mosquitto 2.1.4 dans Docker, code Fog du projet et base SQLite de test. Les donnees sont synthetiques. Le premier essai a expire avant abonnement. La reprise ajoute une attente de demarrage. Aucun arret du broker EMQX distant.

120 publications successives QoS 0 et confirmations applicatives QoS 1. Horloge unique perf_counter_ns du client, avant publish et dans le rappel de confirmation. Une seule mesure en vol. Moyenne 59,329 ms, ecart type echantillonnal 8,456 ms, mediane 62,929 ms. Le temps inclut les boucles Python, le courtier, le stockage et le retour. Il ne mesure ni le trajet Internet de Wokwi ni le rendu du tableau de bord.

Apres la confirmation 120, arret reel du conteneur Mosquitto. Pendant 10 s hors ligne, le client ajoute 10 mesures en memoire, 5 normales puis 5 surcharges detectees. Redemarrage et reconnexion explicites par le script, renvoi hors ordre et 3 doublons. La confirmation reste a 120 en attendant 121, puis atteint 122 et finalement 130. SQLite contient 130 identifiants distincts de 1 a 130. Le tampon Python ne valide pas le tampon du firmware.

test.pcap contient 1283 trames TCP du banc local sur le port 1883, capture Ethernet dans le reseau du courtier de test. Filtre Wireshark tcp.port == 1883. Ne pas presenter comme une capture Wi-Fi Wokwi.

Reproduction depuis app avec Docker actif, images app-inference et eclipse-mosquitto:2.1.4-alpine disponibles. Lancer ..\runtime\Scripts\python.exe network21b.py. Requiert les modules locaux fog, ai et test_fog.

Complement non execute: rtt_optional.patch cible le sketch local. Appliquer sur une copie privee compatible, puis compiler. Le compteur associe la premiere publication reussie au numero exact de la confirmation cumulative et inclut les delais de retransmission. RAM supplementaire des tableaux 4800 octets. Collecter au moins 100 lignes [RTT]. Exporter la capture de la simulation depuis le menu WiFi. Le correctif reste a tester.