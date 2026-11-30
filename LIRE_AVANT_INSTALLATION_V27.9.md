# NICO V27.9

Version construite sur V27.8. Lire NICO_A_Noyau_ajout_V27.9.md avant une nouvelle analyse.

## Projet ChatGPT

Remplacer le ZIP moteur par NICO_Moteur_V27.9.zip et ajouter séparément NICO_A_Noyau_ajout_V27.9.md extrait de ce paquet. Si V27.8 n’était pas installée, ajouter aussi NICO_A_Noyau_ajout_V27.8.md. Conserver le noyau existant et le portefeuille. Pour nico_revue.py séparé, reprendre celui du paquet.

## GitHub

Si V27.8 est installée, remplacer nico.py, atlas_html.py et tests_atlas/regression_atlas.py. Ajouter machine_cash.py, tests_atlas/test_v279.py, tests_atlas/Exemple_V27.9_Machine.json et le complément V27.9. Sinon reprendre l’ensemble des modules du ZIP.

## Vérifications

14 nouveaux tests unitaires et d’intégration passent. Les tests V27.8, V27.7 et V27.7.3 passent. La régression comparative couvre 16 dossiers et la revue. Les rendus HTML sont générés et contrôlés par les tests. La vérification visuelle dans un navigateur reste à effectuer, le navigateur local étant indisponible et son téléchargement bloqué.

Ouvrir apercu/Exemple_V27.9_Machine.html pour voir une entreprise fictive passée de 80 % à 35 %. Tous les chiffres de cet aperçu servent à tester le moteur.

Le seuil prudent de suspension est 65 %. La grille repose sur des appréciations documentées de l’analyste. Son efficacité financière reste à tester sur les cas réels. Les branches sectorielles spécifiques affichent une grille à adapter.
