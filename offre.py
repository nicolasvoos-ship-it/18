"""Affichage du prix payé et du bénéfice nécessaire pour le rendement choisi."""
from html import escape
from math import isclose, isfinite

def real(v):
    return type(v) in (float,int) and isfinite(v)

def num(v,d=1):
    return f'{v:.{d}f}'.replace('.',',') if real(v) else 'n.d.'

def reverse_bpa(d,r,engine):
    central=engine.G(d,'valo.scenarios.central')
    base=engine.vv(engine.G(d,'valo.base_normalisee'))
    cours=engine.vv(engine.G(d,'meta.cours'))
    ctx=r.get('ctx') or {}
    met=engine._sans_accent(str(engine.G(d,'valo.metrique') or '')).lower()
    if (not any(x in met for x in ('bpa','eps','benefice')) or any(x in met for x in ('fcf','cash'))
            or not r.get('valorisation_valide') or r.get('unites_suspectes')
            or not isinstance(central,dict) or not real(base) or base<=0
            or not real(cours) or cours<=0 or not real(ctx.get('gt')) or not real(central.get('multiple'))
            or central['multiple']<=0 or not real(r.get('tx')) or r['tx']<=0):
        return None
    out={'cours':cours,'base':base,'per_normalise':cours/base,'tx':r['tx'],
         'multiple_central':central['multiple'],'g_central':r.get('gc'),'per_sortie':r.get('mult_exige')}
    reported=engine.G(d,'carnet.hist.eps')
    years=engine.G(d,'carnet.hist.years')
    if isinstance(reported,list) and isinstance(years,list) and len(reported)==len(years) and years and real(reported[-1]) and reported[-1]>0 and type(years[-1]) is int:
        out.update(per_publie=cours/reported[-1],exercice=years[-1])
    longevity=r.get('longevite') or {}
    if all(real(longevity.get(k)) for k in ('tm','H')):
        out.update(duree=longevity['tm'],visible=longevity['H'])
    cash_at_exit,financial_income=engine.tn_sc(central,ctx)
    out['hors_cash']=bool(cash_at_exit or financial_income)
    if engine.G(d,'carnet.bpa_comparable') is not True:
        return out
    growth=r.get('g_exigee')
    if not real(growth):return out
    trial=dict(central,bpa=[base*(1+growth/100)**k for k in range(1,5)])
    # L'inversion historique est bornée [-50 %, +60 %]. Rejeter une borne sans racine.
    irr=engine.tri(engine.flux(cours,trial,ctx)[0])
    if not real(irr) or not isclose(irr,r['tx'],abs_tol=1e-5,rel_tol=0):return out
    def exit_eps(sc):
        return engine.bpa_at(sc,base,4,ctx['gt'],ctx.get('tk'))
    out.update(g_exigee=growth,eps_requis=exit_eps(trial),eps_central=exit_eps(central))
    return out

def gauge(mm):
    score=mm.get('score_aff')
    if not mm.get('renseigne') or not real(score) or not 0<=score<=100:
        return '<div class="market-gauge"><b>Mister Market</b><p>Offre non jugée · score indisponible.</p></div>'
    label=escape(str(mm.get('verdict') or 'Offre évaluée'));val=num(score,0)
    history=''
    if real(mm.get('actuel')) and real(mm.get('mediane')):
        history=f'<p class="gauge-history">{escape(str(mm.get("metrique") or "Multiple"))} de la série Mister Market : {num(mm["actuel"])}× {("au cours du dossier" if "ajusté au cours" in str(mm.get("actuel_source")) else "déclaré dans la source")} · médiane {num(mm["mediane"])}×.</p>'
    return (f'<div class="market-gauge"><div class="gauge-top"><b>Mister Market</b><strong>{val}/100 · {label}</strong></div>'
            f'<div class="gauge-track" role="meter" aria-label="Qualité de l’offre de Mister Market" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{val}" aria-valuetext="{val} sur 100, {label}"><i style="left:{num(score,0)}%"></i></div>'
            '<div class="gauge-ends"><span>Offre « arnaque »</span><span>Marché déprimé · belle offre</span></div>'+history+'</div>')

def panel(z,mm,dev):
    dev=escape(str(dev or ''));g=gauge(mm)
    if not z:return '<div class="eps-panel" id="reverse-bpa"><h3>Reverse EPS · bénéfice par action</h3><p>Lecture indisponible. Il faut une valorisation fiable fondée sur un BPA normalisé positif.</p>'+g+'</div>'
    paid=f'<strong>{num(z["per_normalise"])}×</strong> le BPA normalisé de {num(z["base"],2)} {dev}'
    if 'per_publie' in z: paid+=f' · {num(z["per_publie"])}× le BPA publié FY{z["exercice"]}'
    intro='<div class="eps-paid"><span class="ey">Au cours de '+num(z['cours'],2)+' '+dev+'</span><p>'+paid+'</p></div>'
    target=z.get('eps_requis');central=z.get('eps_central');rows=''
    if real(target) and real(central) and central>0:
        rows=(f'<div class="eps-compare"><div><span>BPA exigé à quatre ans</span><b>{num(target,2)} {dev}</b></div>'
              f'<div><span>BPA central à quatre ans</span><b>{num(central,2)} {dev}</b></div></div>')
        needed=z['g_exigee'];baseg=z.get('g_central')
        intro2=f'Pour viser {num(z["tx"],0)} % nets/an avec un multiple de sortie de {num(z["multiple_central"])}×, le BPA doit croître de <b>{num(needed)} %/an</b>'
        intro2+=f', contre {num(baseg)} % dans le central.' if real(baseg) else '.'
        intro2+=' Les deux BPA sont glissants, quatre ans après la date d’évaluation.'
        if real(z.get('per_sortie')):intro2+=f' Avec le BPA central, il faudrait revendre à <b>{num(z["per_sortie"])}×</b>.'
        if z.get('hors_cash'):
            intro2+=' Les multiples de sortie portent sur les bénéfices d’exploitation hors trésorerie.'
        if real(z.get('duree')) and real(z.get('visible')):
            intro2+=f' Durée estimée par NICO : {num(z["duree"])} ans exigés, {num(z["visible"],0)} ans étayés.'
        gap=(target/central-1)*100
        end=(f'Défavorable. Le bénéfice requis dépasse notre central de {num(gap,0)} %. Le rendement visé dépend d’un bénéfice plus élevé ou d’une revente plus chère.' if gap>5 else
             f'Favorable sur le BPA. Le bénéfice requis est inférieur de {num(-gap,0)} % au central. Vérifier ensuite la protection en cas d’erreur.' if gap< -5 else
             'Serré. Le bénéfice requis est proche du central. Une petite déception peut absorber la marge disponible.')
    else:
        intro2='Le bénéfice nécessaire pour atteindre le rendement visé ne peut pas être établi avec les hypothèses disponibles.'
        end='Lecture partielle. Le PER payé est connu. Le niveau de bénéfice à atteindre reste indéterminé.'
    return '<div class="eps-panel" id="reverse-bpa">'+intro+rows+'<p>'+intro2+'</p>'+g+'<p class="eps-conclusion"><b>Conclusion du reverse BPA</b> '+end+'</p></div>'

def cash_check(z,spec,dev):
    if not z:return '<p class="foot">Reverse cash indisponible.</p>'
    years=z['duree'];span='aucune durée finie' if years is None else f'{years} ans'
    meaning='Le cours dépasse le central.' if z['ecart_pct']>5 else 'Une décote subsiste.' if z['ecart_pct']< -5 else 'Le cours est proche du central.'
    return (f'<p class="cash-cross"><b>Contre-vérification par le cash.</b> À {num(spec["actualisation_pct"])} % d’actualisation, '
        f'le cours implique {num(z["croissance_pct"])} %/an de croissance du FCF sur cinq ans, ou {num(z["multiple_cash"])}× le FCF de sortie avec la croissance centrale. '
        f'Le test de durée donne {span} au rythme central avant la perpétuité. Valeur centrale : {num(z["central"],2)} {escape(str(dev))}. {meaning}'
        f' <small>Années 6–10 : {num(spec["phase2_pct"])} % · perpétuité : {num(spec["perpetuel_pct"])} %.</small></p>')
