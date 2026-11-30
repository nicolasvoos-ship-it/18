"""Décisions de portefeuille et cycles, sur les cas fictifs de la V27.8."""
import copy
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import atlas_html
import nico
import nico_revue


def dossier(prix=40, detenue=False):
    d = json.loads((HERE / 'Exemple_V27.7_Solis_BIM.json').read_text(encoding='utf-8'))
    d['meta'].update(cours=prix, detenue=detenue)
    return d


def eroder(d):
    tab = d['croissance']['tableau']
    for nom, valeurs in tab['lignes']:
        if nom == 'Marge nette %':
            valeurs[2:5] = [21, 19, 17]
        elif nom in ('BPA', 'FCF/action'):
            valeurs[2:5] = [3, 2.5, 2]
    return d


def renforcer_preuves(d):
    d['boule_neige'] = {
        'voie': 'RÉINVESTISSEMENT', 'horizon_ans': [5, 'P', 'Contrats 2025'],
        'debouches': ['DÉMONTRÉS', 'En 2025 les contrats couvrent cinq exercices.'],
        'financement': ['DÉMONTRÉ', 'En 2025 les nouveaux contrats sont autofinancés.']}
    d['autofinancement'] = {'rendement_marginal': [25, 'C', 'Comptes 2025']}
    return d


def cycle(d):
    d['profil']['cycle'] = ['BAS DE CYCLE PROBABLE', 'Exemple de test']
    d['cycle_observe'] = {
        'frequence': 'T', 'indicateur_demande': 'Commandes en volume',
        'observations': [
            dict(fin='2026-06-30', publication='2026-07-30', demande_yoy_pct=4, marge_op_yoy_pts=.8, source='Rapport T2'),
            dict(fin='2026-09-30', publication='2026-10-30', demande_yoy_pct=6, marge_op_yoy_pts=1.2, source='Rapport T3')]}
    return d


def calcul(d):
    return nico.traiter_dossier(copy.deepcopy(d), '/fixture/societe.json')


def iwda():
    return dict(cloture_eur=90, max_cloture_52s_eur=100, date_sommet='2026-02-03',
                date='2026-11-27', source='Clôtures ajustées fictives')


class Discipline(unittest.TestCase):
    def test_achat_standard_suspendu_au_meme_prix(self):
        ref, r = calcul(dossier()), calcul(eroder(dossier()))
        self.assertEqual(ref['action']['act'], 'ACHETER')
        self.assertEqual(r['verdict_final'], 'WATCHLIST — CONFIRMATION')
        self.assertFalse(nico.alerte_prix_a(r, 100))
        self.assertIn('Érosion confirmée', r['nico'])
        self.assertEqual(len(r['nico'].split(' | ')), 19)
        self.assertEqual(r['taille']['statut'], 'conditionnel')
        self.assertEqual(r['PA'], ref['PA'])
        self.assertFalse(nico.donnees_ajustement_prix(eroder(dossier()), r)['exportable'])

    def test_renfort_et_prise_de_benefices(self):
        r = calcul(eroder(dossier(detenue=True)))
        self.assertEqual(r['action']['act'], 'GARDER, NE PAS RENFORCER')
        self.assertIsNone(nico_revue.seuil(nico, r)[1])
        ref, r = calcul(dossier(50, True)), calcul(eroder(dossier(50, True)))
        self.assertEqual(ref['action']['act'], 'GARDER, NE PAS RENFORCER')
        self.assertEqual(r['action']['act'], 'ALLÉGER')
        self.assertIn('ALLÉGER', r['nico'])
        self.assertIn('rendement futur', r['action']['pourquoi'])

    def test_limite_de_reinvestissement(self):
        d = dossier(50, True)
        d['boule_neige'] = {'debouches': ['LIMITÉS', 'En 2025 tous les sites sont équipés.']}
        self.assertEqual(calcul(d)['action']['act'], 'ALLÉGER')
        d['meta']['cours'] = 40
        self.assertNotEqual(calcul(d)['action']['act'], 'ALLÉGER')

    def test_cash_seul_et_marge_unique(self):
        d = dossier()
        lignes = d['croissance']['tableau']['lignes']
        lignes[-1][1][2:5] = [4, 3, 2]
        for nom in ['Marge brute %', 'Marge opérationnelle %']:
            lignes.append([nom, [25, 25, 20, 18, 15]])
        t = nico.trajectoire_publiee(d)
        self.assertEqual(t['baisses'], ['FCF/action', 'Marge opérationnelle'])
        self.assertFalse(t['erosion'])

    def test_exercices_trous_projections_et_unites(self):
        d = eroder(dossier())
        tab = d['croissance']['tableau']
        tab['n_estime'] = 0
        self.assertEqual(nico.trajectoire_publiee(d)['annees'], [2023, 2024, 2025])
        tab['annees'][3] = '2024e'
        t = nico.trajectoire_publiee(d)
        self.assertFalse(t['erosion'])
        self.assertNotIn('BPA', t['mesures'])
        tab['annees'][3] = '2024'
        tab['lignes'][-1][0] = 'FCF total (M€)'
        tab['lignes'][-2][1][3] = [1, 'E', 'estimation']
        self.assertNotIn('FCF/action', nico.trajectoire_publiee(d)['mesures'])
        self.assertNotIn('BPA', nico.trajectoire_publiee(d)['mesures'])

    def test_financiere_et_pertes(self):
        d = eroder(dossier())
        d['croissance']['tableau']['lignes'][-1][1][2:5] = [1, 0, -1]
        self.assertTrue(nico.trajectoire_publiee(d)['mesures']['FCF/action']['baisse'])
        d['profil']['financier'] = True
        self.assertIsNone(nico.trajectoire_publiee(d))

    def test_priorite_exige_preuves_et_prix(self):
        d = renforcer_preuves(dossier())
        r = calcul(d)
        self.assertTrue(r['priorite_qualite'])
        self.assertIn('Priorité qualité', r['nico'])
        r['tri_mult_constant'] = r['tx'] - .01
        self.assertFalse(nico.priorite_qualite(d, r))
        for d in [renforcer_preuves(dossier(55)), dossier(), eroder(renforcer_preuves(dossier()))]:
            self.assertFalse(calcul(d).get('priorite_qualite'))
        d = renforcer_preuves(dossier())
        d['meta']['date_cours'] = '02/10/2026'
        self.assertFalse(calcul(d).get('priorite_qualite'))

    def test_cycle_observe_contraction_et_divergence(self):
        d = cycle(eroder(dossier()))
        r = calcul(d)
        self.assertTrue(r['trajectoire']['erosion'])
        self.assertEqual(r['cycle_observe']['lab'], 'Demande et marge en progression')
        self.assertNotEqual(r['action']['act'], 'ACHETER')
        obs = d['cycle_observe']['observations']
        obs[1]['demande_yoy_pct'] = -1
        self.assertEqual(nico.lecture_cycle_publie(d)['lab'], 'Cycle incertain')
        for o in obs:
            o.update(demande_yoy_pct=-1, marge_op_yoy_pts=-1)
        self.assertIn('contraction', nico.lecture_cycle_publie(d)['lab'])

    def test_cycle_dates_sources_et_frequence(self):
        for k, v in [('publication', '2027-01-01'), ('source', ' '), ('fin', '2026-06-30'),
                     ('demande_yoy_pct', None), ('marge_op_yoy_pts', False)]:
            d = cycle(dossier())
            d['cycle_observe']['observations'][1][k] = v
            self.assertEqual(nico.lecture_cycle_publie(d)['lab'], 'Cycle à documenter')
        d = cycle(dossier())
        d['meta']['date_eval'] = '2027-07-01'
        self.assertEqual(nico.lecture_cycle_publie(d)['lab'], 'Cycle à documenter')

    def test_marche_donnees_datees(self):
        d = renforcer_preuves(dossier())
        d['iwda'] = iwda()
        r = calcul(d)
        self.assertTrue(r['repli_iwda']['en_repli'])
        self.assertEqual(r['action']['act'], calcul({k:v for k,v in d.items() if k != 'iwda'})['action']['act'])
        for k, v in [('date', '2026-10-02'), ('date_sommet', '2025-02-02'), ('cloture_eur', 101), ('source', '')]:
            self.assertIsNone(nico.repli_iwda(dict(iwda(), **{k:v}), date(2026, 11, 30)))
        self.assertFalse(nico.repli_iwda(dict(iwda(), cloture_eur=91), date(2026, 11, 30))['en_repli'])

    def test_revue_lot_mise_a_jour_et_publication_manquante(self):
        d = renforcer_preuves(dossier())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'd.json').write_text(json.dumps(d))
            entree = dict(reference='d.json', marche=dict(date='2026-11-27', cours=40, devise='EUR', source='Test'),
                          veille=dict(date='2026-11-30', source='Test', publication=dict(date='2026-11-05', periode='T3 2026', source='Test')),
                          actualisation={'meta': {'date_eval': '2026-11-30'}})
            lot = dict(date='2026-11-30', iwda=iwda(), dossiers=[entree])
            for recente in (False, True):
                if recente:
                    entree['veille']['publication']['date'] = '2026-11-30'
                b = nico_revue.analyser_lot(nico, lot, root, None, root)
                self.assertFalse(b['erreurs'])
                self.assertEqual(b['dossiers'][0]['priorite_qualite'], not recente)
                self.assertIn('Qualité à prix admissible pendant le repli', nico_revue.rendu_html(nico, b))

    def test_atlas_donnees_visibles(self):
        d = cycle(eroder(dossier()))
        r = calcul(d)
        lecteur = atlas_html.Lecteur(nico, d, r)
        texte = atlas_html.trajectoire_html(lecteur) + atlas_html.cycle_html(lecteur)
        for mot in ('Érosion confirmée', '2023–2025', 'Rapport T3', 'Demande et marge en progression'):
            self.assertIn(mot, texte)


if __name__ == '__main__':
    unittest.main()
