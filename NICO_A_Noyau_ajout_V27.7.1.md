# NICO V27.7.1 · Tuiles Atlas et FCF après SBC

Complément au noyau V27.7. Les ajustements interviennent en lecture seule, après le calcul des prix et de la ligne TRI. La version de valorisation est V27.3.

- Les cinq tuiles Atlas gardent une hauteur commune. Chaque tuile affiche une valeur, une note de huit mots maximum et au plus une ligne courte. L’attribut `title` rassemble la note complète, la source et les détails. La valeur, le liseré supérieur et la pastille prennent la couleur de l’état.
- L’offre de rachat théorique utilise le FCF normalisé après déduction de la SBC documentée. Si la SBC manque, l’hypothèse affichée précise que le FCF est brut. L’offre sur l’exemple fictif Solis est de 41,02 € avec la SBC documentée.
- La tuile Qualité utilise la médiane des trois à cinq exercices clos consécutifs les plus récents. Elle indique « Médiane N ans » quand trois ou quatre exercices sont disponibles. Un écart ROIC–WACC ou ROE–coût des fonds propres nécessite toujours un coût du capital renseigné.
- La tuile Cash calcule le rendement sur FCF brut lorsque la SBC manque. Le texte prévient du risque de surestimation. Une pastille qui aurait été verte devient jaune. Les états rouge et gris subsistent lorsque leurs conditions s’appliquent.
- Le contrôle du signe du levier crée une alerte et une entrée dans les contrôles si le levier est supérieur à +0,05 avec une dette nette négative, ou inférieur à −0,05 avec une dette nette positive. Dans l’exemple Solis, le levier fictif vaut −0,40×, soit −80 M€ de dette nette rapportés à 200 M€ de fonds propres.

## Tests

- `python tests_atlas/test_v277.py` vérifie aussi la valeur de l’offre Solis, le cas sans SBC, les historiques courts ou interrompus et l’alerte de cohérence.
- `python tests_atlas/regression_atlas.py /chemin/vers/le/moteur_V27.7` compare 16 dossiers et lance également `compare_rendus.py`.
