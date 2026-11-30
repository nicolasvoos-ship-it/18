"""Tests de décisions et données adverses pour la grille V27.9."""
import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from machine_cash import calculer_machine, rendu, PILIERS
import nico
from test_v278 import dossier, calcul, eroder


def observation(fin='2026-09-30', publication='2026-11-05', niveau='SOLIDE', tendance='STABLE'):
    return dict(fin=fin, publication=publication, piliers={k: dict(niveau=niveau, tendance=tendance,
        preuve='Exemple fictif : indicateur publié et comparaison documentée.', source='Rapport fictif',
        definition=k + ' comparable') for k in PILIERS})


def exemple(niveau='SOLIDE', tendance='STABLE'):
    d=dossier()
    d['machine_cash']=dict(frequence='T', observations=[observation(niveau=niveau,tendance=tendance)])
    return d


class Machine(unittest.TestCase):
    def test_absent_compatible(self):
        r=calcul(dossier())
        self.assertEqual(r['action']['act'],'ACHETER')
        self.assertIsNone(r['machine_cash']['score'])

    def test_solide_stable(self):
        self.assertEqual(calculer_machine(exemple())['score'],80)
        self.assertEqual(calcul(exemple())['action']['act'],'ACHETER')

    def test_decline_blocks_buy_and_reinforce(self):
        for det in (False, True):
            d=exemple('MOYEN','BAISSE')
            d['meta']['detenue']=det
            r=calcul(d)
            self.assertTrue(r['machine_cash']['bloque'])
            self.assertFalse(r['action']['act'].startswith(('ACHETER','RENFORCER')))
            self.assertFalse(nico.alerte_prix_a(r,100))
            self.assertEqual(len(r['nico'].split(' | ')),19)
            self.assertEqual(r['PA'],calcul(dossier())['PA'])
            self.assertIn('Machine à cash',r['nico'])

    def test_erosion_cannot_be_overridden(self):
        r=calcul(eroder(exemple()))
        self.assertTrue(r['trajectoire']['erosion'])
        self.assertNotEqual(r['action']['act'],'ACHETER')

    def test_missing_or_bad_data(self):
        for bloc in (None,[],{},dict(frequence='T',observations=[{}]),dict(frequence=[],observations=[])):
            d=dossier();d['machine_cash']=bloc
            self.assertTrue(calculer_machine(d)['bloque'])
        d=exemple();del d['machine_cash']['observations'][0]['piliers']['cash']
        r=calculer_machine(d)
        self.assertEqual(r['couverture'],75)
        self.assertIsNone(r['score'])

    def test_future_stale_and_duplicate(self):
        for fin,pub in [('2027-01-01','2027-02-01'),('2025-01-01','2025-02-01'),('2026-09-30','2026-08-30')]:
            d=exemple();d['machine_cash']['observations']=[observation(fin,pub)]
            self.assertIsNone(calculer_machine(d)['score'])
        d=exemple();d['machine_cash']['observations']*=2
        self.assertIsNone(calculer_machine(d)['score'])

    def test_two_publications_to_reopen(self):
        d=exemple()
        d['machine_cash']['observations']=[observation('2026-06-30','2026-07-30','FAIBLE'),observation()]
        self.assertTrue(calculer_machine(d)['bloque'])
        d['machine_cash']['observations']=[observation('2026-03-31','2026-04-30','FAIBLE'),
            observation('2026-06-30','2026-07-30'),observation()]
        self.assertFalse(calculer_machine(d)['bloque'])

    def test_definitions_must_match(self):
        d=exemple();d['machine_cash']['observations'].insert(0,observation('2026-06-30','2026-07-30'))
        d['machine_cash']['observations'][0]['piliers']['cash']['definition']='autre'
        self.assertIsNone(calculer_machine(d)['score'])

    def test_rupture(self):
        d=exemple();d['machine_cash']['rupture']=dict(active=True,preuve='Client perdu',source='Rapport',date='2026-10-30')
        r=calcul(d)
        self.assertTrue(r['machine_cash']['bloque'])
        self.assertNotEqual(r['action']['act'],'ACHETER')

    def test_untrusted_scores_and_rupture_type(self):
        d=exemple()
        d['machine_cash']['observations'][0]['piliers']['cash']['score']=999
        self.assertEqual(calculer_machine(d)['score'],80)
        d['machine_cash']['rupture']={'active':'false'}
        self.assertTrue(calculer_machine(d)['bloque'])
        self.assertIsNone(calculer_machine(d)['score'])

    def test_latest_publication_required(self):
        d=exemple()
        d['resultats']['publication']['date']='2026-11-20'
        self.assertIsNone(calculer_machine(d)['score'])

    def test_sectors(self):
        for key in ('financier','actifs','etf_or'):
            d=exemple();d['profil'][key]=True
            self.assertFalse(calculer_machine(d)['active'])

    def test_escape_and_risks_limit(self):
        d=exemple();d['risques']={'registre':[dict(fait='<script>evil</script>',gravite='CRITIQUE',origine='ENTREPRISE')]*4}
        html=rendu(d,{})
        self.assertNotIn('<script>evil',html)
        self.assertEqual(html.count('Attribution à l’entreprise à documenter'),3)

    def test_atlas_normal_entry(self):
        import atlas_html
        d=exemple('FAIBLE');r=calcul(d)
        html=atlas_html.rendre(d,r,nico)
        self.assertIn('id="machine-cash"',html)
        self.assertIn('id="risques-prioritaires"',html)
        self.assertIn('20 %',html)


if __name__=='__main__':
    unittest.main()
