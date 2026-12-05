/* Configurador local. Conserva el contrato JSON IAADG-Rn-1 del corrector v7. */
(()=>{'use strict';
 const cat=window.IAADG_CURRICULO||[]; if(!cat.length||!Array.isArray(stage))return;
 const unit=Number(VERSION.match(/R([1-6])/)[1]);
 const dialog=document.createElement('dialog');dialog.id='curriculumPicker';dialog.style.cssText='width:min(850px,94vw);max-height:88vh;overflow:auto;border:0;border-radius:12px;padding:20px;color:#172e47;box-sizing:border-box';
 dialog.innerHTML=`<h2 style="margin-top:0">Seleccionar referentes curriculares</h2><p>Catálogo recuperado, revisión de referencia 31/10/2026. Contrasta la vigencia y aplicabilidad en la fuente oficial. Para optativas o módulos ausentes, cierra este cuadro y cumplimenta los campos manualmente.</p><div class="field"><label for="ccCycle">Ciclo formativo</label><select id="ccCycle"></select></div><div class="field"><label for="ccModule">Módulo profesional</label><select id="ccModule"></select></div><div id="ccSource"></div><div id="ccCriteria"></div><p id="ccMessage" role="alert" style="font-weight:600"></p><label class="check"><input type="checkbox" id="ccConfirm"><span>He contrastado los referentes seleccionados con la fuente oficial y mi programación.</span></label><div class="actions" style="position:sticky;bottom:0;background:white;padding:8px 0"><button type="button" class="primary" id="ccApply">Aplicar a la unidad</button> <button type="button" class="secondary" id="ccCancel">Cerrar sin cambios</button></div>`;
 document.body.append(dialog);
 const q=id=>dialog.querySelector('#'+id), cycle=q('ccCycle'), mod=q('ccModule'), cr=q('ccCriteria'), src=q('ccSource'), confirmBox=q('ccConfirm'), msg=q('ccMessage');
 const choices=(el,values,selected)=>{el.replaceChildren(new Option('Selecciona…',''),...values.map(x=>new Option(x.label,x.id)));if(values.some(x=>x.id===selected))el.value=selected};
 const currentCycle=()=>cat.find(c=>c.id===cycle.value), currentModule=()=>currentCycle()?.modules.find(m=>m.id===mod.value);
 const url=m=>(m.source.match(/https?:\/\/[^\s|]+/)||[])[0]||'';
 const resetConfirmation=()=>{confirmBox.checked=false;msg.textContent=''};
 function listModules(selected=''){choices(mod,(currentCycle()?.modules||[]).map(m=>({id:m.id,label:[m.code,m.name].filter(Boolean).join(' · ')})),selected);listCriteria()}
 function listCriteria(){resetConfirmation();src.replaceChildren();cr.replaceChildren();const m=currentModule();if(!m)return;
  const p=document.createElement('p');p.textContent=m.source+' · '+(m.version||'');src.append(p);if(url(m)){const a=document.createElement('a');a.textContent='Consultar fuente oficial';a.href=url(m);a.target='_blank';a.rel='noopener noreferrer';src.append(a)}
  if(m.status!=='Correcto'){const warn=document.createElement('p');warn.style.color='#9b4e00';warn.textContent='Atención: '+m.status+' · '+m.note;src.append(warn)}
  for(const r of m.ras){const d=document.createElement('details');d.className='record';const title=document.createElement('summary');title.textContent=r.code+' · '+r.text;d.append(title);const all=document.createElement('button');all.type='button';all.className='secondary';all.textContent='Seleccionar este resultado completo';all.onclick=()=>{const checks=[...d.querySelectorAll('input[type=checkbox]')];const yes=!checks.every(x=>x.checked);checks.forEach(x=>x.checked=yes);resetConfirmation()};d.append(all);for(const c of r.criteria){const l=document.createElement('label');l.className='check';const i=document.createElement('input');i.type='checkbox';i.value=c.id;i.onchange=resetConfirmation;const span=document.createElement('span');span.textContent=c.code+' · '+c.text;l.append(i,span);d.append(l)}cr.append(d)}
 }
 function open(){const c=cat.find(x=>x.name===s.data.cycle),m=c?.modules.find(x=>x.name===s.data.module);choices(cycle,cat.map(x=>({id:x.id,label:x.name})),c?.id||'');listModules(m?.id||'');dialog.showModal()}
 cycle.onchange=()=>listModules();mod.onchange=listCriteria;q('ccCancel').onclick=()=>dialog.close();
 q('ccApply').onclick=()=>{const c=currentCycle(),m=currentModule(),ids=new Set([...cr.querySelectorAll('input:checked')].map(x=>x.value));if(!c||!m||!ids.size||!confirmBox.checked){msg.textContent='Selecciona ciclo, módulo y criterios; confirma la comprobación de la fuente.';return}
  const excerpt=m.ras.map(r=>{const sel=r.criteria.filter(k=>ids.has(k.id));return sel.length?r.code+' · '+r.text+'\n'+sel.map(k=>k.code+' · '+k.text).join('\n'):''}).filter(Boolean).join('\n\n');
  const reference=m.source+' · '+(m.version||'')+' · Contraste docente: '+new Date().toISOString().slice(0,10)+(m.status!=='Correcto'?' · Incidencia: '+m.note:'');
  const full='Fuente: '+reference+'\n\n'+excerpt;
  const updates={cycle:c.name,module:m.name};if(unit===1){updates.source=url(m);updates.sourceSection=reference;updates.excerpt=excerpt}else if(unit===2){updates.source=url(m);updates.curriculum=full}else if(unit===5){updates.program=(s.data.program||'').split('\n\n[REFERENTES CURRICULARES]')[0]+'\n\n[REFERENTES CURRICULARES]\n'+full}else{updates.curriculum=full;if(unit===6&&s.data.curriculum&&!s.data.curriculum.startsWith('Fuente: '))updates.curriculum=s.data.curriculum+'\n\n'+full}
  if(Object.values(updates).some(x=>x.length>10000)){msg.textContent='La selección supera 10.000 caracteres en un campo. Selecciona solo los criterios de tu unidad.';return}
  if(Object.entries(updates).some(([k,v])=>s.data[k]&&s.data[k]!==v)&&!window.confirm('Se actualizarán los campos curriculares y del contexto. ¿Continuar?'))return;
  for(const [k,v] of Object.entries(updates))if(k in fields)s.data[k]=v;changed();save();dialog.close();render();
 };
 const original=stage[0];stage[0]=()=>`<div class="call"><strong>Precarga curricular disponible</strong><p>Selecciona ciclo, módulo y RA/CE de tu unidad. Se completarán los campos del contexto tras tu confirmación. También puedes introducirlos manualmente.</p><button type="button" class="secondary" id="openCurriculum">Abrir catálogo curricular</button></div>`+original();
 $('main').addEventListener('click',e=>{if(e.target.closest('#openCurriculum'))open()});
 if(s.step===0&&!missingBackup)render();
})();
