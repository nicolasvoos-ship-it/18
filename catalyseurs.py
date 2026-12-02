"""Convertit les catalyseurs documentés en BPA de scénario, à partir d'une base explicite."""

import math


SCENARIOS = ('baissier', 'central', 'haussier')
ZERO = (0, 0, 0, 0)
ETATS = ('PROJETE', 'A_SUIVRE')
ETATS_PREVISIONS = ('NON', 'PARTIEL', 'OUI', 'INCONNU', 'INDISPONIBLE')


def _objet(brut, chemin):
    if not isinstance(brut, dict):
        raise ValueError(f'{chemin} doit être un objet.')
    return brut


def _texte(brut, chemin):
    if not isinstance(brut, str) or not brut.strip():
        raise ValueError(f'{chemin} est à renseigner.')
    return brut.strip()


def _fini(x):
    return type(x) in (int, float) and math.isfinite(x)


def _serie(brut, chemin):
    if not isinstance(brut, (list, tuple)) or len(brut) != 4 or not all(_fini(x) for x in brut):
        raise ValueError(f'{chemin} doit contenir quatre nombres finis, un par exercice.')
    return tuple(brut)


def _previsions(brut, chemin):
    brut = _objet(brut, chemin)
    resultat = {}
    for origine in ('guidance', 'consensus'):
        if origine not in brut:
            continue
        cle = f'{chemin}.{origine}'
        fiche = _objet(brut[origine], cle)
        statut = _texte(fiche.get('statut'), f'{cle}.statut')
        if statut not in ETATS_PREVISIONS:
            raise ValueError(f'{cle}.statut doit être NON, PARTIEL, OUI, INCONNU ou INDISPONIBLE.')
        motif = _texte(fiche.get('justification'), f'{cle}.justification')
        resultat[origine] = dict(statut=statut, justification=motif)
        if statut in ('PARTIEL', 'OUI'):
            if fiche.get('base_reconstruite') is True:
                resultat[origine]['base_reconstruite'] = True
            else:
                retrait = _serie(fiche.get('retrait_bpa'), f'{cle}.retrait_bpa')
                if not any(retrait):
                    raise ValueError(f'{cle}.retrait_bpa doit documenter un retrait effectif ou une base reconstruite.')
                resultat[origine]['retrait_bpa'] = retrait
    return resultat


def _effets_annuels(brut, chemin):
    brut = _objet(brut, chemin)
    hypothese = _texte(brut.get('hypothese'), f'{chemin}.hypothese')
    ca = _serie(brut.get('ca_m', ZERO), f'{chemin}.ca_m')
    marge = _serie(brut.get('marge_contributive_pct', None if any(ca) else ZERO), f'{chemin}.marge_contributive_pct')
    autre = _serie(brut.get('autre_roc_m', ZERO), f'{chemin}.autre_roc_m')
    financier = _serie(brut.get('financier_m', ZERO), f'{chemin}.financier_m')
    titres = _serie(brut.get('titres_delta_m', ZERO), f'{chemin}.titres_delta_m')

    roc = [ventes * (taux / 100) + reste for ventes, taux, reste in zip(ca, marge, autre)]
    avant_impot = [op + fin for op, fin in zip(roc, financier)]
    taux = brut.get('impot_pct', None if any(avant_impot) else 0)
    impot = _serie((taux,) * 4 if _fini(taux) else taux, f'{chemin}.impot_pct')
    if any(not 0 <= t <= 100 for t in impot):
        raise ValueError(f'{chemin}.impot_pct doit rester entre 0 et 100 %.')
    net = [benefice * (1 - fiscalite / 100) for benefice, fiscalite in zip(avant_impot, impot)]
    financier_net = [fin * (1 - fiscalite / 100) for fin, fiscalite in zip(financier, impot)]
    if not all(_fini(x) for x in roc + net + financier_net):
        raise ValueError(f'{chemin} produit un résultat non fini.')
    return dict(hypothese=hypothese, ca_m=ca, roc_m=roc, net_m=net, financier_net_m=financier_net, titres_delta_m=titres)


def _projeter(brut, dates, scenarios, devise, applicable):
    date_eval, lire_date = dates
    bloc = _objet(brut, 'catalyseurs')
    recherche = _texte(bloc.get('recherche'), 'catalyseurs.recherche')
    projets = bloc.get('projets')
    if not isinstance(projets, list):
        raise ValueError('catalyseurs.projets doit être une liste, éventuellement vide.')

    pistes = []
    noms = set()
    for i, projet in enumerate(projets, 1):
        chemin = f'Catalyseur {i}'
        projet = _objet(projet, chemin)
        piste = {champ: _texte(projet.get(champ), f'{chemin}.{champ}') for champ in
                 ('nom', 'etat', 'mecanisme', 'preuve', 'source', 'date', 'a_surveiller')}
        nom = ' '.join(piste['nom'].casefold().split())
        if nom in noms:
            raise ValueError(f'{chemin} est déjà renseigné.')
        noms.add(nom)
        publication = lire_date(piste['date'])
        if not (date_eval and publication and publication <= date_eval):
            raise ValueError(f'{chemin} requiert une date de source complète disponible à la date d’évaluation.')
        if piste['etat'] not in ETATS:
            raise ValueError(f'{chemin}.etat doit être PROJETE ou A_SUIVRE.')
        if piste['etat'] == 'PROJETE':
            if not applicable:
                raise ValueError(f'{chemin} : la projection requiert une valorisation opérationnelle fondée sur le BPA.')
            hypotheses = _objet(projet.get('scenarios'), f'{chemin}.scenarios')
            piste['scenarios'] = {k: _effets_annuels(hypotheses.get(k), f'{chemin}.{k}') for k in SCENARIOS}
            piste['previsions'] = _previsions(projet.get('previsions', {}), f'{chemin}.previsions')
            if 'preuve_baissier' in projet:
                piste['preuve_baissier'] = _texte(projet['preuve_baissier'], f'{chemin}.preuve_baissier')
            if not any(any(s[k]) for s in piste['scenarios'].values() for k in ('ca_m', 'net_m', 'titres_delta_m')):
                raise ValueError(f'{chemin} ne comporte aucun effet chiffré. Utiliser A_SUIVRE pour une piste non quantifiée.')
        pistes.append(piste)

    lecture = dict(recherche=recherche, projets=pistes)
    actifs = [p for p in pistes if p['etat'] == 'PROJETE']
    if not actifs:
        return lecture
    if not devise or bloc.get('devise') != devise:
        raise ValueError('catalyseurs.devise doit correspondre à la devise du BPA des scénarios.')

    scenarios = _objet(scenarios, 'valo.scenarios')
    lecture['scenarios'] = {}
    for nom in SCENARIOS:
        chemin = f'valo.scenarios.{nom}'
        sc = _objet(scenarios.get(nom), chemin)
        if sc.get('produit_fin_an4_inclut_catalyseurs') is True and not _fini(sc.get('produit_fin_an4')):
            raise ValueError(f'{chemin}.produit_fin_an4 doit être chiffré si les catalyseurs y sont déjà inclus.')
        base = _serie(sc.get('bpa_hors_catalyseurs'), f'{chemin}.bpa_hors_catalyseurs')
        titres_base = _serie(sc.get('titres_dilues_m'), f'{chemin}.titres_dilues_m')
        contributions = [p['scenarios'][nom] for p in actifs]
        titres = [initial + sum(c['titres_delta_m'][i] for c in contributions) for i, initial in enumerate(titres_base)]
        if any(not _fini(n) or n <= 0 for n in (*titres_base, *titres)):
            raise ValueError(f'{chemin} requiert un nombre de titres dilués fini et positif avec et hors catalyseurs.')

        for c in contributions:
            c['bpa_delta'] = [(net - bpa * variation) / final for net, bpa, variation, final in
                              zip(c['net_m'], base, c['titres_delta_m'], titres)]
        bpa = [initial + sum(c['bpa_delta'][i] for c in contributions) for i, initial in enumerate(base)]
        if not all(_fini(x) for x in bpa):
            raise ValueError(f'{chemin} produit un BPA non fini.')
        financier = [sum(c['financier_net_m'][i] for c in contributions) / n for i, n in enumerate(titres)]
        if not all(_fini(x) for x in financier):
            raise ValueError(f'{chemin} produit un effet financier par titre non fini.')
        resultat = dict(base=base, bpa=bpa, titres_base_m=titres_base, titres_finaux_m=titres)
        if any(financier):
            resultat['financier_catalyseurs_par_titre'] = financier
        if 'distribution_totale_m' in sc:
            distribution = _serie(sc['distribution_totale_m'], f'{chemin}.distribution_totale_m')
            if any(x < 0 for x in distribution):
                raise ValueError(f'{chemin}.distribution_totale_m ne peut être négatif.')
            dividendes = [montant / n for montant, n in zip(distribution, titres)]
            if not all(_fini(x) for x in dividendes):
                raise ValueError(f'{chemin} produit un dividende par titre non fini.')
            resultat['dps'] = dividendes
        lecture['scenarios'][nom] = resultat
    return lecture


def projeter_catalyseurs(brut, dates, scenarios, devise, applicable):
    try:
        return _projeter(brut, dates, scenarios, devise, applicable)
    except OverflowError as exc:
        raise ValueError('Les hypothèses des catalyseurs dépassent les limites numériques.') from exc
