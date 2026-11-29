"""Palette et photographies sectorielles du rendu Atlas."""
import base64
import re
import unicodedata
from pathlib import Path


# Thème : nom lisible, encre de couverture, accent, fond teinté.
THEMES = {
    'architecture': ('Construction et ingénierie', '#12283b', '#355d83', '#e9f0f7'),
    'technologie': ('Technologie et industrie', '#191f39', '#514d88', '#eeedf7'),
    'immobilier': ('Immobilier et logistique', '#2d2631', '#705367', '#f3ecf0'),
    'eau': ('Eau et infrastructures', '#0b2d3a', '#226b79', '#e3f2f4'),
    'mines': ('Mines et métaux', '#30231f', '#85563c', '#f6ede6'),
    'energie': ('Pétrole et gaz', '#122939', '#386575', '#e6f0f2'),
    'transition': ('Électricité et énergie renouvelable', '#18313a', '#457683', '#e8f1f4'),
    'sante': ('Santé et sciences de la vie', '#302338', '#764c79', '#f2ebf4'),
    'commerce': ('Commerce et consommation', '#392625', '#885442', '#f7ece7'),
    'finance': ('Finance et services financiers', '#212945', '#4c608d', '#edf0f8'),
    'jeux': ('Jeux et divertissement', '#272342', '#684c86', '#f1eaf7'),
    'or': ('Or', '#332b20', '#806029', '#f7f0df'),
    'neutre': ('', '#222c39', '#4b5e73', '#edf0f4'),
}

# Les spécialités passent avant des termes génériques comme « logiciel ».
SECTEURS = (
    ('eau', r'\b(eau|eaux|water|assainissement|epuration|wastewater)\b'),
    ('architecture', r'\b(bim|architecture|architectur[a-z]*|construction|structures? metalliques?|ingenierie civile)\b'),
    ('jeux', r'\b(gambling|igaming|casino[s]?|betting|paris sportifs|jeux (?:video|d argent)|gaming)\b'),
    ('sante', r'\b(sante|health(?:care)?|medic[a-z]*|pharma[a-z]*|biotech[a-z]*|diagnosti[a-z]*|dentaire)\b'),
    ('mines', r'\b(mines?|minier[a-z]*|mining|metallurgie|metals|uranium)\b'),
    ('energie', r'\b(petrole|petrolier[a-z]*|oil|gas|gaz|hydrocarbure[s]?)\b'),
    ('transition', r'\b(solaire|eolien[a-z]*|renouvelable[s]?|electricite|electric utilities)\b'),
    ('immobilier', r'\b(immobilie[a-z]*|real estate|reit[s]?|foncier[a-z]*|entrepo[a-z]*|logistiqu[a-z]*|logistics)\b'),
    ('finance', r'\b(financ[a-z]*|fintech|banqu[a-z]*|bank[a-z]*|assurance[s]?|insurance|paiements?|payments?|asset management|gestion d actifs)\b'),
    ('commerce', r'\b(commerce|retail|consommation|consumer|alimenta[a-z]*|food|cosmetiqu[a-z]*|luxury|luxe|mode)\b'),
    ('technologie', r'\b(logiciel[s]?|software|saas|industr[a-z]*|automat[a-z]*|robot[a-z]*|electroniqu[a-z]*|semi conducteur[s]?|semiconductor[s]?|technolog[a-z]*|cloud|telecom[a-z]*)\b'),
)


def normaliser(texte):
    texte = unicodedata.normalize('NFKD', str(texte or '').casefold())
    ascii_ = ''.join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', ' ', ascii_).strip()


def theme_bandeau(L):
    choix = L.G(L.D, 'atlas.theme')
    if isinstance(choix, str) and choix in THEMES:
        return choix
    if L.R.get('assurance_or'):
        return 'or'
    actif = L.G(L.R, 'actifs.type') or L.G(L.D, 'profil.actifs')
    if actif in ('MINIÈRE', 'MINIERE'):
        return 'mines'
    if actif in ('PÉTROLE-GAZ', 'PETROLE-GAZ'):
        return 'energie'
    if actif in ('FONCIÈRE', 'FONCIERE'):
        return 'immobilier'
    for champ in ('meta.secteur', 'acte0.activite'):
        texte = normaliser(L.G(L.D, champ))
        for cle, motif in SECTEURS:
            if re.search(motif, texte):
                return cle
    return 'neutre'


def image_integree(chemin):
    types = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp'}
    if chemin.suffix.lower() not in types:
        return None
    try:
        with chemin.open('rb') as stream:
            contenu = stream.read(2_500_001)
    except OSError:
        return None
    if not contenu or len(contenu) > 2_500_000:
        return None
    mime = types[chemin.suffix.lower()]
    signatures = {'jpeg': contenu.startswith(b'\xff\xd8\xff'),
                  'png': contenu.startswith(b'\x89PNG\r\n\x1a\n'),
                  'webp': contenu[:4] == b'RIFF' and contenu[8:12] == b'WEBP'}
    if not signatures[mime]:
        return None
    return 'data:image/%s;base64,%s' % (mime, base64.b64encode(contenu).decode('ascii'))


def visuel_bandeau(L, src_dir, theme):
    nom = L.G(L.D, 'atlas.bandeau')
    if isinstance(nom, str) and nom.strip() and src_dir:
        image = image_integree(Path(src_dir) / nom)
        if image:
            return image, 'societe'
    if theme != 'neutre':
        image = image_integree(Path(__file__).with_name('atlas_visuels') / (theme + '.webp'))
        if image:
            return image, 'secteur'
    return None, 'degrade'
