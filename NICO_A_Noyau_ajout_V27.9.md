# NICO V27.9 · Machine à cash et risques prioritaires

Complément du 30 novembre 2026, fondé sur V27.8. Pour chaque nouvelle analyse opérationnelle, renseigner `machine_cash` et enrichir `risques.registre` selon ce contrat. Utiliser les dernières publications disponibles au jour de l'analyse. Les hypothèses de notation et les seuils sont expérimentaux et seront à confronter aux cas réels.

## Travail de l'analyste

Lire le dernier rapport annuel et les publications postérieures. Identifier un à trois risques susceptibles de compromettre la thèse. Retenir les risques spécifiques et expliquer leur transmission aux revenus, marges ou cash. Prioriser explicitement de 1 à 3. La priorité relève de l'analyste, sauf hiérarchie explicite de la direction.

Enrichir chaque entrée existante de `risques.registre` avec les champs ci-dessous. Conserver les champs historiques `fait`, `mecanisme`, `gravite`, `indicateur`, `hypothese`. Pour une source entreprise, écrire le document, sa date, son URL dans `source`, et sa page ou rubrique dans `page`. `date` accepte AAAA-MM-JJ et JJ/MM/AAAA. Pour une analyse personnelle, sourcer les faits et préciser l'inférence. Une source insuffisante affiche une attribution à documenter. Les anciens registres restent lisibles. Le tri utilise d'abord la priorité explicite, puis la gravité, et affiche trois entrées au maximum.

```json
{"priorite":1,"fait":"Concentration commerciale","mecanisme":"Perdre le client principal réduirait les volumes et la marge.","gravite":"ÉLEVÉE","indicateur":"Part du premier client et commandes de ce client","hypothese":"Exemple fictif","origine":"ENTREPRISE","source":"Rapport annuel fictif, URL à remplacer","date":"2026-03-20","page":"Risques, p. 38","evolution":"AUGMENTE","seuil":"Client principal perdu ou commandes en baisse de plus de 20 % sur deux publications"}
```

`origine` vaut ENTREPRISE ou ANALYSTE. `evolution` vaut DIMINUE, STABLE ou AUGMENTE. Sélectionner des seuils adaptés à l'entreprise avant la prochaine publication. Distinguer risque anticipé et rupture déjà constatée.

## Grille de fonctionnement économique

Les cinq piliers utilisent des appréciations sourcées, calculées ensuite par une grille fixe. L'analyste doit documenter des chiffres comparables dans `preuve`, leurs dates, la cause des variations et les éventuels retraitements. Le moteur calcule la note et contrôle la complétude. La véracité des preuves reste à vérifier dans les sources.

| Pilier | Poids | Preuves à relever |
|---|---:|---|
| demande | 20 % | Croissance organique et volumes, rétention ou commandes selon le métier. Distinguer inflation, acquisitions et véritable demande. |
| marges | 20 % | Niveau des marges brute et opérationnelle, évolution annuelle, pouvoir de prix, coûts, mix. Évaluer le niveau face au métier et au cycle. |
| cash | 25 % | FCF par action diluée et conversion du bénéfice en CFO sur plusieurs périodes. Expliquer BFR, capex de maintenance et croissance, SBC et dilution sans double retraitement. |
| capital | 20 % | ROIC et spread face au coût du capital, rendement des investissements, acquisitions comprises, capacité de financement. |
| execution | 15 % | Objectifs antérieurs datés, réalisations et guidance comparable. Dépasser des attentes abaissées ou relever un BPA grâce aux rachats demande une réserve. |

Le champ `niveau` prend FAIBLE (20), MOYEN (50), SOLIDE (80) ou EXCELLENT (100). FAIBLE signifie que l'indicateur révèle une fragilité économique. MOYEN signifie que le fonctionnement reste acceptable avec des réserves importantes. SOLIDE exige une performance soutenable démontrée. EXCELLENT exige une performance supérieure durable, étayée sur plusieurs années et contextualisée face aux pairs. Indiquer le repère chiffré qui justifie le niveau. Les niveaux restent des jugements d'analyse, sans seuil universel de marge ou de ROIC.

Le champ `tendance` prend BAISSE_FORTE (−30), BAISSE (−15), STABLE (0), HAUSSE (+10). Examiner la variation sur un an, les douze mois glissants et l'historique de trois à cinq ans. Une baisse forte compromet la capacité à produire du cash ou traduit une détérioration simultanée de plusieurs preuves du pilier. Documenter la matérialité et les causes. Éviter de facturer un même fait dans plusieurs piliers. Une hausse de marge appartient à `marges`. Dans `execution`, évaluer la tenue des engagements et la révision de la perspective à définition constante.

Chaque pilier vaut niveau + tendance, borné de 0 à 100. Le score total est la moyenne pondérée, tronquée à l'entier. Aucun prix, multiple, mouvement de cours ou trésorerie accumulée n'entre dans ce score. Il s'affiche en %, avec la mention score conventionnel, distinct d'une probabilité de rendement. La note de qualité et la confiance restent calculées par leurs règles existantes.

## Contrat machine_cash

```json
{"machine_cash":{"frequence":"T","observations":[{"fin":"2026-09-30","publication":"2026-11-05","piliers":{"demande":{"niveau":"SOLIDE","tendance":"STABLE","definition":"Volumes organiques comparables sur un an","preuve":"Exemple fictif : volumes +5 % contre +5 % un an plus tôt, gains de clients confirmés.","source":"Rapport T3 fictif, page et URL à remplacer"},"marges":{"niveau":"SOLIDE","tendance":"STABLE","definition":"Marge opérationnelle publiée, périmètre constant","preuve":"Exemple fictif : marge 22 %, stable sur un an, mix homogène.","source":"Rapport T3 fictif"},"cash":{"niveau":"SOLIDE","tendance":"STABLE","definition":"FCF par action diluée et CFO/bénéfice sur 12 mois","preuve":"Exemple fictif : FCF/action +5 %, conversion 95 %, BFR et capex expliqués.","source":"Rapport T3 fictif"},"capital":{"niveau":"SOLIDE","tendance":"STABLE","definition":"ROIC acquisitions incluses, capital moyen","preuve":"Exemple fictif : ROIC 20 % pour un coût du capital 10 %, stable.","source":"Rapports annuels et calcul documenté fictifs"},"execution":{"niveau":"SOLIDE","tendance":"STABLE","definition":"Guidance annuelle initiale comparée au réalisé et à la dernière révision","preuve":"Exemple fictif : objectifs tenus, guidance maintenue à périmètre constant.","source":"Communiqués fictifs datés"}}}],"rupture":{"active":false}}}
```

`frequence` vaut T ou S. Chaque observation porte sur un trimestre ou semestre autonome, avec une comparaison sur un an et des données de cash glissantes si disponibles. Conserver les observations précédentes, leurs preuves et leurs définitions. L'historique affiche les notes calculées avec la même version de grille. Ne pas remplacer une observation ancienne par des informations connues ultérieurement.

Les cinq piliers sont obligatoires pour publier une note. La couverture affiche les poids documentés. Un manque ne vaut jamais zéro et ne permet jamais de gonfler une moyenne. Les dates futures, incohérentes, dupliquées ou non consécutives, les définitions changeantes et les données trop anciennes suspendent le score et l'achat. Intervalle accepté entre fins de périodes : 70–110 jours pour T et 150–215 pour S. Âge maximal de la dernière clôture : 190 jours pour T et 305 pour S. La grille doit intégrer au moins la publication citée dans `resultats.publication.date`.

## Effet sur les décisions

| Score | État |
|---|---|
| 80–100 % | Excellente |
| 65–79 % | Solide |
| 50–64 % | Fragilisée |
| 35–49 % | Enrayée |
| 0–34 % | Très dégradée |

**Choix prudent de cette version** : un score inférieur à 65 % suspend l'achat et le renfort durables. Pour une reprise après un passage sous 65 %, deux publications comparables consécutives à au moins 65 % sont requises. Conserver l'historique complet pour que cette règle puisse fonctionner. Une première analyse sans historique reçoit la note de sa publication mais ne prouve aucune reprise antérieure.

Une rupture matérielle explicite (`rupture.active: true`, `preuve`, `source`, `date`) ferme la porte quel que soit le score. Sa levée doit être justifiée dans le dossier, après vérification des faits. Le filtre d'érosion V27.8 demeure une condition indépendante. Une note élevée ne le lève pas.

Une position détenue au score faible appelle un réexamen de thèse. Les règles historiques de vente gardent leur priorité. Le score seul ne déclenche aucune vente automatique. La Voie B conserve ses propres conditions et sa sortie écrite. Les prix plafonds restent des valorisations conditionnelles et le bandeau explique la suspension. La note TRI affiche l'état et le score, avec les 19 champs conservés.

Pour les anciens dossiers sans `machine_cash`, afficher « À documenter » et conserver leur fonctionnement. Pour une nouvelle analyse opérationnelle, le bloc est requis par ces instructions. Un bloc présent mais incomplet ferme la nouvelle porte. Banques, branches Actifs, ETF or et Pari utilisent leurs méthodes sectorielles ; la jauge industrielle affiche « Grille sectorielle requise ». Une adaptation chiffrée de ces branches demande un calibrage spécifique. Les documents qualitatifs et les risques restent affichés.

## Installation et tests

Décompresser le ZIP V27.9. Dans GitHub, remplacer `nico.py`, `atlas_html.py`, `tests_atlas/regression_atlas.py`, ajouter `machine_cash.py`, `tests_atlas/test_v279.py` et ce complément. Les autres fichiers du paquet sont nécessaires aux imports et rendus existants.

Dans le projet ChatGPT, remplacer le ZIP moteur par V27.9 et ajouter ce complément. Garder les instructions antérieures et le portefeuille. La V27.9 reprend intégralement la V27.8, dont le complément est inclus. Si V27.8 n'était pas installée, utiliser tous les fichiers du ZIP et ajouter également son complément au projet.

Tests : `python tests_atlas/test_v279.py`, `python tests_atlas/test_v278.py`, `python tests_atlas/test_v277.py`, `python tests_atlas/test_v2773.py`. Régression comparative : `python tests_atlas/regression_atlas.py /chemin/vers/V27.8`.

Les tests logiciels vérifient les calculs, les entrées incomplètes, les décisions et les rendus. La pertinence boursière des poids et seuils reste à tester hors échantillon. Les fichiers d'aperçu utilisent exclusivement des données fictives.
