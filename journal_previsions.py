"""Prévisions de BPA et publications annuelles comparables. Bibliothèque standard."""
import argparse
import calendar
import datetime as dt
import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from html import escape

from conviction import NAMES, numeric

EVENTS = ('continue', 'durable', 'cible')
IDENTITY = ('ticker', 'bourse', 'devise', 'metrique')


def date_iso(value):
    for pattern in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return dt.datetime.strptime(value, pattern).date()
        except (ValueError, TypeError):
            pass
    raise ValueError(f'Date complète attendue (AAAA-MM-JJ ou JJ/MM/AAAA) : {value!r}')


def identity(meta, metric):
    values = [meta.get(k) for k in IDENTITY[:-1]] + [metric]
    if not all(isinstance(v, str) and v.strip() for v in values):
        raise ValueError('Ticker, bourse, devise et définition du BPA nécessaires.')
    return json.dumps([v.strip().casefold() for v in values], ensure_ascii=False)


def forecast(d, r):
    diag = r.get('conviction_pilote') or {}
    if not diag.get('events') or not r.get('valorisation_valide') or r.get('unites_suspectes'):
        return None
    meta, val = d['meta'], d['valo']
    key = identity(meta, val['metrique'])
    started = date_iso(meta.get('date_eval'))
    first = date_iso(val.get('premier_exercice'))
    if started > dt.date.today():
        raise ValueError('Date d’évaluation future.')
    if first <= started:
        raise ValueError('Premier exercice déjà clos à la date de prévision.')
    explicit = (d.get('carnet') or {}).get('clotures')
    if explicit is not None:
        if not isinstance(explicit, list) or len(explicit) != 4:
            raise ValueError('Quatre clôtures fiscales sont nécessaires.')
        dates = [date_iso(v) for v in explicit]
        if dates[0] != first or any(not 300 <= (b-a).days <= 430 for a,b in zip(dates,dates[1:])):
            raise ValueError('Clôtures annuelles incohérentes avec le premier exercice.')
    else:
        dates = [first.replace(year=y, day=min(first.day, calendar.monthrange(y, first.month)[1]))
                 for y in range(first.year, first.year+4)]
    base = val['base_normalisee']
    return dict(instrument=key, date=started.isoformat(), clotures=[v.isoformat() for v in dates],
                base=base[0] if isinstance(base,list) else base, central=val['scenarios']['central']['bpa'],
                chemins={n:{k:val['scenarios'][n][k] for k in ('poids','bpa')} for n in NAMES},
                probabilites={k:diag['events'][k]['pct'] for k in EVENTS}, action=r['action']['act'],
                cours=meta.get('cours'), taux=r.get('tx'), plafond=r.get('PA'),
                these=(d.get('carnet') or {}).get('these'), version=r.get('version_moteur','V27.5.1'))


def open_db(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.execute('CREATE TABLE IF NOT EXISTS previsions (id INTEGER PRIMARY KEY, saisie TEXT NOT NULL, contenu TEXT UNIQUE NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS realises (instrument TEXT, cloture TEXT, publication TEXT, bpa REAL NOT NULL, source TEXT NOT NULL, PRIMARY KEY(instrument,cloture,publication))')
    return db


def record(path, f):
    payload = json.dumps(f, ensure_ascii=False, sort_keys=True, allow_nan=False)
    with closing(open_db(path)) as db, db:
        day = dt.date.today().isoformat()
        db.execute('INSERT OR IGNORE INTO previsions(saisie,contenu) VALUES (?,?)',(day,payload))
        return db.execute('SELECT id FROM previsions WHERE contenu=?',(payload,)).fetchone()[0]


def ingest(db, rows, today):
    if not isinstance(rows,list) or not rows:
        raise ValueError('Le fichier de réalisés doit contenir une liste non vide.')
    with db:
        for row in rows:
            if not isinstance(row,dict):
                raise ValueError('Chaque réalisé doit être un objet.')
            key = identity(row, row.get('metrique'))
            end, pub = (date_iso(row.get(k)) for k in ('cloture','publication'))
            val, src = row.get('bpa'), row.get('source')
            if not numeric(val) or not isinstance(src,str) or not src.strip() or not end <= pub <= today:
                raise ValueError('BPA fini, source et dates de clôture/publication vérifiables nécessaires.')
            params = (key,end.isoformat(),pub.isoformat())
            if not any(f['instrument']==key and end.isoformat() in f['clotures']
                       for (payload,) in db.execute('SELECT contenu FROM previsions')
                       for f in [json.loads(payload)]):
                raise ValueError('Aucune prévision avec ces titre, bourse, devise, métrique et clôture.')
            previous = db.execute('SELECT bpa,source FROM realises WHERE instrument=? AND cloture=? AND publication=?',params).fetchone()
            if previous and previous != (val,src.strip()):
                raise ValueError('Publication contradictoire. Conserver la date réelle du retraitement.')
            db.execute('INSERT OR IGNORE INTO realises VALUES (?,?,?,?,?)',params+(val,src.strip()))


def report(db, asof):
    rows, buckets, chosen = [], defaultdict(list), set()
    observations = {}
    # First reported annual value is the outcome the investor actually discovered.
    for key, end, pub, bpa, src in db.execute('SELECT * FROM realises WHERE publication<=? ORDER BY publication',(asof,)):
        observations.setdefault((key,end), dict(bpa=bpa,publication=pub,source=src))
    for idx, saved, payload in db.execute('SELECT id,saisie,contenu FROM previsions WHERE saisie<=? ORDER BY id',(asof,)):
        f = json.loads(payload)
        if f['date'] > asof:
            continue
        key, ends = f['instrument'], f['clotures']
        annual = []
        for end, expected in zip(ends,f['central']):
            obs = observations.get((key,end))
            annual.append(dict(cloture=end, central=expected, realise=obs, ecart_bpa=round(obs['bpa']-expected,6) if obs else None))
        samples = [a['realise']['bpa'] if a['realise'] else None for a in annual]
        outcomes = None
        cohort = (key,tuple(ends))
        prospectif = saved < ends[0] and f['date'] < ends[0]
        reference = prospectif and cohort not in chosen
        if reference:
            chosen.add(cohort)
        if None not in samples:
            outcomes = {'continue': all(b>a for a,b in zip([f['base']]+samples,samples)),
                        'durable': min(samples[-2:])>=f['base'], 'cible': samples[-1]>=f['central'][-1]}
            if reference:
                for k in EVENTS:
                    pct = f['probabilites'][k]
                    band = min(4, int(pct//20))
                    buckets[k,band].append((pct,outcomes[k]))
        rows.append(dict(id=idx, date=f['date'], archive=saved, instrument=json.loads(key), decision=f['action'],
                         probabilites=f['probabilites'], annuel=annual, issues=outcomes, reference_calibration=reference))
    stats = [dict(evenement=k,tranche=f'{20*b}–{20*b+20} %',effectif=len(v),
                  prevision_pct=round(sum(p for p,_ in v)/len(v),2),frequence_pct=round(100*sum(ok for _,ok in v)/len(v),2))
             for (k,b),v in sorted(buckets.items())]
    return dict(au=asof, previsions=rows, calibration_observee=stats)


def report_html(data):
    def safe(v):
        return escape(str(v))
    def num(v):
        return ('%g' % v).replace('.', ',')
    def table(headers, rows):
        head = ''.join('<th scope="col">'+safe(h)+'</th>' for h in headers)
        body = ''.join('<tr>'+''.join('<td>'+safe(c)+'</td>' for c in row)+'</tr>' for row in rows)
        return '<div class="scroll"><table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></div>'
    fmt = []
    for row in data['previsions']:
        ticker, exchange, currency, metric = row['instrument']
        title = f'{ticker.upper()} · {exchange.upper()} · prévision du {row["date"]}'
        precision = 'Prévision de référence' if row['reference_calibration'] else 'Révision ou archive rétrospective'
        fmt.append('<section><h2>'+safe(title)+'</h2><p>'+safe(row['decision']+' · '+precision)+'</p><p>'+safe(metric+' · '+currency.upper())+'</p>')
        values = []
        for a in row['annuel']:
            obs = a['realise']
            delta = a['ecart_bpa']
            verdict = ('Au-dessus' if delta>0 else 'En dessous' if delta<0 else 'Conforme') if obs else 'En attente'
            values.append([a['cloture'],num(a['central']),num(obs['bpa']) if obs else '—',
                           verdict+' ('+num(delta)+')' if obs else verdict,obs['source']+' · '+obs['publication'] if obs else '—'])
        fmt.append(table(['Clôture','BPA prévu','BPA réalisé','Écart au central','Publication'],values)+'</section>')
    stats = [[x['evenement'],x['tranche'],x['effectif'],num(x['prevision_pct'])+' %',num(x['frequence_pct'])+' %'] for x in data['calibration_observee']]
    calibration = table(['Événement','Tranche','Effectif','Moyenne annoncée','Fréquence observée'],stats) if stats else '<p>Aucune cohorte prospective complète à cette date.</p>'
    css = 'body{font:16px/1.55 system-ui;color:#312c46;background:#f7f5ff;max-width:960px;margin:auto;padding:24px}h1,h2{line-height:1.2}h1{font:48px Georgia,serif}section{border:1px solid #ded8ee;background:white;border-radius:16px;padding:22px;margin:16px 0}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;text-align:left}td,th{padding:8px;border-bottom:1px solid #dfdbe9}th{color:#584478}td{vertical-align:top}'
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Journal des BPA</title><style>'+css+'</style></head><body>'
            '<h1>Le journal des BPA</h1><p>Lecture au '+safe(data['au'])+'. Chaque écart compare la première publication comparable à la prévision datée.</p>'
            +''.join(fmt)+'<section><h2>Que valent les probabilités annoncées ?</h2>'+calibration+
            '<p>Une observation par instrument et période de quatre exercices. Les périodes peuvent se chevaucher. Un faible effectif permet seulement de décrire les cas observés.</p></section></body></html>')


def main(args):
    p = argparse.ArgumentParser(description='Comparer le BPA annoncé au BPA réalisé.')
    p.add_argument('base',type=Path)
    p.add_argument('--realises',type=Path)
    p.add_argument('--html',type=Path,help='fiche de comparaison lisible dans un navigateur')
    p.add_argument('--au',default=dt.date.today().isoformat())
    ns=p.parse_args(args)
    try:
        if not ns.base.is_file():
            raise ValueError('Journal introuvable. Générer un dossier éligible ou fournir le journal existant.')
        day = date_iso(ns.au)
        if day > dt.date.today():
            raise ValueError('Date de lecture future.')
        with closing(open_db(ns.base)) as db:
            if ns.realises:
                ingest(db,json.loads(ns.realises.read_text(encoding='utf-8')),day)
            data = report(db,day.isoformat())
            if ns.html:
                if ns.html.suffix.lower() not in ('.html','.htm') or ns.html.resolve() in {ns.base.resolve(), ns.realises.resolve() if ns.realises else None}:
                    raise ValueError('Choisir un fichier .html distinct du journal et des données.')
                from nico_revue import ecrire_atomique
                ns.html.parent.mkdir(parents=True,exist_ok=True)
                ecrire_atomique(ns.html,report_html(data))
            print(json.dumps(data,indent=2,ensure_ascii=False))
    except (ValueError,OSError,sqlite3.Error) as exc:
        p.exit(2,f'Journal : {exc}\n')
