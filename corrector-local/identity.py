"""Private mapping between a SCORM pseudonym and a roster project.

The pseudonym is not authentication. Confirm the original AulaTIC submission
before committing a proposed association. No name or token is sent to AI.
"""
import re, unicodedata

TOKEN = re.compile(r'LMS-[a-f0-9]{64}\Z')
def is_token(value):
    return isinstance(value,str) and TOKEN.fullmatch(value) is not None

def name_key(value):
    return ' '.join(unicodedata.normalize('NFKC',value).casefold().split())

def name_keys(value):
    out={name_key(value)}
    if value.count(',')==1:
        family,given=value.split(',')
        if family.strip() and given.strip():out.add(name_key(given+' '+family))
    out.discard('')
    return out

def install(store):
    store.c.execute("""CREATE TABLE IF NOT EXISTS lms_identity(
        token TEXT PRIMARY KEY, project TEXT NOT NULL UNIQUE,
        roster_name TEXT NOT NULL, FOREIGN KEY(project) REFERENCES roster(project))""")
    store.c.commit()

def resolve(store,state,allow_new=False):
    """Return (project, new_binding). Refuse missing, changed or ambiguous names."""
    token=state['data']['project'].strip()
    if not is_token(token):return token.upper(),False
    reported=state.get('lms_name','')
    linked=store.c.execute('SELECT project,roster_name FROM lms_identity WHERE token=?',(token,)).fetchone()
    if linked:
        p=linked['project'];current=store.name(p)
        if not current or name_key(current)!=linked['roster_name']:
            raise ValueError('El censo del código vinculado ha cambiado; revisar identidad.')
        if reported and not (name_keys(reported)&name_keys(current)):
            raise ValueError('El nombre de AulaTIC no coincide con la vinculación anterior.')
        return p,False
    if not allow_new:raise ValueError('Identificación AulaTIC aún no vinculada. Usa Importar ZIP / carpeta y confirma la correspondencia.')
    if not reported:raise ValueError('AulaTIC no ha facilitado el nombre. No se puede vincular automáticamente.')
    matches=[r for r in store.c.execute('SELECT project,name FROM roster') if name_keys(reported)&name_keys(r['name'])]
    if len(matches)!=1:raise ValueError('Nombre de AulaTIC sin coincidencia única en el censo; revisar manualmente.')
    p=matches[0]['project']
    if store.c.execute('SELECT 1 FROM lms_identity WHERE project=?',(p,)).fetchone():
        raise ValueError('El código ya está vinculado a otra cuenta de AulaTIC.')
    return p,True

def preview(store,groups):
    """Return eligible group indexes and their exact proposed binding."""
    rows=[];errors=[];projects={}
    for i,g in enumerate(groups):
        try:
            s=g['state'];p,new=resolve(store,s,True)
            token=s['data']['project'].strip()
            rows.append((i,p,token if is_token(token) else '',new))
            if is_token(token):projects.setdefault(p,set()).add(token)
        except ValueError as exc:errors.append((i,str(exc)))
    conflicting={p for p,tokens in projects.items() if len(tokens)>1}
    for i,p,_,_ in rows:
        if p in conflicting:errors.append((i,'Dos cuentas distintas coinciden con el mismo código; ninguna se vincula.'))
    return [r for r in rows if r[1] not in conflicting],errors

def confirm(store,groups,expected):
    """Revalidate preview under the database write lock, then bind once."""
    with store.c:
        store.c.execute('BEGIN IMMEDIATE')
        rows,errors=preview(store,groups)
        if rows!=expected:raise ValueError('Las asociaciones han cambiado. Repite la vista previa.')
        done=set()
        for i,p,token,new in rows:
            if new and token not in done:
                store.c.execute('INSERT INTO lms_identity(token,project,roster_name) VALUES(?,?,?)',(token,p,name_key(store.name(p))))
                done.add(token)
    return rows,errors
