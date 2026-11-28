"""Rendu autonome des deux carnets. Les champs éditoriaux absents sont signalés."""
from pathlib import Path
from html import escape
from math import floor, ceil
from urllib.parse import urlsplit
import json
from offre import panel, cash_check
from reverse_these import SCALE, grade_reverse, thesis_html
from conviction import numeric, NAMES, history_from_table
from graphiques import linechart, bars

def e(x):return escape(str(x)) if x is not None else 'non renseigné'
def fmt(x,n=1):return f'{x:.{n}f}'.replace('.',',') if numeric(x) else 'n.d.'
def lowerprice(x):return fmt(floor(x*100)/100,2) if numeric(x) else 'n.d.'
def box(title,body):return '<article class="box"><h3>'+e(title)+'</h3>'+body+'</article>'
def para(s):
    if isinstance(s,(tuple,list)):
        s=' · '.join(str(x) for x in s if x is not None)
    return '<p>'+e(s)+'</p>'
def tag(label):
    k={'Favorable':'ok','Plutôt favorable':'ok','Défavorable':'bad','À surveiller':'warn','Mitigé':'warn','Insuffisant':'bad'}.get(label,'unk')
    return '<span class="tag '+k+'">'+e(label)+'</span>'
def chapter(key,title,body,rating):
    level,why=rating
    color,meaning=SCALE[level]
    marker=f'<div class="section-rating"><i class="stick {level}" aria-hidden="true"></i><b>{e(color)} · {e(meaning)}</b></div>'
    return f'<section class="chapter"><header><div class="ey">{e(key)}</div><h2>{e(title)}</h2>{marker}<p class="rating-why">{e(why)}</p></header><div class="body">{body}</div></section>'

def matrix(ret,tx,c):
    if not all(numeric(v) for v in (ret,tx,c)):
        return box('Rendement × confiance',para('Inconnu. Une donnée manque pour juger le couple.'))
    low=floor(min(0,ret-2,tx-3)/5)*5; high=ceil(max(ret+4,tx+6)/5)*5
    y=lambda v:142-120*(v-low)/(high-low)
    x=lambda v:45+295*v/100
    c=min(100,max(0,c));xx=x(c);yy=y(ret);yt=y(tx)
    return f'''<figure class="matrix"><h3>Rendement × confiance · est-ce une perle ?</h3><svg viewBox="0 0 372 176" role="img" aria-label="Rendement {fmt(ret)} pour cent et confiance {fmt(c,0)} sur 100"><rect x="45" y="22" width="295" height="120" fill="#f6f3fd"/><rect x="{x(80)}" y="22" width="59" height="{yt-22}" fill="#dff2e7"/><text x="324" y="37" text-anchor="end" font-size="10" fill="#285642">Perle</text><path d="M45 {yt}H340 M{x(80)} 22V142" stroke="#8c82a9" stroke-dasharray="3 3"/><text x="40" y="{yt+4}" text-anchor="end" font-size="12">{fmt(tx,0)} %</text><text x="45" y="13" font-size="11">Rendement net annuel ↑</text><text x="45" y="161" font-size="11">0</text><text x="202" y="161" font-size="11">Confiance →</text><text x="340" y="161" text-anchor="end" font-size="11">100</text><circle cx="{xx}" cy="{yy}" r="6" fill="#68489c" stroke="white" stroke-width="2"/><text x="{xx+(-8 if c>60 else 8)}" y="{yy-5}" text-anchor="{'end' if c>60 else 'start'}" font-size="12" fill="#503278">{fmt(ret)} % · {fmt(c,0)}/100</text></svg><figcaption>Zone « perle » dès le taux exigé et 80/100 de confiance, selon la lecture NICO. La confiance est un indice de preuves au prix d’achat, distinct d’une fréquence de réussite.</figcaption></figure>'''

def render_history(h):
    if not isinstance(h,dict):return para('Historique non documenté. Impossible de juger la conversion du bénéfice en cash.')
    yrs=h.get('years');ep=h.get('eps');fc=h.get('fcf')
    if not isinstance(yrs,list) or not 2<=len(yrs)<=10 or not all(isinstance(a,int) for a in yrs) or yrs!=sorted(set(yrs)):return para('Exercices historiques à vérifier.')
    if not all(isinstance(s,list) and len(s)==len(yrs) and all(numeric(x) for x in s) for s in (ep,fc)):return para('BPA et FCF par action non comparables dans les séries disponibles.')
    lower=min(0,floor(min(ep+fc)));upper=max(1,ceil(max(ep+fc)))
    ticks=sorted(set([lower,0,round((lower+upper)/2,1),upper]))
    direction='Défavorable. Le cash par action a reculé' if fc[-1]<fc[0] else 'Favorable. Le cash par action a progressé' if fc[-1]>fc[0] else 'Neutre. Le cash par action est stable'
    note=direction+' sur la période.'
    if lower<0:
        note+=' Sous zéro, l’entreprise enregistre une perte ou consomme du cash.'
    hist=linechart('Ce qui revient à une action','Devise de cotation · exercices clos',list(map(str,yrs)),[('BPA dilué',ep),('FCF/action',fc)],upper,ticks,note,lead=True,minimum=lower)
    minors=[]
    for row in h.get('bars') or []:
        if not isinstance(row,list) or len(row)!=4:continue
        title,unit,vs,comment=row
        if not isinstance(vs,list) or len(vs)!=len(yrs) or not all(numeric(v) for v in vs):continue
        if min(vs)<0: minors.append(box(title,para(' · '.join(f'{y} / {fmt(v)} {unit}' for y,v in zip(yrs,vs)))+para(comment)));continue
        minors.append(bars(e(title),e(unit),list(zip(yrs,vs)),max(max(vs)*1.10,1),0 if max(vs)>100 else 1,e(comment)))
    return hist+'<div class="metrics">'+''.join(minors)+'</div>'

def render_events(diag,d,settings):
    result=diag['events']
    if not result:return para('Inconnu. Pour chiffrer ces chances, il faut trois trajectoires complètes et pondérées, un BPA normalisé positif et une définition comparable sur quatre exercices.')
    base=d['valo']['base_normalisee'];base=base[0] if isinstance(base,list) else base
    target=d['valo']['scenarios']['central']['bpa'][-1]
    items=[('continue','Croissance sans interruption','Le BPA augmente chaque année pendant quatre exercices, dès le premier, par rapport à la base normalisée.'),('durable','Bénéfice durable',f'Le BPA atteint au moins {fmt(base,2)} pendant chacun des deux derniers exercices.'),('cible','Cible centrale atteinte',f'Le BPA atteint au moins {fmt(target,2)} au quatrième exercice. Le chemin peut comporter un creux.')]
    cards=[]
    for k,title,definition in items:
        x=result[k];pct=x['pct'];tone='fragile' if pct<40 else 'partagé' if pct<65 else 'plausible dans le modèle'
        which=', '.join(x['scenarios']) or 'aucun'
        cards.append(f'<article class="prob"><div class="pnum large">{fmt(pct,0)} %</div><div><h3>{title}</h3><p>{definition}</p><div class="track"><i style="width:{pct}%"></i></div></div><small><b>{tone.capitalize()}.</b> Scénarios satisfaisants : {e(which)}.</small></article>')
    weights=' / '.join(fmt(100*d['valo']['scenarios'][k]['poids'],0) for k in NAMES)
    dates=d.get('valo',{}).get('premier_exercice','non renseigné')
    return '<div class="probs">'+''.join(cards)+'</div><p class="foot">Premier exercice clos le '+e(dates)+'. Poids baissier / central / haussier : '+weights+' %. Chaque pourcentage additionne les poids des scénarios qui réussissent le test. Ce sont des estimations conditionnelles aux hypothèses de l’analyste. Un résultat de 0 % signifie qu’aucun des trois chemins ne réussit le test.</p>'+ (para(settings['sensibilite']) if settings.get('sensibilite') else '')

def cash_table(diag,dev,flag):
    rows=[]
    for x in diag['risque']:
        cols=''.join(f'<td data-lab="{label}" class="{("minus" if v<0 else "plus")}">{("+" if v>0 else "")}{fmt(v)} %</td>' for v,label in zip(x['gains'],['Baissier','Central','Haussier']))
        rows.append(f'<tr><td>{e(x["nom"])}</td><td data-lab="Prix">{fmt(x["prix"],2)} {dev}</td>{cols}</tr>')
    if not rows:return para('Protection non mesurable avec les flux et contrôles disponibles.')
    return '<div class="tablewrap"><table class="cash-table"><thead><tr><th>Hypothèse d’entrée</th><th>Prix</th><th>Baissier</th><th>Central</th><th>Haussier</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div><p class="foot">Gain ou perte cumulés sur quatre ans. Même calcul pour les trois scénarios : flux nets reçus, revente comprise, rapportés à la mise, sans réinvestir les dividendes. Le seuil de −10 % exprime ici une préférence de protection. Un choc plus grave peut produire une perte supérieure. Baissier du moteur : '+e(flag)+'.</p>'

def strength(y):
    return y if isinstance(y,str) and y else 'Non documenté.'
def readable(x):
    return str(x or '').replace('_',' ').capitalize()
def alertes_uniques(settings, diagnostic):
    """Une preuve manuelle peut préciser un indicateur automatique identifié."""
    manual = settings.get('flags') or []
    auto = diagnostic.get('alertes') or []
    aliases = settings.get('equivalences_alertes') or {}
    aliases = aliases if isinstance(aliases,dict) else {}
    seen, rows = set(), []
    for row in list(manual) + list(auto):
        if not isinstance(row,list) or len(row)!=4 or not all(isinstance(x,str) for x in row):
            continue
        key = str(aliases.get(row[1], row[1])).casefold().strip()
        if key not in seen:
            seen.add(key)
            rows.append(row)
    return rows


def downside(diag, currency):
    rows = diag.get('risque') or []
    if not rows:
        return para('Perte à quatre ans inconnue. Les flux nécessaires au calcul manquent.')
    row = rows[0]
    low, central, high = row['gains']
    outcomes = [('Baissier',low),('Central',central),('Haussier',high)]
    body = '<div class="scenarios-courts">'+''.join(
        f'<div><small>{label}</small><strong class="{("minus" if value<0 else "plus")}">{fmt(value)} %</strong></div>'
        for label,value in outcomes)+'</div>'
    text = f'Au cours de {fmt(row["prix"],2)} {currency}, pour 100 investis, le baissier rend {fmt(100+low,1)}, revente et distributions nettes comprises après quatre ans.'
    points = (diag.get('stress') or {}).get('points') or []
    if points:
        text += f' Si le multiple et le dividende cèdent davantage, il reste {fmt(100+points[0]["net_pct"],1)} sur 100 dans le stress.'
    return body+para(text)+para('Une perte plus lourde reste possible.')


def watchlist(d,r):
    labels={'CONSERVER':'✅ Conserver en watchlist','SOUS SURVEILLANCE':'🟡 Sous surveillance',
            'SPÉCULATIVE':'⚠️ Spéculative','RETIRER':'❌ Retirer de la watchlist'}
    codes={'WL':'CONSERVER','SURV':'SOUS SURVEILLANCE','SPEC':'SPÉCULATIVE','OUT':'RETIRER'}
    v=d.get('verdict') or {}
    raw=str(v.get('suivi') or '').upper()
    decision=next((label for k,label in labels.items() if k in raw or label.split()[0].rstrip('️') in raw),None)
    if not decision:
        decision=labels.get(codes.get(v.get('statut')),'Décision de suivi à documenter')
    if r.get('detenue'):
        return ''
    date=v.get('suivi_date')
    return '<div class="suivi-wl"><b>Watchlist · '+e(decision)+'</b>'+ (para(v['suivi_condition']) if v.get('suivi_condition') else '') + ('<small>Réexamen le '+e(date)+'</small>' if date else '')+'</div>'


def points_cles(lecture):
    cols=[]
    for key,title in [('forces','Points forts'),('faiblesses','Points faibles')]:
        values=lecture.get(key)
        items=[x.strip() for x in values if isinstance(x,str) and x.strip()] if isinstance(values,list) else []
        rows=''.join('<li>'+e(x)+'</li>' for x in dict.fromkeys(items))
        cols.append('<div><h3>'+title+'</h3>'+('<ul>'+rows+'</ul>' if rows else para('À documenter.'))+'</div>')
    return '<div class="points-cles">'+''.join(cols)+'</div>'


def momentum_resultats(r):
    points=(r.get('pastilles') or {}).get('liste') or []
    cards=[]
    for label,_,v in points:
        tone='neutral'
        val='Non renseigné'
        if numeric(v):
            tone='plus' if v>0 else 'minus' if v<0 else 'neutral'
            val=('+' if v>0 else '')+fmt(v)+' %'
        cards.append('<div><span class="'+tone+'"><i aria-hidden="true">●</i> '+e(val)+'</span><small>'+e(label)+'</small></div>')
    if not cards:
        return ''
    return '<div class="mome"><h3>Momentum des résultats</h3><div class="mome-points">'+''.join(cards)+'</div></div>'


def rendre(d,r,style):
    diag=r['conviction_pilote'];s=d.get('carnet') if isinstance(d.get('carnet'),dict) else {}
    meta=d.get('meta',{});act0=d.get('acte0',{});lec=d.get('lecture',{});q=d.get('qualite',{})
    alt=style=='contre-examen';dev=e(meta.get('devise'));name=e(meta.get('nom_court') or meta.get('societe'))
    a=r.get('action') or {};ret=r.get('retenu');tx=r.get('tx');confidence=(r.get('confiance') or {}).get('pct')
    mode='Le contre-examen' if alt else 'Le carnet de conviction'
    lin=(lec.get('lynch') or {});cy=(lec.get('cycle_vie') or {})
    ly={'TURNAROUND':'Redressement','STALWART':'Croissance établie','FAST_GROWER':'Forte croissance','SLOW_GROWER':'Croissance lente','CYCLIQUE':'Cyclique','ASSET_PLAY':'Actifs décotés'}.get(lin.get('categorie'),readable(lin.get('categorie')) or 'non renseigné')
    head=f'<header class="top"><span class="brand">Nico / {mode}</span><small>{e(meta.get("date_eval"))} · {e(meta.get("ticker"))} · {dev}</small></header>'
    hero=f'<section class="hero"><div><div class="ey">{e(meta.get("secteur"))}</div><h1>{name}</h1><p>{e(act0.get("activite"))}</p><p class="profile"><b>Lynch · {e(ly)}</b> &nbsp; / &nbsp; Stade · {e(readable(cy.get("stade")) or "inconnu")}</p></div><aside class="question"><div class="ey">{("L’objection à examiner" if alt else "La question de conviction")}</div><p>{e(s.get("objection" if alt else "question") or lec.get("titre") or "Quel fait validerait la thèse ?")}</p><a href="#reverse-bpa">Voir le reverse EPS et l’offre ↓</a></aside></section>'
    business=para(act0.get('modele_economique'))+'<p class="note">'+e(s.get('lecture_activite') or lin.get('suivi') or 'Interprétation du modèle économique à documenter.')+'</p>'
    hist=render_history(s.get('hist') or history_from_table(d))
    risklist=[]
    for f in alertes_uniques(s,diag):
        if isinstance(f,list) and len(f)==4:
            risklist.append('<li>'+tag(f[0])+' <b>'+e(f[1])+'.</b> '+e(f[2])+' '+e(f[3])+'</li>')
    risks=('<ul class="risk-mini">'+''.join(risklist)+'</ul>') if risklist else para('Alertes à documenter. Une donnée manquante laisse la qualité du bénéfice incertaine.')
    gr=para(s.get('cause') or d.get('croissance',{}).get('moteurs'))+render_events(diag,d,s)
    if lec.get('catalyseur'):
        gr+=box('Catalyseur à surveiller',para(lec['catalyseur']))

    mm=r.get('mister_market') or {}
    ranks=[(12,r.get('P12')),(15,r.get('P15')),(18,r.get('P18'))]
    ladder='<div class="pricebar">'+''.join(f'<div class="{("on" if tx==t else "")}">{t} %/an<b>{lowerprice(v)} {dev}</b></div>' for t,v in ranks)+'</div>'
    price=box('Rendement au prix proposé',f'<div class="spread"><div><b>{fmt(ret)} %</b>estimés / an</div><div><b>{fmt(tx,0)} %</b>exigés / an</div></div>'+ladder+para('Plafond de la ligne au taux propre à son risque : '+lowerprice(r.get('PA'))+' '+str(meta.get('devise') or '')+'. '+('Défavorable. Le rendement estimé reste sous ton exigence.' if numeric(ret) and numeric(tx) and ret<tx else 'Vérifier aussi la qualité, la protection et les conditions d’entrée.')))
    asym=cash_table(diag,dev,(r.get('baissier') or {}).get('lab'))
    stress=diag.get('stress') or {}
    if stress.get('points'):
        points=' · '.join(f'{fmt(v["net_pct"])} % à {fmt(v["prix"],2)} {meta.get("devise")}' for v in stress['points'])
        asym+=box('Si le scénario baissier est encore trop optimiste',tag('Défavorable')+para(stress['motif'])+para('Pertes cumulées : '+points+'. Stress séparé, sans probabilité attribuée.'))
    price+=cash_check(diag.get('reverse'),s.get('reverse'),meta.get('devise'))
    initi=r.get('init') or {}
    quali=box('Avantage concurrentiel · le moat',para(s.get('moat') or q.get('moat'))+para(s.get('preuve_moat') or q.get('pouvoir_prix')))+ '<div class="grid">'+box('Les dirigeants engagent-ils leur argent ?',para(s.get('initié') or initi.get('lab') or 'Achat de marché non documenté.')+para(s.get('lecture_init') or initi.get('effet') or 'Portée du signal à vérifier.'))+box('L’IA change-t-elle le pouvoir de prix ?',para(s.get('ia') or (r.get('ia_bpa') or {}).get('menaces') or 'Risque à documenter.'))+'</div>'
    if s.get('bilan') and not (s.get('hist') or {}).get('bars'):quali+=para(s['bilan'])
    b=r.get('voie_b') or {};part=r.get('partition') or {};rot=r.get('arbitrage_place') or {}
    place=para((part.get('nom') or 'Bloc à classer')+' · '+(part.get('justif') or 'Rôle à documenter.'))
    if part.get('registre'):
        place+=para(rot.get('consigne') or ('Bloc plein. Comparer les lignes avant une nouvelle allocation.' if part.get('plein') else 'Appliquer le plan de financement du registre.'))
    else:place+=para('Disponibilité des places inconnue. Le registre daté du portefeuille est nécessaire pour désigner une ligne à remplacer.')
    dec='<div class="decision"><div class="ey">Décision du moteur</div><strong id="nico-action" class="title">'+e(a.get('act'))+'</strong>'+para(a.get('pourquoi'))+(para(a['ordre']) if a.get('ordre') and a['ordre']!=a.get('pourquoi') else '')+'</div><div class="plotrow">'+matrix(ret,tx,confidence)+box('Lecture du cadran',para(s.get('cadran') or 'Croiser la position du point avec les conditions d’entrée du moteur.')+para('Voie B : '+str(b.get('statut') or 'non évaluée')+'. '+str(b.get('txt') or 'Vérifier le catalyseur et la décote.')))+'</div>'+box('Place et arbitrage',place)
    dec+=watchlist(d,r)
    quali+=points_cles(lec)
    gr=momentum_resultats(r)+gr
    capital=r.get('cap_cours')
    if numeric(capital) and diag.get('risque'):
        asym='<p class="capital-100"><b>'+fmt(capital,0)+' / 100</b> de capital récupéré dans le scénario baissier au cours étudié, après quatre ans.</p>'+asym
    log=r.get('journal_previsions') or {}
    journal=para('Prévision BPA archivée · n° '+str(log['id'])+'. À chaque clôture, comparer le BPA publié au central daté.') if 'id' in log else para(log.get('motif') or 'Prévision de BPA comparable à documenter.')
    sections=[
        ('Activité','Comment l’entreprise gagne son argent',business),
        ('Le reverse','Reverse EPS · ce que le prix avoue',panel(diag.get('reverse_bpa'),mm,meta.get('devise'))),
        ('La thèse','Ce que je joue en achetant',thesis_html(d)),
        ('Qualité','Le bénéfice résiste-t-il à la lecture des comptes ?' if alt else 'Ce que raconte une action',hist+risks),
        ('Croissance','Trois prévisions à mettre à l’épreuve',gr),
        ('Prix et protection','Que reste-t-il si je me trompe ?' if alt else 'Le prix de la marge de sécurité',asym+price if alt else price+asym),

        ('Qualitatif','Ce qui peut défendre les marges',quali),
        ('Recommandation','Ma décision et son prochain test',dec+journal)]
    if alt:
        hero=f'<section class="hero short-hero"><div><div class="ey">Avant de passer un ordre</div><h1>{name}</h1><p>{e(s.get("objection") or lec.get("titre") or "Examiner les conditions d’entrée et de sortie.")}</p></div><aside class="question"><div class="ey">Décision du moteur</div><strong id="nico-action">{e(a.get("act"))}</strong></aside></section>'
        sections=[
            ('Le reverse','Que suppose le prix ?',panel(diag.get('reverse_bpa'),mm,meta.get('devise'))),
            ('Prix et protection','Combien puis-je perdre ?',downside(diag,meta.get('devise') or '')),
            ('La thèse','Qu’est-ce qui me fera couper ?',thesis_html(d))]
    ratings=s.get('notes_chapitres') if s.get('notes_date')==meta.get('date_eval') else {}
    ratings=ratings if isinstance(ratings,dict) else {}
    ch=[]
    for key,title,body in sections:
        if key=='Le reverse':
            z=diag.get('reverse_bpa') or {}
            required,central=z.get('eps_requis'),z.get('eps_central')
            if numeric(required) and numeric(central) and central>0:
                gap=(required/central-1)*100
                level=grade_reverse({'ecart_pct':gap})[0]
                rating=(level,'Bénéfice nécessaire au rendement visé, comparé au scénario central.')
            else:
                rating=('inconnu','BPA requis à documenter.')
        else:
            rating=ratings.get(key)
        if not isinstance(rating,(tuple,list)) or len(rating)!=2 or not isinstance(rating[0],str) or rating[0] not in SCALE or not isinstance(rating[1],str) or not rating[1].strip():
            rating=('inconnu','Appréciation datée à documenter pour ce chapitre.')
        ch.append(chapter(key,title,body,rating))
    links=''.join(f'<a href="{e(url)}">{e(label)}</a>' for label,url in s.get('liens',[]) if isinstance(url,str) and urlsplit(url).scheme in ('http','https'))
    foot='<footer><b>Ligne TRI à copier</b><pre id="nico-tri">'+e(r.get('nico'))+'</pre><p>'+e(s.get('source_note') or 'Les hypothèses et leurs dates figurent dans le dossier source.')+'</p><p>'+links+'</p></footer>'
    data=json.dumps(d.get('_source',d),ensure_ascii=False,default=str).replace('<','\\u003c')
    css=Path(__file__).with_name('carnet.css').read_text(encoding='utf-8')
    return '<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+name+' · '+mode+'</title><style>'+css+'</style></head><body class="'+('alt' if alt else 'carnet')+'"><main>'+head+hero+''.join(ch)+foot+'</main><script type="application/json" id="nico-source">'+data+'</script></body></html>'
