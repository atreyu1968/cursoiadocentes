from pathlib import Path
import shutil,re,zipfile,sys
if len(sys.argv)!=3:raise SystemExit('Uso: python build_scorm_identity.py CARPETA_V52 CARPETA_SALIDA')
src=Path(sys.argv[1]).resolve(); root=Path(sys.argv[2]).resolve()
if root==src:raise SystemExit('La salida debe ser distinta de la carpeta de origen.')
root.mkdir(parents=True,exist_ok=True)
for n in range(1,7):
 u=root/f'UD{n:02}'
 if u.exists():raise SystemExit(f'La carpeta de salida {u} ya existe; usa una carpeta nueva.')
 shutil.copytree(src/u.name,u);p=u/'index.html';h=p.read_text(encoding='utf-8')
 h,nsub=re.subn(r'def\(([\'\"])project\1,.*?\);',"def('project','Identificación del proyecto','AulaTIC identifica tu sesión automáticamente. Fuera de la plataforma, utiliza el código P01–P60 asignado por el ponente.');",h,count=1);assert nsub==1
 h=h.replace("let s=fresh(), api=null", "let lmsToken='',lmsName='',identityPending=true;\nlet s=fresh(), api=null",1)
 h=h.replace('function init(){','async function init(){',1)
 old="storageKey=VERSION+':'+(active?(get('cmi.core.student_id')||'lms'): 'preview');"
 new=old+"""if(active){const raw=get('cmi.core.student_id').trim();lmsName=get('cmi.core.student_name').trim().slice(0,200);if(raw&&globalThis.crypto?.subtle){try{const buf=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('IAADG-2026-27|'+raw));lmsToken='LMS-'+Array.from(new Uint8Array(buf),v=>v.toString(16).padStart(2,'0')).join('')}catch{lmsToken=''}}}identityPending=false;"""
 assert old in h;h=h.replace(old,new,1)
 old='if(!missingBackup){normalize();if(active&&!s.final)';new="if(!missingBackup){applyIdentity(s);normalize();if(active&&!s.final)";assert old in h;h=h.replace(old,new,1)
 pos=h.index('function normalize()');h=h[:pos]+"""function applyIdentity(o){if(!lmsToken)return;if(/^LMS-[a-f0-9]{64}$/.test(o.data.project||'')&&o.data.project!==lmsToken){throw Error('La evidencia pertenece a otra cuenta de AulaTIC.')}if(o.final&&/^P(0[1-9]|[1-5][0-9]|60)$/i.test(o.data.project||''))return;o.data.project=lmsToken;o.lms_name=lmsName;}
"""+h[pos:]
 h=h.replace('if(!missingBackup){applyIdentity(s);normalize();','if(!missingBackup){try{applyIdentity(s)}catch(err){missingBackup=true;warning=err.message;render();return}normalize();',1)
 h=h.replace('function save(){if(missingBackup)','function save(){if(identityPending||missingBackup)',1)
 h=h.replace('!/^P(0[1-9]|[1-5][0-9]|60)$/i.test(text(\'project\'))','!(/^P(0[1-9]|[1-5][0-9]|60)$/i.test(text(\'project\'))||text(\'project\')===lmsToken)',1)
 h=h.replace('!/^P(0[1-9]|[1-5][0-9]|60)$/i.test(text("project"))','!(/^P(0[1-9]|[1-5][0-9]|60)$/i.test(text("project"))||text("project")===lmsToken)',1)
 h=h.replace("if(text('project')&&!", "if(!text('project')||!",1).replace('if(text("project")&&!','if(!text("project")||!',1)
 h=h.replace('El código de proyecto debe ser P01–P60 o quedar vacío.','No se ha identificado el proyecto. Accede desde AulaTIC o introduce el código P01–P60.').replace('Código P01–P60 o vacío.','Accede desde AulaTIC o introduce el código P01–P60.')
 old="function field(k){let f=fields[k],value=";new="function field(k){if(k==='project'&&lmsToken){return `<div class=\"field\"><label>Identificación del proyecto</label><div class=\"call\"><strong>${s.data.project===lmsToken?'Identificación automática de AulaTIC':'Entrega anterior con código conservado'}</strong><p>No necesitas introducir un código. El ponente vinculará la entrega a tu ficha.</p></div></div>`}let f=fields[k],value=";assert old in h;h=h.replace(old,new,1)
 h=h.replace('if(t.dataset.key){s.data[t.dataset.key]=t.value;changed()}','if(t.dataset.key&&!(t.dataset.key===\'project\'&&lmsToken)){s.data[t.dataset.key]=t.value;changed()}',1)
 old="if(!validState(o))throw Error('La copia no pertenece a esta versión del reto o está dañada.');";assert old in h;h=h.replace(old,old+"if(/^LMS-/.test(o.data.project||'')&&(!lmsToken||o.data.project!==lmsToken))throw Error('Abre la copia desde la misma cuenta de AulaTIC.');applyIdentity(o);",1)
 old="if(!confirm('¿Importar el contexto común? No se importarán puntuaciones.'))return;";assert old in h;h=h.replace(old,"if(/^LMS-/.test(o.data.project||'')&&(!lmsToken||o.data.project!==lmsToken))throw Error('El contexto pertenece a otra cuenta de AulaTIC.');"+old,1)
 h=h.replace("if(k in fields&&typeof o.data[k]==='string')s.data[k]", "if(k in fields&&!(k==='project'&&lmsToken)&&typeof o.data[k]==='string')s.data[k]",1)
 h=h.replace("function changed(){s.receipt=null;", "function changed(){if(lmsToken&&s.data.project!==lmsToken){s.final=false;applyIdentity(s)}s.receipt=null;",1)
 h=h.replace("function backup(){if(missingBackup)","function backup(){if(identityPending)return;if(missingBackup)",1)
 h=h.replace("(text('project')||'Proyecto')+'_evidencias.json'", "(lmsToken&&s.data.project===lmsToken?lmsToken.slice(0,16):(text('project')||'Proyecto'))+'_evidencias.json'",1)
 old="f.project!==String(s.data.project||'').trim().toUpperCase()";assert old in h;h=h.replace(old,"f.project!==(String(s.data.project||'').startsWith('LMS-')?String(s.data.project):String(s.data.project||'').trim().toUpperCase())",1)
 h=h.replace("esc(s.data[k]||'PENDIENTE')", "esc(k==='project'&&String(s.data[k]||'').startsWith('LMS-')?'Identificación automática AulaTIC':s.data[k]||'PENDIENTE')",1)
 p.write_text(h,encoding='utf-8')
 z=root/f'SCORM_UD{n:02}_Taller_13p_v5_3_RC.zip'
 with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
  for f in sorted(u.rglob('*')):
   if f.is_file():out.write(f,f.relative_to(u))
 with zipfile.ZipFile(z) as f:assert f.testzip() is None
 print(z.name,z.stat().st_size,flush=True)
