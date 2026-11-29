"""Cas ciblés des lectures V27.7 · python tests_atlas/test_v277.py."""
import copy
import json
import math
from pathlib import Path
import sys

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent))
import nico


def charger(prefix):
    p = next(TESTS.glob(prefix + '*.json'))
    return json.loads(p.read_text(encoding='utf-8'))


def traiter(d):
    return nico.traiter_dossier(d, str(TESTS / 'test_v277.py'))


def tuiles(r):
    return {t['id']: t for t in r['chiffres_cles']}


def cas_bisection():
    solution, motif = nico._offre_bissection(100, [60] * 5, 1, 3.5)
    assert not motif
    ev, dette, ratio = solution
    assert math.isclose(ev, 456.6, rel_tol=.01)
    assert math.isclose(ratio ** .2 - 1, .20, abs_tol=1e-12)

    def rendement(prix):
        initiale = min(350, .65 * prix)
        solde = initiale
        for _ in range(5):
            solde -= 60 - .08 * solde * (1 - .25)
        return ((prix - solde) / (prix - initiale)) ** .2 - 1

    points = [ev * i / 20 for i in range(1, 41)]
    rendements = list(map(rendement, points))
    assert all(x > y for x, y in zip(rendements, rendements[1:]))
    assert math.isclose(rendement(ev), .20, abs_tol=1e-12)
    assert rendement(ev * .999) > .20 > rendement(ev * 1.001)
    assert math.isclose(dette, .65 * ev)
    # Racine après le coude, dette plafonnée à 350.
    long, _ = nico._offre_bissection(100, [200] * 5, 1, 3.5)
    assert long[0] > 350 / .65 and long[1] == 350
    assert nico._offre_bissection(100, [-60] * 5, 1, 3.5)[0] is None
    assert nico._offre_bissection(100, [60] * 5, 3, 3.5)[0] is None


def cas_lectures():
    d = charger('Nemetschek')
    d['quanti'] = dict(ebitda_meur=100, ebit_meur=80, fcf_normalise_meur=75, sbc_meur=8,
                       croissance_5ans_pct=8, croissance_5ans_metrique='BPA', devise_publication='EUR')
    d['actions_diluees_m'] = 100
    d['dette_nette_m'] = -80
    d['rachat'] = dict(actionnaire_controle_pct=60, flottant_pct=35)
    d['signaux'] = {'revisions_bpa': {'consensus_3m': 100, 'consensus': 103}}
    r = traiter(copy.deepcopy(d))
    ts = tuiles(r)
    assert ts['dette']['valeur'] == -.8 and ts['dette']['texte'] == 'Trésorerie nette'
    assert r['rachat']['statut'] == 'ok' and r['rachat']['acheteur']['niveau'] == 'rouge'
    assert 'Dont SBC' in ts['cash']['detail'] and ts['croissance']['revision'] == '↑'
    assert r['baissier']['lab'] == 'CRÉDIBLE' and r['baissier']['tests'][-1][1] is None
    assert r['rachat']['ratio_prix_au_pire'] < .7
    assert 'baissier à relire' in r['rachat']['lecture']
    plus_cher = copy.deepcopy(d)
    plus_cher['quanti']['fcf_normalise_meur'] = 900
    autre = traiter(plus_cher)
    assert autre['rachat']['ratio_prix_au_pire'] >= 1
    assert autre['baissier']['lab'] == 'CRÉDIBLE' and autre['baissier']['tests'][-1][1] is None
    for key in ('PA', 'tx', 'retenu', 'cap_cours', 'confiance', 'taille', 'tranches', 'verdict_final', 'action', 'nico'):
        assert autre[key] == r[key], key
    d['dette_nette_m'] = 350
    r = traiter(copy.deepcopy(d))
    assert tuiles(r)['dette']['valeur'] == 3.5 and tuiles(r)['dette']['niveau'] == 'rouge'
    d['quanti'].pop('ebitda_meur')
    r = traiter(copy.deepcopy(d))
    assert r['rachat']['statut'] == 'n.a.' and 'EBITDA' in r['rachat']['motif']
    assert tuiles(r)['dette']['niveau'] == 'gris'

    d['quanti'].update(ebitda_meur=100, devise_publication='CNY')
    r = traiter(copy.deepcopy(d))
    assert r['rachat']['motif'] == 'devise à confirmer'
    assert all(tuiles(r)[k]['valeur'] is None for k in ('cash', 'dette', 'prix'))
    d['quanti']['taux_conversion'] = .12
    assert tuiles(traiter(copy.deepcopy(d)))['dette']['valeur'] == 3.5  # montants déjà en EUR
    d['quanti']['devise_publication'] = 'EUR'
    d['quanti'].pop('fcf_normalise_meur')
    r = traiter(copy.deepcopy(d))
    assert 'médiane des trois' in tuiles(r)['cash']['source']

    financier = copy.deepcopy(d)
    financier.setdefault('profil', {})['financier'] = True
    financier['rentabilite']['metrique'] = 'ROE (SECTEUR FINANCIER)'
    financier['quanti'].update(dividendes_meur=160, rachats_nets_meur=80, actif_net_tangible_meur=2400,
                               croissance_5ans_pct=6, croissance_5ans_metrique='VCT_PAR_ACTION')
    r = traiter(financier)
    t = tuiles(r)
    assert r['rachat']['statut'] == 'n.a.'
    assert [t[k]['label'] for k in t] == ['ROE − coût des fonds propres', 'Rendement distribué',
        'Solvabilité réglementaire', 'Cours / valeur comptable tangible', 'Croissance de la valeur tangible/action']
    assert math.isclose(t['rentabilite']['valeur'], 14.4) and t['cash']['valeur'] > 0 and t['prix']['valeur'] > 0
    assert t['dette']['valeur'] is None and t['croissance']['valeur'] == 6

    pari = charger('Orbe')
    pari['quanti'] = dict(ebitda_meur=5, croissance_5ans_pct=22, croissance_5ans_metrique='CA')
    r = traiter(pari)
    ts = tuiles(r)
    assert r['rachat']['statut'] == 'n.a.' and ts['rentabilite']['valeur'] is None
    assert ts['cash']['label'] == 'Années de trésorerie' and math.isclose(ts['cash']['valeur'], 7/6)
    assert ts['prix']['valeur'] == (120-7)/50 and ts['croissance']['valeur'] == 22
    actif = traiter(charger('Nacre'))
    assert tuiles(actif)['prix']['valeur'] > 0 and tuiles(actif)['croissance']['valeur'] is None
    assert actif['rachat']['statut'] == 'n.a.'

    for quanti, rachat in [('texte', []), ({'ebitda_meur': 'texte', 'sbc_meur': [True], 'croissance_5ans_metrique': []}, {'levier_max_ebitda': 'texte'})]:
        fragile = charger('Nemetschek')
        fragile.update(quanti=quanti, rachat=rachat)
        assert traiter(fragile)['rachat']['statut'] == 'n.a.'


def cas_v2771():
    solis = charger('Exemple')
    net = traiter(copy.deepcopy(solis))
    assert round(net['rachat']['offre_action'], 2) == 41.02
    assert net['rachat']['sbc_documentee'] is True
    assert tuiles(net)['cash']['ligne'] == 'dont SBC 11,6 %'
    assert tuiles(net)['cash']['niveau'] == 'vert'
    assert not tuiles(net)['rentabilite']['ligne']
    sans_sbc = copy.deepcopy(solis)
    sans_sbc['quanti'].pop('sbc_meur')
    brut = traiter(sans_sbc)
    assert round(brut['rachat']['offre_action'], 2) == 43.63
    assert brut['rachat']['sbc_documentee'] is False
    cash = tuiles(brut)['cash']
    assert math.isclose(cash['valeur'], 100 * 475 / (5585 - 80))
    assert cash['note'] == 'SBC non documentée : rendement possiblement surestimé'
    assert cash['niveau'] == 'jaune'
    assert nico._cash_v277(sans_sbc, dict(brut, tx=50), nico._quanti_v277(sans_sbc, brut), 'A')['niveau'] == 'rouge'
    zero_sbc = copy.deepcopy(solis)
    zero_sbc['quanti']['sbc_meur'] = 0
    zero = traiter(zero_sbc)
    assert zero['rachat']['sbc_documentee'] and tuiles(zero)['cash']['niveau'] == 'vert'

    for n, valeur in ((4, 13.5), (3, 12.6), (2, None)):
        dossier = copy.deepcopy(solis)
        dossier['rentabilite']['roic'] = dossier['rentabilite']['roic'][-n:]
        t = tuiles(traiter(dossier))['rentabilite']
        if valeur is None:
            assert t['valeur'] is None and t['niveau'] == 'gris'
        else:
            assert math.isclose(t['valeur'], valeur) and t['ligne'] == 'Médiane %d ans' % n
    lacune = copy.deepcopy(solis)
    lacune['rentabilite']['roic'] = [x for x in lacune['rentabilite']['roic'] if x[0] != 2023]
    assert tuiles(traiter(lacune))['rentabilite']['valeur'] is None
    manque_wacc = copy.deepcopy(solis)
    manque_wacc['rentabilite'].pop('wacc')
    assert tuiles(traiter(manque_wacc))['rentabilite']['valeur'] is None

    titre = 'Cohérence du signe du levier et de la dette nette'
    for levier, dette, alerte in ((-.4, -80, False), (.4, -80, True), (-.4, 80, True),
                                  (.4, 80, False), (.05, -80, False), (-.05, 80, False), (None, 80, False)):
        dossier = copy.deepcopy(solis)
        dossier['rentabilite']['levier'] = levier
        dossier['dette_nette_m'] = dette
        r = traiter(dossier)
        assert any(w.startswith(titre) for w in nico.WARN) == alerte
        assert any(t == titre and e == 'alerte' for t, e, _ in nico.CHK) == alerte
        for champ in ('PA', 'tx', 'retenu', 'cap_cours', 'taille', 'confiance', 'tranches', 'verdict_final', 'action', 'nico'):
            assert r[champ] == net[champ], champ


if __name__ == '__main__':
    cas_bisection()
    cas_lectures()
    cas_v2771()
    print('Bissection, cas de trésorerie, levier, devises, financier, pari, Actifs, baissier et V27.7.1 : OK')
