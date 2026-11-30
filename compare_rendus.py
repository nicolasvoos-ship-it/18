"""Compare les deux versions du moteur et les correspondances visibles dans Atlas."""
import sys, json, re, html, subprocess, os
from pathlib import Path
OLD, NEW, TESTS = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
sys.path.insert(0, str(NEW)); import nico_revue
out = TESTS / 'comparaison'; out.mkdir(exist_ok=True)
def run(engine, src, dest):
    registre = src.with_suffix('.pf.json')
    options = ['--pf', str(registre)] if registre.is_file() else []
    r = subprocess.run([sys.executable, str(engine / 'nico.py'), str(src), '-o', str(dest), *options],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    return dest / (src.stem + '.html'), json.loads((dest / (src.stem + '.calc.json')).read_text(encoding='utf-8'))
def champs(ligne): return [c.strip() for c in ligne.split(' | ')]
def sz(t):
    # V27.7.2 : l'Atlas retire les « ,0 » inutiles ; la ligne TRI garde son format
    t = str(t)
    return t[:-2] if t.endswith(',0') else t
def atlas_affiche(page):
    t = lambda pat: (re.search(pat, page, re.S) or [None, None])[1]
    tiles = re.findall(r'<dt>(.*?)</dt><dd class="[^"]*">(.*?)<small>', page)
    return {'tuiles': {a: html.unescape(re.sub('<[^>]+>', '', b)) for a, b in tiles},
            'prix_bandeau': html.unescape(re.sub('<[^>]+>', '', t(r'<div class="row(?: np)?"><span>(?:Prix maximum d’achat|Prix d’achat du pari|Plafond d’achat de l’actif).*?<strong>(.*?)</strong>') or '')),
            'cercle': 'Au prix maximum :' in page, 'simulateur': 'id="nico-ajustement-donnees"' in page,
            'bouton_copier': 'id="nico-tri-bouton"' in page}
rows, ok_all = [], True
for name in sys.argv[4:]:
    src = TESTS / name
    old_html, old_calc = run(OLD, src, out / 'ancien')
    new_html, new_calc = run(NEW, src, out / 'atlas')
    l_old, a_old = nico_revue.ligne_archivee(old_html)
    l_new, a_new = nico_revue.ligne_archivee(new_html)
    co, cn = champs(l_old), champs(l_new)
    page = new_html.read_text(encoding='utf-8')
    aff = atlas_affiche(page)
    diffs = []
    if len(cn) != 19: diffs.append('ligne Atlas à %d champs' % len(cn))
    if co != cn: diffs.append('ligne TRI : ' + '; '.join('champ %d %r ≠ %r' % (i + 1, a, b) for i, (a, b) in enumerate(zip(co, cn)) if a != b))
    if a_old != a_new: diffs.append('consigne %r ≠ %r' % (a_old, a_new))
    for k in ('retenu', 'PA', 'tx', 'cap_cours', 'verdict_final', 'confiance', 'taille', 'tranches'):
        if old_calc.get(k) != new_calc.get(k): diffs.append('%s %r ≠ %r' % (k, old_calc.get(k), new_calc.get(k)))
    if old_calc.get('action') != new_calc.get('action'): diffs.append('action différente')
    # ce que l'Atlas affiche doit être la ligne TRI
    prix_tri = cn[5] or 'n.d.'
    if prix_tri in ('', 'n.d.'):
        if 'non publiable' not in aff['prix_bandeau']: diffs.append('prix non publiable mal affiché : ' + aff['prix_bandeau'])
        if aff['cercle']: diffs.append('cercle affiché sans prix')
    elif not aff['prix_bandeau'].startswith(sz(prix_tri).removesuffix(',00')): diffs.append('prix bandeau %r ≠ TRI %r' % (aff['prix_bandeau'], prix_tri))
    rdt = aff['tuiles'].get('Rendement net estimé', '')
    if sz(cn[8] or 'n.d.') != rdt.strip(): diffs.append('rendement tuile %r ≠ TRI %r' % (rdt, cn[8]))
    cap = aff['tuiles'].get('Capital préservé au cours', '')
    if sz(cn[9] or 'n.d.') != cap.strip(): diffs.append('capital tuile %r ≠ TRI %r' % (cap, cn[9]))
    ok = not diffs; ok_all &= ok
    rows.append(dict(dossier=name, ok=ok, ancien=old_html.name, atlas=new_html.name, consigne=a_new, verdict=new_calc.get('verdict_final'),
                     retenu=cn[8], prix=cn[5] or 'n.d.', tx=cn[7], capital=cn[9], ligne=l_new, affichage=aff, ecarts=diffs))
    print('%s %s · consigne %s · prix %s · rendement %s · capital %s · simulateur %s · cercle %s%s' % (
        '✅' if ok else '❌', name, a_new, cn[5] or 'n.d.', cn[8] or 'n.d.', cn[9] or 'n.d.', aff['simulateur'], aff['cercle'], ('\n   ' + '\n   '.join(diffs)) if diffs else ''))
json.dump(rows, open(out / 'comparaison.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
sys.exit(0 if ok_all else 1)
