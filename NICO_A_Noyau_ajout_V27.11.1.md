# NICO V27.11.1 · Correctifs de la contre-expertise

## Résultat financier et trésorerie à la sortie

Dans un dossier qui valorise la trésorerie nette séparément, le moteur conserve les effets financiers des catalyseurs dans le BPA publié par les scénarios. Il enlève automatiquement leur effet net d’impôt par titre de la base valorisée au multiple d’exploitation, à la date exacte de sortie. La trésorerie nette est ajoutée une fois. Le moteur ne déduit pas la variation de trésorerie à partir du montant des intérêts. Documenter `tresorerie_an4` après prise en compte du financement du projet et de la dilution pertinente.

Par défaut, `produit_fin_an4` ou, à défaut, `valo.produit_financier_action` désigne le produit financier **hors effets chiffrés dans** `financier_m`. Si un ancien dossier a déjà incorporé ces effets manuellement dans un `produit_fin_an4` final chiffré, ajouter `"produit_fin_an4_inclut_catalyseurs": true` au scénario concerné, ou rétablir la valeur hors effets. Le multiple des dossiers sans séparation de trésorerie conserve son périmètre.

## Guidance et consensus

Lors d’une nouvelle analyse, documenter les deux repères pour chaque catalyseur projeté. Utiliser `previsions.guidance` et `previsions.consensus`, avec `statut` égal à `NON`, `PARTIEL`, `OUI`, `INCONNU` ou `INDISPONIBLE`. Justifier chaque statut. Pour `PARTIEL` ou `OUI`, indiquer quatre `retrait_bpa` signés déjà retirés de la base, ou `base_reconstruite: true` et expliquer comment la base hors effets a été construite. Déduire l’effet de la base une seule fois, à la préparation des hypothèses. Les retraitements déclarés servent de preuve et le code ne les applique pas une deuxième fois.

```json
{
  "previsions": {
    "guidance": {"statut": "INDISPONIBLE", "justification": "Indiquer la dernière publication consultée."},
    "consensus": {
      "statut": "PARTIEL",
      "justification": "Indiquer la source et les exercices d'où les effets ont été retirés.",
      "retrait_bpa": [0, 0, 0.05, 0.10]
    }
  }
}
```

Dans la fiche, contrôler les lignes « Points à vérifier » avant de reprendre le prix. Les anciennes fiches à catalyseurs sans les nouveaux champs restent lisibles avec une alerte. Lorsque le BPA de base hors catalyseurs atteint ou dépasse le BPA du consensus au même exercice et que l’ajout est positif, le contrôle se déclenche même si un motif d’écart a été saisi. Ce signal appelle une vérification du périmètre. Une base indépendante peut légitimement dépasser le consensus.

## Titres, distributions et scénario baissier

- **Titres.** Renseigner un nombre dilué récent en millions dans les champs habituels. Un écart d’un facteur dix ou plus face à la trajectoire de base déclenche une alerte. Vérifier la période, l’unité, le split et le ratio ADR. Le format compact avec provenance est accepté pour les BPA de base.
- **Dividendes.** Si l’hypothèse est une enveloppe totale, renseigner `distribution_totale_m` sur les quatre exercices du scénario. Elle est divisée par le nombre final de titres dilués en millions. Si l’hypothèse est un dividende par titre explicite, conserver `dps` et justifier sa cohérence avec la politique de distribution et le cash disponible. Une variation du nombre de titres accompagnée d’un dividende positif explicite appelle une vérification.
- **Baissier.** Si une contribution positive reste retenue, documenter le fait déjà sécurisé ou réalisé dans `preuve_baissier`. Privilégier des commandes fermes, un prix signé ou des économies réalisées. En présence d’un effet incertain, réestimer le baissier avant de reprendre le capital préservé. L’alerte laisse le scénario visible pour permettre cette vérification.

Les prix contractuels du signal V27.10 restent des observations de transmission. Pour en tirer un effet sur le BPA, chiffrer le prix réellement encaissable sur les volumes exposés et le calendrier des renégociations dans les hypothèses du catalyseur.
