"""Read-only course snapshot, filtering and local API usage accounting."""
import csv, json, math
from collections import Counter
from pathlib import Path
from local import CODES,score

STATES=('Sin entregar','Recibida','Propuesta IA','Subsanar','Validada')
ALL='Todos'
def snapshot(store):
    rows=[]
    for p in CODES:
        name=store.name(p);cells=[]
        for u in range(1,7):
            r=store.current(p,u)
            g=store.decision(r['id'],'grade') if r else None
            a=store.decision(r['id'],'ai') if r and not g else None
            status=g['status'].capitalize() if g else 'Propuesta IA' if a else 'Recibida' if r else 'Sin entregar'
            cells.append(dict(unit=u,status=status,vid=r['id'] if r else None,revision=r['revision'] if r else None,grade=score(g) if g else None,proposal=sum(x['level']*w for x,w in zip(a['dimensions'],[10,10,5])) if a else None))
        rows.append(dict(project=p,name=name,cells=cells))
    return rows

def visible(rows,query='',unit=0,status=ALL,assigned=False):
    q=query.strip().casefold()
    return [r for r in rows if (not assigned or r['name'] or any(c['vid'] for c in r['cells'])) and q in (r['project']+' '+r['name']).casefold() and any((not unit or c['unit']==unit) and (status==ALL or c['status']==status) for c in r['cells'])]

def selected_cells(rows,unit=0,status=ALL):
    return [c for r in rows for c in r['cells'] if (not unit or c['unit']==unit) and (status==ALL or c['status']==status)]

def counts(rows):
    c=Counter(x['status'] for r in rows for x in r['cells'])
    return {s:c[s] for s in STATES}

def export_matrix(store,path,rows):
    dest=Path(path)
    if dest.resolve()==store.path.resolve():raise ValueError('El destino no puede ser la base de datos.')
    def safe(x):return "'"+x if x.startswith(('=','+','-','@','\t','\r','\n')) else x
    with dest.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Proyecto','Nombre privado']+[f'R{u} {k}' for u in range(1,7) for k in ('estado','nota docente /100','propuesta IA /100','versión')])
        for r in rows:w.writerow([r['project'],safe(r['name'])]+[v for c in r['cells'] for v in (c['status'],c['grade'],c['proposal'],c['revision'])])

def usage_rows(store):
    return [dict(r) for r in store.c.execute("""SELECT model,COUNT(*) AS responses, SUM(input_tokens) AS input_tokens,SUM(output_tokens) AS output_tokens,SUM(cached_tokens) AS cached_tokens FROM api_usage GROUP BY model ORDER BY model""")]

def cost(input_tokens,output_tokens,cached_tokens,rate_input,rate_output,rate_cached):
    rates=[float(x) for x in (rate_input,rate_output,rate_cached)]
    if not all(math.isfinite(x) and x>=0 for x in rates):raise ValueError('Introduce tarifas no negativas y finitas por millón de tokens.')
    if not 0<=cached_tokens<=input_tokens or output_tokens<0:raise ValueError('Contadores de tokens no válidos.')
    return ((input_tokens-cached_tokens)*rates[0]+output_tokens*rates[1]+cached_tokens*rates[2])/1_000_000
