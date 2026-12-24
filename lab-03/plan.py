#!/usr/bin/env python3
"""Лабораторна робота №3: планування програмного проєкту.
Обчислює WBS, PERT, критичний шлях, резерви, бюджет і ризики.
"""
from __future__ import annotations
import argparse, csv, json, random
from collections import defaultdict, deque
from pathlib import Path


def load_tasks(path: str):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    tasks = data['tasks']
    ids = [t['id'] for t in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError('Ідентифікатори завдань мають бути унікальними')
    known = set(ids)
    for t in tasks:
        if not t.get('id') or not t.get('name'):
            raise ValueError('Кожне завдання повинно мати id та name')
        for dep in t.get('depends_on', []):
            if dep not in known:
                raise ValueError(f"Невідома залежність {dep} у завданні {t['id']}")
        for k in ('optimistic', 'most_likely', 'pessimistic'):
            if float(t[k]) < 0:
                raise ValueError(f"Оцінка {k} не може бути від’ємною")
        if not (t['optimistic'] <= t['most_likely'] <= t['pessimistic']):
            raise ValueError(f"Для {t['id']} потрібно a ≤ m ≤ b")
    return data


def calculate(tasks):
    byid = {t['id']: t for t in tasks}
    succ = defaultdict(list); indeg = {i: 0 for i in byid}
    for t in tasks:
        for d in t.get('depends_on', []):
            succ[d].append(t['id']); indeg[t['id']] += 1
    q = deque(i for i in byid if indeg[i] == 0); order=[]
    while q:
        u=q.popleft(); order.append(u)
        for v in succ[u]:
            indeg[v]-=1
            if indeg[v]==0: q.append(v)
    if len(order) != len(tasks): raise ValueError('У графі залежностей знайдено цикл')
    duration={i:(byid[i]['optimistic']+4*byid[i]['most_likely']+byid[i]['pessimistic'])/6 for i in byid}
    es={}; ef={}
    for u in order:
        es[u]=max((ef[d] for d in byid[u].get('depends_on', [])), default=0)
        ef[u]=es[u]+duration[u]
    project=max(ef.values(), default=0)
    lf={}; ls={}
    for u in reversed(order):
        lf[u]=min((ls[v] for v in succ[u]), default=project)
        ls[u]=lf[u]-duration[u]
    rows=[]
    for u in order:
        t=byid[u]; rows.append({**t,'pert':duration[u],'early_start':es[u], 'early_finish':ef[u], 'late_start':ls[u], 'late_finish':lf[u], 'slack':max(0,ls[u]-es[u]), 'critical':abs(ls[u]-es[u])<1e-8})
    return rows, project


def monte_carlo(tasks, iterations=10000, seed=42):
    rng=random.Random(seed); samples=[]
    # DAG is checked by calculate; sample each task from its triangular PERT range.
    rows,_=calculate(tasks); order=[r['id'] for r in rows]; byid={t['id']:t for t in tasks}
    for _ in range(iterations):
        finish={}
        for u in order:
            t=byid[u]
            d=rng.triangular(t['optimistic'], t['pessimistic'], t['most_likely'])
            finish[u]=max((finish[x] for x in t.get('depends_on',[])),default=0)+d
        samples.append(max(finish.values(),default=0))
    samples.sort()
    def pct(p): return samples[min(len(samples)-1, round((len(samples)-1)*p))]
    return {'iterations':iterations,'p50':pct(.50),'p80':pct(.80),'p90':pct(.90),'mean':sum(samples)/len(samples)}


def evaluate_risks(risks):
    out=[]
    for r in risks:
        score=float(r['probability'])*float(r['impact'])
        out.append({**r,'score':score,'level':'високий' if score>=15 else 'середній' if score>=6 else 'низький'})
    return sorted(out,key=lambda x:x['score'],reverse=True)


def main():
    ap=argparse.ArgumentParser(description='Планування програмного проєкту')
    ap.add_argument('input',nargs='?',default='project.json'); ap.add_argument('--iterations',type=int,default=10000)
    args=ap.parse_args(); data=load_tasks(args.input)
    rows,project=calculate(data['tasks'])
    out=Path('output'); out.mkdir(exist_ok=True)
    with (out/'wbs_pert.csv').open('w',newline='',encoding='utf-8-sig') as f:
        fields=['id','name','depends_on','optimistic','most_likely','pessimistic','pert','early_start','early_finish','late_start','late_finish','slack','critical']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in rows:
            rr=r.copy();rr['depends_on']=','.join(rr.get('depends_on',[]));w.writerow({k:rr.get(k) for k in fields})
    mc=monte_carlo(data['tasks'],args.iterations)
    risks=evaluate_risks(data.get('risks',[]))
    hourly=float(data.get('hourly_rate',0)); contingency=float(data.get('contingency_percent',0))
    effort=sum(r['pert']*float(r.get('team_size',1))*8 for r in rows)
    base=effort*hourly; budget=base*(1+contingency/100)
    result={'project_duration_days':project,'critical_tasks':[r['id'] for r in rows if r['critical']], 'monte_carlo':mc,'effort_person_hours':effort,'base_budget':base,'budget_with_contingency':budget,'risks':risks}
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    with (out/'risks.csv').open('w',newline='',encoding='utf-8-sig') as f:
        fields=['id','description','probability','impact','score','level','response'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(risks)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    print('\nФайли результатів збережено в каталозі output/.')

if __name__=='__main__': main()
