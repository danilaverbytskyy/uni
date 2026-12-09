"""Учебная СППР. Ввод JSON, расчёт независимо от интерфейса."""
from pathlib import Path
import json, copy, sys
import numpy as np
from portfolio import solve
from fcm_model import load, simulate
ROOT=Path(__file__).resolve().parent

def array(v,shape,name):
    a=np.asarray(v,dtype=float)
    if a.shape!=shape or not np.isfinite(a).all(): raise ValueError(f'{name}: неверная размерность или пропуск/нечисловое значение')
    return a

def ahp(m):
    if np.any(m<=0) or np.any(m>9+1e-8) or np.any(m<1/9-1e-8) or not np.allclose(m*m.T,1) or not np.allclose(np.diag(m),1):
        raise ValueError('AHP: требуется положительная обратно-симметричная матрица со шкалой 1/9–9')
    eig,vec=np.linalg.eig(m); i=int(np.argmax(eig.real)); lam=float(eig[i].real); g=np.abs(vec[:,i].real); w=g/g.sum(); cr=(lam-6)/5/1.24
    if cr>0.1: raise ValueError(f'AHP: несогласованные суждения CR={cr:.4f} > 0.10')
    return w,lam,max(0,cr)

def topsis(X,w):
    V=X/5*w  # нормировка ЛР4, все баллы уже предпочтительные
    plus=V.max(0); minus=V.min(0); dp=np.linalg.norm(V-plus,axis=1); dm=np.linalg.norm(V-minus,axis=1)
    t=np.divide(dm,dp+dm,out=np.full(len(X),.5),where=(dp+dm)>1e-12)
    return t,dp,dm,V,plus,minus

def leaders(ids,v): return [i for i,x in zip(ids,v) if np.isclose(x,max(v),rtol=0,atol=1e-8)]

def evaluate(data):
    try:
        d=copy.deepcopy(data); seg=d['segments']; ids=[s['id'] for s in seg]
        if ids!=['A1','A2','A3','A4','A5']: raise ValueError('Идентификаторы сегментов должны быть A1–A5 в указанном порядке')
        X=array(d['scores'],(5,6),'Баллы'); Q=array(d['payoffs'],(5,3),'Выигрыши'); p=array(d['probabilities'],(3,),'Вероятности')
        if np.any((X<1)|(X>5)): raise ValueError('Баллы должны быть в [1;5]')
        if np.any(p<0) or not np.isclose(p.sum(),1,atol=1e-9,rtol=0): raise ValueError('Вероятности должны быть неотрицательными и суммироваться к 1')
        M=array(d['pairwise'],(6,6),'Матрица AHP'); w,lam,cr=ahp(M)
        cap=float(d['pd_cap']); warn=float(d['fcm_risk_warning']); b=array([d['limits'][k] for k in ['funding','capital','el']],(3,),'Лимиты')
        if not (0<=cap<=1 and 0<=warn<=1) or np.any(b<0): raise ValueError('Некорректные лимиты')
        eligible=[]; rejected={}
        for s in seg:
            a=array([s[k] for k in ['pd','lgd','margin','capital','min','max']],(6,),s['id']); pd,lgd,margin,capital,lo,hi=a
            if not (0<=pd<=1 and 0<=lgd<=1 and 0<=margin<=1 and 0<=capital<=1 and 0<=lo<=hi): raise ValueError('Некорректные коэффициенты/границы '+s['id'])
            if pd>cap: rejected[s['id']]='PD превышает учебный порог'
            elif hi<=0: rejected[s['id']]='Нулевой лимит сегмента'
            else: eligible.append(s['id'])
        f,l,cfg,fids,idx,W,G,ref,fixed,bias=load(ROOT/'fcm')
        key=d['fcm_scenario']; hist,st=simulate(W,bias,ref,idx,fixed,cfg,cfg['scenarios'][key]); fcm=dict(scenario=key,F1=float(hist[-1,idx['F1']]),F2=float(hist[-1,idx['F2']]),**st)
        fcm['warning']=not st['converged'] or fcm['F1']>=warn
        out=dict(weights=w.tolist(),lambda_max=lam,cr=cr,eligible=eligible,rejected=rejected,fcm=fcm)
        if not eligible: return dict(out,status='no_solution',message='Нет допустимых направлений; рекомендация отсутствует')
        for s in seg:
            if s['id'] not in eligible:
                if s['min']>0: return dict(out,status='no_solution',message='Исключён обязательный сегмент '+s['id']+'; пересмотреть ограничения')
                s['max']=0
        ix=[ids.index(i) for i in eligible]; t,dp,dm,V,plus,minus=topsis(X[ix],w); e=Q[ix]@p; regret=(Q[ix].max(0)-Q[ix])@p
        tl=leaders(eligible,t); rl=leaders(eligible,e); common=[i for i in tl if i in rl]
        ranking=[dict(id=i,topsis=float(t[j]),d_plus=float(dp[j]),d_minus=float(dm[j]),expected=float(e[j]),regret=float(regret[j]),worst=float(Q[ix[j]].min()),weighted=V[j].tolist(),distance_components=((V[j]-plus)**2).tolist()) for j,i in enumerate(eligible)]
        ranking.sort(key=lambda r:(-r['topsis'],r['id']))
        plan=solve(d); out.update(ranking=ranking,topsis_leaders=tl,risk_leaders=rl,portfolio=plan,ideal=plus.tolist(),antiideal=minus.tolist())
        if plan['status']!=0: return dict(out,status='no_solution',message='Оптимизатор не нашёл оптимум: '+plan['message'])
        # Приоритет только среди общих лидеров, имеющих положительный объём в плане.
        common=[i for i in common if plan['x'][ids.index(i)]>1e-8]
        status='review' if len(tl)!=1 or len(rl)!=1 or len(common)!=1 or fcm['warning'] else 'ok'
        msg=('Согласованный приоритет '+common[0]+'; предложить план кредитному комитету' if status=='ok' else 'Ручное рассмотрение: '+('сценарное предупреждение; ' if fcm['warning'] else '')+('конфликт/равенство рейтингов или нулевой объём лидера; ' if len(tl)!=1 or len(rl)!=1 or len(common)!=1 else '')+'план условный, автоматического выбора нет')
        explanation={
            'criteria_weights':dict(zip(d['criteria'],w.tolist())),
            'topsis_leaders':tl,'bayes_leaders':rl,
            'leader_profiles':[{**r,'scores':X[ids.index(r['id'])].tolist()} for r in ranking if r['id'] in tl],
            'active_constraints':plan['active'],'resource_balance':dict(zip(['funding','capital','el'],[dict(limit=l,used=u,slack=s) for l,u,s in zip(plan['limits'],plan['used'],plan['slack'])])),
            'scenario_warning':fcm['warning'],'reason':msg,
            'caveat':'Учебные баллы и коэффициенты; рейтинг направления не является одобрением заявки. Решение принимает ЛПР.'}
        return dict(out,status=status,recommendation=common[0] if status=='ok' else None,message=msg,explanation=explanation)
    except (ValueError,TypeError,KeyError,AssertionError,OverflowError) as exc:
        return dict(status='invalid',message='Ошибка данных: '+(str(exc) or 'некорректная когнитивная модель'))

def load_data(path=ROOT/'data.json'): return json.loads(Path(path).read_text(encoding='utf-8'))

def cases(d):
    c={'base':copy.deepcopy(d)}
    for k in ['stress','boom','no_eligible','invalid_prob','inconsistent','infeasible','tie','capital_down','control','missing','bad_weight']:
        c[k]=copy.deepcopy(d)
    c['stress'].update(probabilities=[.6,.3,.1],pd_cap=.04,fcm_scenario='S2')
    c['boom']['probabilities']=[0,0,1]
    c['no_eligible']['pd_cap']=.01
    c['invalid_prob']['probabilities']=[-.1,.8,.3]
    c['inconsistent']['pairwise'][0][1]=9; c['inconsistent']['pairwise'][1][0]=1/9
    c['inconsistent']['pairwise'][1][2]=9; c['inconsistent']['pairwise'][2][1]=1/9
    c['infeasible']['limits']['funding']=100
    c['tie']['scores']=[[3]*6 for _ in range(5)]; c['tie']['payoffs']=[[80]*3 for _ in range(5)]
    c['capital_down']['limits']['capital']*=.9
    c['missing']['scores'][0][0]=None
    c['bad_weight']['pairwise'][0][1]=-1
    c['control'].update(fcm_scenario='S3',probabilities=[.6,.3,.1],pd_cap=.04)
    return c

def suite(d):
    results={k:evaluate(v) for k,v in cases(d).items()}
    expected={'base':'ok','stress':'review','boom':'review','no_eligible':'no_solution','invalid_prob':'invalid','inconsistent':'invalid','infeasible':'no_solution','tie':'review','capital_down':'ok','control':'review','missing':'invalid','bad_weight':'invalid'}
    checks={k:results[k]['status']==v for k,v in expected.items()}
    checks['repeat']=evaluate(d)==results['base']; checks['control_calculation']=np.isclose(results['base']['portfolio']['z'],61.971022727272725,atol=1e-8) and results['base']['recommendation']=='A3'
    checks['tie_leaders']=len(results['tie']['topsis_leaders'])==5 and len(results['tie']['risk_leaders'])==5
    sens=[]
    for j in range(6):
        for delta in [-.2,.2]:
            m=np.asarray(d['pairwise'],float).copy(); m[j,:]*=1+delta; m[:,j]/=1+delta; v=copy.deepcopy(d); v['pairwise']=m.tolist(); r=evaluate(v)
            sens.append(dict(criterion=j+1,change=delta,status=r['status'],leader=r.get('topsis_leaders'),recommendation=r.get('recommendation'),cr=r.get('cr'),score=next((a['topsis'] for a in r.get('ranking',[]) if a['id']=='A3'),None)))
    return dict(results=results,checks=checks,sensitivity=sens)

if __name__=='__main__':
    d=load_data(sys.argv[1] if len(sys.argv)>1 else ROOT/'data.json')
    if len(sys.argv)>1: print(json.dumps(evaluate(d),ensure_ascii=False,indent=2))
    else:
        r=suite(d); (ROOT/'results.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(r['checks'],ensure_ascii=False,indent=2)); assert all(r['checks'].values())
