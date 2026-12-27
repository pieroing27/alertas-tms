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
bar.innerHTML='<span class="grp" role="group" aria-label="Tamaño de letra"><button type="button" id="fs-m" aria-label="Reducir tamaño de letra">A−</button><button type="button" id="fs-r" aria-label="Tamaño de letra normal">A</button><button type="button" id="fs-p" aria-label="Aumentar tamaño de letra">A+</button></span><span class="grp ejecgrp" role="group" aria-label="Diseño"><button type="button" id="vx-s">Ejecutiva</button><button type="button" id="vx-n">Clásica</button></span><span class="grp" role="group" aria-label="Tipo de vista"><button type="button" id="v-r">Resumen</button><button type="button" id="v-d">Detalle</button></span><button type="button" id="rf" class="rfb" title="Vuelve a cargar los datos ya publicados. No ejecuta la consulta al API. Máximo 5 por hora.">Recargar datos</button><span class="rfm" id="rfm" role="status"></span>';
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
T.setVista=v=>{v=v==="resumen"?"resumen":"detalle";document.documentElement.dataset.vista=v;ls("tms_vista",v);$("v-r").setAttribute("aria-pressed",v==="resumen");$("v-d").setAttribute("aria-pressed",v==="detalle")};
$("v-r").onclick=()=>T.setVista("resumen");$("v-d").onclick=()=>T.setVista("detalle");
T.setVista(ls("tms_vista")==="resumen"?"resumen":"detalle");
T.setEjec=v=>{v=v==="no"?"no":"si";document.documentElement.dataset.ejec=v;ls("tms_ejec_v2",v);$("vx-s").setAttribute("aria-pressed",v==="si");$("vx-n").setAttribute("aria-pressed",v==="no")};
$("vx-s").onclick=()=>T.setEjec("si");$("vx-n").onclick=()=>T.setEjec("no");
T.setEjec(ls("tms_ejec_v2")==="si"?"si":"no");
const pp_=location.pathname.replace(/\/$/,"");const pagina=pp_==="/graficos"?"graficos":pp_==="/indicadores"?"indicadores":"index";if(pagina==="indicadores"){$("v-r").parentNode.style.display="none"}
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
})();
