# NICO V27.8 · Acheter la qualité, reconnaître l’érosion, suivre les cycles

Complément du 30 novembre 2026. Utiliser le moteur V27.8 pour les analyses et les revues. Le prix plafond reste une valorisation conditionnelle. Une évolution de la décision apparaît dans le dossier et dans la note de la ligne TRI à 19 champs.

## Acheter et renforcer

Avant de lire le prix, réunir les trois derniers exercices annuels publiés sur un périmètre comparable. Renseigner le tableau habituel de croissance en séparant réalisés et estimés, puis le ROIC annuel avec ses années de clôture. Préférer le BPA dilué et le FCF par action, ajustés pour les splits. Documenter les retraitements, les changements de périmètre et l’origine du cash. Une variation de stocks ou un investissement de croissance peut temporairement peser sur le FCF. Comparer le flux d’exploitation et les capex avant d’interpréter le signal.

| Mesure | Seuil cumulé sur trois exercices clos |
|---|---|
| BPA et FCF par action, chacun | recul d’au moins 10 % |
| Marge opérationnelle, à défaut brute puis nette | recul d’au moins 2 points |
| ROIC | recul d’au moins 2 points |

Chaque mesure doit reculer pendant les **deux** intervalles annuels. Une seule marge intervient. Trois signaux sur quatre suspendent l’achat et le renfort durables. La fiche donne les exercices, les valeurs et la couverture. Avec une base par action négative, la variation est rapportée à sa valeur absolue. Avec une base nulle, la comparaison relative est indisponible. Les séries interrompues et les valeurs marquées comme estimations sont écartées. Les branches financières, Actifs et Pari utilisent leurs méthodes propres. L’historique incomplet réduit la couverture du diagnostic et empêche la priorité qualité. Il peut laisser subsister une entrée autorisée par les portes historiques. Le contrôle mesure une trajectoire et ne diagnostique pas sa cause. À la publication suivante, réexaminer la cause, le bilan et les nouvelles mesures. Pendant l’érosion, une décote tactique doit satisfaire toutes les conditions propres à la Voie B, avec une sortie écrite.

**Priorité qualité.** Entre candidats déjà admissibles en Voie A, examiner en premier ceux qui ont quatre mesures disponibles, aucun signal de recul persistant, un BPA et un FCF par action positifs et en progression sur la fenêtre, sans repli sur le dernier exercice, et un ROIC supérieur au coût du capital sur les trois ans. Le moteur exige aussi une qualité définitive, une boule de neige étayée et un TRI central à multiple constant au moins égal au taux exigé. Renseigner les débouchés, le financement et la durée dans les champs habituels du noyau. La publication intégrée doit être sourcée et dater de 215 jours au plus, le cours de sept jours au plus. Vérifier les communications parues jusqu’au jour de l’analyse. Dans la revue, le classement exige aussi une actualisation du jour avec publication rapprochée de la veille. La priorité départage les dossiers au sein d’un même niveau de revue et de détention.

## Quand encaisser

Pour les positions tactiques détenues, maintenir l’objectif, l’échéance et l’invalidation consignés à l’entrée. Pour une ligne durable détenue, si le rendement depuis le cours actuel passe même légèrement sous l’exigence, une érosion confirmée, des débouchés documentés comme limités ou un rendement marginal documenté inférieur au coût du capital peuvent déclencher **ALLÉGER**. Les deux derniers cas s’appliquent hors socle dividende. Les règles existantes de rejet, de sortie tactique, de perte baissière et de recherche de remplaçante gardent leur ordre. Aucune tranche de vente forfaitaire. Évaluer les coûts de cession, la fiscalité effective et le rendement de l’emploi des liquidités avant exécution. Comparer le rendement futur de chaque euro investi aujourd’hui. Le gain depuis le PRU est une information distincte.

## Cycle de marché

Dans le JSON d’une société ou à la racine du lot de revue, saisir le bloc facultatif suivant, avec des clôtures ajustées homogènes d’IWDA en EUR. Exemple fictif.

```json
{"iwda":{"cloture_eur":90,"max_cloture_52s_eur":100,"date":"2026-11-27","date_sommet":"2026-06-05","source":"Exemple fictif de série de clôtures ajustées"}}
```

Calculer le sommet sur les 52 semaines se terminant à la clôture fournie et conserver la source. Dès **10 %** de repli, la revue isole les dossiers actualisés qui passent la priorité qualité. Sur une fiche individuelle, le même signal apparaît dans Décision & portefeuille. Cette convention organise la recherche. La direction du prochain mouvement reste inconnue. Les tailles, le taux exigé et les conditions d’entrée proviennent des dossiers. Un sommet hors fenêtre, une clôture de plus de sept jours, une source vide ou un prix incohérent rendent le contexte indisponible.

## Cycle de l’activité

Pour un dossier cyclique, choisir à l’avance une mesure publiée de demande adaptée à l’entreprise, par exemple les commandes en volume ou les ventes organiques à prix constants. Relever sa variation sur un an et la variation annuelle de la marge opérationnelle en points, sur deux trimestres ou semestres consécutifs. Utiliser des périodes autonomes avec un périmètre constant. Ne pas comparer un premier semestre et un cumul neuf mois. Pour un actif extractif, documenter à part le prix réalisé, le coût complet et le financement au creux. Un volume de production seul ne mesure pas la demande.

```json
{"cycle_observe":{
  "frequence":"T",
  "indicateur_demande":"Commandes en volume à périmètre constant",
  "observations":[
    {"fin":"2026-06-30","publication":"2026-07-30","demande_yoy_pct":4,"marge_op_yoy_pts":0.8,"source":"Exemple fictif, rapport T2"},
    {"fin":"2026-09-30","publication":"2026-10-30","demande_yoy_pct":6,"marge_op_yoy_pts":1.2,"source":"Exemple fictif, rapport T3"}
  ]
}}
```

Utiliser « S » pour les semestres. Deux périodes où les deux indicateurs progressent sur un an amènent à réexaminer la valorisation de milieu de cycle et le bilan au creux. Deux replis concordants amènent à rejouer le baissier. Des signes mixtes laissent le cycle incertain. Une publication future, une paire non consécutive ou trop ancienne laisse le cycle à documenter. Le contrôle de date accepte 70–110 jours entre fins trimestrielles et 150–215 entre fins semestrielles. La dernière clôture peut remonter à 190 ou 305 jours respectivement. Toujours prendre la dernière publication disponible à la date d’analyse.

Établir le bénéfice normalisé avec les marges sur un cycle complet, le chiffre d’affaires soutenable et la base de titres actuelle. Comparer la société à ses pairs sur la même période pour distinguer demande sectorielle et perte de parts de marché. Un rebond chez les concurrents accompagné de nouvelles pertes chez la société affaiblit la thèse cyclique. La normalisation et ce rapprochement relèvent de l’analyste. Le signal de publication ne donne aucun bonus de rendement.

## Vérifier l’avantage

Conserver les dossiers horodatés avant décision, y compris les sociétés écartées. À 12 et 24 mois, comparer en EUR, dividendes, frais et change compris, les dossiers retenus, les écartés et la sélection de la V27.7.3 sur le même univers. Comparer aussi à IWDA et, pour les cycliques, à des pairs sectoriels. Documenter nombre de cas, rendement excédentaire, perte maximale et rotation. Inclure les sociétés disparues et les données effectivement publiées à l’époque. Les seuils ci-dessus sont des hypothèses de décision. Les tests logiciels vérifient leur application. La surperformance reste à tester hors échantillon.

## Installation depuis la V27.7.3

- **Projet ChatGPT**. Remplacer le ZIP moteur par `NICO_Moteur_V27.8.zip`. Ajouter le présent `NICO_A_Noyau_ajout_V27.8.md`. Remplacer également l’exemplaire séparé de `nico_revue.py` par celui du ZIP.
- **GitHub**. Remplacer `nico.py`, `nico_revue.py`, `atlas_html.py` et `tests_atlas/regression_atlas.py`. Ajouter `tests_atlas/test_v278.py` et ce complément.
- **Contrôle**. Exécuter `python tests_atlas/test_v278.py`, `python tests_atlas/test_v277.py`, `python tests_atlas/test_v2773.py` et `python tests_atlas/regression_atlas.py /chemin/vers/V27.7.3`.
