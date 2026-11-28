from html import escape
from math import ceil
def num(value,prec=1):
    return f'{value:,.{prec}f}'.replace(',',' ').replace('.',',')
def sline(x1,y1,x2,y2,stroke='var(--line)',extra=''):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" {extra}/>'
def stxt(x,y,val,style='tick',anchor='middle'):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" class="{style}">{escape(str(val))}</text>'
def legend(labels):
    return '<div class="legend">'+''.join(f'<span><i class="linekey {("other" if i else "")}"></i>{l}</span>' for i,l in enumerate(labels))+'</div>'
def linechart(title,unit,years,series,ceiling,ticks,note,lead=False,projection=False,minimum=0):
    def render(w,h):
        left,right,top,bot=30,w-33,22,h-25
        x=lambda i:left+(right-left)*i/(len(years)-1)
        y=lambda v:bot-(bot-top)*(v-minimum)/(ceiling-minimum)
        desc=' | '.join(n+' : '+', '.join(str(a)+' '+num(b,2) for a,b in zip(years,vs)) for n,vs in series)
        parts=[f'<svg class="graph" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title><desc>{escape(desc)}</desc>']
        for z in ticks:
            parts+=[sline(left,y(z),right,y(z)),stxt(left-7,y(z)+4,z,anchor='end')]
        for i,a in enumerate(years):parts.append(stxt(x(i),bot+19,a))
        for j,(n,vs) in enumerate(series):
            tone=['var(--a)','var(--b)'][j];dash='stroke-dasharray="6 4"' if j or projection else ''
            pts=' '.join(f'{x(i):.1f},{y(v):.1f}' for i,v in enumerate(vs))
            parts += [f'<polyline points="{pts}" stroke="{tone}" stroke-width="3.5" stroke-linejoin="round" fill="none" {dash}/>']
            for i,v in enumerate(vs):
                parts.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="3.6" stroke="{tone}" stroke-width="2" fill="var(--paper)"><title>{n} · {years[i]} · {num(v,2)}</title></circle>')
            if len(series)==1 or lead:
                parts.append(stxt(right+4,y(vs[-1])+(-4 if j==0 else 12),num(vs[-1],2 if lead else 1),'dat','start'))
        return ''.join(parts)+'</svg>'
    return f'<figure class="plot {"leadplot" if lead else ""}"><div class="plothead"><h3>{title}</h3><div class="denom">{unit}</div>{legend([n for n,v in series]) if len(series)>1 else ""}</div><div class="frame"><div class="wide">{render(490,220)}</div><div class="compact">{render(340,175)}</div></div><figcaption>{note}</figcaption></figure>'
def bars(title,unit,values,ceiling,places,comment,compare=None):
    w,h=236,111
    count=len(values); dx=218/count; bottom=87
    parts=[f'<svg class="graph" viewBox="0 0 {w} {h}" role="img" aria-label="{title}"><title>{title}</title><desc>'+', '.join(f'{y} : {num(v,places)}' for y,v in values)+'</desc>',sline(9,bottom,228,bottom)]
    for i,(yr,v) in enumerate(values):
        xx=9+(i+.5)*dx;ht=62*v/ceiling;bwidth=dx*.62;yy=bottom-ht
        tone='var(--a)' if i==count-1 else 'var(--mut)'
        parts.append(f'<rect x="{xx-bwidth/2:.1f}" y="{yy:.1f}" width="{bwidth:.1f}" height="{ht:.1f}" rx="1.8" fill="{tone}" opacity="{1 if i==count-1 else .55}"><title>{yr} · {num(v,places)} {unit}</title></rect>')
        parts+=[stxt(xx,yy-4,num(v,places),'dat'),stxt(xx,103,str(yr)[-2:])]
    if compare:
        yref=bottom-62*compare/ceiling;parts.append(sline(4,yref,229,yref,'var(--b)','stroke-width="1.6" stroke-dasharray="4 3"'))
    return f'<figure class="plot smallplot"><h3>{title}</h3><div class="denom">{unit}</div>{"".join(parts)}</svg><figcaption>{comment}</figcaption></figure>'
