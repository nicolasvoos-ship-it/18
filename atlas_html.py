"""NICO V27.6 · rendu Atlas PC.

Ce module ne calcule aucun prix, rendement, verdict ni ligne TRI : il lit les sorties de la branche
active du moteur (Voie A, pari, Actifs, exclusion, assurance or). Les seuls calculs faits ici sont des
lectures des fonctions du moteur (TRI par scénario avec `flux`/`tri`, méthode qui fixe le prix avec
`prix_pour`) ou des rapports d'affichage (cours / ANR, rendement du dividende) étiquetés comme tels.
"""
import json
import math
from pathlib import Path

from atlas_visuels import THEMES, theme_bandeau, visuel_bandeau

LV = {1: 'lv1', 2: 'lv2', 3: 'lv3', 4: 'lv4', 5: 'lv5', 6: 'lv6'}
LYNCH = {'TURNAROUND': 'Redressement', 'STALWART': 'Croissance établie', 'FAST_GROWER': 'Forte croissance',
         'SLOW_GROWER': 'Croissance lente', 'CYCLIQUE': 'Cyclique', 'ASSET_PLAY': 'Actifs décotés'}
STADES = {'DEMARRAGE': 'Démarrage', 'EXPANSION_PRE_RENTABLE': 'Expansion pré-rentable', 'CROISSANCE_RENTABLE': 'Croissance rentable',
          'MATURITE': 'Maturité', 'RALENTISSEMENT': 'Ralentissement', 'DECLIN': 'Déclin'}
WL_LABELS = {'CONSERVER': '✅ Conserver en watchlist', 'SOUS SURVEILLANCE': '🟡 Conserver sous surveillance',
             'SPÉCULATIVE': '⚠️ Watchlist spéculative uniquement', 'RETIRER': '❌ Retirer de la watchlist'}
WL_CODES = {'WL': 'CONSERVER', 'SURV': 'SOUS SURVEILLANCE', 'SPEC': 'SPÉCULATIVE', 'OUT': 'RETIRER'}


class Lecteur:
    """Petits raccourcis sur le module moteur."""

    def __init__(self, E, D, R):
        self.E, self.D, self.R = E, D, R
        self.G, self.num, self.esc, self.fr, self.vv = E.G, E.num, E.esc, E.fr, E.vv
        self.dev = E.G(D, 'meta.devise') or ''

    def lvl(self, x):
        return LV.get(x, 'lvgris') if x != 'gris' else 'lvgris'

    def prix(self, p):
        return (self.E.fplafond(p, self.dev) + ' ' + self.esc(self.dev)) if self.num(p) and p > 0 else 'n.d.'

    def montant(self, p, d=2):
        return (self.fr(p, d) + ' ' + self.esc(self.dev)) if self.num(p) else 'n.d.'

    def pct(self, x, d=1, signe=False):
        return (self.fr(x, d, signe) + ' %') if self.num(x) else 'n.d.'


# ------------------------------------------------------------------ branche active

def branche(L):
    R = L.R
    if R.get('exclusion'):
        return 'exclusion'
    if R.get('assurance_or'):
        return 'or'
    if L.G(R, 'actifs.actif'):
        return 'actifs'
    if L.G(R, 'pari.actif'):
        return 'pari'
    return 'A'


def extractif(L):
    return L.G(L.R, 'actifs.type') in ('MINIÈRE', 'PÉTROLE-GAZ')


def taxe_pct(L, v):
    return L.fr(100 * v, 4).rstrip('0').rstrip(',') + ' %'


def scenarios_extractifs(L):
    P = L.R.get('actifs') or {}
    return [
        ('Coût marginal', P.get('sc', {}).get('baissier') or {}),
        ('Moyenne 5 ans + futures' if (P.get('central_src') or '').startswith('50 %') else 'Moyenne 5 ans',
         P.get('sc', {}).get('central') or {}),
        ('Prix du jour', P.get('sc', {}).get('haussier') or {}),
    ]


def tableau_extractif(L):
    P = L.R['actifs']
    unite = L.esc(P.get('unite') or '')
    rows = []
    for i, (label, sc) in enumerate(scenarios_extractifs(L)):
        prix_mp = ('%s %s' % (L.fr(sc['prix_mp'], 2), unite)) if L.num(sc.get('prix_mp')) else 'n.d.'
        rows.append('<tr%s><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            ' class="central"' if i == 1 else '', label, prix_mp, L.montant(sc.get('fcf_action')),
            L.montant(sc.get('v_now')), L.montant(sc.get('v_fut')), L.pct(sc.get('rdt'))))
    return ('<div class="table-wrap scen"><table><thead><tr><th>Scénario matière première</th><th>Prix de la matière</th>'
            '<th>FCF / action / an</th><th>Valeur actuelle / action</th><th>Valeur à cinq ans / action</th>'
            '<th>Rendement net / an</th></tr></thead><tbody>%s</tbody></table></div>') % ''.join(rows)


def libelle_prix(b, L):
    if b == 'actifs' and extractif(L):
        return 'Plafond d’achat de l’actif', 'plus bas du prix au taux exigé et du plafond au coût marginal'
    return {'A': ('Prix maximum d’achat', 'au taux exigé de %s %%' % L.fr(L.R.get('tx'), 1)),
            'pari': ('Prix d’achat du pari', 'plus bas du plafond de pari et du prix au taux exigé'),
            'actifs': ('Plafond d’achat de l’actif', 'plus bas du rendement central et de la protection au stress'),
            'exclusion': ('Prix maximum d’achat', 'aucun prix pour un dossier hors périmètre'),
            'or': ('Prix maximum d’achat', 'assurance : pas de prix de valorisation')}[b]


def motif_non_publiable(b, L):
    """Pourquoi le prix n'est pas publié : texte du moteur, jamais une supposition."""
    R, G = L.R, L.G
    a = R.get('action') or {}
    if b == 'exclusion':
        return str(R.get('verdict_final') or 'Hors périmètre')
    if b == 'or':
        return 'Assurance or : le Bouclier ne publie ni taux exigé ni prix de valorisation.'
    if b == 'pari':
        P = R.get('pari') or {}
        m = '%s · %s' % (P.get('statut') or 'Pari', P.get('lab') or 'prix non publiable')
        if P.get('reactivation'):
            m += '. Réactivation : ' + ' ; '.join(P['reactivation'])
        return m
    if b == 'actifs':
        P = R.get('actifs') or {}
        return '%s · %s' % (P.get('statut') or 'Actif', P.get('lab') or 'plafond non publiable')
    if a.get('dossier_a_corriger'):
        return 'Dossier à corriger : ' + str(a.get('pourquoi') or 'données incohérentes')
    if not R.get('calc'):
        return 'Valorisation non exécutée : scénarios ou cours incomplets.'
    if not R.get('valorisation_valide'):
        return 'Ancrage terminal non validé : prix indicatif seulement.'
    if R.get('unites_suspectes'):
        return 'Incohérence d’unités probable : ' + str(R['unites_suspectes'])
    if R.get('P60') is None and L.num(R.get('cap_cours')):
        return 'Règle des −40 % : aucun prix ne garde 60/100 dans le baissier.'
    return 'Prix non calculable avec les données du dossier.'


def prix_publie(b, L):
    """Même règle que le champ 6 de la ligne TRI : prix de la branche active, sauf dossier à corriger."""
    p = L.R.get('PA')
    if (L.R.get('action') or {}).get('dossier_a_corriger'):
        return None
    return p if (b in ('A', 'pari', 'actifs') and L.num(p) and p > 0) else None


def prix_indicatif(b, L):
    return b == 'A' and prix_publie(b, L) is not None and not L.R.get('valorisation_valide')


# ------------------------------------------------------------------ lectures de la Voie A

def scenarios_voie_a(L):
    """TRI net par scénario avec les fonctions du moteur. Rien n'est recalculé autrement."""
    E, D, R, G = L.E, L.D, L.R, L.G
    ctx, scs, cours = R.get('ctx'), G(D, 'valo.scenarios'), L.vv(G(D, 'meta.cours'))
    if not (R.get('calc') and ctx and isinstance(scs, dict) and L.num(cours) and cours > 0):
        return None
    rows = []
    for nom, titre in (('baissier', 'Baissier'), ('central', 'Central'), ('haussier', 'Haussier')):
        sc = scs.get(nom)
        if not isinstance(sc, dict):
            return None
        try:
            bpa = E.bpa_at(sc, ctx['base'], 4.0, ctx['gt'], ctx.get('tk'))
            sortie = E.val_term(sc, ctx)
            t = E.tri(E.flux(cours, sc, ctx)[0])
        except (KeyError, TypeError, ValueError, ZeroDivisionError, IndexError):
            return None
        rows.append(dict(nom=nom, titre=titre, poids=sc.get('poids', E.POIDS_DEF[nom]), bpa=bpa,
                         multiple=sc.get('multiple'), sortie=sortie, tri=t))
    poids = '/'.join(L.fr(100 * r['poids'], 4).rstrip('0').rstrip(',') for r in rows)
    flux_label = 'les flux pondérés ' + poids
    tc, tp = R.get('tri_central'), R.get('tri_pondere')
    methode_rdt = None
    if L.num(tc) and L.num(tp):
        methode_rdt = 'le scénario central' if tc <= tp + 1e-12 else flux_label
    elif L.num(tc):
        methode_rdt = 'le scénario central'
    # méthode qui fixe le prix maximum : même définition que _prix() du moteur
    methode_prix = None
    tx, PA = R.get('tx'), R.get('PA')
    if R.get('plancher_limite'):
        methode_prix = 'la règle des −40 % (au moins 60/100 récupérés dans le baissier)'
    elif L.num(tx) and L.num(PA):
        pmax = cours * 20
        try:
            pc = E.prix_pour(tx / 100.0, lambda P: E.flux(P, scs['central'], ctx)[0], pmax)
            pp = E.prix_pour(tx / 100.0, lambda P: E.flux_pond(P, scs, ctx), pmax)
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            pc = pp = None
        if L.num(pc) and L.num(pp):
            methode_prix = 'le scénario central' if pc <= pp else flux_label
        elif L.num(pc) or L.num(pp):
            methode_prix = 'le scénario central' if L.num(pc) else flux_label
    rdt_pa = None
    if L.num(PA) and PA > 0:
        try:
            c_ = E.tri(E.flux(PA, scs['central'], ctx)[0])
            p_ = E.tri(E.flux_pond(PA, scs, ctx))
            vals = [v for v in (c_, p_) if L.num(v)]
            rdt_pa = min(vals) if vals else None
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            rdt_pa = None
    return dict(rows=rows, tri_central=tc, tri_pondere=tp, retenu=R.get('retenu'), methode_rdt=methode_rdt,
                methode_prix=methode_prix, rdt_pa=rdt_pa, poids=poids)


def anr_sectoriel(L):
    return L.E.anr_sectoriel(L.D, L.R)


# ------------------------------------------------------------------ petits graphiques SVG

def _echelle(vals, bas=0.18, haut=0.22):
    v = [x for x in vals if x is not None]
    if not v:
        return 0, 1
    lo, hi = min(v), max(v)
    span = (hi - lo) or abs(hi) or 1
    return lo - span * bas, hi + span * haut


def svg_lignes(series, labels, L, h=210, proj_from=None, unit=''):
    """series = [(nom, couleur, valeurs, pointillé_depuis)] ; valeurs None = absente, jamais inventée."""
    W, left, right, top, bottom = 640, 46, 16, 16, 28
    allv = [x for _, _, vals, _ in series for x in vals if L.num(x)]
    if not allv:
        return '<p class="na">Série non renseignée : aucun point n’est dessiné.</p>'
    lo, hi = _echelle(allv)
    n = len(labels)
    X = lambda i: left + (i * (W - left - right) / max(1, n - 1))
    Y = lambda v: top + (hi - v) / (hi - lo) * (h - top - bottom)
    out = ['<svg class="chart-svg" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, h, L.esc(' / '.join(s[0] for s in series)))]
    if proj_from is not None and proj_from < n:
        x0 = X(proj_from - 1) if proj_from > 0 else left
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#edf6ed"/>' % (x0, top, W - right - x0, h - top - bottom))
    # graduations
    pas = (hi - lo) / 4
    for k in range(5):
        v = lo + k * pas
        y = Y(v)
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#e1e8dd"/>' % (left - 4, W - right, y, y))
        out.append('<text x="%d" y="%.1f" font-size="11" fill="#52665e" text-anchor="end">%s</text>' % (left - 7, y + 4, L.fr(v, 2)))
    if lo < 0 < hi:
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#9aa59e"/>' % (left, W - right, Y(0), Y(0)))
    for i, lab in enumerate(labels):
        out.append('<text x="%.1f" y="%d" font-size="11" fill="#52665e" text-anchor="middle">%s</text>' % (X(i), h - 8, L.esc(lab)))
    for nom, coul, vals, dash_from in series:
        segs, cur = [], []
        for i, v in enumerate(vals):
            if L.num(v):
                cur.append((i, v))
            elif cur:
                segs.append(cur)
                cur = []
        if cur:
            segs.append(cur)
        for seg in segs:
            pleins = [(i, v) for i, v in seg if dash_from is None or i < dash_from]
            tirets = [(i, v) for i, v in seg if dash_from is not None and i >= dash_from - 1]
            for pts, dash in ((pleins, ''), (tirets, ' stroke-dasharray="6 5"')):
                if len(pts) >= 2:
                    out.append('<polyline fill="none" stroke="%s" stroke-width="2.6"%s points="%s"/>' % (
                        coul, dash, ' '.join('%.1f,%.1f' % (X(i), Y(v)) for i, v in pts)))
            for i, v in seg:
                out.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"><title>%s %s : %s%s</title></circle>' % (
                    X(i), Y(v), coul, L.esc(nom), L.esc(labels[i]), L.fr(v, 2), unit))
    out.append('</svg>')
    return ''.join(out)


def svg_perle(L, ret, tx, conf, ret_pa, montrer_cercle):
    W, h, left, right, top, bottom = 640, 250, 46, 16, 22, 40
    if not (L.num(tx) and L.num(conf)):
        return '<p class="na">Carte indisponible : %s.</p>' % ('indice de confiance non calculé' if not L.num(conf) else 'taux exigé non calculé')
    vals = [v for v in (ret, tx, ret_pa if montrer_cercle else None) if L.num(v)]
    lo = math.floor((min(vals) - 3) / 5) * 5
    hi = math.ceil((max(vals) + 4) / 5) * 5
    X = lambda c: left + (min(95, max(30, c)) - 30) / 65 * (W - left - right)
    Y = lambda v: top + (hi - min(hi, max(lo, v))) / (hi - lo) * (h - top - bottom)
    yt, x80, x65 = Y(tx), X(80), X(65)
    o = ['<svg class="chart-svg pearl-chart-svg" viewBox="0 0 %d %d" role="img" aria-label="Rendement net et indice de confiance">' % (W, h)]
    o.append('<rect x="%d" y="%d" width="%.1f" height="%.1f" fill="#f2efee"/>' % (left, top, x80 - left, yt - top))
    o.append('<rect x="%.1f" y="%d" width="%.1f" height="%.1f" fill="#e0f0e4"/>' % (x80, top, W - right - x80, yt - top))
    o.append('<rect x="%d" y="%.1f" width="%.1f" height="%.1f" fill="#f5ece6"/>' % (left, yt, x80 - left, h - bottom - yt))
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#faf1d9"/>' % (x80, yt, W - right - x80, h - bottom - yt))
    o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#8f742f" stroke-dasharray="3 4"/>' % (left, W - right, yt, yt))
    for xx in (x65, x80):
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#9fb3a8" stroke-dasharray="3 4"/>' % (xx, xx, top, h - bottom))
    o.append('<text x="%d" y="%.1f" font-size="11" text-anchor="end" fill="#52665e">%s %%</text>' % (left - 5, yt + 4, L.fr(tx, 0)))
    o.append('<text x="%d" y="14" font-size="11" fill="#52665e">Rendement net annuel estimé</text>' % left)
    for lab, xx, yy, anc in (('💎 Perle', W - right - 6, top + 14, 'end'), ('🎲 Risqué', left + 6, top + 14, 'start'),
                             ('⚠️ Fragile', left + 6, h - bottom - 7, 'start'), ('🏷️ Sain mais cher', W - right - 6, h - bottom - 7, 'end')):
        o.append('<text x="%.1f" y="%.1f" font-size="11" font-weight="700" fill="#4a5a52" text-anchor="%s">%s</text>' % (xx, yy, anc, lab))
    for v in (30, 65, 80, 95):
        o.append('<text x="%.1f" y="%d" font-size="11" text-anchor="middle" fill="#52665e">%d</text>' % (X(v), h - bottom + 15, v))
    o.append('<text x="%.1f" y="%d" font-size="11" text-anchor="middle" fill="#52665e">Indice de confiance du moteur (%%)</text>' % ((left + W - right) / 2, h - 4))
    if montrer_cercle and L.num(ret_pa):
        o.append('<circle cx="%.1f" cy="%.1f" r="7" fill="#fff4cd" stroke="#a66927" stroke-width="2.4"><title>Au prix maximum : %s %%/an</title></circle>' % (X(conf), Y(ret_pa), L.fr(ret_pa, 1)))
    if L.num(ret):
        o.append('<circle cx="%.1f" cy="%.1f" r="7" fill="#266b59" stroke="#fff" stroke-width="2.4"><title>Au cours : %s %%/an</title></circle>' % (X(conf), Y(ret), L.fr(ret, 1)))
    o.append('</svg>')
    return ''.join(o)


# ------------------------------------------------------------------ blocs

def tuile(titre, valeur, unite, note, cls='', na=False):
    return '<div><dt>%s</dt><dd class="%s%s">%s<small>%s</small></dd><p>%s</p></div>' % (
        titre, cls, ' na' if na else '', valeur, unite, note)


def tuiles(b, L):
    R, D, G = L.R, L.D, L.G
    ret, tx = R.get('retenu'), R.get('tx')
    lvl_r = L.lvl(L.E.L_RDT_TX(ret, tx)) if L.num(ret) and L.num(tx) else 'lvgris'
    horizon = {'pari': 'sur cinq ans (pari)', 'actifs': 'central sur cinq ans'}.get(b, 'sur quatre ans')
    statut = G(R, 'pari.statut') if b == 'pari' else None
    indic = ' · <b>indicatif : %s</b>' % L.esc(statut) if statut and statut not in ('PARI OUVERT', 'PARI VALIDE — ATTENDRE LE PRIX') else ''
    t1 = tuile('Rendement net estimé', L.fr(ret, 1) if L.num(ret) else 'n.d.', ' % / an' if L.num(ret) else '',
               ('face à <b>%s %%</b> exigés · %s, net d’impôts et de frais' % (L.fr(tx, 1), horizon)) if L.num(tx)
               else 'taux exigé non calculé pour cette branche', lvl_r, not L.num(ret)).replace('</p></div>', indic + '</p></div>', 1)
    # tuile 2 : croissance centrale ou décote sur l'ANR
    lynch = G(D, 'lecture.lynch.categorie')
    if b == 'actifs' and extractif(L):
        score = G(R, 'actifs.score')
        statut = G(R, 'actifs.statut') or 'Grille à documenter'
        t2 = tuile('Grille Actifs', L.fr(score, 0) if L.num(score) else 'n.d.', ' / 100' if L.num(score) else '',
                   L.esc(statut), na=not L.num(score))
    elif b == 'actifs' or (lynch == 'ASSET_PLAY' and b == 'A'):
        anr = anr_sectoriel(L) if b == 'actifs' else None
        cours = L.vv(G(D, 'meta.cours'))
        if L.num(anr) and anr > 0 and L.num(cours):
            dec = 100 * (1 - cours / anr)
            t2 = tuile('Décote sur l’ANR', L.fr(dec, 1), ' %', 'cours %s pour un ANR de %s par action (avant décote de holding) · P/ANR %s×'
                       % (L.montant(cours), L.montant(anr), L.fr(cours / anr, 2)), 'lv5' if dec > 0 else 'lv3')
        else:
            t2 = tuile('Décote sur l’ANR', 'n.d.', '', 'ANR non documenté dans le bloc actif.sectoriel', na=True)
    elif b == 'pari':
        g = L.vv(G(D, 'pari.croissance_ca_centrale_pct'))
        t2 = tuile('Croissance centrale', L.fr(g, 1, True) if L.num(g) else 'n.d.', ' % / an' if L.num(g) else '',
                   'chiffre d’affaires · scénario central du pari (5 ans)', 'lv5' if L.num(g) and g >= 15 else '', not L.num(g))
    elif b == 'A':
        g = R.get('gc')
        met = 'FCF par action' if 'FCF' in str(G(D, 'valo.metrique') or '').upper() else 'BPA'
        t2 = tuile('Croissance centrale', L.fr(g, 1, True) if L.num(g) else 'n.d.', ' % / an' if L.num(g) else '',
                   '%s · scénario central du moteur' % met, L.lvl(L.E._lvl_g(g)) if L.num(g) else '', not L.num(g))
    else:
        t2 = tuile('Croissance centrale', 'n.d.', '', 'sans objet pour ce dossier', na=True)
    conf = G(R, 'confiance.pct')
    lc = 'lv5' if L.num(conf) and conf >= 80 else 'lv4' if L.num(conf) and conf >= 65 else 'lv3' if L.num(conf) and conf >= 50 else 'lv2' if L.num(conf) else ''
    t3 = tuile('Indice de confiance', L.fr(conf, 0) if L.num(conf) else 'n.d.', ' %' if L.num(conf) else '',
               'au prix d’achat de référence · convention de sélection, pas une probabilité' if L.num(conf) else 'non calculé pour cette branche',
               lc, not L.num(conf))
    cc = R.get('cap_cours')
    note_cap = {'pari': 'si le pari casse (estimation E)', 'actifs': 'au stress actuel de l’actif'}.get(b, 'si le baissier arrive, après quatre ans')
    if b == 'actifs' and extractif(L):
        note_cap = 'valeur au coût marginal ÷ cours'
    t4 = tuile('Capital préservé au cours', L.fr(cc, 0) if L.num(cc) else 'n.d.', ' / 100' if L.num(cc) else '',
               note_cap if L.num(cc) else 'non calculé', L.lvl(L.E.L_CAP(cc)) if L.num(cc) else '', not L.num(cc))
    return '<dl class="metrics">%s%s%s%s</dl>' % (t1, t2, t3, t4)


def bandeau(b, L, image_css, origine, theme):
    D, R, G = L.D, L.R, L.G
    meta, act0, lec = D.get('meta') or {}, D.get('acte0') or {}, D.get('lecture') or {}
    nom = meta.get('nom_court') or meta.get('societe') or 'Société'
    ly = LYNCH.get(G(D, 'lecture.lynch.categorie'))
    st = STADES.get(G(D, 'lecture.cycle_vie.stade'))
    profil = ' · '.join(x for x in (ly, st) if x) or 'Profil Lynch à documenter'
    a = R.get('action') or {}
    cours = L.vv(meta.get('cours'))
    lib, sous = libelle_prix(b, L)
    pa = prix_publie(b, L)
    if pa:
        if prix_indicatif(b, L):
            sous = 'indicatif : ancrage terminal non validé, achat bloqué'
        prix_row = '<div class="row"><span>%s<span class="sub">%s</span></span><strong>%s</strong></div>' % (lib, L.esc(sous), L.prix(pa))
    else:
        prix_row = ('<div class="row np"><span>%s</span><strong>non publiable</strong></div><span class="sub">%s</span>'
                    % (lib, L.esc(motif_non_publiable(b, L))))
    mm = R.get('mister_market') or {}
    equa = ''
    if L.num(mm.get('actuel')):
        equa = '<span class="sub">%s payé : %s×</span>' % (L.esc(mm.get('metrique') or 'Multiple'), L.fr(mm['actuel'], 2))
    type_titre = 'par ADR' if str(meta.get('type_cotation') or '').upper() == 'ADR' else 'par action'
    adr = meta.get('actions_par_adr')
    if type_titre == 'par ADR' and L.num(adr):
        equa += '<span class="sub">1 ADR = %s action(s)</span>' % L.fr(adr, 2).rstrip('0').rstrip(',')
    cours_row = ('<div class="row"><span>Cours du %s<span class="sub">%s · %s</span></span><strong>%s</strong></div>%s'
                 % (L.esc(meta.get('date_cours') or 'n.d.'), L.esc(meta.get('bourse') or meta.get('ticker') or ''), type_titre,
                    L.montant(cours) if L.num(cours) and cours > 0 and not a.get('cours_invalide') else 'n.d. <span class="sub">cours invalide</span>', equa))
    cls = 'hero has-img' if image_css else 'hero'
    style = ' style="--hero-image:url(%s)"' % image_css if image_css else ''
    caption = ('<span class="hero-caption">Illustration sectorielle · %s</span>' % L.esc(THEMES[theme][0])) if origine == 'secteur' else ''
    return ('<header class="%s" data-visuel="%s"%s><div class="pattern" aria-hidden="true"></div><div><div class="sector"><span>%s</span>'
            '<span class="pill">%s</span><span class="pill">%s · %s</span></div><h1>%s</h1><p>%s</p>%s</div>'
            '<aside class="verdict"><small>Décision du moteur</small><b><strong id="nico-action">%s</strong></b>%s%s</aside></header>') % (
        cls, origine, style, L.esc(meta.get('secteur') or ''), L.esc(profil), L.esc(meta.get('ticker') or ''), L.esc(L.dev),
        L.esc(nom), L.esc(act0.get('activite') or lec.get('titre') or ''), caption, L.esc(a.get('act') or 'n.d.'), cours_row, prix_row)


def ratios_lynch(b, L):
    """Trois ratios adaptés à la catégorie Lynch et à la branche. Absent = n.d., jamais une valeur supposée."""
    D, R, G, E = L.D, L.R, L.G, L.E
    cours = L.vv(G(D, 'meta.cours'))
    cat = G(D, 'lecture.lynch.categorie')
    rent = R.get('rentab') or {}
    met_r = G(D, 'rentabilite.metrique') or 'ROIC'
    wacc = L.vv(G(D, 'rentabilite.wacc'))
    sg = R.get('sources_g') or {}
    dps = G(D, 'valo.scenarios.central.dps')
    dps1 = dps[0] if isinstance(dps, list) and dps and L.num(dps[0]) else None
    fcf_h = [v for v in (sg.get('fcf') or [])[:sg.get('nh') or 0]]
    fcf_last = next((v for v in reversed(fcf_h) if L.num(v)), None)
    r_ = []

    def add(lab, val, note):
        r_.append((lab, val, note))

    if b == 'pari':
        P = R.get('pari') or {}
        mb = L.vv(G(D, 'pari.marge_brute_pct'))
        add('Marge brute', L.pct(mb, 0), 'dernier trimestre publié')
        tres = next((p for p in (P.get('portes') or []) if p[0] == 'Trésorerie'), None)
        add('Années de trésorerie', L.esc(tres[3]) if tres else 'n.d.', 'porte anti-story : %s' % (L.esc(tres[1]) if tres else '≥ 2 ans'))
        ca, act = L.vv(G(D, 'pari.ca_ttm_m')), L.vv(G(D, 'pari.actions_m'))
        ps = cours / (ca / act) if all(L.num(x) and x > 0 for x in (cours, ca, act)) else None
        add('Cours / chiffre d’affaires', (L.fr(ps, 2) + '×') if ps else 'n.d.', 'CA des douze derniers mois par action')
    elif b == 'actifs' and extractif(L):
        P = R['actifs']
        add('Grille Actifs', (L.fr(P['score'], 0) + ' / 100') if L.num(P.get('score')) else 'n.d.',
            'note calculée par le moteur')
        add('Durée de vie des réserves', (L.fr(P['duree_brute'], 1) + ' ans') if L.num(P.get('duree_brute')) else 'n.d.',
            'durée retenue dans la valorisation : %s' % (L.fr(P['duree'], 1) + ' ans' if L.num(P.get('duree')) else 'n.d.'))
        quartile = L.vv(G(D, 'actif.quartile_couts'))
        position = ('1er quartile' if quartile == 1 else '%se quartile' % L.fr(quartile, 0)) if quartile in (1, 2, 3, 4) else 'n.d.'
        add('Position sur la courbe des coûts', position, 'quartile déclaré')
    elif b == 'actifs':
        P = R.get('actifs') or {}
        anr = anr_sectoriel(L)
        add('Cours / ANR', (L.fr(cours / anr, 2) + '×') if L.num(anr) and anr > 0 and L.num(cours) else 'n.d.', 'ANR d’aujourd’hui avant décote')
        add('Capital préservé au stress', (L.fr(P.get('cap'), 0) + ' / 100') if L.num(P.get('cap')) else 'n.d.', 'valeur au stress actuel ÷ cours')
        add('Plafond au stress', L.prix(P.get('prix_stress')), 'valeur au stress ÷ 0,60 (règle des −40 %)')
    elif cat == 'SLOW_GROWER' or R.get('socle_dividende'):
        add('Couverture du dividende', (L.fr(fcf_last / dps1, 2) + '×') if L.num(fcf_last) and dps1 else 'n.d.',
            'dernier FCF par action publié ÷ premier dividende du central')
        add('Rendement du dividende', L.pct(100 * dps1 / cours) if dps1 and L.num(cours) and cours > 0 else 'n.d.', 'premier dividende brut du central ÷ cours')
        add('Croissance centrale', L.pct(R.get('gc'), 1, True), 'par action, scénario central')
    elif cat == 'CYCLIQUE':
        add('Capital préservé au cours', (L.fr(R.get('cap_cours'), 0) + ' / 100') if L.num(R.get('cap_cours')) else 'n.d.', 'baissier ancré sur le creux')
        add('%s au creux' % met_r, L.pct(rent.get('min'), 1), 'plus bas de la série de rentabilité')
        base = L.vv(G(D, 'valo.base_normalisee'))
        add('PER sur BPA normalisé', (L.fr(cours / base, 1) + '×') if L.num(base) and base > 0 and L.num(cours) else 'n.d.', 'milieu de cycle')
    elif cat == 'TURNAROUND':
        add('Croissance centrale', L.pct(R.get('gc'), 1, True), 'par action, scénario central')
        add('Capital préservé au cours', (L.fr(R.get('cap_cours'), 0) + ' / 100') if L.num(R.get('cap_cours')) else 'n.d.', 'si le redressement échoue')
        bil = G(R, 'q.pil.bilan.pct')
        add('Pilier bilan', L.pct(bil, 0), 'financement jusqu’au rétablissement')
    elif cat == 'STALWART':
        add('Croissance centrale', L.pct(R.get('gc'), 1, True), 'par action, scénario central')
        add('Rendement à multiple constant', L.pct(R.get('tri_mult_constant'), 1), 'net, sans revalorisation')
        add('Rendement du dividende', L.pct(100 * dps1 / cours) if dps1 and L.num(cours) and cours > 0 else 'n.d.', 'premier dividende brut du central ÷ cours')
    else:  # FAST_GROWER ou non classée
        add('Croissance centrale', L.pct(R.get('gc'), 1, True), 'par action, scénario central')
        add('%s médian' % met_r, L.pct(rent.get('med'), 1), ('contre un coût de %s %%' % L.fr(wacc, 1)) if L.num(wacc) else 'coût du capital non renseigné')
        add('Conversion en cash', L.pct(sg.get('conv'), 0), ('FCF ÷ BPA cumulés sur %s/%s exercices' % (sg.get('ncv'), sg.get('nN'))) if L.num(sg.get('conv')) else 'non mesurée')
    return r_


def ratios_quanti(b, L, deja):
    D, R, G = L.D, L.R, L.G
    out = []
    tab = R.get('tableau_aff') or G(D, 'croissance.tableau') or {}
    n_est = tab.get('n_estime') if isinstance(tab.get('n_estime'), int) else 0
    levier = (R.get('rentab') or {}).get('levier')
    if L.num(levier):
        out.append(('Dette nette / fonds propres', L.pct(100 * levier), 'levier déclaré dans les données de rentabilité'))
    for nom, vals in (tab.get('lignes') or []):
        if 'marge' in str(nom).lower() and isinstance(vals, list):
            hist = vals[:len(vals) - n_est] if n_est else vals
            last = next((v for v in reversed(hist) if L.num(v)), None)
            out.append((str(nom).replace(' %', ''), L.pct(last, 1), 'dernier exercice clos'))
    rent = R.get('rentab') or {}
    met = G(D, 'rentabilite.metrique') or 'ROIC'
    out.append(('%s (dernier exercice)' % met, L.pct(rent.get('last'), 1), 'série du dossier'))
    sg = R.get('sources_g') or {}
    out.append(('Conversion en cash', L.pct(sg.get('conv'), 0), sg.get('clab') or 'non mesurée'))
    q = R.get('q') or {}
    out.append(('Note de qualité', L.pct(q.get('Q'), 0), 'couverture %s' % L.pct(q.get('cov'), 0)))
    f = G(D, 'risques.forensique') or {}
    for k, lab, d in (('f_piotroski', 'Piotroski F', 0), ('z_altman', 'Altman Z', 2), ('m_beneish', 'Beneish M', 2)):
        v = L.vv(f.get(k))
        out.append((lab, L.fr(v, d) if L.num(v) else 'n.d.', 'drapeau, pas une preuve'))
    if b == 'pari':
        P = R.get('pari') or {}
        out.insert(0, ('Force du pari', ('%s / 100' % L.fr(P.get('force'), 0)) if L.num(P.get('force')) else 'n.d.', P.get('palier') or ''))
    noms = {x.lower() for x in deja}
    vus, res = set(), []
    for lab, val, note in out:
        cle = lab.lower()
        if any(cle.startswith(n.split(' (')[0]) or n.startswith(cle.split(' (')[0]) for n in noms) or cle in vus:
            continue
        vus.add(cle)
        res.append((lab, val, note))
    return res


def bloc_resultats(L):
    R, G = L.R, L.G
    P = R.get('pastilles') or {}
    liste = P.get('liste') or []
    if not liste:
        return '<h3>Momentum du dernier trimestre</h3><p class="na">Repères des derniers résultats non renseignés.</p>'
    ab = P.get('abaissee')
    cards = []
    for lab, ok, v in liste:
        cls = 'ok' if ok is True else 'ko' if ok is False else ''
        val = (L.fr(v, 1, True) + ' %') if L.num(v) else 'n.d.'
        cards.append('<div class="pastille %s%s"><i></i><b>%s</b><small>%s</small></div>' % (cls, ' annule' if ab else '', val, L.esc(lab)))
    dr = R.get('derniers_resultats') or {}
    tete = 'Momentum du dernier trimestre%s' % ((' · %s' % L.esc(dr.get('periode'))) if dr.get('periode') else '')
    pied = ''
    gcas = R.get('guidance_cas')
    if ab:
        pied = ('<div class="veto">⛔ Guidance abaissée : le score momentum est annulé (règle du 20/07)%s.</div>'
                % ('' if not gcas else ' · cas %s' % L.esc(gcas)))
    else:
        pied = '<p class="guidance-ok">%s/%s pastilles vertes · guidance non abaissée%s</p>' % (
            P.get('n_ok', 0), P.get('n_conn', 0), (' · note de la publication %s %%' % L.fr(dr.get('note_investisseur_pct'), 0)) if L.num(dr.get('note_investisseur_pct')) else '')
    if gcas == 'VETO ACTIF':
        pied += '<div class="veto">⛔ Veto guidance actif : WATCHLIST — GUIDANCE tant que la nouvelle base n’est pas confirmée.</div>'
    return '<h3>%s</h3><div class="pastilles">%s</div>%s' % (tete, ''.join(cards), pied)


def alias_chiffres_cles(R):
    labels = [item['label'] for item in R.get('chiffres_cles', [])]
    aliases = {'ROIC − WACC': ('ROIC',), 'ROE − coût des fonds propres': ('ROE',)}
    return [*labels, *(alias for label in labels for alias in aliases.get(label, ()))]


def bloc_chiffres_cles(L):
    tuiles = []
    for item in L.R.get('chiffres_cles', []):
        niveau = item['niveau']
        valeur = item.get('texte') or ('%s %s' % (L.fr(item['valeur'], 1, item['unite'] == 'pts'), item['unite'])
                                       if L.num(item['valeur']) else 'n.d.')
        revision = item.get('revision')
        ligne = item.get('ligne') or ''
        revision_detail = ''
        if item['id'] == 'croissance':
            if revision:
                variation = L.fr(item['revision_pct'], 1, True) + ' %'
                ligne = '%s Rév. BPA %s' % (revision, variation)
                revision_detail = 'Révisions BPA 3 mois : ' + variation
            else:
                revision_detail = 'Révisions BPA 3 mois : n.d.'
        note = item['note']
        mots = note.split()
        note_visible = ' '.join(mots[:8]) + '…' if len(mots) > 8 else note
        infobulle = '\n'.join(filter(None, (note, ligne, item.get('detail'), revision_detail, item['source'])))
        sous = '<small class="v277-ligne">%s</small>' % L.esc(ligne) if ligne else ''
        tuiles.append(
            '<div class="v277-tuile" data-chiffre="%s" data-niveau="%s" title="%s">'
            '<span class="v277-theme"><i aria-label="%s"></i>%s</span><span class="v277-label">%s</span>'
            '<strong>%s</strong><small class="v277-note">%s</small>%s</div>' % (
                L.esc(item['id']), L.esc(niveau), L.esc(infobulle), L.esc(niveau), L.esc(item['theme']),
                L.esc(item['label']), L.esc(valeur), L.esc(note_visible), sous))
    return '<section class="v277-chiffres"><h3>🔢 Les 5 chiffres clés</h3><div class="v277-grille">%s</div></section>' % ''.join(tuiles)


def bloc_rachat(L):
    r = L.R.get('rachat') or {}
    titre = '<h3>🏦 Offre de rachat théorique</h3>'
    mention = '<small>Repère de lecture : ne modifie ni le prix d’achat, ni le capital préservé.</small>'
    if r.get('statut') != 'ok':
        motif = r.get('motif') or 'données non renseignées'
        statut = 'n.a.' if motif in ('hors valorisation opérationnelle', 'secteur financier, branche Pari ou Actifs') else 'n.d.'
        return '<section class="v277-rachat" aria-label="Offre de rachat théorique">%s<p>%s · %s</p>%s</section>' % (
            titre, statut, L.esc(motif), mention)
    repere = [('pire', 'Prix au pire', r.get('prix_au_pire')), ('offre', 'Offre théorique', r['offre_action']),
              ('cours', 'Cours', r.get('cours'))]
    valeurs = [v for _, _, v in repere if L.num(v)]
    lo, hi = min(valeurs), max(valeurs)
    pas = hi - lo
    points = ''.join('<i class="v277-point %s" style="left:%.2f%%" title="%s"></i>' % (
        classe, 50.0 if pas == 0 else 7 + 86 * (v - lo) / pas, L.esc(label)) for classe, label, v in repere if L.num(v))
    legende = ''.join('<span class="%s">%s <b>%s</b></span>' % (classe, L.esc(label), L.montant(v)) for classe, label, v in repere)
    acheteur = r['acheteur']
    badge = {'vert': 'Plausible', 'jaune': 'Incertain', 'rouge': 'Peu probable'}
    lecture = '<p class="v277-lecture">%s</p>' % L.esc(r['lecture']) if r.get('lecture') else ''
    ecart = ' · %s face au cours' % L.pct(r['ecart_cours_pct'], 1, True) if L.num(r.get('ecart_cours_pct')) else ''
    return (
        '<section class="v277-rachat" aria-label="Offre de rachat théorique">%s'
        '<p class="v277-offre"><b>%s</b><span>%s</span></p>'
        '<div class="v277-reglette" aria-hidden="true">%s</div><div class="v277-reperes">%s</div>%s'
        '<p class="v277-acheteur" data-niveau="%s"><i></i><b>Acheteur %s</b> · %s</p>'
        '<p class="v277-hypotheses">Levier maximal %s× EBITDA · mise %s %% · TRI %s/an · %s ans · '
        'sortie au multiple d’entrée · bénéfices du baissier · %s.</p>%s</section>' % (
            titre, L.montant(r['offre_action']), ecart, points, legende, lecture, L.esc(acheteur['niveau']),
            badge[acheteur['niveau']].lower(), L.esc(' · '.join(acheteur['motifs'])), L.fr(r['levier'], 1),
            L.fr(r['mise_pct'], 1), L.pct(r['tri'], 1), L.E.RACHAT_HORIZON,
            'FCF après SBC' if r.get('sbc_documentee') else 'FCF brut · SBC non documentée', mention))


CSS_V277 = """
.v277-chiffres { margin: 12px 0 16px; }
.v277-grille { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); grid-auto-rows:1fr; align-items:stretch; gap:.45rem; }
.v277-tuile { min-width:0; padding:.55rem .5rem; background:var(--theme-fond); border:1px solid var(--line); border-top:3px solid var(--signal-v277,#59656b); border-radius:10px; }
.v277-theme, .v277-label, .v277-note, .v277-ligne { display:block; }
.v277-theme { color:var(--theme-accent); font-weight:700; font-size:.72rem; }
.v277-label { font-weight:650; font-size:.74rem; line-height:1.25; margin:.35rem 0; overflow-wrap:anywhere; }
.v277-tuile strong { display:block; color:var(--signal-v277,#59656b); font-size:1rem; line-height:1.25; overflow-wrap:anywhere; }
.v277-note,.v277-ligne { font-size:.68rem; color:var(--dim); line-height:1.3; margin-top:.3rem; }
.v277-ligne { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.v277-tuile i,.v277-acheteur i { display:inline-block; width:.52rem; height:.52rem; border-radius:50%; background:var(--signal-v277,#59656b); margin-right:.32rem; }
[data-niveau="vert"] { --signal-v277:#216c45; }
[data-niveau="jaune"] { --signal-v277:#85530c; }
[data-niveau="rouge"] { --signal-v277:#a43232; }
.v277-rachat { margin:12px 0; padding:13px 14px; border:1px solid var(--line); border-radius:11px; background:var(--theme-fond); }
.v277-rachat h3 { margin-top:0; }
.v277-rachat p { font-size:12px; }
.v277-rachat > small,.v277-hypotheses { display:block; color:var(--dim); margin-top:.45rem; font-size:.68rem; }
.v277-offre { display:flex; flex-wrap:wrap; gap:.3rem; align-items:baseline; }
.v277-offre b { font-size:1.42rem; color:var(--theme-accent); }
.v277-reglette { position:relative; height:.28rem; border-radius:1rem; background:var(--line); margin:.7rem 0; }
.v277-point { position:absolute; top:-.23rem; width:.68rem; height:.68rem; transform:translateX(-50%); border:1px solid white; border-radius:50%; background:#59616b; }
.v277-point.offre { background:var(--theme-accent); z-index:1; }
.v277-point.pire { background:#b14949; }
.v277-reperes { display:flex; flex-wrap:wrap; gap:.3rem .75rem; font-size:10px; color:var(--dim); margin-bottom:.35rem; }
.v277-reperes .offre { color:var(--theme-accent); }
.v277-lecture,.v277-acheteur { margin-top:.5rem; }
@media (max-width:1150px) { .v277-grille { grid-template-columns:repeat(3,minmax(0,1fr)); } }
@media (max-width:500px) { .v277-grille { grid-template-columns:repeat(2,minmax(0,1fr)); } }
"""


def bloc_qualite(b, L, noms_bandeau):
    R, G = L.R, L.G
    q = R.get('q') or {}
    pil = q.get('pil') or {}
    faible = min(((v.get('pct'), v.get('lab')) for v in pil.values() if L.num(v.get('pct'))), default=None)
    intro = ('<b>Qualité %s</b>%s' % (L.pct(q.get('Q'), 0), (' · point faible : %s (%s)' % (L.esc(faible[1]).lower(), L.pct(faible[0], 0))) if faible else '')) if L.num(q.get('Q')) else 'Note de qualité non calculée.'
    noms = {v.casefold() for v in noms_bandeau}
    rows = [r for r in ratios_lynch(b, L) if r[0].casefold() not in noms
            and not (r[0].endswith(' médian') and r[0].removesuffix(' médian').casefold() in noms)]
    html = ''.join('<div class="ratio"><span>%s<small>%s</small></span><strong%s>%s</strong></div>' % (
        L.esc(l), L.esc(n), ' class="na"' if v == 'n.d.' else '', v) for l, v, n in rows)
    vig = ''
    for r in (G(L.D, 'risques.registre') or []):
        if isinstance(r, dict) and str(r.get('gravite', '')).upper() in ('CRITIQUE', 'ÉLEVÉE'):
            vig = '<p class="risk"><b>Point de vigilance</b> %s · %s</p>' % (L.esc(r.get('fait')), L.esc(r.get('indicateur') or ''))
            break
    cat = LYNCH.get(G(L.D, 'lecture.lynch.categorie'), 'catégorie non classée')
    return ('<article class="card quality" id="qualite"><h2>Qualité</h2><p class="intro">%s</p>'
            '<p class="kpi-tag">En plus, pour une société « %s »%s</p><div class="ratio-list">%s</div>%s</article>' % (
                intro, L.esc(cat.lower()), ' · branche pari' if b == 'pari' else ' · branche Actifs' if b == 'actifs' else '', html, vig)), [r[0] for r in rows]


def bloc_croissance(b, L):
    R, D, G = L.R, L.D, L.G
    sg = R.get('sources_g') or {}
    corps = ''
    if b == 'A' and sg.get('annees'):
        nh = sg.get('nh') or 0
        labels = [str(a) for a in sg['annees']]
        bpa = sg.get('bpa') or []
        corps = svg_lignes([('BPA', '#7c4fc9', bpa, nh)], labels, L, proj_from=nh, unit=' ' + L.dev)
        corps += '<div class="legend"><span><i class="bpa"></i>BPA publié</span><span><i class="est"></i>Scénario central du moteur</span></div>'
        corps += '<p class="growth-note">BPA de %s à %s dans le scénario central · %s</p>' % (
            L.montant(L.vv(G(D, 'valo.base_normalisee'))),
            L.montant(bpa[-1] if bpa else None), L.esc(sg.get('lab') or ''))
    elif b == 'pari':
        tab = G(D, 'croissance.tableau') or {}
        ca = next((v for n, v in (tab.get('lignes') or []) if str(n).upper() == 'CA'), None)
        if isinstance(ca, list):
            corps = svg_lignes([('CA', '#7c4fc9', ca, None)], [str(a) for a in tab.get('annees', [])], L, unit=' M')
            corps += '<div class="legend"><span><i class="bpa"></i>Chiffre d’affaires publié (M)</span></div>'
        P = R.get('pari') or {}
        corps += '<p class="growth-note">Croissance exigée par le cours : %s/an sur cinq ans · croissance organique publiée %s</p>' % (
            L.pct(P.get('g_exige'), 1, True), L.pct(P.get('g_org'), 1, True))
    elif b == 'actifs' and extractif(L):
        P = R['actifs']
        corps = '<p class="intro">Valorisation au prix des matières premières · %s</p>%s' % (
            L.esc(P.get('matiere') or P.get('type') or ''), tableau_extractif(L))
    elif b == 'actifs':
        P = R.get('actifs') or {}
        sc = P.get('sc_sectoriels') or {}
        rows = ''.join('<tr><td>%s</td><td>%s</td></tr>' % (t, L.montant((sc.get(k) or {}).get('valeur')))
                       for k, t in (('stress_actuel', 'Stress aujourd’hui'), ('baissier', 'Baissier à 5 ans'), ('central', 'Central à 5 ans'), ('haussier', 'Haussier à 5 ans')))
        corps = '<div class="table-wrap"><table><thead><tr><th>Valeur par action</th><th>Après décote</th></tr></thead><tbody>%s</tbody></table></div>' % rows
    else:
        corps = '<p class="na">Pas de trajectoire de croissance pour ce dossier.</p>'
    corps += bloc_resultats(L)
    titre = 'Croissance' if b != 'actifs' else 'Valeur de l’actif'
    return '<article class="card" id="croissance"><h2>%s</h2>%s</article>' % (titre, corps)


def bloc_quanti(b, L, deja):
    rows = ratios_quanti(b, L, deja)
    body = ''.join('<tr><td>%s<small>%s</small></td><td%s>%s</td></tr>' % (L.esc(l), L.esc(n), ' class="na"' if v == 'n.d.' else '', v) for l, v, n in rows)
    return ('<article class="card quant"><h2>Ratios quantitatifs</h2>%s<p class="intro">Dernier exercice clos · sans doublon avec les ratios Lynch</p>'
            '<table><tbody>%s</tbody></table></article>' % (bloc_chiffres_cles(L), body))


def bloc_bpa_cash(L):
    sg = L.R.get('sources_g') or {}
    nh = sg.get('nh') or 0
    if not sg.get('annees') or not nh:
        tab = L.G(L.D, 'croissance.tableau') or {}
        lig = {str(n).upper(): v for n, v in (tab.get('lignes') or [])}
        n_est = tab.get('n_estime') if isinstance(tab.get('n_estime'), int) else 0
        ann = tab.get('annees') or []
        nh = len(ann) - n_est
        labels, bpa, fcf = [str(a) for a in ann[:nh]], (lig.get('BPA') or [])[:nh], (lig.get('FCF/ACTION') or [])[:nh]
    else:
        labels = [str(a) for a in sg['annees'][:nh]]
        bpa, fcf = (sg.get('bpa') or [])[:nh], (sg.get('fcf') or [])[:nh]
    if not labels:
        return '<article class="card"><h2>BPA &amp; cash libre</h2><p class="na">Exercices clos non renseignés.</p></article>'
    fcf = list(fcf) + [None] * (len(labels) - len(fcf))
    bpa = list(bpa) + [None] * (len(labels) - len(bpa))
    svg = svg_lignes([('BPA', '#7c4fc9', bpa, None), ('Cash libre par action', '#0e9aa7', fcf, None)], labels, L, unit=' ' + L.dev)
    last_b = next((v for v in reversed(bpa) if L.num(v)), None)
    last_f = next((v for v in reversed(fcf) if L.num(v)), None)
    manque = '' if any(L.num(v) for v in fcf) else ' · <span class="na">cash libre par action non renseigné</span>'
    return ('<article class="card"><h2>BPA &amp; cash libre</h2><p class="intro">%s exercices clos · par action</p>%s'
            '<div class="legend"><span><i class="bpa"></i>Bénéfice par action</span><span><i class="fcfl"></i>Cash libre par action</span></div>'
            '<p class="growth-note">Dernier exercice · BPA <b>%s</b> · cash libre par action <b>%s</b>%s</p></article>') % (
        len(labels), svg, L.montant(last_b), L.montant(last_f), manque)


def bloc_perle(b, L, va):
    R, D = L.R, L.D
    ret, tx, conf = R.get('retenu'), R.get('tx'), L.G(R, 'confiance.pct')
    cours = L.vv(L.G(D, 'meta.cours'))
    pa = prix_publie(b, L)
    ret_pa = None
    if pa:
        if b == 'A' and va:
            ret_pa = va.get('rdt_pa')
        elif b == 'pari':
            ret_pa = L.G(R, 'pari.rdt_prix')
        elif b == 'actifs':
            ret_pa = L.G(R, 'actifs.rdt_prix')
    cercle = bool(pa and L.num(cours) and cours > pa and L.num(ret_pa))
    svg = svg_perle(L, ret, tx, conf, ret_pa, cercle)
    leg = '<span><i></i>Au cours de %s · %s</span>' % (L.montant(cours), L.pct(ret, 1) + ' / an')
    if cercle:
        leg += '<span><i></i>Au prix maximum %s · %s / an</span>' % (L.prix(pa), L.pct(ret_pa, 1))
    elif not pa and b in ('A', 'pari', 'actifs'):
        leg += '<span class="na">Prix non publiable : pas de cercle · %s</span>' % L.esc(motif_non_publiable(b, L))
    a = R.get('action') or {}
    phrase = '<b>%s.</b> %s' % (L.esc(a.get('act') or 'n.d.'), L.esc(a.get('pourquoi') or ''))
    return ('<article class="card pearl-card"><h2>Rendement × confiance · est-ce une perle ?</h2>'
            '<p class="intro">Zone « perle » dès le taux exigé et 80 %% de confiance. L’indice se lit au prix d’achat de référence.</p>'
            '%s<div class="pearl-legend">%s</div><p class="growth-note">%s</p></article>') % (svg, leg, phrase)


def bloc_confirment(b, L):
    sg = L.R.get('sources_g') or {}
    tab = L.R.get('tableau_aff') or L.G(L.D, 'croissance.tableau') or {}
    ann = tab.get('annees') or []
    n_est = tab.get('n_estime') if isinstance(tab.get('n_estime'), int) else 0
    nh = len(ann) - n_est
    if nh < 2:
        return '<article class="card evidence-card"><h2>Ce que les chiffres confirment</h2><p class="na">Moins de deux exercices clos : comparaison impossible.</p></article>'
    rows = ''
    for nom, vals in (tab.get('lignes') or []):
        if not isinstance(vals, list) or len(vals) < nh:
            continue
        a1, a0 = vals[nh - 2], vals[nh - 1]
        suf = ' %' if '%' in str(nom) else ''
        rows += '<tr><td>%s</td><td>%s%s</td><td>%s%s</td></tr>' % (L.esc(nom), L.fr(a1, 2) if L.num(a1) else 'n.d.', suf if L.num(a1) else '', L.fr(a0, 2) if L.num(a0) else 'n.d.', suf if L.num(a0) else '')
    pts = ''
    dr = L.R.get('derniers_resultats') or {}
    pp, pn = dr.get('points_positifs') or [], dr.get('points_negatifs') or []
    if pp or pn:
        pts = '<h3>Dernière publication%s</h3><div class="points"><ul class="plus">%s</ul><ul class="moins">%s</ul></div>' % (
            (' · ' + L.esc(dr.get('periode'))) if dr.get('periode') else '',
            ''.join('<li>%s</li>' % L.esc(x) for x in pp) or '<li class="na">à documenter</li>',
            ''.join('<li>%s</li>' % L.esc(x) for x in pn) or '<li class="na">à documenter</li>')
    return ('<article class="card evidence-card"><h2>Ce que les chiffres confirment</h2><div class="table-wrap"><table><thead><tr>'
            '<th>Exercices clos</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>'
            '<p class="growth-note">%s</p>%s</article>') % (L.esc(ann[nh - 2]), L.esc(ann[nh - 1]), rows,
                                                           L.esc(sg.get('clab') or ''), pts)


def jauge_mm(L):
    mm = L.R.get('mister_market') or {}
    s = mm.get('score_aff')
    if not mm.get('renseigne') or not L.num(s):
        motif = mm.get('abstention') or ('bloc mister_market absent' if not mm.get('renseigne') else 'offre non jugée')
        return '<div class="gauge"><div class="gauge-top"><div><span>Lecture de l’offre · Mister Market</span><strong>non jugée</strong></div></div><p class="method">%s</p></div>' % L.esc(motif)
    met = L.esc(mm.get('metrique') or 'Multiple')
    mult = ''.join('<div><span>%s</span><b>%s</b></div>' % (t, (L.fr(v, 2) + '×') if L.num(v) else 'n.d.')
                   for t, v in (('%s payé' % met, mm.get('actuel')), ('Habituel', mm.get('mediane')), ('Juste', mm.get('juste'))))
    badge = mm.get('badge')
    badge_html = '<p class="market-badge">%s</p>' % L.esc(badge[1]) if isinstance(badge, (list, tuple)) and len(badge) > 1 else ''
    hist = ''.join('<div><small>%s</small>%s×</div>' % (L.esc(a), L.fr(v, 1)) for a, v in (mm.get('hist') or []))
    juges = ''.join('<li>%s %s %% · %s</li>' % (L.esc(j[0]), L.fr(j[1], 0, True), L.esc(j[2])) for j in (mm.get('juges') or []))
    pe = mm.get('poids_effectifs') or {}
    poids = ', '.join('%s %s %%' % (k, L.fr(v, 0)) for k, v in pe.items())
    abst = '<p class="method">%s</p>' % L.esc(mm['abstention']) if mm.get('abstention') else ''
    return ('<div class="gauge"><div class="gauge-top"><div><span>Lecture de l’offre · Mister Market</span><strong>%s %s</strong></div><b>%s<small> /100</small></b></div>'
            '<div class="gauge-bar"><i style="left:%s%%"></i></div><div class="gauge-labels"><span>Arnaque</span><span>Offre gonflée</span><span>Prix plein</span><span>Belle offre</span><span>Très belle offre</span></div>'
            '<div class="multiples">%s</div>%s<details class="method"><summary>Historique et détail des votes</summary>%s<ul class="mm-votes">%s</ul><p>Pondérations appliquées · %s.</p>%s</details></div>') % (
        L.esc(mm.get('ico') or ''), L.esc(mm.get('verdict') or ''), L.fr(s, 0), format(max(0, min(100, s)), '.1f'), mult, badge_html,
        ('<div class="mm-hist">%s</div>' % hist) if hist else '<p class="na">Historique du multiple non renseigné : le juge Historique s’abstient.</p>',
        juges, L.esc(poids or 'n.d.'), abst)


def bloc_prix(b, L, va):
    R, D, G = L.R, L.D, L.G
    cours = L.vv(G(D, 'meta.cours'))
    tx, ret = R.get('tx'), R.get('retenu')
    pa = prix_publie(b, L)
    exige = ''
    table = ''
    methode = ''
    if b == 'A' and va:
        gex, mex = R.get('g_exigee'), R.get('mult_exige')
        mc = G(D, 'valo.scenarios.central.multiple')
        exige = ('<p>À %s, obtenir <b>%s %%</b> nets par an demande une croissance du BPA de <b>%s/an</b> (central : %s/an) '
                 'ou un multiple de sortie de <b>%s×</b> (central : %s×).</p>') % (
            L.montant(cours), L.fr(tx, 1), L.pct(gex, 1, True), L.pct(R.get('gc'), 1, True),
            L.fr(mex, 1) if L.num(mex) else 'n.d.', L.fr(mc, 1) if L.num(mc) else 'n.d.')
        if pa:
            base = L.vv(G(D, 'valo.base_publiee'))
            if L.num(base) and base > 0:
                exige += '<p>Au prix maximum de <b>%s</b>, tu paies un PER de <b>%s×</b> sur le BPA publié.</p>' % (L.prix(pa), L.fr(pa / base, 2))
        met = 'FCF/action' if 'FCF' in str(G(D, 'valo.metrique') or '').upper() else 'BPA'
        body = ''.join('<tr class="%s"><td>%s <span class="kpi-tag">%s %%</span></td><td>%s</td><td>%s×</td><td>%s</td><td>%s</td></tr>' % (
            'central' if r['nom'] == 'central' else '', r['titre'], L.fr(100 * r['poids'], 0), L.montant(r['bpa']),
            L.fr(r['multiple'], 1) if L.num(r['multiple']) else 'n.d.', L.montant(r['sortie']), L.pct(r['tri'], 1)) for r in va['rows'])
        body += '<tr class="pond"><td>Flux pondérés %s</td><td></td><td></td><td></td><td>%s</td></tr>' % (va['poids'], L.pct(va['tri_pondere'], 1))
        body += '<tr class="retenu"><td>Rendement retenu</td><td colspan="3">le plus bas du central et des flux pondérés</td><td>%s</td></tr>' % L.pct(va['retenu'], 1)
        table = ('<div class="table-wrap scen"><table><thead><tr><th>Scénario</th><th>%s à la sortie</th><th>Multiple</th><th>Valeur de sortie</th>'
                 '<th>Rendement net / an</th></tr></thead><tbody>%s</tbody></table></div>') % (met, body)
        methode = '<div class="scen"><p class="methode">Le rendement retenu (%s) est fixé par <b>%s</b>.%s</p></div>' % (
            L.pct(va['retenu'], 1), L.esc(va['methode_rdt'] or 'n.d.'),
            (' Le prix maximum (%s) est fixé par <b>%s</b>.' % (L.prix(pa), L.esc(va['methode_prix']))) if pa and va.get('methode_prix') else '')
        valo = D.get('valo') or {}
        table += ('<div class="scen"><p class="note">Sortie quatre ans après l’évaluation, sur le %s des douze mois glissants. '
                  'Valeur de sortie = exploitation × multiple + trésorerie nette isolée. Hypothèses du moteur : TOB %s à l’achat et à la vente, '
                  'précompte %s, imposition des plus-values %s, retenue étrangère %s, frais d’achat %s et de vente %s.</p></div>') % (
            met, taxe_pct(L, L.E.TOB), taxe_pct(L, valo.get('precompte', .30) or 0),
            taxe_pct(L, L.E.TAX_PV), taxe_pct(L, valo.get('retenue_etrangere') or 0),
            taxe_pct(L, R['ctx']['fa']), taxe_pct(L, R['ctx']['fv']))
    elif b == 'pari':
        P = R.get('pari') or {}
        exige = '<p>À %s, le pari demande une croissance du chiffre d’affaires de <b>%s/an</b> sur cinq ans, avec une marge nette mature de %s et un PER mature de %s×.</p>' % (
            L.montant(cours), L.pct(P.get('g_exige'), 1, True), L.pct(P.get('marge'), 1), L.fr(P.get('per'), 0))
        body = ('<tr class="central"><td>Central (5 ans)</td><td>%s</td><td>%s</td></tr>'
                '<tr><td>Casse (estimation E)</td><td>%s</td><td>capital préservé %s/100</td></tr>'
                '<tr class="retenu"><td>Rendement retenu</td><td></td><td>%s</td></tr>') % (
            L.montant(P.get('v_fut')), L.pct(P.get('rdt_cours'), 1), L.montant(P.get('casse')), L.fr(P.get('cap'), 0), L.pct(ret, 1))
        table = '<div class="table-wrap scen"><table><thead><tr><th>Scénario du pari</th><th>Valeur par action</th><th>Rendement net / an</th></tr></thead><tbody>%s</tbody></table></div>' % body
        prix_txt = ''
        if L.num(P.get('prix_taux')) or L.num(P.get('prix_plafond')):
            prix_txt = ' Contraintes : plafond de pari %s · prix au taux exigé %s.' % (L.prix(P.get('prix_plafond')), L.prix(P.get('prix_taux')))
        methode = '<div class="scen"><p class="methode">Le rendement retenu est celui du <b>scénario central du pari</b> (méthode du module pari, %s ans, %s/an de dilution).%s%s</p></div>' % (
            L.fr(P.get('H'), 0), taxe_pct(L, P['dh'] / 100) if L.num(P.get('dh')) else 'n.d.', prix_txt, (' Le prix est fixé par <b>%s</b>.' % L.esc(P['contrainte'])) if pa and P.get('contrainte') else '')
    elif b == 'actifs' and extractif(L):
        P = R['actifs']
        table = tableau_extractif(L)
        exige = '<p>Prix au rendement exigé : <b>%s</b> · plafond au coût marginal : <b>%s</b>.</p>' % (
            L.prix(P.get('prix_taux')), L.prix(P.get('prix_plancher')))
        methode = '<div class="scen"><p class="methode">Rendement retenu au cours : <b>%s</b> dans le scénario central à cinq ans.%s</p></div>' % (
            L.pct(ret), (' Plafond : <b>%s</b>.' % L.esc(P['contrainte'])) if pa and P.get('contrainte') else '')
    elif b == 'actifs':
        P = R.get('actifs') or {}
        sc = P.get('sc_sectoriels') or {}
        rs = P.get('rdt_scenarios') or {}
        body = ''.join('<tr class="%s"><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            'central' if k == 'central' else '', t, L.montant((sc.get(k) or {}).get('valeur')), L.montant((sc.get(k) or {}).get('dividende')),
            L.pct(rs.get(k), 1) if k != 'stress_actuel' else 'aujourd’hui')
            for k, t in (('stress_actuel', 'Stress actuel'), ('baissier', 'Baissier'), ('central', 'Central'), ('haussier', 'Haussier')))
        body += '<tr class="retenu"><td>Rendement retenu</td><td colspan="2">central à cinq ans</td><td>%s</td></tr>' % L.pct(ret, 1)
        table = ('<div class="table-wrap scen"><table><thead><tr><th>Scénario</th><th>Valeur par action</th><th>Dividende net / an</th><th>Rendement net / an</th></tr></thead>'
                 '<tbody>%s</tbody></table></div>') % body
        exige = '<p>Plafond au rendement central : <b>%s</b> · plafond de protection au stress : <b>%s</b>.</p>' % (L.prix(P.get('prix_rdt')), L.prix(P.get('prix_stress')))
        methode = '<div class="scen"><p class="methode">Le rendement retenu est fixé par <b>le scénario central à cinq ans</b> du module Actifs.%s</p></div>' % (
            (' Le plafond est fixé par <b>%s</b>.' % L.esc(P['contrainte'])) if pa and P.get('contrainte') else '')
    else:
        table = '<p class="na">Aucun scénario de valorisation pour ce dossier.</p>'
    np_box = '' if pa or b not in ('A', 'pari', 'actifs') else '<p class="np-box"><b>Prix non publiable.</b> %s</p>' % L.esc(motif_non_publiable(b, L))
    cap = ''
    if L.num(R.get('cap_cours')):
        cap = '<p class="cap-line">Capital préservé : <b>%s/100</b> au cours%s.</p>' % (
            L.fr(R['cap_cours'], 0), (' · <b>%s/100</b> au prix maximum' % L.fr(R.get('cap_PA'), 0)) if pa and L.num(R.get('cap_PA')) else '')
    if b == 'A':
        donnees = L.E.donnees_ajustement_prix(L.D, L.R)
        if donnees:
            L.sim = donnees
            L.sim_html = L.E.ajustement_prix_html(donnees)
    sim = ''
    return ('<article class="card scen-card" id="prix"><div class="price-head"><h2>Prix &amp; scénarios</h2><small>%s</small></div>'
            '<div class="pricegrid"><div>%s%s</div><div class="market"><h3>Ce que le cours exige</h3>%s</div></div>%s%s%s%s%s</article>') % (
        'sortie à quatre ans' if b == 'A' else 'sortie à cinq ans' if b in ('pari', 'actifs') else '',
        jauge_mm(L), bloc_rachat(L), exige or '<p class="na">Lecture indisponible.</p>', table, methode, np_box, cap, sim)


def deux_kpi(L):
    D, R, G = L.D, L.R, L.G
    k = G(D, 'carnet.these.kpi')
    if isinstance(k, list) and len(k) == 2 and all(isinstance(x, dict) for x in k):
        return ''.join('<div class="kpi"><b>%s</b><small>Base : %s · confirme : %s</small><span class="break">Rupture : %s</span></div>' % (
            L.esc(x.get('nom')), L.esc(x.get('base')), L.esc(x.get('confirmation')), L.esc(x.get('rupture'))) for x in k)
    voy = G(D, 'lecture.voyants')
    if isinstance(voy, list) and voy:
        return ''.join('<div class="kpi"><b>%s</b><small>Seuil : %s · revue %s</small></div>' % (
            L.esc(v[0]), L.esc(v[1] if len(v) > 1 else ''), L.esc(v[2] if len(v) > 2 else '')) for v in voy[:2] if isinstance(v, list) and v)
    return '<p class="na">Deux indicateurs et leurs seuils à documenter.</p>'


def statut_watchlist(L):
    v = L.D.get('verdict') or {}
    raw = str(v.get('suivi') or '').upper()
    dec = next((lab for k, lab in WL_LABELS.items() if k in raw), None)
    if not dec:
        dec = WL_LABELS.get(WL_CODES.get(str(v.get('statut') or '').upper()), 'Décision de watchlist à documenter')
    return dec, v.get('suivi_condition'), v.get('suivi_date')


def bloc_decision(b, L):
    R, D, G = L.R, L.D, L.G
    a = R.get('action') or {}
    part = R.get('partition') or {}
    pa = prix_publie(b, L)
    lignes = []
    lignes.append(('Verdict', L.esc(R.get('verdict_final') or 'n.d.')))
    if a.get('plan_tactique'):
        lignes.append(('Plan tactique · Voie B', L.esc(a['plan_tactique'])))
    if b == 'A' and not a.get('plan_tactique'):
        t = R.get('taille') or {}
        lignes.append(('Taille maximale', ('%s %% du portefeuille' % L.fr(t.get('max'), 1)) if L.num(t.get('max')) else 'n.d.'))
        lignes.append(('Tranches', L.esc(R.get('tranches') or 'n.d.')))
    elif b == 'pari':
        lignes.append(('Poche pari', '2,5 % au plus · entrée en trois tranches'))
    elif b == 'actifs':
        lignes.append(('Taille', '2,7 % au plus (Bouclier)'))
    lignes.append(('Bloc', L.esc(part.get('nom') or 'à classer')))
    if R.get('detenue'):
        lignes.append(('Ligne détenue', 'oui · poids %s' % L.pct(G(D, 'meta.position_pct'), 1)))
    arb = G(R, 'arbitrage_place.consigne') or ''
    if not arb and part.get('alertes'):
        arb = ' · '.join(str(x[1] if isinstance(x, (list, tuple)) and len(x) > 1 else x) for x in part['alertes'][:2])
    dec, cond, date = statut_watchlist(L)
    inval = G(D, 'lecture.invalidation')
    return ('<article class="card decision" id="decision"><h2>Décision &amp; portefeuille</h2>'
            '<div class="position"><span class="act">%s</span><br>%s%s</div>'
            '<dl>%s</dl><h3>Deux indicateurs à suivre</h3>%s%s<h3>Arbitrage</h3><p class="arb">%s</p>'
            '<h3>Watchlist</h3><p class="case"><b>%s</b>%s</p></article>') % (
        L.esc(a.get('act') or 'n.d.'), L.esc(a.get('pourquoi') or ''), ('<br>' + L.esc(a['ordre'])) if a.get('ordre') and a.get('ordre') != a.get('pourquoi') else '',
        ''.join('<dt>%s</dt><dd>%s</dd>' % (k, v) for k, v in lignes),
        deux_kpi(L), ('<p class="risk"><b>Ce qui me fera couper</b> %s</p>' % L.esc(inval)) if inval else '',
        L.esc(arb or (part.get('justif') or 'Registre du portefeuille absent : places et arbitrage à vérifier.')),
        L.esc(dec), (' · %s%s' % (L.esc(cond), (' · réexamen le ' + L.esc(date)) if date else '')) if cond else (' · réexamen le ' + L.esc(date) if date else ''))


def bloc_points(L):
    lec = L.D.get('lecture') or {}

    def col(k):
        v = lec.get(k)
        items = [x.strip() for x in v if isinstance(x, str) and x.strip()] if isinstance(v, list) else []
        return ''.join('<li>%s</li>' % L.esc(x) for x in dict.fromkeys(items)) or '<li class="na">À documenter.</li>'
    return ('<article class="card wide"><h2>Points forts · points faibles</h2><div class="points"><div><h3>Points forts</h3><ul class="plus">%s</ul></div>'
            '<div><h3>Points faibles</h3><ul class="moins">%s</ul></div></div></article>') % (col('forces'), col('faiblesses'))


def bloc_conclusion(b, L):
    R, D, G = L.R, L.D, L.G
    a = R.get('action') or {}
    rc = R.get('recit') or {}
    th = G(D, 'acte0.these.texte') or ''
    pa = prix_publie(b, L)
    lib = libelle_prix(b, L)[0].lower()
    p1 = '%s %s' % (rc.get('titre') or '', th)
    p1 = p1.strip()
    chiffres = 'Au cours de %s, le moteur estime %s nets par an pour %s exigés' % (
        L.montant(L.vv(G(D, 'meta.cours'))), L.pct(R.get('retenu'), 1), L.pct(R.get('tx'), 1))
    chiffres += (' ; %s : %s.' % (lib, L.prix(pa))) if pa else ' ; %s non publiable (%s).' % (lib, motif_non_publiable(b, L))
    just = G(D, 'lecture.justification_action')
    raison = just.get(a.get('act')) if isinstance(just, dict) else (just[1] if isinstance(just, list) and len(just) > 1 and just[0] == a.get('act') else None)
    def phrase(t):
        t = str(t or '').strip()
        if not t:
            return ''
        t = t[0].upper() + t[1:]
        return t if t[-1] in '.!?' else t + '.'
    p2 = ' '.join(x for x in (phrase(raison or a.get('pourquoi')), phrase(a.get('ordre')),
                              phrase('Condition de sortie : ' + (G(D, 'lecture.invalidation') or 'à documenter'))) if x)
    dec, cond, date = statut_watchlist(L)
    return ('<article class="card conclusion wide" id="conclusion"><h2>Conclusion</h2><p>%s</p><p>%s</p><p>%s</p>'
            '<div class="wl">Décision de watchlist · %s<small>%s%s</small></div></article>') % (
        L.esc(p1.strip()), L.esc(chiffres), L.esc(p2.strip()), L.esc(dec), L.esc(cond or ''), (' · réexamen le ' + L.esc(date)) if date else '')


def bloc_tri(L):
    return ('<article class="card tri wide" id="ligne-tri"><h2>Ligne TRI</h2><label for="nico-tri-copie" class="kpi-tag">Ligne à copier dans l’outil de tri (19 champs)</label>'
            '<textarea id="nico-tri-copie" rows="3" readonly>%s</textarea><div class="row"><button class="btn" id="nico-tri-bouton" type="button">Copier la ligne TRI</button>'
            '<p id="nico-tri-etat" role="status">Ligne NICO d’origine.</p></div></article>') % L.esc(L.R.get('nico') or '')


def bloc_sources(L):
    E, D = L.E, L.D
    src = ''.join('<li>%s%s %s</li>' % (L.esc(s[0]), (' — <a href="%s">lien</a>' % L.esc(s[1])) if len(s) > 1 and str(s[1]).startswith(('http://', 'https://')) else '',
                                        L.esc(s[2] if len(s) > 2 else '')) for s in (D.get('sources') or []) if isinstance(s, list) and s)
    ctr = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (L.esc(c[0]), L.esc(c[1]), L.esc(c[2] if len(c) > 2 else ''))
                  for c in list(D.get('controles') or []) + [list(x) for x in E.CHK] if isinstance(c, (list, tuple)) and len(c) >= 2)
    alertes = ''.join('<li>%s</li>' % L.esc(w) for w in E.WARN)
    return ('<details class="sources"><summary>Sources, contrôles et alertes du moteur</summary><ul>%s</ul>'
            '<div class="table-wrap"><table><thead><tr><th>Contrôle</th><th>État</th><th>Note</th></tr></thead><tbody>%s</tbody></table></div>'
            '<ul>%s</ul></details>') % (src or '<li class="na">Aucune source déclarée.</li>', ctr, alertes)


JS_COPIE = r"""(() => {
  const b = document.getElementById('nico-tri-bouton'), t = document.getElementById('nico-tri-copie'), s = document.getElementById('nico-tri-etat');
  if (!b || !t || document.getElementById('nico-ajustement-donnees')) return;
  b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(t.value); s.textContent = 'Ligne copiée.'; }
    catch (e) { t.focus(); t.select(); s.textContent = 'Sélectionne la ligne puis copie-la (Ctrl+C).'; }
  });
})();"""


def rendre(D, R, E, src_dir=None):
    L = Lecteur(E, D, R)
    L.sim = None
    L.sim_html = ''
    b = branche(L)
    theme = theme_bandeau(L)
    image, origine = visuel_bandeau(L, src_dir, theme)
    _, encre, accent, fond = THEMES[theme]
    palette = '--theme-hero:%s;--theme-accent:%s;--theme-fond:%s' % (encre, accent, fond)
    va = scenarios_voie_a(L) if b == 'A' else None
    meta = D.get('meta') or {}
    noms_bandeau = alias_chiffres_cles(R)
    q_html, lynch_labels = bloc_qualite(b, L, noms_bandeau)
    prix_html = bloc_prix(b, L, va)  # prépare aussi le simulateur
    nav = ''.join('<a href="#%s">%s</a>' % (k, t) for k, t in (('qualite', 'Qualité'), ('croissance', 'Croissance'), ('perle', 'Rendement × confiance'),
                                                             ('prix', 'Prix'), ('decision', 'Décision'), ('conclusion', 'Conclusion'), ('ligne-tri', 'Ligne TRI')))
    corps = (bandeau(b, L, image, origine, theme) + tuiles(b, L) + '<nav class="nav">%s</nav>' % nav +
             '<div class="columns">%s%s</div>' % (q_html, bloc_croissance(b, L)) +
             '<div class="columns quant-band">%s%s</div>' % (bloc_quanti(b, L, lynch_labels + noms_bandeau), bloc_bpa_cash(L)) +
             '<div class="evidence" id="perle">%s%s</div>' % (bloc_perle(b, L, va), bloc_confirment(b, L)) +
             '<div class="lower">%s%s</div>' % (prix_html, bloc_decision(b, L)) +
             (('<section class="card wide sim-card" id="ajuster">%s</section>' % L.sim_html) if L.sim else '') +
             '<div class="evidence">%s%s%s</div>' % (bloc_points(L), bloc_conclusion(b, L), bloc_tri(L)) + bloc_sources(L))
    here = Path(__file__).with_name
    css = here('atlas_fonts.css').read_text(encoding='utf-8') if here('atlas_fonts.css').is_file() else ''
    css += here('atlas.css').read_text(encoding='utf-8') + E.CSS_AJUSTEMENT_PRIX + CSS_V277
    source = json.dumps(E._fini(D.get('_source') or {}), ensure_ascii=False, allow_nan=False).replace('</', '<\\/')
    scripts = '<script type="application/json" id="nico-source" data-version="%s">%s</script>' % (E.VERSION, source)
    if L.sim:
        scripts += '<script type="application/json" id="nico-ajustement-donnees">%s</script>' % json.dumps(L.sim, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
        scripts += '<script>%s</script>' % E.JS_AJUSTEMENT_PRIX
    scripts += '<script>%s</script>' % JS_COPIE
    nom = L.esc(meta.get('nom_court') or meta.get('societe') or 'Dossier')
    pied = ('<footer class="end"><div class="width"><span>NICO %s · rendu Atlas · calculs %s</span><span>%s · %s · évaluation du %s</span></div></footer>'
            % (L.esc(E.VERSION), L.esc(E.VERSION_VALORISATION), L.esc(meta.get('ticker') or ''), L.esc(L.dev), L.esc(meta.get('date_eval') or 'n.d.')))
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s · NICO Atlas</title><style>%s</style></head><body data-branche="%s" data-theme="%s" style="%s"><main class="width">%s</main>%s%s</body></html>') % (
        nom, css, b, theme, palette, corps, pied, scripts)
