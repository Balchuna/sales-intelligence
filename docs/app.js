'use strict'
const $ = id => document.getElementById(id)
const local = location.origin === 'http://127.0.0.1:8765'
const stages = ['Em revisão','Pronto','Contatado','Respondeu','Proposta','Ganho','Perdido','Não contatar']
const channels = ['E-mail','WhatsApp','Telefone','Instagram','LinkedIn','Outro']
const clean = value => String(value??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase()
const esc = s => String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const options = a => a.map(s=>'<option>'+esc(s)+'</option>').join('')
const brl = n => n==null?'—':(n/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'})
const date = d => d?d.split('-').reverse().join('/'):'Sem data'
const ratio = (a,b) => b?a+' de '+b+' ('+Math.round(a/b*100)+'%)':'—'
const done = r => ['Perdido','Não contatar'].includes(r.stage)
const due = r => !done(r) && r.due && r.due<=data.today
let data,selected,filtered=[],onlyDue=false,timer,scrollYBefore=0
function toast(s){
  $('toast').textContent=s
  $('toast').hidden=false
  clearTimeout(timer)
  timer=setTimeout(()=>$('toast').hidden=true,4600)
}
function badge(r){
  const cls=['Em revisão','Pronto','Contatado','Respondeu','Proposta','Ganho'].includes(r.stage)?
    ['review','success','wait','success','wait','success'][stages.indexOf(r.stage)]:'muted'
  return '<span class="stage '+cls+'">'+esc(r.stage)+'</span>'
}
function links(r){
  const seen=new Set()
  return [r.site,r.link1,r.link2].map((s,i)=>{
    if(!/^https?:\/\//i.test(s)||seen.has(s))return ''
    seen.add(s)
    return '<a target="_blank" rel="noreferrer noopener" href="'+esc(s)+'">'+['Abrir site','Fonte 1','Fonte 2'][i]+'</a>'
  }).join('')
}
function render(){
  const q=clean($('search').value.trim())
  const stage=$('stage').value,source=$('source').value
  filtered=data.rows.filter(r=>(!stage||stage===r.stage)&&(!source||source===r.source)&&(!onlyDue||due(r))&&
    clean([r.name,r.city,r.segment,r.offer,r.contact,r.task].join(' ')).includes(q))
    .sort((a,b)=>Number(done(a))-Number(done(b))||(a.due||'9999').localeCompare(b.due||'9999')||a.priority-b.priority)
  $('count').textContent=filtered.length+' de '+data.rows.length+(data.rows.length===1?' empresa':' empresas')
  $('pending').setAttribute('aria-pressed',onlyDue)
  if(!filtered.some(r=>r.id===selected))selected=filtered[0]?.id
  $('list').innerHTML=filtered.length?'<div class="listhead"><span>Empresa e próxima ação</span><span>Etapa</span><span>Prazo</span></div>'+filtered.map(r=>
    '<button class="lead" data-id="'+r.id+'" aria-current="'+(r.id===selected)+'"><span><strong>'+esc(r.name)+'</strong><small>'+
    esc(r.city)+' · '+esc(r.task||r.offer||'Sem ação')+'</small></span>'+badge(r)+'<span class="date">'+
    (r.due?'<span class="'+(r.due<data.today?'late':'')+'">'+esc(date(r.due).slice(0,5))+'</span>':'—')+'</span></button>').join(''):
    '<div class="empty">Nenhum resultado. <button id="reset">Limpar filtros</button></div>'
  detail()
}
function detail(){
  const r=data.rows.find(r=>r.id===selected)
  $('detail').scrollTop=0
  if(!r){$('detail').innerHTML='Selecione uma empresa para abrir a ficha.';return}
  const edit=local?'<button id="edit">Editar ficha</button>':''
  const copy=local&&r.draft&&!done(r)?'<button id="copy">Copiar texto</button>':''
  $('detail').innerHTML='<button class="back" id="back">Voltar à fila</button><div class="meta">'+badge(r)+'<span>'+
    esc([r.source,r.grade&&'Classe '+r.grade,r.score&&r.score+'/10'].filter(Boolean).join(' · '))+'</span></div><h2>'+esc(r.name)+'</h2>'+
    '<p class="detailtext">'+esc([r.city,r.segment].filter(Boolean).join(' · '))+'</p>'+
    '<div class="task"><span>'+esc(done(r)?'Encerrada':date(r.due))+'</span><strong>'+esc(done(r)?r.stage:(r.task||'Definir próxima ação'))+'</strong></div>'+
    (local?'<div class="actions block">'+edit+'<button class="dark" id="event">Registrar atividade</button></div>':'')+
    '<div class="block"><h3>'+esc(r.offer||'Oportunidade')+'</h3><p>'+esc(r.evidence||'Sem observações.')+'</p>'+
    '<div class="links">'+links(r)+'</div><p class="muted">'+esc(r.contact||'Canal a confirmar')+'</p></div>'+
    (!done(r)?'<div class="block"><div class="rowhead"><h3>Rascunho</h3>'+copy+'</div><p class="draft">'+esc(r.draft||'Sem rascunho.')+'</p></div>':'')+
    '<div class="block"><h3>Histórico</h3><p class="muted">Contratado '+brl(r.booked)+' · Recebido '+brl(r.paid)+' · '+r.minutes+' min</p>'+
    (r.history.map(h=>'<p><small>'+esc(date(h.day))+'</small> · <b>'+esc(h.event)+'</b> '+(h.cents?brl(h.cents):'')+' '+esc(h.note)+'</p>').join('')||'<p>Nenhuma atividade registrada.</p>')+'</div>'
  $('back').onclick=()=>{$('desk').classList.remove('open');window.scrollTo(0,scrollYBefore);document.querySelector('[aria-current=true]')?.focus({preventScroll:true})}
  if($('copy'))$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(r.draft);toast('Texto copiado. Nenhuma mensagem enviada.')}catch{toast('Selecione o texto para copiar.')}}
  if(local){
    $('edit').onclick=()=>editForm(r)
    $('event').onclick=()=>activity(r)
  }
}
function results(){
  const rows=data.rows
  const total=key=>rows.reduce((s,r)=>s+r[key],0)
  const touched=rows.filter(r=>r.first_touch).length
  const replied=rows.filter(r=>r.first_reply).length
  const values=[['Recebido',brl(total('paid'))],['Contratado',brl(total('booked'))],['A receber',brl(total('booked')-total('paid'))],
    ['Recebido por hora',brl(total('minutes')?total('paid')*60/total('minutes'):null)]]
  $('analysis').innerHTML='<div class="title"><h1>Resultados comerciais</h1><span>Até '+date(data.today)+'</span></div>'+
    '<div class="totals">'+values.map(([k,v])=>'<div>'+k+'<strong>'+v+'</strong></div>').join('')+'</div>'+
    '<p>'+touched+(touched===1?' empresa contatada · ':' empresas contatadas · ')+replied+' com resposta · '+rows.filter(r=>r.versions).length+' com proposta · '+rows.filter(r=>r.booked).length+' com aceite · '+(total('minutes')/60).toLocaleString('pt-BR',{maximumFractionDigits:1})+' h de trabalho</p>'+
    '<h2>Primeiros 30 dias por canal</h2><p>O primeiro contato define o canal. Só entram empresas com 30 dias de observação completos. A receita por hora inclui prospecção, entrega e retrabalho.</p>'+
    (data.channels.length?'<div class="scroll"><table><thead><tr><th>Canal</th><th>Respostas</th><th>Aceites por oportunidade</th><th>Mediana até receber</th><th>Recebido</th><th>Por hora</th></tr></thead><tbody>'+
    data.channels.map(c=>'<tr><td>'+esc(c.channel)+'</td><td>'+ratio(c.replies,c.companies)+'</td><td>'+ratio(c.wins,c.quotes)+'</td><td>'+(c.median_days==null?'—':String(c.median_days).replace('.',',')+' dias')+'</td><td>'+brl(c.paid)+'</td><td>'+brl(c.hourly)+'</td></tr>').join('')+
    '</tbody></table></div><p class="muted">A mediana considera quem pagou. Amostras pequenas são descritivas. O traço indica que faltam dados para o cálculo.</p>':
    '<div class="task">Ainda não há empresas com 30 dias de histórico após o primeiro contato.</div>')+
    '<h2>Distribuição da carteira</h2><div class="scroll"><table><thead><tr><th>Etapa atual</th><th>Empresas</th><th>Participação</th></tr></thead><tbody>'+
    stages.map(s=>{const n=rows.filter(r=>r.stage===s).length;return n?'<tr><td>'+s+'</td><td>'+n+'</td><td><meter aria-label="Participação" value="'+n+'" max="'+rows.length+'"></meter>'+Math.round(n/rows.length*100)+'%</td></tr>':''}).join('')+'</tbody></table></div>'
}
function input(label,name,value='',type='text',opts=''){
  return '<label>'+label+(type==='area'?'<textarea rows="4" name="'+name+'">'+esc(value)+'</textarea>':
    '<input type="'+type+'" name="'+name+'" value="'+esc(value)+'" '+opts+'>')+'</label>'
}
function select(label,name,items){return '<label>'+label+'<select name="'+name+'">'+options(items)+'</select></label>'}
function dialog(title,html,action){
  $('heading').textContent=title
  $('fields').innerHTML=html
  $('error').textContent=''
  $('form').dataset.action=action
  $('modal').showModal()
}
function editForm(r){
  dialog('Editar ficha',input('Próxima ação','task',r.task)+input('Data da ação','due',r.due,'date')+
    input('Canal comercial','contact',r.contact)+input('Oferta','offer',r.offer)+input('Rascunho','draft',r.draft,'area'),'save')
}
function activity(r){
  const actions=['Nota','Tempo']
  if(!done(r)){
    if(r.stage==='Em revisão')actions.unshift('Pronto')
    else actions.unshift('Contato')
    if(r.first_touch)actions.push('Resposta')
    if(r.first_touch&&!r.booked)actions.push('Proposta')
    if(r.stage==='Proposta')actions.push('Aceite')
    if(!r.booked)actions.push('Perdido')
    actions.push('Não contatar')
  }
  if(r.booked>r.paid)actions.push('Pagamento')
  dialog('Registrar atividade',select('Atividade','action',actions)+'<div id="extra"></div>'+
    input('Data','day',data.today,'date','required max="'+data.today+'"')+input('Anotação','note','','area')+
    '<p class="muted">Registre apenas fatos ocorridos. Ao mudar de etapa, defina a próxima ação em Editar ficha.</p>','event')
  const picker=$('form').elements.action
  picker.onchange=()=>{
    const v=picker.value
    let html=''
    if(v==='Pronto')html='<p>Confirme que verificou a empresa, o canal comercial e o histórico de contatos.</p>'
    if(['Contato','Resposta'].includes(v))html=select('Canal','channel',channels)
    if(v==='Tempo')html=select('Trabalho','kind',['Prospecção','Entrega','Retrabalho'])+input('Minutos','minutes','','number','min="1" required')
    if(['Proposta','Pagamento'].includes(v))html=input('Valor em reais','amount','','number','step="0.01" min="0.01" required')
    if(v==='Aceite')html='<p>Confirmar a última proposta registrada de '+brl(r.latest_quote)+'?</p>'
    if(['Não contatar','Perdido'].includes(v))html='<p>A ficha será encerrada. Essa ação não pode ser desfeita pela interface.</p>'
    $('extra').innerHTML=html
  }
  picker.onchange()
}
async function post(payload){
  const res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
  const out=await res.json()
  if(!res.ok)throw Error(out.error||'Não foi possível salvar. Recarregue a página.')
  return out
}
function reset(){
  $('search').value=$('stage').value=$('source').value=''
  onlyDue=false
  render()
}
function sources(){
  const prior=$('source').value
  $('source').innerHTML='<option value="">Todas as origens</option>'+options([...new Set(data.rows.map(r=>r.source).filter(Boolean))])
  $('source').value=prior
}
function exportFile(){
  const keys=['name','city','segment','source','stage','task','due','offer','contact','site','link1','link2','evidence','draft','booked','paid','minutes']
  const header='empresa;cidade;segmento;origem;etapa;tarefa;data;oferta;canal_comercial;site;fonte_1;fonte_2;observacao;mensagem;contratado_centavos;recebido_centavos;minutos'
  const cell=v=>'"'+String(v??'').replace(/^([\s]*[=+@-])/,"'$1").replaceAll('"','""')+'"'
  const blob=new Blob(['\uFEFF'+[header,...filtered.map(r=>keys.map(k=>cell(r[k])).join(';'))].join('\r\n')],{type:'text/csv;charset=utf-8'})
  const a=document.createElement('a')
  a.download=(local?'carteira-privada-':'exemplo-')+data.today+'.csv'
  a.href=URL.createObjectURL(blob);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
async function init(){
  const res=await fetch(local?'/api':'example.json',{cache:'no-store'})
  if(!res.ok)throw Error()
  data=await res.json()
  $('mode').textContent=local?'Base local · Privada':'Dados fictícios · Somente leitura'
  $('stage').innerHTML+=options(stages)
  sources()
  $('list').onclick=e=>{
    if(e.target.id==='reset')return reset()
    const button=e.target.closest('[data-id]')
    if(!button)return
    selected=Number(button.dataset.id)
    for(const el of document.querySelectorAll('.lead'))el.setAttribute('aria-current',el===button)
    detail()
    scrollYBefore=window.scrollY
    $('desk').classList.add('open')
    if(matchMedia('(max-width:820px)').matches){window.scrollTo(0,0);$('back').focus()}
  }
  for(const id of ['stage','search','source'])$(id).oninput=render
  $('pending').onclick=()=>{onlyDue=!onlyDue;render()}
  $('export').onclick=exportFile
  for(const id of ['queue','report'])$(id).onclick=()=>{
    $('desk').hidden=id==='report';$('analysis').hidden=id==='queue'
    $('queue').setAttribute('aria-pressed',id==='queue');$('report').setAttribute('aria-pressed',id==='report')
    $('desk').classList.remove('open')
    if(id==='report')results()
  }
  if(local){
    $('backup').hidden=$('add').hidden=false
    $('backup').onclick=async()=>{try{toast('Cópia salva em '+(await post({action:'backup'})).path)}catch{toast('Falha ao criar cópia. Confira o servidor local.')}}
    $('add').onclick=()=>dialog('Nova empresa',input('Empresa','empresa','','text','required')+input('Cidade','cidade','','text','required')+
      input('Segmento','segmento')+input('Origem da pesquisa','origem')+input('Site','site','','url')+
      input('Canal comercial','canal_comercial')+input('Oferta','oferta')+input('Observação','observacao','','area'),'new')
    $('close').onclick=()=>$('modal').close()
    $('form').onsubmit=async e=>{
      e.preventDefault()
      const form=e.currentTarget
      const payload={id:selected,version:data.rows.find(r=>r.id===selected)?.version,action:form.dataset.action,...Object.fromEntries(new FormData(form))}
      if(payload.amount)payload.amount=Math.round(Number(payload.amount)*100)
      const submit=form.querySelector('[type=submit]')
      submit.disabled=true
      try{
        data=await post(payload);selected=data.selected
        $('modal').close();sources()
        if(payload.action==='new'||$('stage').value||onlyDue||$('search').value)reset()
        else render()
        if(payload.action==='new')$('desk').classList.add('open')
        document.querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest'})
        toast('Registro salvo na base local.')
      }catch(err){$('error').textContent=err.message}finally{submit.disabled=false}
    }
  }
  render()
}
init().catch(()=>{$('warning').textContent='Não foi possível abrir a base. Confira o servidor e recarregue a página.'})
