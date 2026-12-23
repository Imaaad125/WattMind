# WattMind | Energie et cout du prototype | Jalon 3

## Charge de reference

[M] 1617 mesures distinctes en 1893.0 secondes entre premiere et derniere reception. [E] 27538 octets/min de publications MQTT et confirmations reconstruites, hors TLS, TCP, retransmissions et deuxieme liaison du broker. Ce volume ne donne pas le temps radio reel.

## Estimation du noeud [E]

Les trois variantes conservent la meme acquisition et la meme telemetrie. Seul le placement de l'inference change. Le calcul couvre la puce ESP32 sous 3,3 V, hors capteurs, LED, convertisseur USB, regulateur, PC et serveur. La consommation du foyer simule est une autre grandeur.

Modele sans veille profonde, 24 h sur 24. Hypothese de travail par seconde, 10 ms en emission Wi-Fi 802.11g a 190 mA et 990 ms en ecoute a 97,5 mA (milieu de 95 a 100 mA). Veille 0 ms. Courant moyen = (190 x 10 + 97,5 x 990) / 1000 = 98,425 mA. Charge = courant moyen x 24 = 2 362,2 mAh/j. Puissance = 324,8 mW. Energie = 7,80 Wh/j. Le CSV explore aussi 1 et 50 ms/s. Ces durees sont des hypotheses. Une economie S3 ne peut etre etablie sans mesurer les etats radio et CPU sur carte. Le temps Wokwi de 0.0631 ms [I] ne mesure pas le courant.

## Budget indicatif en DA [E]

Banc de simulation physique basse tension uniquement. Carte 2 450 + DHT22 1 100 + provision non cotee 600 pour deux potentiometres, LED, resistance et cablage = 4 150 DA. Alimentation USB, PC, broker et acces Internet deja disponibles sans surcout suppose. Hors livraison, electricite, maintenance, taxes supplementaires et instrumentation secteur. Aucun achat effectue.

| Placement | Materiel | Hebergement mensuel additionnel | Premiere annee |
|---|---:|---:|---:|
| S1 serveur loue hypothetique | 4150 | 2900 | 38950 |
| S1 Docker local sur PC existant | 4150 | 0 | 4150 |
| S2 Fog sur PC existant | 4150 | 0 | 4150 |
| S3 Edge avec passerelle existante | 4150 | 0 | 4150 |

Le test utilise Docker local et Wokwi. Le VPS est un scenario de budget, sans validation de capacite. Le banc physique est facultatif. La simulation ne demande aucun achat de carte.

## Choix propose

Conserver la detection et le seuil independant sur ESP32 pour fonctionner en cas de coupure du Fog. Confier historique et analyse temporelle au Fog. Reserver le Cloud aux traitements differes. Les 932 decisions concordantes justifient la coherence du modele EXP-002, sans prouver un gain energetique. Les temps REST incluent le transport local alors que les temps Edge sont simules.

## References

- Espressif, ESP32 Series Datasheet, RF Current Consumption, 3,3 V et 25 degres C. https://documentation.espressif.com/esp32_datasheet_en.pdf
- DZProto, ESP32 DevKit V1. https://dzproto.com/store.html
- Digibox, DHT22 DG1041. https://digibox-dz.com/fr/products/DG1041/
- Octenium, VPS Algerie 2 Go. https://octenium.com/serveur-vps-algerie
