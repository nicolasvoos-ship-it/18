"""Diagnostic du prix par action. Les trois inconnues sont résolues séparément."""
from math import ceil, isfinite, log1p, isclose
from html import escape

def number(x):
    return type(x) in (float,int) and isfinite(x)

def value(cash, early, middle, terminal, rate):
    flow=cash
    total=0.
    for t in range(1,11):
        flow*=1+(early if t<=5 else middle)
        total+=flow/(1+rate)**t
    return total+flow*(1+terminal)/((rate-terminal)*(1+rate)**10)

def duration(cash, price, fast, terminal, rate):
    stable=cash*(1+terminal)/(rate-terminal)
    if price<=stable or isclose(price,stable,rel_tol=1e-12):
        return 0
    if fast<=terminal:
        return None
    increment=cash*(fast-terminal)/(rate-terminal)
    change=(fast-rate)/(1+rate)
    gap=(price-stable)/increment
    if abs(change)<1e-14:
        years=gap
    elif gap*change<=-1:
        return None
    else:
        years=log1p(gap*change)/log1p(change)
    return ceil(years-1e-10)

def reverse(spec,price,currency,valid=True):
    if not isinstance(spec,dict) or not valid or spec.get('devise')!=currency or not currency:
        return None
    vals=[spec.get(k) for k in ('cash_base','central_pct','phase2_pct','perpetuel_pct','actualisation_pct')]
    if not all(number(x) for x in [price,*vals]) or not spec.get('origine'):return None
    b,central,g2,gt,r=vals
    if b<=0 or price<=0 or not -95<central<=100 or not -95<g2<=100 or not -95<gt<r or not 0<r<=100:return None
    central,g2,gt,r=[x/100 for x in (central,g2,gt,r)]
    lo=-1.;hi=1.
    while value(b,hi,g2,gt,r)<price:
        hi=hi*2+1
    for _ in range(100):
        g=(lo+hi)/2
        if value(b,g,g2,gt,r)<price:lo=g
        else:hi=g
    cash5=b*(1+central)**5
    pv5=sum(b*((1+central)/(1+r))**t for t in range(1,6))
    exit_price=(price-pv5)*(1+r)**5
    fair=value(b,central,g2,gt,r)
    conversion=spec.get('fcf_sur_bpa')
    return {'croissance_pct':100*(lo+hi)/2,'multiple_cash':exit_price/cash5,
            'multiple_bpa':exit_price/cash5*conversion if number(conversion) and conversion>0 and exit_price>0 else None,
            'reference_cash':(fair-pv5)*(1+r)**5/cash5,'prix_sortie':exit_price,
            'duree':duration(b,price,central,gt,r),'stable':b*(1+gt)/(r-gt),'central':fair,
            'ecart_pct':100*(price/fair-1),'cours':price,'central_pct':100*central,'cash_base':b}

SCALE={'rouge_vif':('Rouge vif','Très défavorable'),'rouge_leger':('Rouge léger','Défavorable'),
       'orange':('Orange','Fragile'),'jaune':('Jaune','Partagé'),'vert':('Vert','Favorable'),
       'vert_fluo':('Vert fluo','Très favorable'),'inconnu':('Non noté','Preuve manquante')}

def grade_reverse(z):
    if not z:return ('inconnu','Hypothèses de cash ou de taux à documenter.')
    gap=z['ecart_pct']
    level=('rouge_vif' if gap>=30 else 'rouge_leger' if gap>=15 else 'orange' if gap>5 else
           'jaune' if gap>=-5 else 'vert' if gap>-25 else 'vert_fluo')
    return (level,'Le cours dépasse la valeur centrale du reverse.' if gap>5 else
                  'Le cours laisse une décote sur la valeur centrale du reverse.' if gap<-5 else
                  'Le cours est proche de la valeur centrale du reverse.')

def fmt(x,n=1):
    return f'{x:.{n}f}'.replace('.',',')
def html_reverse(z,spec,dev):
    if not z:return '<p>Lecture indéterminée. Il faut un cours et un cash par action positifs dans la même devise, des hypothèses sourcées et un taux d’actualisation supérieur à la croissance perpétuelle.</p>'
    dev=escape(dev);g=z['croissance_pct'];base=z['central_pct']
    a=f'<b>{fmt(g)} %/an</b> pendant cinq ans, puis {fmt(spec["phase2_pct"])} % les années 6 à 10 et {fmt(spec["perpetuel_pct"])} % à perpétuité.'
    comp=f'Face aux {fmt(base)} %/an du central, le cours exige {fmt(abs(g-base))} points de croissance annuelle '+('supplémentaires.' if g>base else 'de moins.')
    mult=f'<b>{fmt(z["multiple_cash"])}× le FCF</b>' if z['multiple_cash']>0 else '<b>Aucune revente positive nécessaire</b>'
    if z['multiple_bpa'] is not None:mult+=f', soit un PER de {fmt(z["multiple_bpa"])}× avec la conversion FCF/BPA supposée de {fmt(100*spec["fcf_sur_bpa"],0)} %.'
    mult_read=f'À fin d’année 5, les flux des années 6 et suivantes justifient {fmt(z["reference_cash"])}× le cash annuel. '+('Le marché demande une revente plus chère.' if z['multiple_cash']>z['reference_cash'] else 'Les flux futurs centraux couvrent la valeur de revente demandée.')
    years=z['duree']
    dur='<b>Aucune année nécessaire.</b>' if years==0 else '<b>Aucune durée finie ne suffit.</b>' if years is None else f'<b>{years} années entières</b> au rythme de {fmt(base)} %, puis {fmt(spec["perpetuel_pct"])} % à perpétuité.'
    dur_read=f'En passant immédiatement à {fmt(spec["perpetuel_pct"])} %, la valeur ressort à {fmt(z["stable"],2)} {dev}. '+('Le cash stable suffit déjà à justifier le cours.' if years==0 else 'Le cours implique une période de croissance supérieure.' if years else 'Il faudrait relever le rythme de croissance ou abaisser le rendement demandé.')
    rows=[('Croissance implicite · années 1 à 5',a,comp),('Multiple de sortie implicite · année 5',mult,mult_read),('Durée de croissance nécessaire',dur,dur_read)]
    table='<div class="tablewrap"><table class="reverse-table"><thead><tr><th>Aveu</th><th>Résultat</th><th>Lecture</th></tr></thead><tbody>'+''.join(f'<tr><th scope="row">{k}</th><td>{v}</td><td>{p}</td></tr>' for k,v,p in rows)+'</tbody></table></div>'
    level,reason=grade_reverse(z)
    concl=f'<aside class="reverse-end"><h3>Conclusion du reverse</h3><p><b>{SCALE[level][1]}.</b> {reason} Le scénario central vaut {fmt(z["central"],2)} {dev} par action face à {fmt(z["cours"],2)} {dev}. '
    concl+=('Acheter à ce cours revient à parier sur une reprise du cash plus rapide ou plus longue que celle du scénario central.' if z['ecart_pct']>5 else 'Le scénario central laisse une marge à confronter au risque de baisse et à la solidité de la thèse.' if z['ecart_pct']<-5 else 'Le scénario central est déjà largement reflété dans le cours. La marge d’erreur est étroite.')
    return table+concl+'</p></aside><p class="foot">Trois questions indépendantes. Flux par action de départ '+fmt(z['cash_base'],2)+' '+dev+', actualisation nominale en devise de cotation à '+fmt(spec['actualisation_pct'])+' %, flux en fin d’année. La durée teste une croissance centrale suivie directement de la perpétuité. Ce DCF précède la fiscalité personnelle. Le plafond NICO utilise séparément ton taux net exigé.</p><p class="foot">'+escape(spec['origine'])+'</p>'

def thesis_html(d):
    s=d.get('carnet',{}).get('these',{})
    if not isinstance(s,dict):s={}
    kpis=s.get('kpi');current=d.get('acte0',{}).get('these') or {}
    intro=s.get('pari') or current.get('texte') or 'Pari économique à documenter.'
    html='<p class="thesis-intro">'+escape(intro)+'</p>'
    if isinstance(kpis,list) and len(kpis)==2 and all(isinstance(x,dict) and all(isinstance(x.get(k),str) and x[k].strip() for k in ('nom','base','confirmation','rupture')) for x in kpis):
        html+='<div class="quotes">'+''.join('<article class="box"><div class="ey">KPI '+str(i+1)+'</div><h3>'+escape(x['nom'])+'</h3><p>'+escape(x['base'])+'</p><p><b>Confirme.</b> '+escape(x['confirmation'])+'</p><p><b>Invalide.</b> '+escape(x['rupture'])+'</p></article>' for i,x in enumerate(kpis))+'</div>'
    else:html+='<p>Les deux KPI et leurs seuils restent à documenter avant une entrée.</p>'
    invalid=s.get('sortie') or d.get('lecture',{}).get('invalidation') or 'Règle de sortie à documenter avant de prendre position.'
    html+='<aside class="exit-rule"><h3>Ce qui me fera couper</h3><p>'+escape(invalid)+'</p></aside>'
    if s.get('date_revue'):html+='<p class="foot">'+escape(s['date_revue'])+'</p>'
    return html
