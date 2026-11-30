"""V27.9. Grille documentée de santé opérationnelle, indépendante du prix."""
from datetime import datetime
from html import escape
from math import floor

PILIERS = {'demande': ('Demande', 20), 'marges': ('Rentabilité', 20),
           'cash': ('Cash produit', 25), 'capital': ('Capital réinvesti', 20),
           'execution': ('Exécution', 15)}
NIVEAUX = {'FAIBLE': 20, 'MOYEN': 50, 'SOLIDE': 80, 'EXCELLENT': 100}
TENDANCES = {'BAISSE_FORTE': -30, 'BAISSE': -15, 'STABLE': 0, 'HAUSSE': 10}


def objet(value):
    return value if isinstance(value, dict) else {}


def texte(value):
    return value.strip() if isinstance(value, str) else ''


def date(value):
    for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(str(value), fmt).date()
        except (ValueError, TypeError):
            pass
    return None


def note_publication(observation, evaluation):
    o = objet(observation)
    pub, fin = date(o.get('publication')), date(o.get('fin'))
    result = dict(score=None, couverture=0, composants={}, fin=o.get('fin'), publication=o.get('publication'))
    if not (evaluation and pub and fin and fin <= pub <= evaluation):
        return result
    for cle, (nom, poids) in PILIERS.items():
        p = objet(objet(o.get('piliers')).get(cle))
        niveau, tendance = p.get('niveau'), p.get('tendance')
        if not (isinstance(niveau, str) and niveau in NIVEAUX and isinstance(tendance, str)
                and tendance in TENDANCES and texte(p.get('preuve')) and texte(p.get('source'))
                and texte(p.get('definition'))):
            continue
        score = max(0, min(100, NIVEAUX[niveau] + TENDANCES[tendance]))
        result['couverture'] += poids
        result['composants'][cle] = dict(nom=nom, poids=poids, score=score, niveau=niveau, tendance=tendance,
                                                 preuve=p['preuve'], source=p['source'], definition=p['definition'])
    if result['couverture'] == 100:
        result['score'] = floor(sum(p['score'] * p['poids'] for p in result['composants'].values()) / 100)
    return result


def calculer_machine(d):
    bloc = objet(d.get('machine_cash'))
    r = dict(score=None, couverture=0, historique=[], composants={}, bloque=False,
             active='machine_cash' in d, etat='À documenter', motif='Grille non renseignée.', couleur='#777')
    profil = objet(d.get('profil'))
    if profil.get('financier') or profil.get('actifs') or profil.get('etf_or') or objet(d.get('pari')).get('actif'):
        r.update(active=False, etat='Grille sectorielle requise', motif='Indicateurs industriels inadaptés à cette branche.')
        return r
    if not r['active']:
        return r
    r['bloque'] = True
    evaluation = date(objet(d.get('meta')).get('date_eval'))
    observations = bloc.get('observations')
    frequence = bloc.get('frequence')
    if not isinstance(observations, list) or not observations or frequence not in ('T', 'S'):
        r['motif'] = 'Renseigner la fréquence T/S et les publications comparables.'
        return r
    historique = [note_publication(o, evaluation) for o in observations]
    r['historique'] = historique
    courant = historique[-1]
    r.update(couverture=courant['couverture'], composants=courant['composants'])
    if any(h['score'] is None for h in historique):
        r['motif'] = 'Chaque publication exige cinq composantes sourcées et des dates valides.'
        return r
    limites = (70, 110) if frequence == 'T' else (150, 215)
    for precedent, suivant in zip(historique, historique[1:]):
        ecart = (date(suivant['fin']) - date(precedent['fin'])).days
        if not (limites[0] <= ecart <= limites[1] and date(precedent['publication']) < date(suivant['publication'])):
            r['motif'] = 'Publications dupliquées, désordonnées ou périodes non consécutives.'
            return r
        if any(precedent['composants'][k]['definition'] != suivant['composants'][k]['definition'] for k in PILIERS):
            r['motif'] = 'Définitions modifiées. Rétablir des comparaisons homogènes.'
            return r
    if (evaluation - date(courant['fin'])).days > (190 if frequence == 'T' else 305):
        r['motif'] = 'Dernière période trop ancienne. Actualiser la grille.'
        return r
    derniere = date(objet(objet(d.get('resultats')).get('publication')).get('date'))
    if derniere and date(courant['publication']) < derniere:
        r['motif'] = 'La grille précède la publication intégrée au dossier.'
        return r
    score = courant['score']
    r.update(score=score, bloque=False, etat='Très dégradée', couleur='#b42336')
    for seuil, etat, couleur in ((80, 'Excellente', '#16845b'), (65, 'Solide', '#16845b'),
                                (50, 'Fragilisée', '#a77800'), (35, 'Enrayée', '#c66a16')):
        if score >= seuil:
            r.update(etat=etat, couleur=couleur)
            break
    r['motif'] = 'Étudier le prix et les risques.'
    # Après un passage sous 65, deux publications >=65 rétablissent l'admissibilité.
    reprise = len(historique) > 1 and historique[-2]['score'] < 65
    if score < 65 or reprise:
        r.update(bloque=True, motif='Achat et renfort durables suspendus. Exiger deux publications consécutives à 65 % ou plus.')
    rupture = objet(bloc.get('rupture'))
    if 'rupture' in bloc and (not isinstance(bloc['rupture'], dict) or type(rupture.get('active')) is not bool):
        r.update(score=None, bloque=True, motif='Le statut de rupture doit être un booléen explicite.')
    if rupture.get('active') is True:
        r.update(bloque=True, etat='Rupture de thèse', couleur='#b42336',
                 motif='Rupture déclarée : ' + (texte(rupture.get('preuve')) or 'preuve à documenter'))
        if not (texte(rupture.get('source')) and date(rupture.get('date')) and date(rupture['date']) <= evaluation):
            r.update(score=None, motif='Rupture déclarée. Source et date valides requises avant réexamen.')
    return r


def risques_prioritaires(d):
    registre = objet(d.get('risques')).get('registre')
    if not isinstance(registre, list):
        return []
    gravites = {'CRITIQUE': 0, 'ÉLEVÉE': 1, 'MODÉRÉE': 2, 'FAIBLE': 3}
    risques = [r for r in registre if isinstance(r, dict) and texte(r.get('fait'))]
    def ordre(r):
        rang = r.get('priorite')
        return (rang if type(rang) is int and 1 <= rang <= 3 else 4, gravites.get(texte(r.get('gravite')), 4))
    return sorted(risques, key=ordre)[:3]


def rendu(d, r):
    m = r.get('machine_cash') or calculer_machine(d)
    esc = lambda v: escape(str(v or ''), quote=True)
    score = m['score']
    valeur = str(score) + ' %' if score is not None else 'Non déterminable'
    jauge = ('<meter min="0" max="100" value="%s" aria-label="Score de fonctionnement économique" style="width:100%%;height:25px">%s</meter>' % (score, valeur)) if score is not None else ''
    historique = ' → '.join('%s · %s %%' % (esc(h['fin']), h['score']) for h in m['historique'] if h['score'] is not None)
    lignes = ''.join('<tr><td>%s · %s %% du score</td><td>%s %%</td><td>%s<br><small>%s · %s</small></td></tr>' %
                     (esc(p['nom']), p['poids'], p['score'], esc(p['preuve']), esc(p['definition']), esc(p['source'])) for p in m['composants'].values())
    machine = ('<section class="card" id="machine-cash"><h2>⚙️ Machine à cash</h2>'
               '<p style="font-size:1.5rem;color:%s"><b>%s · %s</b></p>%s<p>%s</p><p>%s</p>'
               '<details><summary>Preuves · couverture %s %%</summary><table><tbody>%s</tbody></table>'
               '<p>Score conventionnel fondé sur une appréciation documentée des niveaux et tendances. '
               'Il ne mesure pas une probabilité de gain. Grille V27.9.</p></details></section>') % (
                   m['couleur'], valeur, esc(m['etat']), jauge, esc(m['motif']), historique, m['couverture'], lignes)
    risques = []
    for risque in risques_prioritaires(d):
        origine = texte(risque.get('origine'))
        attribution = {'ENTREPRISE': 'Déclaré par l’entreprise', 'ANALYSTE': 'Analyse personnelle'}.get(origine, 'Origine à documenter')
        source = texte(risque.get('source'))
        pub = date(risque.get('date'))
        page = texte(risque.get('page'))
        if origine == 'ENTREPRISE' and not (source and pub and page):
            attribution = 'Attribution à l’entreprise à documenter'
        evolution = texte(risque.get('evolution'))
        evol = {'DIMINUE': '🟢 Diminue', 'STABLE': '🟡 Stable', 'AUGMENTE': '🔴 Augmente'}.get(evolution, 'Évolution à documenter')
        risques.append('<article><h3>%s</h3><p>%s</p><p><b>%s</b> · %s</p><p>À surveiller — %s</p>'
                       '<p>Réexaminer si — %s</p><small>%s · %s · %s · %s</small></article>' % (
                           esc(risque['fait']), esc(risque.get('mecanisme')), esc(risque.get('gravite')), evol,
                           esc(risque.get('indicateur') or 'à documenter'), esc(risque.get('seuil') or 'à documenter'),
                           attribution, esc(source or 'source manquante'), esc(risque.get('date')), esc(page)))
    return '<div class="evidence">' + machine + '<section class="card" id="risques-prioritaires"><h2>🛡️ Risques prioritaires</h2>' + (''.join(risques) or '<p>Identifier un à trois risques et leurs sources.</p>') + '<p><small>Priorités de l’analyse, à confronter au dernier rapport et aux publications suivantes.</small></p></section></div>'
