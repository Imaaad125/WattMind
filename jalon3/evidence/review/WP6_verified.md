# WP6 - NEXUS - Equipe 13
Source: WattMind_EXP002_results.zip, edge_metrics.csv et uci_metrics.csv.
Regle: F1 32.745%; EXP001 72.994%; foret 81.850%; compact 81.951%. Exactitude foret 91.233%, compact 91.367%, variation +0.133 point. Rappel 75.158% vers 74.525%. 891 noeuds, tableaux 7170 octets, parite C++/Python 3000/3000. La regle de surcharge reste independante.
Prevision UCI: MAE 325.133 Wh contre 405.777 Wh pour la meilleure reference simple (heure precedente), gain 19.87%. Un foyer reel, prevision glissante a une heure. Detection: donnees synthetiques, foyers disjoints.
Supervision proposee (non validee en exploitation): surveiller distributions V/I/P/T, taux d'alertes et donnees manquantes; revue hebdomadaire. Sur donnees etiquetees, declencher une evaluation de reentrainement si F1 baisse de 5 points ou rappel sous 70%. Valider sur foyers disjoints avant remplacement. Aucun reentrainement automatique revendique.
Notebook EXP002 copie avec identification corrigee; sorties conservees, pas de nouvelle execution.
