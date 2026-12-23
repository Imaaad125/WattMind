# WattMind | Comparaison EXP-002 | 21 decembre 2026

Les 932 mesures Wokwi du demarrage 2a7590dde476976a (1 a 932) ont ete rejouees sur PC et dans Docker. Les trois sorties concordent sur 932 cas, dont 379 positifs. Cette concordance ne mesure pas la justesse des predictions.

| Variante | Moyenne (ms) | Ecart type (ms) | Perimetre |
|---|---:|---:|---|
| S1 [M] | 5.635 | 3.087 | HTTP local vers Docker, session persistante, reponse JSON incluse |
| S2 [M] | 0.086 | 0.186 | Fonction Python locale du Fog |
| S3 [I] | 0.063 | 0.030 | Temps rapporte par le simulateur ESP32 |

Les durees excluent la collecte et le transport MQTT. Elles ne permettent pas de classer les machines physiques. Les 932 requetes S1 totalisent 78 505 octets JSON et les reponses 28 892 octets hors en-tetes. S2 et S3 calculent localement sans appel REST supplementaire. Le trafic MQTT persiste. Les compteurs Docker sont cumulatifs.

Memoire [M] : instantane Docker pendant la charge 38,25 Mio (CPU 39,42 %). Processus recepteur Fog 18,25 Mio de memoire residente, hors lanceur. Le banc Python est distinct du recepteur. Le fichier model_data.h occupe 17 688 octets sur disque, la RAM ESP32 reste a mesurer. Ces perimetres sont differents.

Sur les 3 000 exemples etiquetes de test, S1 et S2 donnent 2 153 vrais negatifs, 58 faux positifs, 201 faux negatifs et 588 vrais positifs. Exactitude 91,37 %, precision 91,02 %, rappel 74,52 %, F1 81,95 %. Conserver une alarme independante. S3 ne fait pas partie de ce test etiquete.

Reproduction depuis app avec le meme historique SQLite et le modele EXP-002 : docker compose up -d inference puis ..\runtime\Scripts\python.exe benchmark_j3_live_21.py. Les fichiers CSV sont les sorties individuelles. Dans summary.json les statistiques temporelles suivent l'ordre effectif, moyenne, ecart type echantillonnal. Les matrices suivent TN, FP, FN, TP, exactitude, precision, rappel, F1.
