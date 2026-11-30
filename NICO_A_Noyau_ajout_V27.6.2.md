# NICO V27.6.2 · Rendu Atlas PC
29 novembre 2026 · Version des calculs financiers V27.3 (inchangée)

**Cette section remplace le paragraphe « Instructions de restitution en vigueur » du noyau V27.5.1.** Le reste du noyau s'applique sans changement.

## Instructions de restitution en vigueur

Pour un nouveau titre, charger le JSON documenté dans le moteur livré avec cette version. Exécuter `python nico.py dossier.json -o resultats`. Le dossier est rendu **en Atlas** pour toutes les branches (Voie A, pari, Actifs, exclusion, assurance or). Remettre le HTML comme fichier téléchargeable et la ligne TRI de 19 champs. L'ancien rendu reste disponible avec `--carnet conviction`, `--carnet contre-examen` ou `--carnet historique` (fichier suffixé). La revue trimestrielle produit aussi des dossiers Atlas.

## Ce que l'Atlas lit, et d'où

L'Atlas ne calcule ni prix, ni rendement, ni verdict, ni ligne TRI. Il lit les sorties de la **branche active** du moteur.

| Bloc | Source moteur |
|---|---|
| Bandeau | `meta.cours` et `meta.date_cours` (cours daté par action), `R.PA` nommé selon la branche : « Prix maximum d'achat » (Voie A), « Prix d'achat du pari », « Plafond d'achat de l'actif ». Prix non publiable : motif du moteur. Décision : `R.action.act` (`id="nico-action"`). |
| Tuile 1 · rendement | `R.retenu` face à `R.tx`, grille figée (seuil, −5, −10). Pari suspendu : mention « indicatif ». |
| Tuile 2 · profil | Voie A : `R.gc`. Pari : `pari.croissance_ca_centrale_pct`. Actifs sectoriels : décote sur l’ANR d’aujourd’hui (avant décote de holding). Minière et pétrole-gaz : note de la grille Actifs. |
| Tuile 3 · confiance | `R.confiance.pct` en %, lu au prix d'achat de référence. **La note sur 4 de la maquette est supprimée.** |
| Tuile 4 · capital | `R.cap_cours` /100 (baissier, casse du pari ou stress de l’actif sectoriel ou valeur au coût marginal pour une société extractive). |
| Qualité | trois ratios selon `lecture.lynch.categorie` et la branche (tableau ci-dessous), point de vigilance = premier risque CRITIQUE ou ÉLEVÉ du registre. |
| Croissance | BPA publié puis central (`R.sources_g`), CA pour un pari, valeurs par action pour un actif ; les quatre pastilles `R.pastilles` et le veto guidance dans leur logique actuelle. |
| Ratios quantitatifs | marge, rentabilité, conversion, Q, Piotroski, Altman, Beneish, sans doublon avec les ratios Lynch. |
| BPA & cash libre | exercices clos de `R.sources_g`, **BPA mauve, cash libre turquoise**. Point absent = trou dans la courbe. |
| Perle | `R.retenu`, `R.tx`, `R.confiance.pct`. Cercle au prix maximum seulement si le prix est publié et le cours au-dessus, placé au rendement calculé à ce prix. |
| Prix & scénarios | Voie A : chaque scénario lu avec `flux`/`tri` du moteur, ligne « flux pondérés » avec les poids effectifs, ligne **Rendement retenu** et la **méthode qui le fixe** (central ou pondérés) ; méthode qui fixe le prix (central, pondérés ou règle des −40 %). Pari : central et casse du module. Actifs sectoriels : stress et trois sorties à cinq ans. Minière et pétrole-gaz : coût marginal, moyenne sur cinq ans avec futures lorsqu’ils existent, prix du jour. Données lues dans les sorties du moteur. Jauge Mister Market du moteur. |
| Ajuster mon prix | simulateur net existant (`donnees_ajustement_prix`), affiché là où le moteur le propose (Voie A valorisable, hors ligne tactique). |
| Décision | action, verdict, taille et tranches (Voie A), bloc de la Partition, deux KPI de `carnet.these.kpi` (à défaut `lecture.voyants`), invalidation, arbitrage, statut watchlist. |
| Fin | forces / faiblesses, conclusion, **ligne TRI de 19 champs avec bouton Copier** (`id="nico-tri-copie"`), sources et contrôles. |

### Trois ratios Lynch

| Profil | Ratios |
|---|---|
| Pari actif | marge brute · années de trésorerie (porte anti-story) · cours / CA |
| Actifs sectoriels | cours / ANR · capital préservé au stress · plafond au stress |
| Minière et pétrole-gaz | grille Actifs · durée des réserves · quartile de coûts |
| SLOW_GROWER ou socle dividende | couverture du dividende par le cash libre · rendement du dividende · croissance centrale |
| STALWART | croissance centrale · rendement à multiple constant · rendement du dividende |
| FAST_GROWER ou non classé | croissance centrale · rentabilité médiane face au coût du capital · conversion en cash |
| CYCLIQUE | capital préservé · rentabilité au creux · PER sur BPA normalisé |
| TURNAROUND | croissance centrale · capital préservé · pilier bilan |

### Champ facultatif

`atlas.bandeau` = nom d'un fichier image (jpg, png, webp, 2,5 Mo au plus) placé à côté du JSON. Le mode Revue cherche également ce fichier à côté du dossier référencé dans le lot. L’image fournie passe avant l’illustration déduite du secteur.

Sans fichier propre à la société, l’Atlas détecte un thème d’après la branche du moteur, le secteur et l’activité du dossier. Les illustrations sectorielles incluses sont génériques et signalées comme telles. Le dossier peut préciser `atlas.theme` avec l’une des clés suivantes : `architecture`, `technologie`, `immobilier`, `eau`, `mines`, `energie` (pétrole et gaz), `transition` (électricité et renouvelables), `sante`, `commerce`, `finance`, `jeux`, `or`, `neutre`. Si le thème ne dispose pas d’image, sa palette est appliquée en dégradé. Les illustrations sont intégrées au HTML, qui peut s’ouvrir hors connexion.

Dans GitHub, placer `atlas_visuels.py` et le dossier `atlas_visuels/` au même niveau que `nico.py` et `atlas_html.py`. Le thème affecte le bandeau et les accents de mise en page. Les couleurs de lecture des scores gardent leur signification.

## Ajout de lecture dans le moteur

`calc_actifs_sectoriels` publie `rdt_scenarios` (rendement net de chaque scénario au cours) et `rdt_prix` (rendement central au plafond). Lecture seule : prix, taux, tailles, portes, verdict et ligne TRI inchangés. `VERSION = V27.6.2`, `VERSION_VALORISATION = V27.3`.

## Contrôle de concordance

`tests_atlas/compare_rendus.py ANCIEN_MOTEUR NOUVEAU_MOTEUR DOSSIER_TESTS fichiers…` rend chaque dossier avec le moteur V27.5.1 d'origine et avec l'Atlas V27.6, puis vérifie : ligne TRI identique champ par champ, consigne identique, `retenu`, `PA`, `tx`, `cap_cours` et verdict identiques, prix, rendement et capital de l'Atlas égaux aux champs 6, 9 et 10 de la ligne TRI, motif affiché et cercle masqué quand le prix n'est pas publié.

## Contrôles supplémentaires V27.6.1

Le curseur de Mister Market utilise une valeur adaptée au CSS. Les libellés de l’Atlas reprennent les poids effectifs, la dilution du pari, la TOB, la fiscalité des plus-values, le précompte, la retenue étrangère et les frais dans les sections où ces hypothèses s’appliquent. Le tableau quantitatif montre la dette nette rapportée aux fonds propres quand le levier est documenté. La ligne tactique affiche le plan du registre et la cotation d’un ADR indique son unité.

Dans la branche extractive, le moteur expose également le rendement net au prix maximum à partir de sa fonction de rendement existante. La carte affiche ce repère lorsque le cours est au-dessus du plafond publiable.

Depuis le dossier du moteur, lancer `python tests_atlas/regression_atlas.py /chemin/vers/le/moteur_V27.5.1`. Le test rejoue les cinq cas d’origine et onze variantes, compare l’export de calcul et la ligne TRI, puis vérifie le contenu du rendu et le chargement d’un bandeau en mode Revue. Les seuls nouveaux champs de l’export concernent les rendements affichés à partir des flux Actifs.
