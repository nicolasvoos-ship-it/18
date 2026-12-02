# NICO V27.10 · Signal avancé sur les prix de vente

Utiliser cette lecture complémentaire lorsqu’un prix observable peut faire bouger les bénéfices de l’entreprise. Dans la DRAM, préciser le produit et le débouché. DDR4 pour PC, DDR4 grand public, DDR5 pour serveurs et HBM suivent des marchés différents. Préciser aussi la région si les tendances s’opposent. Vérifier la dernière publication de l’entreprise et les sources sectorielles récentes à la date du dossier.

## Données à relever

| Champ | Fait à documenter |
| --- | --- |
| `offre` | Capacité réellement disponible, arrêt confirmé, sortie de gamme, réallocation ou démarrage daté. Un projet d’usine ne vaut pas production. |
| `demande` | Commandes, réservations, reports et demande finale. Préciser si les commandes sont avancées par précaution ou de saison. |
| `disponibilite` | Stocks chez les fournisseurs ou les clients, délais et taux de service. Si les stocks divergent, nommer les deux côtés du canal. |
| `prix_avance` | Tendance du spot, prime spot sur contrat à référence et unité comparables, ou dernières offres documentées. Chercher plusieurs relevés ou transactions représentatives. Un mouvement d’une seule séance ne suffit pas. |
| `contrats` | Prix de contrats signés, ou évolution publiée sur le même produit. Une prévision de contrat reste dans la note de suivi. |

La direction décrit la **pression sur le prix**. Une baisse de capacité peut donc être `HAUSSIER`. Les autres valeurs sont `BAISSIER`, `NEUTRE` et `MIXTE`. Affecter un fait à une seule ligne. Par exemple, une commande anticipée alimente la demande. Pour conclure aussi sur les stocks, chercher une mesure distincte. Sans fait exploitable, omettre la ligne. Renseigner la date de publication et, si elle est différente, la date de l’observation. Les dates postérieures à l’analyse sont écartées.

## Règle de lecture

Deux des trois signaux offre, demande et disponibilité doivent pointer dans le même sens. Un signal fondamental opposé ou mixte, ou un prix avancé à contresens de ces deux signaux, donne **Signaux divergents**. Si le prix avancé converge, il corrobore la direction. Les contrats déjà observés restent visibles pour suivre la transmission, sans servir au déclenchement.

Les observations expirent après 120 jours pour l’offre, 60 jours pour demande et disponibilité, 30 jours pour le prix avancé et 100 jours pour les contrats. Ce sont des repères de veille. Une information plus récente qui invalide le fait doit le remplacer avant son expiration. Relever un prochain événement vérifiable, typiquement la prochaine négociation ou publication. Conserver les anciens dossiers datés pour mesurer ensuite le délai et la fréquence des faux signaux.

## Transmission au dossier

Renseigner, dès que possible, la part des ventes exposées, le calendrier des renégociations, les plafonds contractuels, les volumes et l’évolution des coûts unitaires. Si l’entreprise achète le produit, rechercher quelle part du surcoût elle peut répercuter et avec quel délai. Pour un producteur, en première approximation à volumes constants, la sensibilité du CA du groupe est la part du CA exposée qui se renégocie multipliée par la variation du prix réalisé. Faire ensuite le pont vers la marge et le BPA avec les coûts, impôts et actions diluées. Une hausse du benchmark peut coexister avec une baisse des volumes ou un prix réalisé plafonné.

La rubrique s’affiche dans **Croissance** sur Atlas. Les sources sont saisies lors de la préparation du dossier. Les calculs de valorisation V27.3 continuent d’utiliser les hypothèses saisies dans les scénarios. La grille est une règle de lecture testée sur des exemples. Sa capacité prédictive reste à mesurer sur un historique de signaux datés.

## Format JSON à ajouter au dossier

```json
{
  "prix_vente": [
    {
      "marche": "DDR4 pour PC",
      "exposition": "Décrire les unités vendues, les prix renégociables et la part du CA exposée.",
      "a_surveiller": "Prix contractuels au T3 et rythme de substitution par la DDR5.",
      "signaux": {
        "offre": {
          "direction": "HAUSSIER",
          "date": "2025-06-05",
          "source": "TrendForce",
          "url": "https://www.trendforce.com/presscenter/news/20250605-12608.html",
          "fait": "Les principaux fournisseurs réduisent la production DDR4."
        }
      }
    }
  ]
}
```

Le tableau `prix_vente` peut contenir plusieurs marchés. Le fichier `tests_atlas/Exemple_V27.10_DRAM.json` contient les faits de deux dates, à utiliser séparément. La date utilisée par le moteur est celle de `meta.date_eval`.
