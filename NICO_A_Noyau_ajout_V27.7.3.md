# NICO V27.7.3 · Rendu Atlas

29 novembre 2026. Mise à jour de présentation de la V27.7.2. Le moteur continue d’utiliser les calculs V27.3.

- Le bandeau place le profil Lynch et le stade de vie sous le secteur. Les titres et pastilles qualifient chaque section. Les cartes, notes et chiffres ont une typographie plus grande. Sur téléphone, les cartes se lisent sur une colonne et les graphiques annuels défilent dans leur propre cadre.
- Les cinq chiffres clés occupent une ligne entière chacun. Le segment coloré de chaque barrette indique la classe du moteur. Une valeur dont la qualité est incertaine reste jaune même si sa valeur brute est élevée. Le gris correspond à une lecture indisponible.
- La trajectoire centrale est en pointillés. Les variations entre exercices adjacents sont vertes à la hausse, rouges à la baisse et grises à l’équilibre. Un trou de série interrompt le tracé. Le bilan annuel distingue la variation en points de marge de la variation relative en pourcentage. Le rapprochement du BPA et du cash libre indique la couverture de la série.
- La carte rendement × confiance utilise le taux exigé et 80 % d’indice de confiance comme frontières. Le point plein marque le cours et le losange marque le prix maximum quand il est affichable et inférieur au cours.
- Les quatre bandes du prix reprennent les bornes et les taux déjà calculés. Quand le risque baissier fixe un plafond inférieur au prix compatible avec le rendement cible, la réglette affiche le plafond séparément. Le graphique de gain ou perte est cumulé sur quatre ans, dividendes nets inclus.
- Les scores dans le texte de la fiche sont en pourcentage et les décimales nulles sont retirées. La ligne TRI reste au format de 19 champs. Le tableau secondaire « Dernier exercice clos » retiré en V27.7.2 reste absent.

## Installation

- Sur GitHub, depuis la V27.7.2, remplacer `atlas_html.py` et `nico.py`. Dans `nico.py`, seule la constante de version change.
- Dans le projet, remplacer l’ancien ZIP moteur par `NICO_Moteur_V27.7.3.zip` et ajouter ce fichier Markdown. Garder le noyau et les compléments précédents déjà actifs, ainsi que le registre du portefeuille et le mode revue. Le ZIP contient les dépendances Atlas et les ressources sectorielles. Si les fichiers GitHub sont encore en V27.7.1, les deux remplacements indiqués suffisent aussi pour le rendu, les autres composants d’exécution des deux ZIP fournis étant identiques.

## Vérification

- `python tests_atlas/regression_atlas.py /chemin/vers/la/V27.7.2` compare les calculs et la ligne TRI sur 16 cas et vérifie la génération en mode revue.
- `python tests_atlas/test_v277.py` et `python tests_atlas/test_v2773.py` contrôlent les lectures financières existantes et les cas limites d’affichage.
- La régénération d’EVS à partir des données d’origine donne les mêmes sorties financières et la même ligne TRI. L’aperçu est annoté pour signaler le rapprochement à faire avec les comptes publiés. Le BPA dilué comparatif 2024 est de 3,01 € dans le [rapport annuel EVS 2025](https://evs.com/sites/default/files/2026-04/EVS%20-%20ANNUAL%20REPORT%202025%20-%20ENG.pdf). Le FCF/action d’origine nécessite une définition et un calcul reproductibles.
