(()=>{
const T=window.TMS={};
const ls=(k,v)=>{try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}};
T.esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
T.act=(el,fn)=>{el.classList.add("clk");el.tabIndex=0;el.setAttribute("role","button");el.addEventListener("click",fn);el.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();fn()}})};
T.table=(cols,rows,empty)=>{
 const c=x=>x&&x.html!==undefined?x.html:T.esc(x);
 if(!rows.length)return `<p class="empty">${T.esc(empty||"Sin datos.")}</p>`;
 return `<div class="scroll"><table class="stack"><thead><tr>${cols.map(h=>`<th>${T.esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((x,i)=>`<td class="nw" data-l="${T.esc(cols[i])}">${c(x)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
};
T.donut=(el,segs,center,fn)=>{
 el.replaceChildren();
 const sum=segs.reduce((a,s)=>a+s.n,0);
 if(!sum){const p=document.createElement("p");p.className="empty";p.textContent="Sin datos con estos filtros.";el.append(p);return}
 const NS="http://www.w3.org/2000/svg",svg=document.createElementNS(NS,"svg");
 svg.setAttribute("viewBox","0 0 200 200");svg.setAttribute("role","group");
 svg.setAttribute("aria-label","Gráfico de anillo: "+segs.filter(s=>s.n).map(s=>`${s.k} ${s.n}`).join(", "));
 const P=(r,a)=>[100+r*Math.cos(a),100+r*Math.sin(a)];
 let a0=-Math.PI/2;
 for(const s of segs){
  if(!s.n)continue;
  const a1=a0+2*Math.PI*Math.min(s.n/sum,.99999),big=a1-a0>Math.PI?1:0;
  const [x1,y1]=P(92,a0),[x2,y2]=P(92,a1),[x3,y3]=P(58,a1),[x4,y4]=P(58,a0);
  const p=document.createElementNS(NS,"path");
  p.setAttribute("d",`M${x1},${y1}A92,92 0 ${big} 1 ${x2},${y2}L${x3},${y3}A58,58 0 ${big} 0 ${x4},${y4}Z`);
  p.style.fill=s.c;p.style.stroke="var(--sf)";p.style.strokeWidth="2px";
  p.setAttribute("aria-label",`${s.k}: ${s.n}`);
  if(fn)T.act(p,()=>fn(s));
  svg.append(p);a0=a1;
 }
 const t=document.createElementNS(NS,"text");
 t.setAttribute("x",100);t.setAttribute("y",108);t.setAttribute("text-anchor","middle");
 t.style.cssText="font:700 28px Poppins,system-ui,sans-serif;fill:var(--ik);pointer-events:none";
 t.textContent=center!=null?center:sum;svg.append(t);el.append(svg);
 const ul=document.createElement("ul");ul.className="leg";
 for(const s of segs){
  const li=document.createElement("li"),i=document.createElement("i"),sp=document.createElement("span"),b=document.createElement("b");
  i.style.background=s.c;sp.textContent=s.k;sp.title=s.k;b.textContent=`${s.n} · ${(100*s.n/sum).toFixed(1)}%`;
  li.append(i,sp,b);if(fn&&s.n)T.act(li,()=>fn(s));ul.append(li);
 }
 el.append(ul);
};
const top=document.querySelector(".top div"),nav=top&&top.querySelector("nav");
if(!top)return;
const bar=document.createElement("span");bar.className="ctlbar";
bar.innerHTML='<span class="grp" role="group" aria-label="Tamaño de letra"><button type="button" id="fs-m" aria-label="Reducir tamaño de letra">A−</button><button type="button" id="fs-r" aria-label="Tamaño de letra normal">A</button><button type="button" id="fs-p" aria-label="Aumentar tamaño de letra">A+</button></span><button type="button" id="pz" class="rfb" hidden title="Ocultar gráficos o cambiar su orden">Personalizar</button><button type="button" id="rf" class="rfb" title="Vuelve a cargar los datos ya publicados. No ejecuta la consulta al API. Máximo 5 por hora.">Recargar datos</button><span class="rfm" id="rfm" role="status"></span>';
top.insertBefore(bar,nav);
if(location.protocol==="https:"){const o=document.createElement("a");o.href="/api/logout";o.textContent="Salir";o.className="salir";o.style.cssText="color:#fff;opacity:.85;font-size:12.5px;font-weight:600;text-decoration:none;padding:6px 10px;border:1px solid #ffffff59;border-radius:6px";bar.append(o)}
const $=id=>document.getElementById(id);
const sizes=[.85,1,1.15,1.3,1.5];
let fi=Number(ls("tms_fs")??1);if(!(fi>=0&&fi<sizes.length))fi=1;
function font(){const m=document.querySelector("main");if(m)m.style.zoom=sizes[fi];$("fs-m").disabled=fi===0;$("fs-p").disabled=fi===sizes.length-1;$("fs-r").textContent=Math.round(sizes[fi]*100)+"%";}
$("fs-m").onclick=()=>{fi=Math.max(0,fi-1);ls("tms_fs",fi);font()};
$("fs-p").onclick=()=>{fi=Math.min(sizes.length-1,fi+1);ls("tms_fs",fi);font()};
$("fs-r").onclick=()=>{fi=1;ls("tms_fs",fi);font()};
font();
T.setVista=()=>{document.documentElement.dataset.vista="detalle"};T.setEjec=()=>{document.documentElement.dataset.ejec="no"};T.setVista();T.setEjec();
const pp_=location.pathname.replace(/\/$/,"");const pagina=pp_==="/graficos"?"graficos":pp_==="/indicadores"?"indicadores":"index";
$("rf").textContent="Actualizar ahora";
$("rf").title="Consulta el API del TMS en este momento (puede tardar hasta 1 minuto). Sin límite de actualizaciones.";
$("rf").onclick=async()=>{
 const b=$("rf"),m=$("rfm");b.disabled=true;m.textContent="Consultando el API del TMS… puede tardar hasta 1 minuto.";
 try{
  const r=await fetch("/api/refresh?p="+pagina,{credentials:"same-origin",cache:"no-store"});
  if(r.status===401){location.reload();return}
  if(!r.ok){m.textContent=await r.text();b.disabled=false;return}
  const q=r.headers.get("X-Refresh-Quedan"),l=r.headers.get("X-Refresh-Limite"),html=await r.text();
  try{sessionStorage.setItem("tms_live",JSON.stringify({t:Date.now(),q,l}))}catch(e){}
  document.open();document.write(html);document.close();
 }catch(e){m.textContent="No se pudo actualizar. Revisa tu conexión e intenta de nuevo.";b.disabled=false}
};
try{const v=JSON.parse(sessionStorage.getItem("tms_live")||"null");if(v&&Date.now()-v.t<30000){const d=new Date(Date.now()-18e6),hh=String(d.getUTCHours()).padStart(2,"0")+":"+String(d.getUTCMinutes()).padStart(2,"0");const m=$("rfm");m.textContent=`Actualizado en vivo a las ${hh}.`;sessionStorage.removeItem("tms_live")}}catch(e){}

T.layout=(cont,key,skip)=>{
 if(!cont)return;key="tms_lay_"+key;
 const kids=()=>[...cont.children].filter(e=>!e.matches("script,style")&&!(skip&&skip(e)));
 kids().forEach((e,i)=>{if(e.dataset.w)return;const d=e.id?e:e.querySelector("[id]");e.dataset.w=(d&&d.id)||("w"+i)});
 const ws=()=>kids().filter(e=>e.dataset.w);
 const title=e=>{const h=e.querySelector("h2,summary");return (e.dataset.t||(h&&h.textContent)||"Indicadores").trim()};
 let st={};try{st=JSON.parse(ls(key)||"{}")||{}}catch(e){}
 const save=()=>ls(key,JSON.stringify({o:ws().map(w=>w.dataset.w),h:ws().filter(w=>w.hidden).map(w=>w.dataset.w)}));
 const all=ws();
 if(all.length){
  const end=document.createComment("");all[all.length-1].after(end);
  const ord=(st.o||[]),idx=w=>{const i=ord.indexOf(w.dataset.w);return i<0?1e6+all.indexOf(w):i};
  [...all].sort((a,b)=>idx(a)-idx(b)).forEach(w=>cont.insertBefore(w,end));end.remove();
 }
 const hid=new Set(st.h||[]);all.forEach(w=>{w.hidden=hid.has(w.dataset.w)});
 all.forEach(w=>{
  const tb=document.createElement("div");tb.className="wtb";
  tb.innerHTML='<button type="button" class="wgrip" title="Arrastra para mover (o mantén presionado el título)" aria-label="Mover">⠿</button><button type="button" class="whide" title="Ocultar este gráfico" aria-label="Ocultar">✕</button>';
  w.append(tb);w._tb=tb;new MutationObserver(()=>{if(w._tb.parentNode!==w)w.append(w._tb)}).observe(w,{childList:true});
  tb.querySelector(".whide").onclick=()=>{w.hidden=true;save();panel()};
  tb.querySelector(".wgrip").addEventListener("pointerdown",ev=>{ev.preventDefault();begin(w,ev)});
  w.addEventListener("pointerdown",ev=>{
   const h=ev.target.closest("h2");if(!h||!w.contains(h)||ev.target.closest("button,a,input,select"))return;
   if(h.closest(".det2,#det,#h-det,#r-panel"))return;
   if(ev.pointerType==="mouse"&&ev.button!==0)return;
   pend={x:ev.clientX,y:ev.clientY,t:setTimeout(()=>{if(pend){const p=pend;pend=null;begin(w,ev)}},380)};
  });
 });
 let pend=null,drag=null,lastSwap=0,ly=0,raf=0;
 function begin(w,ev){drag=w;ly=ev.clientY;w.classList.add("wdrag");document.body.classList.add("wdragging");loop()}
 function loop(){if(!drag)return;const m=70;if(ly<m)scrollBy(0,-Math.ceil((m-ly)/4));else if(ly>innerHeight-m)scrollBy(0,Math.ceil((ly-(innerHeight-m))/4));raf=requestAnimationFrame(loop)}
 function end(){if(pend){clearTimeout(pend.t);pend=null}if(!drag)return;drag.classList.remove("wdrag");document.body.classList.remove("wdragging");drag=null;cancelAnimationFrame(raf);save();panel()}
 addEventListener("pointermove",ev=>{
  if(pend&&Math.hypot(ev.clientX-pend.x,ev.clientY-pend.y)>8){clearTimeout(pend.t);pend=null}
  if(!drag)return;ly=ev.clientY;
  const now=Date.now();if(now-lastSwap<140)return;
  const t=document.elementsFromPoint(ev.clientX,ev.clientY).map(x=>x.closest("[data-w]")).find(x=>x&&x!==drag&&x.parentNode===cont&&!x.hidden);
  if(!t)return;
  if(drag.compareDocumentPosition(t)&Node.DOCUMENT_POSITION_FOLLOWING)t.after(drag);else t.before(drag);
  lastSwap=now;
 });
 addEventListener("pointerup",end);addEventListener("pointercancel",end);
 document.addEventListener("touchmove",ev=>{if(drag&&ev.cancelable)ev.preventDefault()},{passive:false});
 document.addEventListener("contextmenu",ev=>{if(drag||pend)ev.preventDefault()});
 const pz=document.getElementById("pz"),pp=document.createElement("div");pp.id="pzp";pp.hidden=true;document.body.append(pp);
 function panel(){
  pp.innerHTML='<h3>Personalizar</h3><p class="note">Marca lo que quieres ver. Para cambiar el orden arrastra ⠿ (o mantén presionado un título) o usa las flechas.</p><ul></ul><div class="pzb"><button type="button" class="btn" id="pz-r">Restaurar</button><button type="button" class="btn" id="pz-c">Cerrar</button></div>';
  const ul=pp.querySelector("ul");
  ws().forEach(w=>{
   const li=document.createElement("li"),lb=document.createElement("label"),cb=document.createElement("input");
   cb.type="checkbox";cb.checked=!w.hidden;cb.onchange=()=>{w.hidden=!cb.checked;save()};
   lb.append(cb,document.createTextNode(" "+title(w)));
   const up=document.createElement("button"),dn=document.createElement("button");up.type=dn.type="button";up.textContent="▲";dn.textContent="▼";up.title="Subir";dn.title="Bajar";
   up.onclick=()=>{const l=ws(),i=l.indexOf(w);if(i>0)l[i-1].before(w);save();panel()};
   dn.onclick=()=>{const l=ws(),i=l.indexOf(w);if(i<l.length-1)l[i+1].after(w);save();panel()};
   li.append(lb,up,dn);ul.append(li);
  });
  pp.querySelector("#pz-c").onclick=()=>{pp.hidden=true};
  pp.querySelector("#pz-r").onclick=()=>{ls(key,"{}");location.reload()};
 }
 pz.hidden=false;pz.onclick=()=>{pp.hidden=!pp.hidden;if(!pp.hidden)panel()};
};
})();
