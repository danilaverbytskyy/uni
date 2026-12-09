from pathlib import Path
import json, platform
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent

def load(root=ROOT):
    factors=pd.read_csv(root/'lab8_factors.csv'); links=pd.read_csv(root/'lab8_links.csv')
    cfg=json.loads((root/'lab8_config.json').read_text(encoding='utf-8'))
    ids=factors.code.tolist(); idx={k:i for i,k in enumerate(ids)}
    assert len(ids)==len(set(ids)) and 10<=len(ids)<=15
    assert not links.duplicated(['source','target']).any()
    W=np.zeros((len(ids),len(ids)))
    for r in links.itertuples(): W[idx[r.source],idx[r.target]]=r.weight
    assert np.max(np.abs(W))<=1 and np.all(np.diag(W)==0)
    G=nx.from_pandas_edgelist(links,'source','target',edge_attr='weight',create_using=nx.DiGraph)
    G.add_nodes_from(ids)
    assert np.allclose(W,nx.to_numpy_array(G,nodelist=ids,weight='weight'))
    ref=factors.base.to_numpy(float); assert np.all((ref>0)&(ref<1))
    fixed=factors.loc[factors.role.isin(['Внешний','Управляющий']),'code'].tolist()
    b=np.log(ref/(1-ref))/cfg['lambda']-ref@W
    return factors,links,cfg,ids,idx,W,G,ref,fixed,b

def simulate(W,b,ref,idx,fixed,cfg,changes):
    assert set(changes)<=set(fixed)
    levels={k:changes.get(k,float(ref[idx[k]])) for k in fixed}
    assert all(0<=v<=1 for v in levels.values())
    A=np.full(len(ref),cfg['initial_endogenous'],float)
    def clamp(a):
        for k,v in levels.items(): a[idx[k]]=v
        return a
    A=clamp(A); hist=[A.copy()]; first=None; residual=[]
    for t in range(1,cfg['steps']+1):
        z=np.clip(cfg['lambda']*(A@W+b),-700,700)
        new=clamp(1/(1+np.exp(-z)))
        residual.append(float(np.max(np.abs(new-A))))
        if first is None and residual[-1]<cfg['epsilon']: first=t
        hist.append(new.copy()); A=new
    assert np.all((np.asarray(hist)>=0)&(np.asarray(hist)<=1))
    return np.array(hist), {'first_step':first,'converged':residual[-1]<cfg['epsilon'],'residual':residual[-1]}

def calculate(root=ROOT):
    factors,links,cfg,ids,idx,W,G,ref,fixed,b=load(root)
    def run(w,changes): return simulate(w,b,ref,idx,fixed,cfg,changes)
    trajectories={}; rows=[]
    for key,change in cfg['scenarios'].items():
        hist,status=run(W,change); trajectories[key]=hist
        rows.append(dict(scenario=key,**dict(zip(ids,hist[-1])),**status))
    scenarios=pd.DataFrame(rows).set_index('scenario'); assert np.max(np.abs(scenarios.loc['S0',ids].astype(float)-ref))<1e-6
    controls=[]
    for k in factors.loc[factors.role=='Управляющий','code']:
        level=ref[idx[k]]+cfg['control_increment']; hist,status=run(W,{k:level})
        delta=hist[-1]-trajectories['S0'][-1]
        controls.append(dict(control=k,level=level,**dict(zip(ids,delta)),**status))
    sens=[]
    for src,dst in cfg['sensitivity_edges']:
        for pct in cfg['weight_changes']:
            modified=W.copy(); modified[idx[src],idx[dst]]*=1+pct
            assert np.max(np.abs(modified))<=1
            out={s:run(modified,ch) for s,ch in cfg['scenarios'].items()}
            delta=out['S1'][0][-1]-out['S0'][0][-1]; stress=out['S3'][0][-1]-out['S2'][0][-1]
            sens.append(dict(edge=f'{src} → {dst}',change=pct,weight=modified[idx[src],idx[dst]],risk_delta=delta[0],profit_delta=delta[1],stress_risk_delta=stress[0],stress_profit_delta=stress[1],all_converged=all(v[1]['converged'] for v in out.values())))
    cycles=[]
    for cy in nx.simple_cycles(G):
        j=min(range(len(cy)),key=lambda i:idx[cy[i]]); cy=cy[j:]+cy[:j]; closed=cy+[cy[0]]
        prod=float(np.prod([W[idx[a],idx[c]] for a,c in zip(closed,closed[1:])]))
        cycles.append(dict(cycle=' → '.join(closed),product=prod,type='Усиливающий' if prod>0 else 'Балансирующий'))
    cycles=pd.DataFrame(sorted(cycles,key=lambda x:(len(x['cycle']),x['cycle'])))
    return dict(factors=factors,links=links,cfg=cfg,ids=ids,W=W,G=G,b=b,trajectories=trajectories,scenarios=scenarios,controls=pd.DataFrame(controls),sensitivity=pd.DataFrame(sens),cycles=cycles)

def plot_results(r,root=ROOT):
    dest=root/'figs'; dest.mkdir(exist_ok=True); plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    ids=r['ids']; factors=r['factors']; G=r['G']; W=r['W']; colors={'Целевой':'#c5ddeb','Промежуточный':'#e9eef2','Внешний':'#fae4b4','Управляющий':'#c7e5d6'}
    pos={'F9':(0,3.8),'F10':(0,2.7),'F11':(0,1.6),'F12':(0,.5),'F13':(0,-.6),'F4':(2.6,4.5),'F3':(2.6,2.7),'F8':(2.6,.1),'F7':(5.1,3.0),'F6':(5.1,1.5),'F5':(7.5,.5),'F1':(7.5,4.1),'F2':(10,2.0)}
    fig,ax=plt.subplots(figsize=(13,7.3)); ax.set_axis_off()
    for role,group in factors.groupby('role',sort=False):
        nx.draw_networkx_nodes(G,pos,nodelist=group.code.tolist(),node_size=2750,node_color=colors[role],edgecolors='#536675',linewidths=1,ax=ax,label=role)
    for sign,col in [(1,'#287c9b'),(-1,'#bc5050')]:
        edges=[(a,b) for a,b,d in G.edges(data=True) if np.sign(d['weight'])==sign]
        nx.draw_networkx_edges(G,pos,edgelist=edges,edge_color=col,arrows=True,arrowsize=17,width=1.4,alpha=.82,connectionstyle='arc3,rad=0.12',node_size=2750,ax=ax)
    labels={r.code:r.code+'\n'+r.short.replace(' ','\n',1) for r in factors.itertuples()}; labels.update({'F12':'F12\nДиверси-\nфикация','F8':'F8\nКонцен-\nтрация','F9':'F9\nМакро-\nстресс'}); nx.draw_networkx_labels(G,pos,labels,font_size=8.5,ax=ax)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    handles=[Patch(facecolor=c,edgecolor='#536675',label=role) for role,c in colors.items()]; handles += [Line2D([0],[0],color='#287c9b',label='Положительная связь (+)'),Line2D([0],[0],color='#bc5050',label='Отрицательная связь (−)')]
    ax.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,-.035),ncol=3,frameon=False); ax.margins(.13); fig.tight_layout(); fig.savefig(dest/'graph.png',dpi=200,bbox_inches='tight'); plt.close(fig)
    for code,filename in [('F1','risk'),('F2','profit')]:
        fig,ax=plt.subplots(figsize=(8,3.1)); j=ids.index(code)
        for s,a in r['trajectories'].items(): ax.plot(np.arange(len(a)),a[:,j],label=s,lw=2)
        ax.set(xlabel='Условный шаг',ylabel='Нормированный индекс',title=factors.loc[factors.code==code,'name'].iloc[0]); ax.grid(alpha=.2); ax.legend(ncol=4,loc='best'); fig.tight_layout(); fig.savefig(dest/f'{filename}.png',dpi=180); plt.close(fig)
    c=r['controls']; fig,ax=plt.subplots(figsize=(8,3.1)); x=np.arange(len(c)); ax.bar(x-.17,c.F1,.34,label='Δ риска F1'); ax.bar(x+.17,c.F2,.34,label='Δ эффекта F2'); ax.axhline(0,color='gray',lw=.8); ax.set_xticks(x,c.control); ax.set_ylabel('Изменение индекса'); ax.legend(); ax.grid(axis='y',alpha=.2); fig.tight_layout(); fig.savefig(dest/'controls.png',dpi=180); plt.close(fig)
    s=r['sensitivity']; fig,ax=plt.subplots(figsize=(8,3.4));
    for i,(edge,g) in enumerate(s.groupby('edge',sort=False)):
        vals=g.risk_delta.to_numpy(); ax.plot(vals,[i,i],color='gray'); ax.scatter(vals,[i,i],c=['#bc5050','#287c9b'],zorder=3)
    ax.axvline(r['scenarios'].loc['S1','F1']-r['scenarios'].loc['S0','F1'],ls='--',color='black',lw=1); ax.set_yticks(range(s.edge.nunique()),s.edge.drop_duplicates()); ax.set_xlabel('Δ F1 (S1 − S0)'); ax.grid(axis='x',alpha=.2); fig.tight_layout(); fig.savefig(dest/'sensitivity.png',dpi=180); plt.close(fig)

def save(r,root=ROOT):
    for name in ['scenarios','controls','sensitivity','cycles']: r[name].to_csv(root/f'lab8_{name}.csv',index=(name=='scenarios'),encoding='utf-8-sig')
    pd.DataFrame(r['W'],index=r['ids'],columns=r['ids']).to_csv(root/'lab8_matrix.csv',encoding='utf-8-sig')
    pd.DataFrame(r['b'],index=r['ids'],columns=['b']).to_csv(root/'lab8_bias.csv',encoding='utf-8-sig')
    pd.concat([pd.DataFrame(a,columns=r['ids']).assign(scenario=s,step=np.arange(len(a))) for s,a in r['trajectories'].items()]).to_csv(root/'lab8_trajectories.csv',index=False,encoding='utf-8-sig')
    (root/'lab8_versions.json').write_text(json.dumps(dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,networkx=nx.__version__,matplotlib=matplotlib.__version__),indent=2))

if __name__=='__main__':
    r=calculate(); save(r); plot_results(r); print(r['scenarios'].to_string()); print(r['controls'].to_string(index=False)); print(r['sensitivity'].to_string(index=False)); print(r['cycles'].to_string(index=False))
