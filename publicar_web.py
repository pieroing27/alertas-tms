import json, sys, re, os, shutil, subprocess, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude")
import alertas_uva as A
HORAS_HISTORIAL = 48
aw = json.load(open("alertas_web.json"))
alertas = aw["rows"]
ots = json.load(open("ots_web.json"))["rows"]
hora = aw["meta"][0]["value"][:16]
hist = []
try:
 import cifrar, urllib.request
 try:
  txt = urllib.request.urlopen("https://raw.githubusercontent.com/pieroing27/alertas-tms/main/index.enc", timeout=60).read().decode()
 except Exception:
  shutil.rmtree("gh_prev", ignore_errors=True)
  subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/pieroing27/alertas-tms.git", "gh_prev"],
     check=True, capture_output=True, timeout=120)
  txt = open("gh_prev/index.enc").read()
 prev = cifrar.descifrar_texto(txt).decode("utf-8")
 m = re.search(r'<script type="application/json" id="datos">(.*?)</script>', prev, re.S)
 d0 = json.loads(m.group(1).replace("<\\/", "</"))
 if d0.get("corridas"):
  hist = d0["corridas"]
except Exception as e:
 print("AVISO: no se pudo leer el historial previo:", str(e)[:150])
shutil.rmtree("gh_prev", ignore_errors=True)
hist = [c for c in hist if c.get("hora") and c["hora"] != hora]
hist.append({"hora": hora, "alertas": alertas, "ots": ots})
lim = (dt.datetime.strptime(hora, "%Y-%m-%d %H:%M") - dt.timedelta(hours=HORAS_HISTORIAL)).strftime("%Y-%m-%d %H:%M")
hist = sorted([c for c in hist if c["hora"] >= lim], key=lambda c: c["hora"])
datos = json.dumps({"corridas": hist}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Alertas TMS UVA (público)</title>
<meta name="robots" content="noindex, nofollow, noarchive">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
/*__CSS__*/
.hist{max-height:300px;overflow-y:auto;padding-right:4px}.note.sub{margin-top:10px}.card.sec{gap:12px}</style>
<script>new MutationObserver(()=>{for(const e of document.querySelectorAll(".stack td:not([data-l])")){let t=0,o=e;for(;o=o.previousElementSibling;)t+=o.colSpan;e.dataset.l=e.closest("table").rows[0].cells[t]?.textContent||""}}).observe(document,{childList:!0,subtree:!0});</script>
</head>
<body>
<header class="top"><div>
<span class="brand"><svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#5b8fa8"/><path d="M16 7 5 26h22zM16 14v6" fill="none" stroke="#fff" stroke-width="2.4" stroke-linejoin="round"/></svg><span>TMS UVA<small>Alertas operativas</small></span></span>
<nav aria-label="Secciones"><a href="/" aria-current="page">Alertas</a><a href="/graficos">Gráficos</a><a href="/indicadores">Indicadores</a><a href="/indicadores#proyeccion">Proyección</a></nav>
</div></header>
<main>
<section>
<p class="eye">Control de transporte · Packing</p>
<h1>Alertas TMS UVA</h1>
<p class="lead" id="lead"></p>
<div class="fresh">
<span class="dot" id="dot"></span>
<span>Actualizado: <b id="gen">—</b> (hora Perú)</span>
<span class="age" id="age">—</span>
<span class="nxt">Cada hora (~min :45) · Próxima: <b id="nxt">—</b></span>
</div>
</section>
<section class="card">
<h2>Qué mostrar</h2>
<div class="filt">
<label>Corrida (con su cantidad de alertas)<select id="fr"></select></label>
<label>Día de la cita en packing<select id="fd"><option value="hoy">Hoy</option><option value="mañana">Mañana</option><option value="todos">Hoy y mañana</option></select></label>
</div>
<p class="note sub" id="nr" style="margin-bottom:0"></p>
</section>
<section class="kpis">
<div class="card kpi main"><p>Alertas activas</p><b id="k1">—</b></div>
<div class="card kpi"><p id="l2">OTs con cita hoy</p><b id="k2">—</b></div>
<div class="card kpi"><p>OTs con al menos 1 alerta</p><b id="k3">—</b></div>
<div class="card kpi"><p>Sin retransmisión GPS</p><b id="k4">—</b></div>
</section>
<section class="two">
<div class="card"><h2>Alertas por tipo</h2><p class="note">Toca una barra para filtrar la lista.</p><div class="bars" id="bt"></div></div>
<div class="card"><h2>Alertas por operador</h2><p class="note">Toca una barra para filtrar la lista.</p><div class="bars" id="bo"></div></div>
</section>
<section class="card solo-clas">
<h2>Alertas por corrida (últimas 48 h)</h2>
<p class="note">Cantidad de alertas de cada corrida para el día elegido. Toca una barra para ver esa corrida.</p>
<div class="bars hist" id="bh"></div>
</section>
<section class="card sec">
<h2>Detalle de alertas</h2><p class="note" id="nf" style="margin:0"></p>
<div class="filt">
<select id="ft" aria-label="Tipo de alerta"></select>
<select id="fo" aria-label="Operador"></select>
<input id="fq" type="search" placeholder="Buscar varios pedidos, BK o placas (coma o espacio)" aria-label="Buscar varios pedidos, BK o placas">
<button class="btn" id="fx" type="button">Quitar filtros</button>
</div>
<div class="scroll"><table class="stack" id="ta"><thead><tr><th>Tipo</th><th>Pedido</th><th>BK</th><th>Operador</th><th>Tracto</th><th>Cita packing</th><th>Detalle</th><th>Mapa</th></tr></thead><tbody></tbody></table></div>
</section>
<section class="card sec">
<h2 id="h2o">OTs con cita hoy</h2>
<p class="note" style="margin:0">Ordenadas por hora de cita. La etapa sale de los hitos de geocerca registrados en la corrida elegida.</p>
<div class="scroll"><table class="stack" id="to"><thead><tr><th>Pedido</th><th>BK</th><th>Operador</th><th>Tracto</th><th>Cita</th><th>Etapa</th><th>Contenedor</th><th>EIR</th><th>Cita puerto</th><th>GPS</th><th>Ubicación</th><th>Alertas</th></tr></thead><tbody></tbody></table></div>
</section>
</main>
<script type="application/json" id="datos">__DATOS__</script>
<script>{const t=JSON.parse(document.getElementById("datos").textContent).corridas||[],a=t=>document.getElementById(t),n=t=>String(t??"").replace(/[&<>"']/g,t=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[t])),e={run:t.length-1,dia:"hoy",tipo:"",opl:"",q:""},o=t=>`${t.slice(8,10)}/${t.slice(5,7)}`,s=t=>`${o(t)} ${t.slice(11,16)}`,l=(t,a)=>a.dia||(String(a.cita).slice(0,5)===o(t.hora)?"hoy":"mañana"),r=(t,a)=>(a||[]).filter(a=>"todos"===e.dia||l(t,a)===e.dia),i=t[t.length-1]||{hora:"",alertas:[],ots:[]},d=String(i.hora||"").match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/),c=d?Date.UTC(+d[1],+d[2]-1,+d[3],+d[4]+5,+d[5]):null;let p=i,$=[],u=[],g=[],h=[];const m=t=>{const a=new Map;for(const n of $){const e=a.get(n[t])||{k:n[t],icono:n.icono,orden:+n.orden,n:0};e.n++,a.set(n[t],e)}return[...a.values()].sort((t,a)=>a.n-t.n||t.orden-a.orden||String(t.k).localeCompare(String(a.k)))},f=t=>t<=75?"ok":t<=150?"warn":"bad",v=["Por iniciar","En alm. vacío","En ruta a planta","En planta","Salió de planta","En puerto"],k=()=>"hoy"===e.dia?"hoy":"mañana"===e.dia?"mañana":"hoy y mañana";function sel(){p=t[e.run]||i,$=r(p,p.alertas),u=r(p,p.ots),g=m("tipo"),h=m("operador"),e.tipo&&!g.some(t=>t.k===e.tipo)&&(e.tipo=""),e.opl&&!h.some(t=>t.k===e.opl)&&(e.opl="")}function frescura(){a("gen").textContent=d?`${d[3]}/${d[2]} ${d[4]}:${d[5]}`:"—";const t=a("age"),n=a("dot");if(t.className="age",n.className="dot",null!=c){const a=Math.max(0,Math.round((Date.now()-c)/6e4)),e=f(a);t.classList.add(e),n.classList.add(e);const o=a<60?`hace ${a} min`:`hace ${Math.floor(a/60)} h ${a%60} min`;t.textContent="ok"===e?o:`${o} · datos desactualizados`}const e=new Date(Date.now()-18e6),o=new Date(e);o.setUTCMinutes(45,0,0),o<=e&&o.setUTCHours(o.getUTCHours()+1),a("nxt").textContent=`${String(o.getUTCHours()).padStart(2,"0")}:45`}function resumen(){const n=u.filter(t=>+t.alertas>0).length;a("k1").textContent=$.length,a("k2").textContent=u.length,a("k3").textContent=n,a("k4").textContent=$.filter(t=>"SIN RETRANSMISIÓN"===t.tipo).length,a("l2").textContent=`OTs con cita ${k()}`,a("h2o").textContent=`OTs con cita ${k()}`;const o=g[0],l=e.run===t.length-1;a("lead").textContent=($.length?`${$.length} alertas activas en ${n} de ${u.length} OTs con cita en packing ${k()}. El bloque con más casos es ${o.icono} ${o.k} (${o.n}).`:`Sin alertas activas en las ${u.length} OTs con cita en packing ${k()}.`)+(l?"":` Estás viendo la corrida del ${s(p.hora)}, no la última.`),a("nr").textContent=`Corrida del ${s(p.hora)}${l?" (la última)":""}. Se guardan ${t.length} corridas de las últimas 48 h.`}function barras(t,o,s,l){const r=Math.max(1,...o.map(t=>t.n));a(t).innerHTML=o.length?o.map((t,a)=>`<button type="button" class="${e[s]?e[s]===t.k?"on":"off":""}" data-i="${a}" aria-pressed="${e[s]===t.k}"><span class="l" title="${n(l(t))}">${n(l(t))}</span><span class="trk"><span class="f" style="width:${(t.n/r*100).toFixed(1)}%"></span></span><span class="n">${t.n}</span></button>`).join(""):'<p class="empty">Sin alertas activas.</p>',a(t).querySelectorAll("button").forEach(t=>t.addEventListener("click",()=>{const a=o[+t.dataset.i].k;e[s]=e[s]===a?"":a,todo()}))}function historial(){const o=t.map((t,a)=>({i:a,hora:t.hora,n:r(t,t.alertas).length})).reverse(),l=Math.max(1,...o.map(t=>t.n));a("bh").innerHTML=o.map(a=>`<button type="button" class="${a.i===e.run?"on":""}" data-i="${a.i}" aria-pressed="${a.i===e.run}"><span class="l">${n(s(a.hora))}${a.i===t.length-1?" · última":""}</span><span class="trk"><span class="f" style="width:${(a.n/l*100).toFixed(1)}%"></span></span><span class="n">${a.n}</span></button>`).join(""),a("bh").querySelectorAll("button").forEach(t=>t.addEventListener("click",()=>{e.run=+t.dataset.i,todo()}))}function selects(){a("fr").innerHTML=t.map((t,a)=>({c:t,i:a})).reverse().map(({c:a,i:e})=>`<option value="${e}">${n(s(a.hora))} · ${r(a,a.alertas).length} alertas${e===t.length-1?" (última)":""}</option>`).join(""),a("fr").value=String(e.run),a("fd").value=e.dia,a("ft").innerHTML='<option value="">Todos los tipos</option>'+g.map(t=>`<option value="${n(t.k)}">${n(t.icono+" "+t.k)} (${t.n})</option>`).join(""),a("fo").innerHTML='<option value="">Todos los operadores</option>'+h.map(t=>`<option value="${n(t.k)}">${n(t.k)} (${t.n})</option>`).join(""),a("ft").value=e.tipo,a("fo").value=e.opl}const b=t=>{const a=Number(t.lat),n=Number(t.lng);return null!=t.lat&&null!=t.lng&&isFinite(a)&&isFinite(n)?`<a href="https://maps.google.com/?q=${a},${n}" target="_blank" rel="noopener">ver</a>`:""};function tablaAlertas(){const t=e.q.toUpperCase().split(/[\s,;]+/).map(x=>x.replace(/[^A-Z0-9]/g,"")).filter(Boolean),o=$.filter(a=>(!e.tipo||a.tipo===e.tipo)&&(!e.opl||a.operador===e.opl)&&(!t.length||t.some(x=>[a.pedido,a.bk,a.tracto].some(v=>String(v??"").toUpperCase().replace(/[^A-Z0-9]/g,"").includes(x))))).sort((t,a)=>+t.orden-+a.orden||String(t.operador).localeCompare(String(a.operador)));a("nf").textContent=o.length===$.length?`Mostrando las ${$.length} alertas.`:`Mostrando ${o.length} de ${$.length} alertas.`,a("ta").tBodies[0].innerHTML=o.length?o.map(t=>`<tr><td class="nw"><span class="chip ${+t.orden<=2?"b":+t.orden<=4?"w":""}">${n(t.icono+" "+t.tipo)}</span></td><td class="nw">${n(t.pedido)}</td><td class="nw">${n(t.bk)}</td><td class="nw">${n(t.operador)}</td><td class="nw">${n(t.tracto)}</td><td class="nw">${n(t.cita)}</td><td>${n(t.detalle)}</td><td>${b(t)}</td></tr>`).join(""):`<tr><td colspan="8" class="empty">${$.length?"Ninguna alerta coincide con los filtros.":"Sin alertas activas en esta corrida."}</td></tr>`}function tablaOts(){a("to").tBodies[0].innerHTML=u.length?u.map(t=>{const a=+t.alertas,e=b(t);return`<tr><td class="nw">${n(t.pedido)}</td><td class="nw">${n(t.bk)}</td><td class="nw">${n(t.operador)}</td><td class="nw">${n(t.tracto)}</td><td class="nw">${n(t.cita)}</td><td class="nw"><span class="pill" style="--c:var(--s${Math.max(0,v.indexOf(t.etapa))})">${n(t.etapa)}</span></td><td class="nw">${n(t.contenedor||"—")}</td><td class="nw"><span class="tag ${"Sí"===t.eir?"ok":"bad"}">${n(t.eir)}</span></td><td>${n(t.cita_puerto)}</td><td class="nw">${n(t.gps)}</td><td>${n(t.ubicacion)}${e?" · "+e:""}</td><td><span class="cnt ${a>0?"bad":""}">${a}</span></td></tr>`}).join(""):'<tr><td colspan="12" class="empty">No hay OTs con cita en este día.</td></tr>'}function todo(){sel(),resumen(),barras("bt",g,"tipo",t=>`${t.icono} ${t.k}`),barras("bo",h,"opl",t=>t.k),historial(),selects(),tablaAlertas(),tablaOts()}a("fr").addEventListener("change",t=>{e.run=+t.target.value,todo()}),a("fd").addEventListener("change",t=>{e.dia=t.target.value,todo()}),a("ft").addEventListener("change",t=>{e.tipo=t.target.value,todo()}),a("fo").addEventListener("change",t=>{e.opl=t.target.value,todo()}),a("fq").addEventListener("input",t=>{e.q=t.target.value,tablaAlertas()}),a("fx").addEventListener("click",()=>{e.tipo="",e.opl="",e.q="",a("fq").value="",todo()}),addEventListener("claude:export",t=>t.detail.setRows("#ta",$.map(t=>({Tipo:t.tipo,Pedido:t.pedido,BK:t.bk,Operador:t.operador,Tracto:t.tracto,"Cita packing":t.cita,Detalle:t.detalle})))),frescura(),todo();setInterval(frescura,3e4)}</script>
<script>/*__COMUN__*/</script>
<script>(()=>{
const T=window.TMS,$=id=>document.getElementById(id);
const data=JSON.parse($("datos").textContent).corridas||[];
const dayOf=(c,a)=>a.dia||(String(a.cita).slice(0,5)===c.hora.slice(8,10)+"/"+c.hora.slice(5,7)?"hoy":"mañana");
function cur(){const c=data[+$("fr").value]||data[data.length-1]||{hora:"",alertas:[],ots:[]},d=$("fd").value,f=a=>d==="todos"||dayOf(c,a)===d;return{c,al:(c.alertas||[]).filter(f),ots:(c.ots||[]).filter(f)}}
const hue=i=>`hsl(${(i*137.5)%360} 48% 52%)`;
const mapa=o=>o.lat!=null&&o.lng!=null&&isFinite(+o.lat)&&isFinite(+o.lng)?{html:`<a href="https://maps.google.com/?q=${+o.lat},${+o.lng}" target="_blank" rel="noopener">ver</a>`}:"";
const ETAPAS=["Por iniciar","En alm. vacío","En ruta a planta","En planta","Salió de planta","En puerto"];
/* resumen */
const res=document.createElement("section");res.className="three solo-res";res.id="res";
res.innerHTML='<div class="card"><h2>Alertas por tipo</h2><p class="note">Toca un sector para ver su detalle.</p><div class="don" id="r-tipo"></div></div><div class="card"><h2>Alertas por operador</h2><p class="note">Toca un sector para ver su detalle.</p><div class="don" id="r-opl"></div></div><div class="card"><h2>OTs por etapa</h2><p class="note">Toca un sector para ver sus OTs.</p><div class="don" id="r-etapa"></div></div>';
const pan=document.createElement("div");pan.id="r-panel";pan.className="solo-res";
document.querySelector(".kpis").after(res);res.after(pan);
/* eta */
const eta=document.createElement("section");eta.className="card sec";eta.id="eta";
eta.innerHTML='<h2>Llegadas por ETA a planta</h2><p class="note" style="margin:0">Unidades que aún no llegan a planta, según el ETA del GPS (OTs con cita hoy y mañana). Elige un rango de horas, por ejemplo de 17:00 a 18:00, o usa los atajos.</p><div class="filt"><label>Desde<select id="e-d"></select></label><label>Hasta<select id="e-h"></select></label></div><div class="chips" id="e-chips"></div><p class="note" id="e-n" style="margin:0"></p><div class="don" id="e-don"></div><div class="solo-det" id="e-tb"></div>';
$("ta").closest("section").after(eta);
for(let h=0;h<24;h++)$("e-d").add(new Option(String(h).padStart(2,"0")+":00",h));
for(let h=1;h<=24;h++)$("e-h").add(new Option(String(h).padStart(2,"0")+":00",h));
$("e-d").value=0;$("e-h").value=24;
const CH=[["Hasta 16:00",0,16],["Hasta 17:00",0,17],["Hasta 18:00",0,18],["Después de 18:00",18,24],["Todo el día",0,24]];
$("e-chips").innerHTML=CH.map((c,i)=>`<button type="button" class="btn" data-i="${i}" aria-pressed="false">${c[0]}</button>`).join("");
$("e-chips").addEventListener("click",ev=>{const b=ev.target.closest("button");if(!b)return;const c=CH[+b.dataset.i];$("e-d").value=c[1];$("e-h").value=c[2];renderEta()});
$("e-d").onchange=$("e-h").onchange=()=>renderEta();
let OV={};
const E=o=>OV[o.pedido]&&OV[o.pedido].eta?OV[o.pedido].eta:(o.eta_iso||"");
function renderEta(){
 const c=cur().c,ots=c.ots||[],d=+$("e-d").value,h=+$("e-h").value,day=c.hora.slice(0,10);
 [...$("e-chips").children].forEach((b,i)=>b.setAttribute("aria-pressed",CH[i][1]===d&&CH[i][2]===h));
 const base=ots.filter(o=>E(o)&&["Por iniciar","En alm. vacío","En ruta a planta"].includes(o.etapa));
 const hoyR=base.filter(o=>E(o).slice(0,10)===day),otra=base.length-hoyR.length;
 if(d>=h){$("e-n").textContent="El rango no es válido: «Desde» debe ser menor que «Hasta».";$("e-don").replaceChildren();$("e-tb").innerHTML="";return}
 const mins=o=>+E(o).slice(11,13)*60+ +E(o).slice(14,16);
 const inR=hoyR.filter(o=>mins(o)>=d*60&&mins(o)<=h*60).sort((a,b)=>E(a).localeCompare(E(b)));
 $("e-n").textContent=`${inR.length} unidad${inR.length===1?"":"es"} con ETA entre ${String(d).padStart(2,"0")}:00 y ${String(h).padStart(2,"0")}:00 del ${c.hora.slice(8,10)}/${c.hora.slice(5,7)}.`+(otra?` Hay ${otra} más con ETA en otra fecha, no incluidas.`:"");
 const segs=[];for(let x=d;x<h;x++){const rr=inR.filter(o=>+E(o).slice(11,13)===x);if(rr.length)segs.push({k:`${String(x).padStart(2,"0")}:00 a ${String(x+1).padStart(2,"0")}:00`,n:rr.length,c:hue(x*2.1),h:x})}
 T.donut($("e-don"),segs,inR.length,s=>{$("e-d").value=s.h;$("e-h").value=s.h+1;renderEta()});
 const man=o=>OV[o.pedido]&&OV[o.pedido].eta;
 $("e-tb").innerHTML=T.table(["Pedido","Operador","Tracto","Cita","ETA","Velocidad","Etapa","ETA manual","Mapa"],inR.map(o=>[o.pedido,o.operador,o.tracto||"—",o.cita,E(o).slice(11,16)+(man(o)?" (manual)":""),o.vel!=null&&isFinite(+o.vel)?Math.round(+o.vel)+" km/h":"s/d",o.etapa,{html:`<span class="etam"><input type="datetime-local" data-p="${T.esc(o.pedido)}" value="${T.esc(E(o))}" aria-label="ETA manual de ${T.esc(o.pedido)}"><button type="button" class="btn" data-a="g" data-p="${T.esc(o.pedido)}">Guardar</button>${man(o)?`<button type="button" class="btn" data-a="q" data-p="${T.esc(o.pedido)}">Quitar</button>`:""}</span>`},mapa(o)]),"Ninguna unidad con ETA en este rango.");
}
async function enviarEta(p,eta){
 const n=$("e-n"),prev=n.textContent;n.textContent="Guardando…";
 try{
  const r=await fetch("/api/eta",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({pedido:p,eta})});
  const j=await r.json().catch(()=>({}));
  if(!r.ok){n.textContent=j.error||"No se pudo guardar.";return}
  OV=j.eta||{};renderEta();$("e-n").textContent=(eta?`ETA manual de ${p} guardado: ${eta.slice(11,16)}. `:`ETA manual de ${p} quitado. `)+$("e-n").textContent;
 }catch(e){n.textContent="No se pudo guardar. Revisa tu conexión."}
}
$("e-tb").addEventListener("click",ev=>{
 const b=ev.target.closest("button[data-a]");if(!b)return;
 const p=b.dataset.p;
 if(b.dataset.a==="q")return enviarEta(p,"");
 const i=[...$("e-tb").querySelectorAll("input[data-p]")].find(x=>x.dataset.p===p);
 if(!i||!i.value){$("e-n").textContent="Escribe una fecha y hora de ETA antes de guardar.";return}
 enviarEta(p,i.value);
});
if(location.protocol==="https:")fetch("/api/eta",{credentials:"same-origin"}).then(r=>r.ok?r.json():null).then(j=>{if(j&&j.eta){OV=j.eta;renderEta()}}).catch(()=>{});
function setSel(id,v){const s=$(id);s.value=v;s.dispatchEvent(new Event("change"));T.setVista("detalle");$("ta").scrollIntoView({behavior:"smooth",block:"start"})}
function count(list,key){const m=new Map();for(const a of list){let e=m.get(a[key]);if(!e){e={k:a[key],n:0,o:+a.orden||0};m.set(a[key],e)}e.n++}return[...m.values()].sort((a,b)=>b.n-a.n||a.o-b.o)}
function renderRes(){
 const{al,ots}=cur();
 T.donut($("r-tipo"),count(al,"tipo").map(s=>({...s,c:hue(s.o)})),null,s=>setSel("ft",s.k));
 T.donut($("r-opl"),count(al,"operador").map((s,i)=>({...s,c:hue(i*1.7)})),null,s=>setSel("fo",s.k));
 const segs=ETAPAS.map((k,i)=>({k,n:0,c:`var(--s${i})`,rows:[]}));
 for(const o of ots){const s=segs[Math.max(0,ETAPAS.indexOf(o.etapa))];s.n++;s.rows.push(o)}
 T.donut($("r-etapa"),segs,ots.length,s=>{pan.innerHTML=`<section class="card sec"><h2>OTs en etapa: ${T.esc(s.k)} (${s.rows.length})</h2>`+T.table(["Pedido","BK","Operador","Tracto","Cita","Alertas","Mapa"],s.rows.map(o=>[o.pedido,o.bk||"—",o.operador,o.tracto||"—",o.cita,o.alertas,mapa(o)]),"Sin OTs.")+'<button class="btn" id="r-x" type="button" style="align-self:flex-start">Cerrar detalle</button></section>';$("r-x").onclick=()=>{pan.innerHTML=""}});
}

/* ejecutiva: kpis, severidad, tendencia */
document.documentElement.dataset.tieneEjec="1";
const SEV=t=>{t=String(t).toUpperCase();return/NO LLEG|RIESGO DE CITA|EN PISCO SIN CONTENEDOR|PLACA DUPLICADA/.test(t)?0:/VAC.O SIN EIR|VAC.O SIN CONTENEDOR|SIN UNIDAD/.test(t)?2:1};
const SN=["Crítico","Atención","Informativo"],SC=["var(--bd)","var(--s3)","var(--s1)"];
const sevCnt=l=>{const r=[0,0,0];for(const a of l)r[SEV(a.tipo)]++;return r};
const ex=document.createElement("section");ex.id="ejec";ex.className="solo-ejec";ex.style.cssText="display:grid;gap:12px";
document.querySelector(".kpis").classList.add("solo-clas");document.querySelector(".kpis").before(ex);
const stat=(v,w,b)=>v>=b?"s-bad":v>=w?"s-warn":"s-ok";
const dlt=(n,p,txt)=>{if(p==null)return'<span class="dl">sin corrida previa</span>';const d=n-p;return`<span class="dl ${d>0?"up":d<0?"dn":""}">${d>0?"▲ +"+d:d<0?"▼ "+d:"= sin cambio"} vs corrida previa</span>`};
function met(i){const c=data[i];if(!c)return null;const d=$("fd").value,f=a=>d==="todos"||dayOf(c,a)===d,al=(c.alertas||[]).filter(f),ots=(c.ots||[]).filter(f),s=sevCnt(al);
 return{cr:s[0],at:s[1],tot:al.length,ots:ots.length,con:ots.filter(o=>+o.alertas>0).length,gps:al.filter(a=>/RETRANSMISI/i.test(a.tipo)).length,tar:al.filter(a=>/LLEGADA TARD/i.test(a.tipo)).length}}
function renderEjec(){
 const i=Math.min(Math.max(0,+$("fr").value||0),data.length-1),m=met(i);if(!m)return;const p=i>0?met(i-1):null;
 const st=m.cr>=4?"s-bad":(m.cr>=1||m.at>=6)?"s-warn":"s-ok",tx={"s-ok":"Normal","s-warn":"Atención","s-bad":"Crítico"}[st];
 const pc=m.ots?Math.round(100*m.con/m.ots):0;
 const K=(l,v,cl,d,sub)=>`<div class="card kpi ${cl}"><p>${l}</p><b>${v}</b>${d}${sub?`<small>${sub}</small>`:""}</div>`;
 ex.innerHTML=`<div class="card ban ${st}"><span>Estado operativo: ${tx}</span><small>${m.cr} crítica${m.cr===1?"":"s"} · ${m.at} de atención · corrida ${data[i].hora.slice(8,10)}/${data[i].hora.slice(5,7)} ${data[i].hora.slice(11,16)}</small></div><div class="ejk">`+
 K("Alertas críticas",m.cr,stat(m.cr,1,4),dlt(m.cr,p&&p.cr))+K("Alertas totales",m.tot,"",dlt(m.tot,p&&p.tot))+
 K("OTs con alerta",pc+"%",pc>=50?"s-bad":pc>=25?"s-warn":"s-ok",dlt(m.con,p&&p.con),m.con+" de "+m.ots+" OTs")+
 K("Sin retransmisión GPS",m.gps,stat(m.gps,1,4),dlt(m.gps,p&&p.gps))+K("Llegadas tardías (ETA>18:00)",m.tar,"",dlt(m.tar,p&&p.tar))+"</div>";
}
const pr=document.createElement("section");pr.id="prio";pr.className="card sec solo-ejec";$("ta").closest("section").before(pr);
const TH0=$("ta").tHead.innerHTML;let tabBusy=false;
let obsT;function tablaDocs(){
 if(tabBusy)return;tabBusy=true;obsT&&obsT.disconnect();
 try{
  const ft=$("ft"),op=ft.selectedOptions[0]?ft.selectedOptions[0].textContent:"",th=$("ta").tHead;
  if(!/DOCUMENTACIÓN VENCIDA/.test(op)){if(th.innerHTML!==TH0)th.innerHTML=TH0;return}
  const ped=new Set([...$("ta").tBodies[0].rows].map(r=>r.cells[1]&&r.cells[1].textContent.trim()));
  const rows=[];
  cur().al.filter(a=>a.tipo==="DOCUMENTACIÓN VENCIDA"&&ped.has(a.pedido)).forEach(a=>(a.docs||[]).forEach(x=>rows.push([a.pedido,a.bk||"—",a.operador,a.cita,a.tracto||"—",a.carreta||"—",x.de==="Conductor"?x.nom:(a.conductor||"—"),x.de==="Conductor"?x.dni:(a.dni||"—"),x.de,x.de==="Conductor"?x.nom:x.id,x.doc,x.f])));
  const H=["Pedido","BK","Operador","Cita packing","Tracto","Carreta","Conductor","DNI","Vencido de","Placa / persona","Documento vencido","Venció"];
  th.innerHTML="<tr>"+H.map(h=>"<th>"+T.esc(h)+"</th>").join("")+"</tr>";
  const tb=$("ta").tBodies[0];tb.replaceChildren();
  if(!rows.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=H.length;td.className="empty";td.textContent="Sin documentación vencida.";tr.append(td);tb.append(tr)}
  rows.forEach(r=>{const tr=document.createElement("tr");r.forEach((v,i)=>{const td=document.createElement("td");td.textContent=v;td.dataset.l=H[i];td.className="nw";if(i===10)td.style.fontWeight="600";tr.append(td)});tb.append(tr)});
 }finally{tabBusy=false;obsT.observe($("ta"),{childList:true,subtree:true})}
}
obsT=new MutationObserver(tablaDocs);tablaDocs();
function renderPrio(){
 const{al}=cur(),s=sevCnt(al),top=al.filter(a=>SEV(a.tipo)===0),usar=top.length?top:al.filter(a=>SEV(a.tipo)===1);
 pr.innerHTML='<h2>Prioridad de atención</h2><div class="sev3">'+SN.map((n,k)=>`<div class="card" style="border-top:4px solid ${SC[k]}"><b>${s[k]}</b>${n}</div>`).join("")+`</div><p class="note" style="margin:0">${top.length?"Alertas críticas a atender primero.":"No hay alertas críticas; se muestran las de atención."}</p>`+
 T.table(["Severidad","Tipo","Pedido","Operador","Tracto","Cita","Detalle","Mapa"],usar.slice(0,15).map(a=>[{html:`<span class="chip ${SEV(a.tipo)===0?"b":SEV(a.tipo)===1?"w":""}">${SN[SEV(a.tipo)]}</span>`},a.tipo,a.pedido,a.operador,a.tracto||"—",a.cita,a.detalle,mapa(a)]),"Sin alertas.")+(usar.length>15?`<p class="note" style="margin:0">Se muestran 15 de ${usar.length}; el resto está en el detalle.</p>`:"");
}
function recolor(){for(const tr of document.querySelectorAll("#ta tbody tr")){const ch=tr.querySelector(".chip");if(!ch)continue;const k=SEV(ch.textContent);ch.classList.remove("b","w");if(k===0)ch.classList.add("b");else if(k===1)ch.classList.add("w")}}
new MutationObserver(recolor).observe($("ta"),{childList:true,subtree:true});recolor();
const rs=document.createElement("div");rs.className="card";rs.innerHTML='<h2>Alertas por severidad</h2><p class="note">Toca un sector para ver su lista.</p><div class="don" id="r-sev"></div>';$("r-etapa").closest(".card").after(rs);
function renderSev(){const{al}=cur(),s=sevCnt(al);T.donut($("r-sev"),SN.map((k,j)=>({k,n:s[j],c:SC[j],j})),al.length,g=>{const rows=al.filter(a=>SEV(a.tipo)===g.j);pan.innerHTML=`<section class="card sec"><h2>Alertas ${g.k.toLowerCase()}s (${rows.length})</h2>`+T.table(["Tipo","Pedido","Operador","Tracto","Cita","Detalle","Mapa"],rows.map(a=>[a.tipo,a.pedido,a.operador,a.tracto||"—",a.cita,a.detalle,mapa(a)]),"Sin alertas.")+'<button class="btn" id="r-x" type="button" style="align-self:flex-start">Cerrar detalle</button></section>';$("r-x").onclick=()=>{pan.innerHTML=""}})}
const tr=document.createElement("section");tr.id="trend";tr.className="card sec trend solo-ejec";pr.after(tr);
function renderTrend(){
 const i0=Math.max(0,+$("fr").value||0),N=data.length,cut=new Date(data[N-1].hora.replace(" ","T")+"Z").getTime()-48*36e5,idx=[];
 for(let k=0;k<N;k++){if(new Date(data[k].hora.replace(" ","T")+"Z").getTime()>=cut)idx.push(k)}
 const ms=idx.map(met),mx=Math.max(4,...ms.map(m=>m.cr+m.at+(m.tot-m.cr-m.at))),W=900,H=220,L=34,B=26,bw=(W-L)/Math.max(1,idx.length),NS="http://www.w3.org/2000/svg";
 let g=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Alertas por corrida, últimas 48 horas">`;
 for(let t=0;t<=4;t++){const y=10+(H-B-10)*(1-t/4);g+=`<line x1="${L}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--ln)"/><text x="${L-6}" y="${y+4}" text-anchor="end">${Math.round(mx*t/4)}</text>`}
 const stepL=Math.ceil(idx.length/10);
 idx.forEach((k,j)=>{const m=ms[j],inf=m.tot-m.cr-m.at,x=L+j*bw,h=v=>(H-B-10)*v/mx;let y=H-B;const sel=k===i0;
  g+=`<g class="bar" data-k="${k}" tabindex="0" role="button"><title>${data[k].hora.slice(8,10)}/${data[k].hora.slice(5,7)} ${data[k].hora.slice(11,16)} · ${m.cr} críticas, ${m.at} atención, ${inf} informativas</title><rect x="${x}" y="10" width="${bw}" height="${H-B-10}" fill="transparent"/>`;
  [[m.cr,SC[0]],[m.at,SC[1]],[inf,SC[2]]].forEach(([v,c])=>{if(v>0){y-=h(v);g+=`<rect x="${x+1}" y="${y}" width="${Math.max(1,bw-2)}" height="${h(v)}" fill="${c}"${sel?' class="sel"':""}/>`}});
  g+=`</g>`;if(j%stepL===0)g+=`<text x="${x}" y="${H-8}">${data[k].hora.slice(11,16)}</text>`});
 g+="</svg>";
 tr.innerHTML=`<h2>Tendencia de alertas (últimas 48 h)</h2><p class="note" style="margin:0">Alertas por corrida: <b style="color:var(--bd)">■</b> crítico <b style="color:var(--s3)">■</b> atención <b style="color:var(--s1)">■</b> informativo. Toca una barra para ver esa corrida.</p>`+g;
}
tr.addEventListener("click",ev=>{const b=ev.target.closest(".bar");if(!b)return;$("fr").value=b.dataset.k;$("fr").dispatchEvent(new Event("change"))});
tr.addEventListener("keydown",ev=>{if((ev.key==="Enter"||ev.key===" ")&&ev.target.closest&&ev.target.closest(".bar")){ev.preventDefault();ev.target.closest(".bar").dispatchEvent(new Event("click",{bubbles:true}))}});
$("fd").addEventListener("change",()=>{renderEjec();renderPrio();renderSev();renderTrend()});

/* buscador de OTs: varios valores a la vez */
const BF=[["todos","Todos los campos",null],["pedido","Pedido",["pedido"]],["bk","Booking",["bk"]],["placa","Placa (tracto o carreta)",["tracto","carreta"]],["contenedor","Contenedor",["contenedor"]],["naviera","Naviera",["naviera"]],["operador","Operador",["operador"]],["conductor","Conductor",["conductor"]]];
const ALLF=["pedido","bk","tracto","carreta","contenedor","naviera","operador","conductor"];
const nz=v=>String(v??"").toUpperCase().replace(/[^A-Z0-9]/g,"");
const bs=document.createElement("section");bs.className="card sec";bs.id="bus";bs.dataset.t="Buscador de OTs";
bs.innerHTML='<h2>Buscador de OTs</h2><p class="note" style="margin:0">Pega varios valores a la vez (uno por línea, o separados por coma o espacio, por ejemplo una columna de Excel): pedidos, bookings, placas, contenedores, navieras, operadores o conductores. Busca entre todas las OTs de la corrida elegida (hoy y mañana). No importan mayúsculas ni guiones.</p><div class="filt"><label>Buscar en<select id="b-f"></select></label><label class="chk"><input type="checkbox" id="b-ex"> Coincidencia exacta</label></div><textarea id="b-q" rows="3" placeholder="Ej.: Y400-18807, 282824150, BVZ-723 MSC" aria-label="Valores a buscar" style="width:100%;box-sizing:border-box;font:inherit;padding:8px 10px;border:1px solid var(--bd,#ccc);border-radius:8px;resize:vertical"></textarea><div><button class="btn" id="b-x" type="button">Limpiar búsqueda</button></div><p class="note" id="b-n" style="margin:0" role="status"></p><div id="b-r"></div>';
document.querySelector("main > .card").after(bs);
$("b-f").innerHTML=BF.map(([k,n])=>`<option value="${k}">${n}</option>`).join("");
function renderBus(){
 const raw=$("b-q").value,toks=[...new Set(raw.split(/[\s,;]+/).map(nz).filter(Boolean))],out=$("b-r"),n=$("b-n");
 if(!toks.length){n.textContent="Escribe o pega uno o más valores para buscar.";out.innerHTML="";return}
 const fl=(BF.find(x=>x[0]===$("b-f").value)||BF[0])[2]||ALLF,ex=$("b-ex").checked,ots=cur().c.ots||[],hit=new Set(),rows=[];
 const ok=(v,t)=>{v=nz(v);return v&&(ex?v===t:v.includes(t))};
 for(const o of ots){let m=false;for(const t of toks){if(fl.some(f=>ok(o[f],t))){hit.add(t);m=true}}if(m)rows.push(o)}
 const miss=toks.filter(t=>!hit.has(t));
 n.textContent=`${rows.length} OT${rows.length===1?"":"s"} encontrada${rows.length===1?"":"s"} con ${toks.length} valor${toks.length===1?"":"es"} buscado${toks.length===1?"":"s"}.`+(miss.length?` Sin resultado: ${miss.join(", ")}.`:"");
 out.innerHTML=T.table(["Pedido","BK","Operador","Naviera","Tracto","Carreta","Conductor","Contenedor","Cita","Etapa","Alertas","Mapa"],rows.sort((a,b)=>String(a.cita_iso||a.cita).localeCompare(String(b.cita_iso||b.cita))).map(o=>[o.pedido,o.bk||"—",o.operador,o.naviera||"—",o.tracto||"—",o.carreta||"—",o.conductor||"—",o.contenedor||"—",o.cita,o.etapa,o.alertas,mapa(o)]),"Ninguna OT coincide con lo buscado.");
}
/* mapa de unidades */
const ms=document.createElement("section");ms.className="card sec";ms.id="mapa";ms.dataset.t="Mapa de unidades";
ms.innerHTML='<h2>Mapa de unidades</h2><p class="note" style="margin:0" id="m-n"></p><div id="m-box"></div>';
bs.after(ms);const MAP=T.mapaInit($("m-box"));
function renderMapa(){const{ots}=cur(),r=MAP.set(ots);$("m-n").textContent=`${r.con} unidad${r.con===1?"":"es"} en el mapa según la última posición del GPS (las OTs que muestra «Qué mostrar»).`+(r.sin?` ${r.sin} sin coordenadas.`:"")+" Rueda del mouse o botones para acercar; arrastra para mover."}
$("b-q").addEventListener("input",renderBus);$("b-f").addEventListener("change",renderBus);$("b-ex").addEventListener("change",renderBus);
$("b-x").onclick=()=>{$("b-q").value="";renderBus();$("b-q").focus()};
function all(){pan.innerHTML="";renderBus();renderMapa();renderRes();renderEta();renderEjec();renderPrio();renderSev();renderTrend();recolor()}
new MutationObserver(all).observe($("nr"),{childList:true});
all();
{const mn=document.querySelector("main");T.layout(mn,"alertas",e=>e===mn.firstElementChild||/solo-(res|ejec)/.test(e.className))}
})();</script>
</body>
</html>
"""
html = HTML.replace("/*__CSS__*/", open(os.path.join(AQUI, "estilo.css"), encoding="utf-8").read()).replace("/*__COMUN__*/", open(os.path.join(AQUI, "comun.js"), encoding="utf-8").read()).replace("__DATOS__", datos)
prohibidos = [A.API_KEY, A.TG_TOKEN, A.TG_TOKEN.split(":")[-1], A.BASE, "tmscontrolvg", "api.telegram.org", "x-api-key"]
encontrados = [p for p in prohibidos if p and p.lower() in html.lower()]
if encontrados:
 sys.exit("BLOQUEADO: publico.html contiene datos sensibles del API; no se publica")
open("publico.html", "w", encoding="utf-8").write(html)
print(f"publico.html: {len(alertas)} alertas, {len(ots)} OTs, {len(hist)} corridas en el historial")
