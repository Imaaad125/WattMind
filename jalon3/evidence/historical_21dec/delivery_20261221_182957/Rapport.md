# WattMind | Livraison et trafic | 21 decembre 2026

[M] Les 1 617 sequences du demarrage 2a7590dde476976a sont presentes une fois chacune. Sur les sequences 1593 a 1617, chaque nouvelle ligne observee dans SQLite figure dans la premiere reponse GET /measurements (25/25). Sondage toutes les 40 ms environ. Chronometrage PC de la requete jusqu'au decodage JSON, hors sondage, MQTT et rendu Streamlit. Moyenne 80,33 ms, ecart type echantillonnal 196,94 ms, maximum 1 024,64 ms a la sequence 1608. Le tableau interroge le service toutes les deux secondes. Le decalage des horodatages passe de 9 s a 290 s. Il ne mesure pas la latence. Pour un aller-retour applicatif, chronometrer publication et reception de la confirmation sur la meme horloge monotone ESP32 et identifier la sequence confirmee.

[E] Reconstitution MQTT 3.1.1 sur une seule liaison par message. JSON compact depuis SQLite, sujet et en-tete PUBLISH inclus. Hypotheses par sequence unique: une publication QoS 0 de mesure et une publication QoS 1 de confirmation applicative. 700 136 + 168 678 = 868 814 octets. La serialisation du firmware peut differer. Hors PUBACK, retransmissions, autres sujets, seconde liaison du broker et couches TLS/TCP/IP. Aucune capture reseau. Le CSV fournit les hypotheses par sequence.

Reproduction depuis app avec LIVE et Wokwi actifs: executer delivery_probe21.py puis delivery_summary21.py avec le nouveau dossier affiche en argument. Conserver les scripts dans app pour la reproduction.
Mediane API [M] 39.51 ms.
