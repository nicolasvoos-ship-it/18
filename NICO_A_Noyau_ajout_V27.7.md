# NICO V27.7 · Offre de rachat théorique et cinq chiffres clés

29 novembre 2026 · Version des calculs financiers V27.3

L’Atlas affiche deux lectures supplémentaires. L’offre de rachat théorique apparaît sous Mister Market. Les cinq chiffres clés ouvrent la carte Ratios quantitatifs. **Lecture seule.** Ces blocs sont calculés après la décision et la ligne TRI. La comparaison avec le prix au pire est ajoutée aux contrôles du baissier avec l’état `None`, sans incidence sur sa qualification.

## Entrées communes

| Champ facultatif | Définition |
|---|---|
| `quanti.ebitda_meur` | EBITDA normalisé du dernier exercice clos, commun à l’offre et au ratio de dette. |
| `quanti.ebit_meur` | Résultat opérationnel du dernier exercice clos. |
| `quanti.fcf_normalise_meur` | FCF normalisé, médiane sur trois exercices clos, avant déduction de la SBC. À défaut, médiane des trois derniers FCF par titre clos si consécutifs, convertie en total avec les titres dilués documentés et le change de cotation. |
| `quanti.sbc_meur` | Rémunération en actions du dernier exercice. Indiquer 0 lorsqu’elle est effectivement nulle. |
| `quanti.ev_ebit_mediane_5ans` | Historique comparable, sur cinq ans. |
| `quanti.croissance_5ans_pct` et `quanti.croissance_5ans_metrique` | Croissance annualisée en % avec métrique `BPA`, `CA`, `VCT_PAR_ACTION` (valeur comptable tangible par titre, secteur financier) ou `ANR_PAR_ACTION` (actifs). |
| `quanti.dividendes_meur`, `quanti.rachats_nets_meur`, `quanti.actif_net_tangible_meur` | Entrées facultatives pour les remplacements financiers. Dividendes et rachats nets sur le même exercice. Les émissions réduisent les rachats nets. |
| `dette_nette_m` | En M€, sur la base de `meta.capitalisation_meur`. À défaut, signe inversé de `plancher.tresorerie_nette_meur`. Le tableau peut également lire la dette/trésorerie documentée de Pari ou Actifs. |
| `actions_diluees_m` | Nombre de titres dilués en millions, sur la même unité que le cours, dont équivalents ADR le cas échéant. Le moteur peut reprendre `meta.actions_diluees_m` ou `valo.cash_action.actions_diluees_m`. |

Les montants monétaires des nouveaux champs sont **déjà convertis en M€**, comme la capitalisation. Pour une publication dans une autre devise, déclarer `quanti.devise_publication` et `quanti.taux_conversion` (EUR pour une unité de publication) pour documenter la conversion effectuée lors de la saisie. Le moteur applique `meta.fx_eur` uniquement lorsqu’il doit passer entre EUR et devise de cotation pour un montant par titre ou une donnée existante en devise de cotation. Une conversion ambiguë conduit à « devise à confirmer ».

Les nombres acceptent également les entrées NICO documentées `[valeur, provenance, source]`. Les exemples de montants, ratios et sources complètes figurent dans `tests_atlas/Exemple_V27.7_Solis_BIM.json`.

## Offre de rachat

- Hypothèses fixes. TRI de 20 % sur cinq ans, dette à 8 %, économie d’impôt de 25 % sur l’intérêt et mise minimale de 35 %. Sortie au multiple d’entrée.
- Les années 1 à 4 lisent les quatre BPA du baissier. Pour l’année 5, le brief fournit quatre BPA et un horizon de cinq ans. La convention retenue prolonge **le rythme du baissier entre les exercices 3 et 4**. Si l’un des deux BPA est non positif, prolonger leur écart absolu. La trajectoire garde les valeurs négatives.
- La bissection cherche le plus grand prix d’entreprise compatible avec le rendement, en distinguant les segments avant et après plafonnement de la dette. La pente du ratio des mises est contrôlée sur le segment recherché. Le modèle suit la récurrence du brief jusqu’à l’année 5. Lorsque la dette nette passe en trésorerie nette, le solde négatif reste dans la récurrence. Le résultat de référence est 456,60 M€ pour une trajectoire plate d’EBITDA à 100 et FCF à 60.
- Champs de rachat facultatifs. `rachat.levier_max_ebitda` fixe la borne. À défaut, le moteur emploie 4× pour Stalwart, Slow Grower et Socle dividende, 2,5× pour Cyclique et Turnaround et 3,5× autrement. Le taux de mise affiché est celui de l’offre résolue. `rachat.actionnaire_controle_pct` et `rachat.flottant_pct` alimentent le drapeau de crédibilité.
- Le scénario théorique est inapplicable à Pari, Actifs et au secteur financier. L’absence d’un intrant explique la valeur non disponible. L’offre est un repère du modèle, distinct d’une transaction observée.

## Les cinq chiffres clés

1. **Qualité** · médiane de cinq exercices de ROIC moins WACC. Pour un financier, ROE moins coût des fonds propres. L’intensité du capital déjà calculée porte l’alerte sur le ROIC.
2. **Cash** · FCF normalisé moins SBC, rapporté à EV. La pastille compare le rendement FCF ajouté à la croissance centrale au taux exigé. La Visite rapporte du FCF par titre projeté au cours. Ici, la fenêtre est historique, la base est EV et la SBC est déduite. Pour un financier, rendement distribué. Pour Pari, années de trésorerie.
3. **Risque** · dette nette sur EBITDA. Pour un financier, repère de solvabilité à lire dans le dossier.
4. **Prix** · EV sur EBIT face à sa médiane, ou aux seuils absolus documentés lorsque l’historique manque. Remplacements selon la branche. Cours sur valeur comptable tangible, EV sur CA ou cours sur ANR. Les remplacements sans seuil dans le brief ont une pastille grise.
5. **Croissance** · croissance historique normalisée adaptée à la branche et comparaison avec le central lorsqu’ils mesurent le même indicateur. Les révisions BPA sur trois mois relisent exactement les entrées des Signaux avancés.

## Vérifications

- `python tests_atlas/test_v277.py` couvre le cas manuel de bissection, la monotonie, les données manquantes et les branches.
- `python tests_atlas/regression_atlas.py /chemin/vers/le/moteur_V27.6.2` rejoue les cinq cas d’origine et les onze variantes, puis relance `compare_rendus.py` sur les mêmes dossiers, avec les registres propres aux cas concernés.
- `Diff_V27.6.2_vers_V27.7.patch` contient les différences de `nico.py` et `atlas_html.py`.
