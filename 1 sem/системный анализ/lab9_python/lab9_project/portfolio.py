"""ЛР 7. Линейная оптимизация кредитного портфеля."""
import json, sys, platform
from pathlib import Path
import numpy as np
import scipy
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parent
RESOURCE_NAMES = ['Фондирование', 'Капитал', 'EL']

def solve(data, parameter=None, change=0.0):
    seg = data['segments']
    pd = np.array([s['pd'] for s in seg], dtype=float)
    lgd = np.array([s['lgd'] for s in seg], dtype=float)
    el = pd * lgd
    margin = np.array([s['margin'] for s in seg], dtype=float)
    c = margin - el
    a = np.array([np.ones(len(seg)), [s['capital'] for s in seg], el])
    b = np.array([data['limits'][k] for k in ['funding','capital','el']], dtype=float)
    bounds = [(s['min'], s['max']) for s in seg]
    if parameter in ('funding','capital','el'):
        b[['funding','capital','el'].index(parameter)] *= 1 + change
    elif parameter == 'c3':
        j = next(i for i,s in enumerate(seg) if s['id']=='A3')
        c[j] *= 1 + change  # изменение чистого эффекта при неизменном EL
        margin[j] = c[j] + el[j]
    elif parameter is not None:
        raise ValueError(parameter)
    r = linprog(-c, A_ub=a, b_ub=b, bounds=bounds, method='highs')
    out = dict(parameter=parameter, change=change, status=int(r.status), message=r.message,
               limits=b.tolist(), c=c.tolist())
    if not r.success or r.status != 0:
        return out
    x = r.x
    used = a @ x
    slack = b - used
    tol = 1e-7 * np.maximum(1, np.abs(b))
    lows = x - np.array([lo for lo,hi in bounds]); ups = np.array([hi for lo,hi in bounds]) - x
    btol = 1e-7 * np.maximum(1, np.array([hi for lo,hi in bounds]))
    z = float(c @ x)
    violation = max(0.0, float(-slack.min()), float(-lows.min()), float(-ups.min()))
    assert np.all(slack >= -tol) and np.all(lows >= -btol) and np.all(ups >= -btol)
    assert np.isclose(z, -r.fun, rtol=1e-9, atol=1e-9)
    active = [n for n,s,t in zip(RESOURCE_NAMES,slack,tol) if abs(s)<=t]
    active += [f'x{i+1} min' for i,s in enumerate(lows) if abs(s)<=btol[i]]
    active += [f'x{i+1} max' for i,s in enumerate(ups) if abs(s)<=btol[i]]
    out.update(x=x.tolist(), z=z, used=used.tolist(), slack=slack.tolist(),
               lower_slack=lows.tolist(), upper_slack=ups.tolist(), active=active,
               shadow=(-r.ineqlin.marginals).tolist(), lower_relax=r.lower.marginals.tolist(),
               upper_relax=(-r.upper.marginals).tolist(), max_violation=violation,
               objective_difference=abs(z+r.fun), gross_margin=float(margin@x),
               contribution=(c*x).tolist())
    return out

def run(data):
    return {'versions': {'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__},
            'base':solve(data), 'scenarios':[solve(data,p,d) for p in data['sensitivity'] for d in data['changes']]}

def figures(results, target):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    target.mkdir(parents=True, exist_ok=True)
    base=results['base']
    if base['status']!=0: return
    x=base['x']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,ax=plt.subplots(figsize=(8,3.1)); bars=ax.bar(['A1','A2','A3','A4','A5'],x,color=['#6685a6','#6685a6','#207e87','#6685a6','#6685a6']); ax.bar_label(bars,fmt='%.1f',padding=3); ax.set_ylabel('млн руб.'); ax.set_ylim(0,max(x)*1.18); ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(target/'plan.png',dpi=190); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,2.4)); v=np.array(base['used'])/base['limits']*100; bars=ax.barh(RESOURCE_NAMES,v,color='#207e87'); ax.bar_label(bars,fmt='%.0f%%',padding=5); ax.axvline(100,color='#707070',linestyle='--'); ax.set_xlim(0,115); ax.set_xlabel('Использование лимита, %'); ax.invert_yaxis(); fig.tight_layout(); fig.savefig(target/'resources.png',dpi=190); plt.close(fig)
    fig,axs=plt.subplots(2,2,figsize=(8,5)); labels={'funding':'Бюджет выдач','capital':'Лимит капитала','el':'Лимит EL','c3':'Чистый эффект A3'}
    for ax,(p,label) in zip(axs.flat,labels.items()):
        points=sorted([(s['change']*100,s['z']) for s in results['scenarios'] if s['parameter']==p and s['status']==0]+[(0,base['z'])]); ax.plot(*zip(*points),marker='o',color='#207e87'); ax.set_title(label,fontsize=10); ax.set_xticks([-10,0,10],['−10%','0','+10%']); ax.set_ylabel('Z, млн руб.'); ax.grid(alpha=.22)
    fig.tight_layout(); fig.savefig(target/'sensitivity.png',dpi=190); plt.close(fig)

if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'lab7_data.json'
    data=json.loads(path.read_text(encoding='utf-8'))
    results=run(data)
    (ROOT/'lab7_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    if results['base']['status']==0:
        figures(results,ROOT/'figs')
    for s in [results['base']]+results['scenarios']:
        print(s['parameter'] or 'Базовый',s['change'],s['status'],s.get('x'),s.get('z'),s.get('active'),s['message'])
