# NICO V27.7.2 · Atlas plus lisible et plus visuel

29 novembre 2026 · Version des calculs financiers V27.3 (inchangée). Seul `atlas_html.py` change (et la constante `VERSION` de `nico.py`). Prix, taux, rendements, portes, verdict, confiance et ligne TRI sont identiques à la V27.7.1 (contrôlé par `regression_atlas.py` et `compare_rendus.py` sur les 16 cas).

Demandes de Nico du 29/11/2026, appliquées au rendu Atlas :

1. **Profil Lynch visible** : « Cyclique · Ralentissement » passe sous la ligne du secteur, dans un grand badge jaune.
2. **Pourcentages, jamais « /100 »** : capital préservé, grille Actifs, force du pari et score Mister Market s’affichent en %.
3. **Pas de « ,0 » inutile** : 21,0 % → 21 %, 7,0× → 7×, 3,00 € → 3 €. La ligne TRI garde son format d’origine.
4. **Courbe du BPA** : chaque segment est vert si le BPA monte, rouge s’il baisse, avec la variation en % au-dessus de chaque point. Une phrase donne la croissance publiée par an et l’écart entre le BPA de sortie du central et le dernier BPA publié.
5. **Tableau « Dernier exercice clos » retiré** des ratios quantitatifs.
6. **Les 5 chiffres clés** prennent toute la largeur : une ligne par chiffre, barrette du rouge vif au vert fluo, curseur et grande valeur colorée. Échelles de lecture : ROIC − WACC de −10 à +20 pts, rendement FCF/EV de 0 à 15 %, dette nette/EBITDA de +4× à −2× (inversé), EV/EBIT de 25× à 0× (inversé), croissance de −10 à +20 %. Pour les remplacements sectoriels sans échelle, le curseur suit le niveau du moteur (vert, jaune, rouge).
7. **BPA & cash libre** : une phrase d’analyse sous le graphique (croissance du BPA, régularité du cash libre, conversion, écart du dernier exercice).
8. **Rendement × confiance** : carte en dégradé du rouge vif (fragile) au vert fluo (perle), point du jour bien visible avec son étiquette. Le cercle du prix maximum reste affiché quand le cours est au-dessus.
9. **Ce que les chiffres confirment** : chaque ligne (CA, marge, BPA, FCF/action) affiche la variation, une flèche colorée et une explication. Une synthèse compte les indicateurs en progrès et en recul et signale un cash libre qui recule bien plus que le bénéfice.
10. **Prix & scénarios** : sous « Ce que le cours exige », réglette à 4 bandes (taux exigé, −5, −10) avec le cours du jour et « si j’achète aujourd’hui → X %/an », puis « Pile ou face » (100 € investis aujourd’hui après quatre ans, dividendes compris, d’après le capital préservé du moteur).
11. **Police plus grande** partout (corps 17 px, notes 14 à 16 px).
12. **Une couleur par partie** : chaque carte a un liseré et une pastille colorés (vert, jaune, orange, rouge, gris) qui disent d’un coup d’œil si la partie est bonne. Règles : qualité selon les paliers de Nico (≥ 70 vert, 65 jaune, 60 orange, < 60 rouge) ; croissance centrale ≥ 5 % vert, 0–5 % orange, < 0 rouge, guidance abaissée au mieux orange ; prix selon la grille figée (taux exigé, −5, −10) ; décision et conclusion selon la consigne du moteur ; perle selon le quadrant.

**Lecture seule** : la réglette réutilise `prix_pour` du moteur aux taux exigé −5 et −10 (même définition que le prix maximum, minimum du central et des flux pondérés) ; la borne verte est le prix maximum publié par le moteur. Aucune de ces vues ne modifie un calcul.

## Tests

- `python tests_atlas/regression_atlas.py /chemin/vers/le/moteur_V27.7.1` : 16 cas ✅ (la vérification « Dette nette / fonds propres » est remplacée par la présence des barrettes ; les comparaisons de nombres ignorent les « ,0 » retirés).
- `python tests_atlas/test_v277.py` : OK.
