"""Cas limites de présentation Atlas. Exécution : python tests_atlas/test_v2773.py."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atlas_html as atlas
import nico


class RenduAtlas(unittest.TestCase):
    def lecteur(self, resultats=None, donnees=None):
        return atlas.Lecteur(nico, donnees or {'meta': {'devise': 'EUR', 'cours': 17}}, resultats or {})

    def test_formats_et_traitements_proteges(self):
        entree = '<p>68 / 100. 21.0% · 7,0× · 25/50/100</p><textarea>68 / 100 | 7,0</textarea>'
        attendu = '<p>68 %. 21% · 7× · 25/50/100</p><textarea>68 / 100 | 7,0</textarea>'
        self.assertEqual(atlas.nettoyer_nombres(entree), attendu)

    def test_trou_historique_et_segment_projete(self):
        svg = atlas.svg_bpa_tendance(['2022', '2023', '2024', '2025e'], [1, None, 2, 1], 3, self.lecteur())
        self.assertEqual(svg.count('stroke-linecap="round"'), 1)
        self.assertIn('#be123c', svg)
        self.assertIn('stroke-dasharray', svg)
        self.assertIn('-50 %', svg)

    def test_deux_quadrants_a_confiance_identique(self):
        svg = atlas.svg_perle(self.lecteur(), 14.4, 16, 51, 16, True)
        x, y = re.search(r'<circle cx="([\d.]+)" cy="([\d.]+)"', svg).groups()
        y_seuil, x_seuil = re.search(r'<path d="M\d+ ([\d.]+)H\d+ M([\d.]+)', svg).groups()
        self.assertLess(float(x), float(x_seuil))
        self.assertGreater(float(y), float(y_seuil))
        self.assertIn('rotate(45', svg)
        self.assertIn('Au prix maximum : 16 %/an', svg)
        html = atlas.bloc_perle('A', self.lecteur({'retenu': 17, 'tx': 16, 'confiance': {'pct': 51}}), None)
        self.assertIn('confiance sous 80 %', html)

    def test_plafond_risque_avant_le_seuil_de_rendement(self):
        r = {'valorisation_valide': True, 'PA': 12, 'PA_fond': 15, 'PJ': 20, 'PO': 25,
             'retenu': 11, 'tx_bandes': (12, 7, 2)}
        html = atlas.reglette_prix('A', self.lecteur(r), {'rows': []})
        self.assertIn('jusqu’à 15 EUR', html)
        self.assertIn('Plafond NICO de <b>12 EUR</b>', html)
        self.assertIn('class="rp-plafond"', html)
        self.assertIn('2 % à &lt; 7 %', html)
        self.assertEqual(atlas.reglette_prix('A', self.lecteur(dict(r, valorisation_valide=False)), {'rows': []}), '')

    def test_comparaison_cash_sans_previsions_ni_cause_inventee(self):
        tab = {'annees': ['2024', '2025', '2026e'],
               'lignes': [['BPA', [3.06, 2.73, 40]], ['FCF/action', [4.06, 1.61, 45]]]}
        html = atlas.bloc_confirment(self.lecteur({'tableau_aff': tab}))
        self.assertIn('2024 → 2025', html)
        self.assertIn('-60,3 %', html)
        self.assertIn('133 % à 59 %', html)
        self.assertNotIn('2026e', html)


if __name__ == '__main__':
    unittest.main()
