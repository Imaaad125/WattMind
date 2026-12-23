from pathlib import Path
import csv,json,zipfile,datetime,shutil
root=Path('evidence')
p=root/datetime.datetime.now().strftime('Energy_DA_%Y%m%d_%H%M%S')
p.mkdir()
a=json.loads((root/'delivery_20261221_182957/summary.json').read_text())
b=json.loads((root/'S123_20261221_182524/summary.json').read_text())
assert a['unique']==a['count']==1617 and b['live']['edge_differences']==0
base=2450+1100+600
with (p/'scenarios.csv').open('w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['scenario','TX_ms_per_s_E','RX_ms_per_s_E','mA_E','mAh_day_E','mW_E','Wh_day_E','hardware_DA_E','monthly_DA_E','year1_DA_E'])
 for name,fee in [('S1_VPS',2900),('S1_local_Docker',0),('S2_existing_PC',0),('S3_existing_gateway',0)]:
  for tx in [1,10,50]:
   i=(tx*190+(1000-tx)*97.5)/1000
   w.writerow([name,tx,1000-tx,i,round(i*24,3),round(i*3.3,3),round(i*3.3*24/1000,5),base,fee,base+12*fee])
   if tx==10:print(name,i*24,i*3.3*24/1000,base+12*fee)
rate=60*(a['publish']+a['ack'])/a['elapsed_s']
text=f"""# WattMind | Energie et cout du prototype | Jalon 3

## Charge de reference

[M] {a['count']} mesures distinctes en {a['elapsed_s']} secondes entre premiere et derniere reception. [E] {rate:.0f} octets/min de publications MQTT et confirmations reconstruites, hors TLS, TCP, retransmissions et deuxieme liaison du broker. Ce volume ne donne pas le temps radio reel.

## Estimation du noeud [E]

Les trois variantes conservent la meme acquisition et la meme telemetrie. Seul le placement de l'inference change. Le calcul couvre la puce ESP32 sous 3,3 V, hors capteurs, LED, convertisseur USB, regulateur, PC et serveur. La consommation du foyer simule est une autre grandeur.

Modele sans veille profonde, 24 h sur 24. Hypothese de travail par seconde, 10 ms en emission Wi-Fi 802.11g a 190 mA et 990 ms en ecoute a 97,5 mA (milieu de 95 a 100 mA). Veille 0 ms. Courant moyen = (190 x 10 + 97,5 x 990) / 1000 = 98,425 mA. Charge = courant moyen x 24 = 2 362,2 mAh/j. Puissance = 324,8 mW. Energie = 7,80 Wh/j. Le CSV explore aussi 1 et 50 ms/s. Ces durees sont des hypotheses. Une economie S3 ne peut etre etablie sans mesurer les etats radio et CPU sur carte. Le temps Wokwi de {b['live']['wokwi_ms'][1]:.4f} ms [I] ne mesure pas le courant.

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
"""
(p/'Rapport.md').write_text(text,encoding='utf8')
for source in [root/'delivery_20261221_182957/summary.json',root/'S123_20261221_182524/summary.json']:shutil.copyfile(source,p/(source.parent.name+'.json'))
shutil.copyfile(__file__,p/'energy_cost21.py')
with zipfile.ZipFile(p.with_suffix('.zip'),'x',zipfile.ZIP_DEFLATED) as z:
 for x in p.iterdir():z.write(x,x.name)
with zipfile.ZipFile(p.with_suffix('.zip')) as z:print(z.filename,z.testzip(),len(z.namelist()))
