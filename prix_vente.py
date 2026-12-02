"""Pression sur le prix d’un produit à partir de faits datés par marché."""

from datetime import date, datetime
from html import escape
from urllib.parse import urlsplit


SIGNAUX = {
    'offre': ('Capacité et offre', 120),
    'demande': ('Commandes et demande', 60),
    'disponibilite': ('Stocks et délais', 60),
    'prix_avance': ('Prix spot ou offres récentes', 30),
    'contrats': ('Prix contractuels observés', 100),
}
FONDAMENTAUX = ('offre', 'demande', 'disponibilite')
DIRECTIONS = {'HAUSSIER': '↑ Haussier', 'BAISSIER': '↓ Baissier', 'NEUTRE': 'Stable', 'MIXTE': 'Divergent'}


def _texte(valeur):
    return valeur.strip() if isinstance(valeur, str) else ''


def _date(valeur):
    valeur = _texte(valeur)
    try:
        return datetime.strptime(valeur, '%d/%m/%Y').date() if '/' in valeur else date.fromisoformat(valeur)
    except ValueError:
        return None


def _lien(valeur):
    url = _texte(valeur)
    try:
        parts = urlsplit(url)
    except ValueError:
        return ''
    return url if parts.scheme in ('http', 'https') and parts.hostname and not parts.username else ''


def _signal(brut, reference, duree):
    brut = brut if isinstance(brut, dict) else {}
    direction = _texte(brut.get('direction')).upper()
    fait, source = _texte(brut.get('fait')), _texte(brut.get('source'))
    publication = _date(brut.get('date'))
    observation = _date(brut.get('date_observation', brut.get('date')))
    if not (direction in DIRECTIONS and fait and source and publication and observation and reference):
        return {'statut': 'À documenter'}
    if not observation <= publication <= reference:
        return {'statut': 'Date incompatible avec l’analyse'}
    if (reference - observation).days > duree:
        return {'statut': 'À actualiser'}
    return dict(statut='Documenté', direction=direction, fait=fait, source=source,
                date=publication.isoformat(), url=_lien(brut.get('url')))


def _lecture(signaux):
    directions = [signaux[cle].get('direction') for cle in FONDAMENTAUX]
    avance = signaux['prix_avance'].get('direction')
    haussiers, baissiers = directions.count('HAUSSIER'), directions.count('BAISSIER')
    fond_divergent = 'MIXTE' in directions or (haussiers and baissiers)
    prix_contraire = (haussiers >= 2 and avance == 'BAISSIER') or (baissiers >= 2 and avance == 'HAUSSIER')
    if fond_divergent or prix_contraire:
        return 'Signaux divergents', 'warn'
    if haussiers >= 2:
        return ('Hausse corroborée par le prix avancé', 'haussier') if avance == 'HAUSSIER' else ('Pression haussière à suivre', 'warn')
    if baissiers >= 2:
        return ('Baisse corroborée par le prix avancé', 'stop') if avance == 'BAISSIER' else ('Pression baissière à suivre', 'warn')
    if sum(direction is not None for direction in directions) < 2:
        return 'Données insuffisantes', 'neutre'
    return 'Pas de direction nette', 'neutre'


def evaluer_prix_vente(marches, date_eval):
    """Évalue les faits disponibles à la date du dossier, marché par marché."""
    if not isinstance(marches, list):
        return []
    reference = _date(date_eval)
    lectures = []
    for marche in marches:
        if not isinstance(marche, dict) or not _texte(marche.get('marche')):
            continue
        bruts = marche.get('signaux')
        bruts = bruts if isinstance(bruts, dict) else {}
        signaux = {cle: _signal(bruts.get(cle), reference, duree) for cle, (_, duree) in SIGNAUX.items()}
        lecture, ton = _lecture(signaux)
        lectures.append(dict(marche=_texte(marche['marche']), lecture=lecture, ton=ton, signaux=signaux,
                             exposition=_texte(marche.get('exposition')), a_surveiller=_texte(marche.get('a_surveiller'))))
    return lectures


def rendu_prix_vente(lectures):
    if not lectures:
        return ''
    cartes = []
    for marche in lectures:
        lignes = []
        for cle, (libelle, _) in SIGNAUX.items():
            s = marche['signaux'][cle]
            if 'direction' in s:
                direction = escape(DIRECTIONS[s['direction']])
                source = escape(s['source'])
                if s['url']:
                    source = '<a href="%s"><u>%s</u></a>' % (escape(s['url']), source)
                preuve = '%s <small>· %s · %s</small>' % (escape(s['fait']), source, escape(s['date']))
            else:
                direction, preuve = escape(s['statut']), ''
            lignes.append('<tr><th scope="row">%s</th><td>%s</td><td>%s</td></tr>' % (escape(libelle), direction, preuve))
        notes = ''.join('<p class="growth-note"><strong>%s</strong> · %s</p>' % (libelle, escape(marche[cle]))
                        for cle, libelle in (('exposition', 'Effet sur l’entreprise'), ('a_surveiller', 'Prochain point à vérifier'))
                        if marche[cle])
        badge = {'warn': 'badge warn', 'stop': 'badge stop', 'neutre': 'na'}.get(marche['ton'], 'badge')
        cartes.append('<h4>%s</h4><p><strong class="%s">%s</strong></p>%s'
                      '<details class="method"><summary>Signaux, dates et sources</summary>'
                      '<div class="table-wrap"><table><thead><tr><th scope="col">Signal</th><th scope="col">Lecture</th>'
                      '<th scope="col">Fait observé</th></tr></thead><tbody>%s</tbody></table></div></details>' %
                      (escape(marche['marche']), badge, escape(marche['lecture']), notes, ''.join(lignes)))
    return '<section id="prix-vente"><h3>Signal avancé sur les prix de vente</h3>%s</section>' % ''.join(cartes)
