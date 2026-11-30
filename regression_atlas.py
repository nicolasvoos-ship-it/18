"""Test de rendu V27.6.1. Usage : python tests_atlas/regression_atlas.py /chemin/moteur_V27.5.1."""
import base64
import copy
from datetime import datetime
from html import unescape
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

TESTS = Path(__file__).resolve().parent
CURRENT = TESTS.parent
BASE = Path(sys.argv[1]).resolve()
POINT = '<title>Au prix maximum :'


def lire(prefix):
    return json.loads(next(TESTS.glob(prefix + '*.json')).read_text(encoding='utf-8'))


def ecrire(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    return path


def cli(engine, args):
    run = subprocess.run([sys.executable, str(engine / 'nico.py'), *map(str, args)], text=True, capture_output=True)
    assert run.returncode == 0, run.stderr
    return run.stdout


def extrait(document, pattern):
    found = re.search(pattern, document, re.S)
    assert found, pattern
    return unescape(found[1])


def vue_number(x):
    # V27.7.2 : l'Atlas n'affiche jamais de « ,0 » inutile
    t = ('%.1f' % x).replace('.', ',')
    return t[:-2] if t.endswith(',0') else t


def retrait_nouvelles_lectures(calc):
    calc.pop('machine_cash', None)
    calc.pop('trajectoire', None)
    calc.pop('cycle_observe', None)
    calc.pop('rachat', None)
    calc.pop('chiffres_cles', None)
    if calc.get('baissier'):
        calc['baissier']['tests'] = [t for t in calc['baissier']['tests'] if t[0] != 'Offre de rachat théorique']
    if calc.get('actifs'):
        calc['actifs'].pop('rdt_prix', None)
        calc['actifs'].pop('rdt_scenarios', None)
    return calc


def variantes():
    nem = lire('Nemetschek')
    nacre = lire('Nacre')
    orbe = lire('Orbe')
    mine = copy.deepcopy(nacre)
    mine['meta'].update(societe='Mine fictive', nom_court='Mine fictive', ticker='MINE', devise='USD', cours=14)
    mine['profil']['actifs'] = 'MINIÈRE'
    mine['actif'] = dict(matiere='or', unite='USD/oz', devise_cotation='USD', juridiction='STABLE',
                        prix_jour=[2400, 'P', 'fixture'], moyenne_5ans=[2000, 'P', 'fixture'],
                        cout_marginal=[1600, 'E', 'fixture'], futures_absents=True,
                        production_an=.35, cout_complet=1150, reserves=7, tresorerie_nette_m=30,
                        actions_m=100, quartile_couts=1, actifs_majeurs=3,
                        allocation=['DISCIPLINEE', 'fixture'])
    petrole = copy.deepcopy(mine)
    petrole['meta'].update(societe='Pétrole fictif', nom_court='Pétrole fictif', ticker='PETR')
    petrole['profil']['actifs'] = 'PÉTROLE-GAZ'
    petrole['actif'].update(matiere='pétrole', unite='USD/baril', futures_absents=False,
                           prix_jour=[90, 'P', 'fixture'], moyenne_5ans=[75, 'P', 'fixture'],
                           cout_marginal=[60, 'E', 'fixture'], future=[79, 'P', 'fixture'],
                           future_echeance='29/11/2029', production_an=11.5, cout_complet=35, reserves=230)
    junior = copy.deepcopy(mine)
    junior['actif'].update(reserves=0, production_an=0)
    fonciere = copy.deepcopy(nacre)
    fonciere['profil']['actifs'] = 'FONCIÈRE'
    for k in ('stress_actuel', 'baissier', 'central', 'haussier'):
        s = fonciere['actif']['sectoriel'][k]
        s.update(loyers_nets_m=s['participations_m']*.06, taux_capitalisation_pct=6)
    etf_or = {'meta': {'societe': 'ETF Or fictif', 'ticker': 'OR', 'devise': 'EUR', 'cours': 30,
                    'date_eval': '29/11/2026', 'fx_eur': 1}, 'profil': {'etf_or': True}}
    detenue = copy.deepcopy(nem)
    detenue['meta'].update(detenue=True, cours=30)
    tactique = copy.deepcopy(nem)
    tactique['verdict']['these_invalidee'] = False
    adr = copy.deepcopy(nem)
    adr['meta'].update(type_cotation='ADR', actions_par_adr=2)
    adr['valo'].update(unite_par_action='ADR', devise_par_action=adr['meta']['devise'])
    pari_valide = copy.deepcopy(orbe)
    pari_valide['pari'].update(tresorerie_nette_m=[22, 'P', 'fixture'], dilution_hyp_pct=8)
    pari_valide['meta']['cours'] = 110
    pari_ouvert = copy.deepcopy(pari_valide)
    pari_ouvert['meta']['cours'] = 6
    poids = copy.deepcopy(nem)
    for k, w in zip(('baissier', 'central', 'haussier'), (.4, .4, .2)):
        poids['valo']['scenarios'][k]['poids'] = w
    poids['valo'].update(precompte=.175, retenue_etrangere=.15, frais_achat_pct=.2, frais_vente_pct=.25)
    return {'Mine': mine, 'Petrole': petrole, 'Fonciere': fonciere, 'Junior': junior, 'Or': etf_or,
            'Detenue': detenue, 'Tactique': tactique, 'ADR': adr,
            'PariValide': pari_valide, 'PariOuvert': pari_ouvert, 'Ponderation': poids}


def check_mine(page, calc, nom):
    assert 'Grille Actifs' in page and 'Durée de vie des réserves' in page
    assert 'Position sur la courbe des coûts' in page and 'Décote sur l’ANR' not in page
    assert 'valeur au coût marginal ÷ cours' in page
    valeur = extrait(page, r'id="croissance">(.*?)</article>')
    prix = extrait(page, r'id="prix">(.*?)</article>')
    for block in (valeur, prix):
        for k, v in calc['actifs']['sc'].items():
            assert vue_number(v['rdt']) + ' %' in block, (nom, k)
        scenarios = extrait(block, r'<tbody>(.*?)</tbody>')
        assert 'n.d.' not in scenarios
        assert 'Coût marginal' in scenarios and 'Prix du jour' in scenarios
        assert ('Moyenne 5 ans + futures' in scenarios) == (nom == 'Petrole')
    if calc.get('PA') and calc['actifs']['rdt_cours'] < calc['actifs']['rdt_prix']:
        assert POINT + ' ' + vue_number(calc['actifs']['rdt_prix']) in page, nom


def comparer(src, nom, pf=None):
    opts = ['--pf', pf] if pf else []
    old_text = cli(BASE, [src, '-o', temp / 'ancien', *opts])
    new_text = cli(CURRENT, [src, '-o', temp / 'atlas', *opts])
    r0 = json.loads((temp / 'ancien' / (src.stem + '.calc.json')).read_text(encoding='utf-8'))
    r1 = json.loads((temp / 'atlas' / (src.stem + '.calc.json')).read_text(encoding='utf-8'))
    page = (temp / 'atlas' / (src.stem + '.html')).read_text(encoding='utf-8')
    assert retrait_nouvelles_lectures(copy.deepcopy(r0)) == retrait_nouvelles_lectures(copy.deepcopy(r1)), nom
    a = extrait(old_text, r'(?m)^(NICO \| [^\n]+)$')
    b = extrait(new_text, r'(?m)^(NICO \| [^\n]+)$')
    assert a == b and len(a.split(' | ')) == 19, nom
    assert extrait(page, r'<textarea id="nico-tri-copie" [^>]*>(.*?)</textarea>') == a, nom
    assert extrait(page, r'id="nico-action">(.*?)</strong>') == r1['action']['act'], nom
    assert 'id="nico-tri-bouton"' in page
    assert page.count('data-chiffre=') == 5 and 'Offre de rachat théorique' in page
    for style in re.findall(r'\bstyle="([^"]*)"', page):
        assert not re.search(r'\b(?:left|right|width|height|top|bottom):[+-]?\d+,\d+%', style), (nom, style)
    if '<div class="gauge-bar">' in page:
        pos = extrait(page, r'<div class="gauge-bar"><i style="left:([\d.]+)%')
        assert float(pos) == float(r1['mister_market']['score_aff'])
    if nom in ('Mine', 'Petrole'):
        check_mine(page, r1, nom)
    les_themes = {'Nemetschek': 'architecture', 'Nacre': 'immobilier', 'Orbe': 'technologie',
                  'Mine': 'mines', 'Petrole': 'energie', 'Or': 'or'}
    if nom in les_themes:
        assert extrait(page, r'<body .*?data-theme="([^"]+)"') == les_themes[nom]
        assert 'data-visuel="secteur"' in page and 'data:image/webp;base64,' in page
    if nom == 'Nemetschek':
        # V27.7.2 : tableau « Dernier exercice clos » retiré à la demande de Nico ; les 5 chiffres clés restent
        assert 'Dette nette / fonds propres' not in page and 'cc-barre' in page
    if nom == 'Ponderation':
        assert 'Flux pondérés 40/40/20' in page
        assert 'précompte 17,5 %' in page and 'retenue étrangère 15 %' in page
        assert 'frais d’achat 0,2 % et de vente 0,25 %' in page
        assert '25/50/25' not in extrait(page, r'id="prix">(.*?)</article>')
    if nom in ('PariValide', 'PariOuvert'):
        attendu = 'PARI VALIDE — ATTENDRE LE PRIX' if nom == 'PariValide' else 'PARI OUVERT'
        assert r1['pari']['statut'] == attendu and '8 %/an de dilution' in page, (nom, r1['pari']['statut'])
        assert (POINT in page) == (nom == 'PariValide')
        if nom == 'PariOuvert':
            assert r1['action']['act'] == 'ACHETER (POCHE PARI)', r1['action']['act']
    if nom == 'Orbe':
        assert r1['action']['act'] == 'NE PAS ACHETER (PARI SUSPENDU)'
        assert POINT not in page and 'id="nico-ajustement-donnees"' not in page
    if nom == 'Fonciere':
        assert r1['actifs']['type'] == 'FONCIÈRE' and 'Décote sur l’ANR' in page
    if nom == 'Junior':
        assert 'JUNIOR EN EXPLORATION' in page and POINT not in page
    if nom == 'Or':
        assert r1['assurance_or'] and POINT not in page
    if nom == 'Detenue':
        assert r1['action']['act'].startswith(('VENDRE', 'RENFORCER')), r1['action']['act']
    if nom == 'Tactique':
        assert r1['action']['act'] == 'SORTIR — OBJECTIF ATTEINT'
        assert 'Plan tactique · Voie B' in page and 'id="nico-ajustement-donnees"' not in page
    if nom == 'ADR':
        assert 'par ADR' in page and '1 ADR = 2 action(s)' in page
    print(nom + ' · ' + r1['action']['act'])


def check_revue():
    folder = temp / 'reference'
    folder.mkdir()
    # Pixel suffisant pour vérifier le chargement, indépendamment du design.
    pixel = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2TwAAAAASUVORK5CYII='
    (folder / 'bandeau.png').write_bytes(base64.b64decode(pixel))
    d = lire('Nemetschek')
    d['atlas'] = {'bandeau': 'bandeau.png'}
    ecrire(folder / 'dossier.json', d)
    pub = d['resultats']['publication']
    date_pub = datetime.strptime(pub['date'], '%d/%m/%Y').date().isoformat()
    lot = {'date': '2026-11-29', 'dossiers': [{
        'reference': 'reference/dossier.json',
        'marche': {'date': '2026-11-27', 'cours': 55.85, 'devise': 'EUR', 'source': 'fixture'},
        'veille': {'date': '2026-11-29', 'source': 'fixture',
                   'publication': {'date': date_pub, 'periode': pub['periode'], 'source': 'fixture'}},
        'actualisation': {'meta': {'date_eval': '2026-11-29'}}}]}
    cli(CURRENT, ['revue', ecrire(temp / 'lot.json', lot), '-o', temp / 'revue'])
    outputs = list((temp / 'revue').glob('dossiers_*/*.html'))
    assert len(outputs) == 1
    page = outputs[0].read_text(encoding='utf-8')
    assert 'data:image/png;base64,' + pixel in page and 'data-visuel="societe"' in page
    print('Revue · bandeau chargé depuis le dossier de référence')


with TemporaryDirectory() as name:
    temp = Path(name)
    cas = []
    for prefix in ('Nemetschek', 'NemLacunaire', 'NemCoursInvalide', 'Orbe', 'Nacre'):
        original = next(TESTS.glob(prefix + '*.json'))
        src = temp / original.name
        src.write_bytes(original.read_bytes())
        cas.append(src.name)
        comparer(src, prefix)
    for nom, dossier in variantes().items():
        pf = None
        if nom == 'Tactique':
            pf = ecrire(temp / (nom + '.pf.json'), {'maj': '29/11/2026', 'lignes': [
                {'ticker': 'NEM.DE', 'voie': 'B', 'poids_pct': 1.5, 'bloc': 'MOTEUR', 'exposition': 'DE',
                 'objectif': 50, 'echeance': '30/06/2027', 'stop_these': 'Croissance < 8 %'}]})
        if nom == 'PariOuvert':
            pf = ecrire(temp / (nom + '.pf.json'), {'maj': '29/11/2026', 'lignes': []})
        src = ecrire(temp / (nom + '.json'), dossier)
        cas.append(src.name)
        comparer(src, nom, pf)
    check_revue()
    subprocess.run([sys.executable, str(TESTS / 'compare_rendus.py'), str(BASE), str(CURRENT), str(temp), *cas],
                   check=True)
