"""Lectures du Carnet : probabilités conditionnelles et cash récupéré. Aucun ordre."""
from math import floor, isfinite, isclose
from collections.abc import Mapping
from reverse_these import reverse
from offre import reverse_bpa

NAMES = ('baissier', 'central', 'haussier')

def numeric(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x)

def events(scenarios, base):
    if not isinstance(scenarios, Mapping) or not numeric(base) or base <= 0:
        return None
    paths = []
    for key in NAMES:
        s = scenarios.get(key)
        if not isinstance(s, Mapping):
            return None
        w, values = s.get('poids'), s.get('bpa')
        if not numeric(w) or not 0 <= w <= 1 or not isinstance(values, (list,tuple)) or len(values) != 4 or not all(numeric(v) for v in values):
            return None
        paths.append((w, values))
    if not isclose(sum(w for w,_ in paths), 1, abs_tol=1e-6, rel_tol=0):
        return None
    target = paths[1][1][-1]
    tests = {'continue':lambda v: all(b > a for a,b in zip([base]+list(v[:-1]),v)),
             'durable':lambda v:min(v[-2:])>=base,
             'cible':lambda v:v[-1]>=target}
    return {k:{'pct':round(100*sum(w for w,v in paths if test(v)),5),
               'scenarios':[name for name,(_,v) in zip(NAMES,paths) if test(v)]}
            for k,test in tests.items()}

def prepare(d,r,engine):
    g=engine.G
    if (r.get('exclusion') or r.get('assurance_or') or g(r,'actifs.actif') or g(r,'pari.actif')
            or g(r,'pf.tactique_ligne') or r.get('socle_dividende')):
        return {'special':True}
    result={'special':False,'events':None,'risque':[],'protecteur':None,'alertes':screen(d,r,engine)}
    base=engine.vv(g(d,'valo.base_normalisee'))
    scenarios=g(d,'valo.scenarios')
    metric=engine._sans_accent(str(g(d,'valo.metrique') or '')).lower()
    if g(d,'carnet.bpa_comparable') is True and eps_metric_for_stress(metric):
        result['events']=events(scenarios,base)
    if not r.get('calc') or r.get('unites_suspectes') or not r.get('valorisation_valide') or not r.get('ctx') or not isinstance(scenarios,Mapping):
        return result
    if not all(isinstance(scenarios.get(k),dict) for k in NAMES):
        return result
    cours=engine.vv(g(d,'meta.cours'))
    if not numeric(cours) or cours<=0:
        return result
    result['reverse_bpa']=reverse_bpa(d,r,engine)
    result['reverse']=reverse(g(d,'carnet.reverse'),cours,g(d,'meta.devise'))
    prices=[('Au cours',cours),('Au plafond NICO',r.get('PA'))]
    p60=r.get('P60')
    if g(r,'baissier.lab')=='CRÉDIBLE' and numeric(p60) and p60>0:
        limit=engine.prix_plancher(scenarios['baissier'],r['ctx'],p60,90)
        if numeric(limit) and limit>0:
            # Diagnostic price only when the 90% mark really is bracketed.
            if abs(engine.cap_preserve(limit,scenarios['baissier'],r['ctx'])-90)<.001:
                result['protecteur']=limit
                prices.append(('Avec un baissier à −10 %',limit))
    for name,p in prices:
        if not numeric(p) or p<=0:continue
        if name!='Au cours':
            p=floor(p*100)/100
        if p<=0:continue
        gains=[engine.cap_preserve(p,scenarios[k],r['ctx'])-100 for k in NAMES]
        if all(numeric(x) for x in gains):
            result['risque'].append({'nom':name,'prix':p,'gains':gains})
    stress=g(d,'carnet.stress_bpa')
    if isinstance(stress,Mapping) and eps_metric_for_stress(metric) and isinstance(stress.get('motif'),str) and stress['motif'].strip():
        multiple=stress.get('multiple')
        dividends=stress.get('dps')
        bear=scenarios['baissier']
        if (numeric(multiple) and numeric(bear.get('multiple')) and 0<multiple<=bear['multiple']
                and isinstance(dividends,list) and len(dividends)==4 and all(numeric(v) and v>=0 for v in dividends)
                and isinstance(bear.get('dps'),list) and len(bear['dps'])==4
                and all(numeric(v) and a<=v for a,v in zip(dividends,bear['dps']))):
            shocked=dict(bear,multiple=multiple,dps=dividends)
            result['stress']={'motif':stress['motif'],'points':[
                {'prix':row['prix'],'net_pct':engine.cap_preserve(row['prix'],shocked,r['ctx'])-100}
                for row in result['risque']]}
    return result

def eps_metric_for_stress(metric):
    return any(word in metric for word in ('bpa','eps','benefice')) and not any(word in metric for word in ('fcf','cash'))

def history_from_table(d):
    """Disposer des années closes explicites ; ne jamais joindre une prévision à l’historique."""
    import re
    table=(d.get('croissance') or {}).get('tableau') or {}
    if not isinstance(table,Mapping):return None
    years=table.get('annees');rows=table.get('lignes');split=table.get('n_estime')
    if not isinstance(years,list) or not isinstance(rows,list):return None
    if type(split) is int and 0<=split<=len(years):
        take=len(years)-split
    else:
        take=next((i for i,x in enumerate(years) if re.search(r'\d\s*e\s*$',str(x),re.I)),len(years))
    annual=[]
    for x in years[:take]:
        m=re.fullmatch(r'(?:FY\s*)?(\d{2}|\d{4})',str(x).strip(),re.I)
        if not m:return None
        a=int(m[1]);annual.append(a if len(m[1])==4 else (2000+a if a<70 else 1900+a))
    if len(annual)<2 or annual!=sorted(set(annual)):return None
    vals={str(pair[0]).strip().casefold():pair[1] for pair in rows if isinstance(pair,(tuple,list)) and len(pair)==2}
    eps=next((vals[k] for k in ('bpa','eps') if k in vals),None)
    fcf=next((vals[k] for k in ('fcf/action','fcf par action','fcf/share') if k in vals),None)
    if not all(isinstance(s,list) and len(s)>=take and all(numeric(x) for x in s[:take]) for s in (eps,fcf)):return None
    return {'years':annual[-10:], 'eps':eps[:take][-10:], 'fcf':fcf[:take][-10:], 'bars':[]}

def screen(d,r,engine):
    """Indicateurs de relecture seulement ; les seuils sont des choix explicites du pilote."""
    alerts=[]
    def emit(tone,title,why,next_step):alerts.append([tone,title,why,next_step])
    def n(x):return f'{x:.1f}'.replace('.',',')
    metric=engine._sans_accent(str(engine.G(d,'valo.metrique') or '')).lower()
    eps_metric=any(w in metric for w in ('bpa','eps','benefice'))
    base=engine.vv(engine.G(d,'valo.base_normalisee'));pub=engine.vv(engine.G(d,'valo.base_publiee'))
    if eps_metric and all(numeric(v) and v>0 for v in (base,pub)) and base<pub*.85:
        emit('Défavorable','Bénéfice normalisé inférieur au publié',
             'Le retraitement réduit le BPA de '+n(100*(1-base/pub))+' %. Seuil de relecture proposé : 15 %.',
             'Vérifier les éléments exceptionnels et recalculer le PER sur une base reproductible.')
    hist=history_from_table(d)
    if hist and len(hist['eps'])>=3:
        eps3,fcf3=hist['eps'][-3:],hist['fcf'][-3:]
        if all(v>0 for v in eps3) and sum(fcf3)/sum(eps3)<.8:
            emit('À surveiller','Conversion en cash faible sur trois exercices',
                 'FCF cumulé par action / BPA cumulé : '+n(100*sum(fcf3)/sum(eps3))+' %. Seuil de relecture proposé : 80 %.',
                 'Départager investissement de croissance, besoin en fonds de roulement et dégradation durable. Vérifier la définition sectorielle du FCF.')
    dur=r.get('longevite') or {};h=dur.get('H');t=dur.get('tm')
    if numeric(h) and numeric(t) and t-h>=2:
        emit('À surveiller','Le cours mise sur une croissance plus longue que les preuves',
             f'Visibilité étayée : {n(h)} ans. Durée exigée par le cours : {n(t)} ans. Seuil de relecture proposé : deux ans d’écart.',
             'Vérifier la durée des commandes, le pouvoir de prix ou la rentabilité du capital réinvesti.')
    return alerts
