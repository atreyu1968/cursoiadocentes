"""Static, bounded inspection of submitted training products. Never executes HTML or code."""
import io,json,zipfile,stat,re,hashlib,math,unicodedata,csv
from pathlib import PurePosixPath

REQUIRED={
  3: {'banco.json'},
  4: {'portafolio.html','entrega_demo.json'},
  5: {'corrector.html','entrega_correcta.json','entrega_con_errores.json','calificaciones.csv'},
  6: {'banco.json','portafolio.html','corrector.html','entrega_correcta.json','entrega_con_errores.json','calificaciones.csv','guia.txt','pruebas.txt'}}
ALLOWED={'.json','.html','.csv','.txt','.pdf','.docx','.xlsx','.md','.png','.jpg','.webp'}
def bank_of(raw):
    text=raw.decode('utf-8-sig')
    m=re.search(r'const BANK\s*=\s*',text)
    if not m:raise ValueError('HTML no generado con el esquema del curso')
    return json.JSONDecoder().raw_decode(text[m.end():])[0]
def check_bank(bank):
    if not isinstance(bank,dict) or not all(isinstance(bank.get(k),str) and bank[k] for k in ('id','version','fingerprint')):raise ValueError('Banco sin identificación')
    criteria=bank.get('criteria');weights=bank.get('weights')
    if not isinstance(criteria,dict) or not criteria or not isinstance(weights,dict) or set(criteria)!=set(weights):raise ValueError('Criterios y pesos incoherentes')
    if any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in weights.values()):raise ValueError('Peso incorrecto')
    tasks={};coverage={k:0 for k in criteria}
    for case in bank['cases']:
        for t in case['tasks']:
            if t['id'] in tasks or t['ce'] not in criteria or not t['fields']:raise ValueError('Actividad duplicada o sin criterio/campos')
            fields=set()
            for f in t['fields']:
                if f['id'] in fields or f['kind'] not in ('number','text','select'):raise ValueError('Campo duplicado o tipo inválido')
                fields.add(f['id'])
                if f['kind']=='number' and (type(f['answer']) not in (int,float) or not math.isfinite(f['answer'])):raise ValueError('Clave numérica inválida')
                if f['kind']=='select' and (not isinstance(f.get('options'),list) or f['answer'] not in f['options'] or len(set(f['options']))!=len(f['options'])):raise ValueError('Clave de selección inválida')
            tasks[t['id']]=t;coverage[t['ce']]+=1
    if not tasks or len(tasks)>300 or not all(coverage.values()):raise ValueError('Cobertura insuficiente')
    return tasks,coverage
def normal(v):
    return ' '.join(unicodedata.normalize('NFKC',v).strip().lower().split())
def mark(field,value):
    if not isinstance(value,str) or not value.strip() or len(value)>500:raise ValueError('Respuesta vacía o inválida')
    if field['kind']=='number':
        value=value.strip().replace(',','.')
        return bool(re.fullmatch(r'[+-]?\d+(?:\.\d+)?',value)) and abs(float(value)-field['answer'])<.005
    if field['kind']=='select':
        if value not in field['options']:raise ValueError('Respuesta fuera de opciones')
        return value==field['answer']
    return normal(value)==normal(field['answer'])
def recalculate_details(bank,delivery):
    tasks,coverage=check_bank(bank)
    if not isinstance(delivery,dict) or delivery.get('format')!='IAADG-portfolio-v2' or delivery.get('final') is not True or delivery.get('bank')!=bank['id'] or delivery.get('version')!=bank['version'] or delivery.get('fingerprint')!=bank['fingerprint']:raise ValueError('Entrega no final o incompatible')
    if not isinstance(delivery.get('code'),str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',delivery['code']):raise ValueError('Código inválido')
    entries=delivery['entries']
    if not isinstance(entries,dict) or set(entries)!=set(tasks):raise ValueError('Entrega incompleta')
    points={k:[0,0] for k in coverage}
    for id,t in tasks.items():
        a=entries[id]
        if type(a.get('attempts')) is not int or not 1<=a['attempts']<=10000:raise ValueError('Intentos inválidos')
        expected={f['id'] for f in t['fields']}
        for i,k in enumerate(('first','last')):
            answers=a[k]
            if not isinstance(answers,dict) or set(answers)!=expected:raise ValueError('Campos de respuesta incompatibles')
            points[t['ce']][i]+=sum(mark(f,answers[f['id']]) for f in t['fields'])/len(t['fields'])
        if a['attempts']==1 and a['first']!=a['last']:raise ValueError('Primer intento incoherente')
    weights=bank['weights'];total=sum(weights.values())
    return {'total':[round(100*sum(points[k][i]/coverage[k]*weights[k] for k in coverage)/total,6) for i in range(2)],'criteria':{k:[round(100*points[k][i]/coverage[k],6) for i in range(2)] for k in coverage}}
def recalculate(bank,delivery):
    return recalculate_details(bank,delivery)['total']
def verify_csv(raw,bank,expected):
    """Verify the exported global and criterion scores against both original demos."""
    if len(expected)!=2:raise ValueError('Se requieren dos entregas de prueba válidas con códigos distintos para contrastar el CSV.')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';')
    headers=['Código','Primera /100','Última /100']+[k+' '+suffix for k in bank['criteria'] for suffix in ('primera','última')]
    actual=reader.fieldnames or []
    if len(actual)!=len(headers) or set(actual)!=set(headers):raise ValueError('CSV: faltan columnas de calificación global o por criterio, o hay columnas duplicadas.')
    seen=set()
    for row in reader:
        code=row.get('Código')
        if None in row or code not in expected or code in seen:raise ValueError('CSV: códigos ajenos, repetidos o columnas inconsistentes. Exporta únicamente las dos entregas de prueba adjuntas.')
        seen.add(code);d=expected[code];scores={'Primera /100':d['total'][0],'Última /100':d['total'][1]}
        for k,values in d['criteria'].items():scores[k+' primera'],scores[k+' última']=values
        for key,value in scores.items():
            try:n=float((row.get(key) or '').strip().replace(',','.'))
            except (TypeError,ValueError):raise ValueError(f'CSV: puntuación no numérica de {code}, {key}.')
            if not math.isfinite(n) or not 0<=n<=100 or abs(n-value)>.005001:raise ValueError(f'CSV: puntuación discrepante de {code}, {key}. Esperada {value:.2f}.')
    if seen!=set(expected):raise ValueError('CSV: faltan participantes de las entregas de prueba.')
    return len(seen)
def inspect(raw):
    files={};warnings=['Inventario y recálculo estáticos: no acreditan la ejecución, autoría, validez curricular ni corrección de las soluciones. No se ejecutan archivos.']
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        if len(entries)>80 or sum(x.file_size for x in entries)>20_000_000:raise ValueError('ZIP de producto excesivo')
        seen=set()
        for i in entries:
            name=i.filename.replace('\\','/');p=PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or ':' in name or name in seen or stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1:raise ValueError('Rutas, enlaces, duplicados o cifrado no admitidos')
            seen.add(name)
            if i.is_dir():continue
            if len(p.parts)!=1 or p.suffix.lower() not in ALLOWED or i.file_size>2_000_000:raise ValueError('El ZIP debe contener archivos admitidos en su raíz, sin ZIP anidados')
            if p.name.lower() in files:raise ValueError('Nombre duplicado')
            files[p.name.lower()]=z.read(i)
    if not files:raise ValueError('ZIP vacío')
    text=['Inventario estático del producto:']+[f'{k}: {len(v)} bytes; SHA256 {hashlib.sha256(v).hexdigest()}' for k,v in sorted(files.items())]
    banks=[]
    for name in ('banco.json','portafolio.html','corrector.html'):
        if name in files:
            try:
                b=json.loads(files[name].decode('utf-8-sig')) if name.endswith('.json') else bank_of(files[name]);tasks,coverage=check_bank(b);banks.append((name,b));text.append(f'{name}: {len(tasks)} actividades; cobertura {coverage}; versión {b["version"]}')
            except (ValueError,TypeError,KeyError,AttributeError) as e:warnings.append(f'{name}: comprobación estática fallida ({type(e).__name__})')
    issues=[];csv_expected={}
    if banks:
        b=banks[0][1]
        if any(other!=b for _,other in banks):issues.append('Los bancos contenidos en los archivos no coinciden.')
        for name in ('entrega_demo.json','entrega_correcta.json','entrega_con_errores.json'):
            if name in files:
                try:
                    d=json.loads(files[name].decode('utf-8-sig'));detail=recalculate_details(b,d);s=detail['total'];text.append(f'{name}: primera {s[0]} /100; última {s[1]} /100, recalculadas')
                    if name in ('entrega_correcta.json','entrega_con_errores.json'):
                        if d['code'] in csv_expected:issues.append('Las dos entregas de prueba deben tener códigos distintos.')
                        csv_expected[d['code']]=detail
                    if name=='entrega_correcta.json' and s!=[100,100]:issues.append('La entrega correcta no obtiene 100 en ambos intentos.')
                    if name=='entrega_con_errores.json' and s[0]>=100:issues.append('La entrega con errores no presenta error en primer intento.')
                except (ValueError,TypeError,KeyError,AttributeError):issues.append(f'{name}: entrega inválida o incompatible.')
    for name in ('banco.json','portafolio.html','corrector.html'):
        if name in files and not any(k==name for k,_ in banks):issues.append(f'{name}: no se pudo comprobar el banco.')
    if 'calificaciones.csv' in files:
        try:
            if not banks:raise ValueError('No hay banco válido para contrastar el CSV.')
            n=verify_csv(files['calificaciones.csv'],banks[0][1],csv_expected)
            text.append(f'CSV: {n} entregas; notas globales y de todos los CE contrastadas con las respuestas.')
        except (UnicodeError,csv.Error,ValueError,TypeError) as e:issues.append('CSV: '+str(e)[:600])
    warnings+=issues
    return {'text':'\n'.join(text)[:24000],'warnings':warnings,'product_files':sorted(files),'product_issues':issues}
