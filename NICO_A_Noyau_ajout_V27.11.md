# NICO V27.11 · Catalyseurs du BPA

En V27.11.1, utiliser aussi le complément V27.11.1 pour la trésorerie et les effets financiers, la traçabilité du consensus et le calcul des dividendes par titre.

## Identifier le catalyseur

Pour une nouvelle analyse ou une mise à jour, chercher ce qui pourrait modifier matériellement le BPA sur l’horizon de quatre ans. Partir de la dernière publication et de la guidance, puis remonter aux commandes, contrats, prix, volumes, capacités et coûts utiles à la thèse. Consulter le rapport annuel, les présentations, les annonces récentes et les données de marché utiles. Dater les sources et distinguer le fait observé, les objectifs de l’entreprise et les hypothèses du dossier.

Retenir les moteurs propres à l’entreprise. Un catalyseur peut toucher la demande, le prix réalisé, le mix, la capacité livrable, les coûts, le financement ou le nombre de titres. Rechercher aussi les freins matériels. Pour chaque piste, écrire le mécanisme causal, la preuve la plus utile, la période de montée en puissance et le prochain jalon ou seuil d’invalidation. Si aucun changement chiffrable ne se dégage, documenter brièvement la recherche. Une piste intéressante avec trop peu de données reste **À surveiller**.

## Construire les scénarios

Vérifier si la guidance et le consensus intègrent déjà le changement. Partir d’un BPA de base hors effets des seuls catalyseurs chiffrés dans ce bloc. Si une prévision publique les intègre, retirer leur contribution déjà incorporée avant de la reprendre comme base ou reconstruire la base. Prendre en compte la cannibalisation, le calendrier des références annuelles, les parts récurrentes et temporaires et les effets partagés entre projets.

Construire pour chaque catalyseur les effets annuels incrémentaux du baissier, du central et du haussier. Relier la première année touchée et la trajectoire à des faits observables. Le baissier peut inclure un retard, des coûts de démarrage et un plafond de volumes. Si le signal sur les prix de vente est documenté, traduire le prix de marché en prix réalisé, sur la part effectivement exposée, au calendrier des contrats. Utiliser cette variation une seule fois dans le scénario. Les baisses de coûts, les coûts de démarrage, les amortissements et les intérêts supplémentaires doivent aussi apparaître là où ils affectent le résultat. Évaluer séparément le besoin de financement et le FCF ou les dividendes prévus quand ils changent. Actualiser les hypothèses de trésorerie et de produit financier des scénarios si le projet les modifie.

## Entrées et calcul

Le bloc racine `catalyseurs` reçoit le résumé `recherche` et la liste `projets`, qui peut rester vide si aucun catalyseur assez matériel n’est retenu. Chaque projet contient `nom`, `etat`, `mecanisme`, `preuve`, `source`, `date` de publication de la preuve et `a_surveiller`. Une preuve est disponible à la date du dossier. Les anciennes fiches peuvent être relancées avec leur source d’origine.

- `etat: A_SUIVRE` affiche le fait et son jalon.
- `etat: PROJETE` requiert une valorisation opérationnelle fondée sur le BPA, une devise de scénario cohérente et quatre effets annuels dans chaque scénario. Pour un ADR, exprimer le nombre de titres en millions d’équivalents ADR et les résultats dans la devise du BPA par ADR.

Pour chaque scénario de `valo.scenarios`, renseigner quatre `bpa_hors_catalyseurs` et quatre `titres_dilues_m` du scénario de base. Le moteur produit `bpa` à partir de ces bases et des effets. Conserver les multiples, dividendes et autres champs exigés par la valorisation. Dans le tableau de croissance, les BPA affichés reprennent le scénario recalculé. Si le CA ou le FCF prévisionnel y figure, saisir aussi des projections cohérentes avec les effets retenus.

| Champ d’un effet par scénario | À renseigner |
| --- | --- |
| `hypothese` | Explication du calendrier et des conditions du scénario. |
| `ca_m` | Variation de CA par exercice, en millions, après cannibalisation. |
| `marge_contributive_pct` | Pourcentage de contribution au résultat opérationnel sur ce CA incrémental. Obligatoire si le CA change. |
| `autre_roc_m` | Économies et coûts opérationnels qui ne figurent pas dans la marge contributive, en millions. Les coûts sont négatifs. |
| `financier_m` | Autre variation de résultat avant impôt, en millions. Les intérêts supplémentaires à payer sont négatifs. |
| `impot_pct` | Taux unique ou par exercice sur le résultat incrémental. Obligatoire s’il y a un effet avant impôt. Mettre 0 % sur une perte sans avantage fiscal prévisible. |
| `titres_delta_m` | Variation du nombre moyen de titres dilués en millions face à la base. Une émission est positive. |

Les séries sont ordonnées de l’exercice 1 à l’exercice 4. Les effets monétaires ou sur les titres laissés absents valent zéro. Les hypothèses portent sur le périmètre et la devise du BPA retenu dans `valo`. Chaque scénario suit le calcul ci-dessous.

1. Résultat opérationnel incrémental = variation de CA × marge contributive + autres effets opérationnels.
2. Résultat net incrémental = (résultat opérationnel incrémental + variation financière) × (1 − taux d’impôt).
3. BPA projeté = (BPA de base × titres dilués de base + somme des résultats nets incrémentaux) ÷ (titres dilués de base + somme des variations de titres).

L’onglet Croissance montre la trajectoire annuelle hors effets, chaque contribution par action et le total repris par les scénarios. La somme des contributions réconcilie le BPA même lorsque plusieurs catalyseurs changent le nombre de titres. Les multiples, flux et règles d’achat suivent la méthode NICO existante. Si une projection a été demandée avec des entrées incohérentes, la relance signale les champs à corriger.

L’analyste ou l’assistant prépare la recherche et les hypothèses lors de la construction du dossier. Le programme Python applique le calcul hors ligne sur les données du dossier. Le fichier `tests_atlas/Exemple_V27.11_Catalyseurs.json` illustre le bloc à intégrer et les champs à fusionner dans les trois scénarios.
