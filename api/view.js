const crypto = require("crypto");
const { verify, getCookie, secHeaders } = require("./_lib");
const LOGIN = `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>Acceso · Alertas TMS UVA</title><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#eef1f5;font:15px/1.5 system-ui,sans-serif;color:#232b33}@media(prefers-color-scheme:dark){body{background:#12161f;color:#e6eaf0}form{background:#1c2230!important;border-color:#2e384a!important}input{background:#242c3c!important;color:#e6eaf0!important;border-color:#2e384a!important}}
form{width:min(92vw,360px);background:#fff;border:1px solid #dde2e8;border-radius:8px;padding:28px 24px;display:flex;flex-direction:column;gap:14px;box-shadow:0 1px 3px #1d283314}h1{font-size:20px;margin:0}p{margin:0;color:#68737e;font-size:13px}label{display:flex;flex-direction:column;gap:5px;font-size:12px;font-weight:600;color:#68737e}input{font:inherit;font-size:15px;padding:10px 12px;border:1px solid #dde2e8;border-radius:6px;background:#f4f6f9;color:#232b33}button{font:inherit;font-weight:600;padding:11px;border:0;border-radius:6px;background:#3f4a8d;color:#fff;cursor:pointer}button:disabled{opacity:.6}#e{color:#c25757;font-size:13px;min-height:18px}</style></head><body>
<form id="f" autocomplete="on"><h1>Alertas TMS UVA</h1><p>Acceso restringido. Inicia sesión para ver los datos.</p><label>Usuario<input id="u" name="username" autocomplete="username" required autofocus></label><label>Contraseña<input id="p" name="password" type="password" autocomplete="current-password" required></label><div id="e" role="alert"></div><button id="b" type="submit">Entrar</button></form>
<script>document.getElementById("f").addEventListener("submit",async ev=>{ev.preventDefault();const b=document.getElementById("b"),e=document.getElementById("e");b.disabled=true;e.textContent="";try{const r=await fetch("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({user:document.getElementById("u").value,password:document.getElementById("p").value}),credentials:"same-origin"});const j=await r.json().catch(()=>({}));if(r.ok){location.reload();return}e.textContent=j.error||"No se pudo iniciar sesión."}catch(x){e.textContent="Error de conexión."}b.disabled=false});</script></body></html>`;
module.exports = async (req, res) => {
  secHeaders(res);
  const ses = verify(getCookie(req, "sid"));
  if (!ses) {
    res.statusCode = 401;
    res.setHeader("Content-Type", "text/html; charset=utf-8");
    return res.end(LOGIN);
  }
  const p = ["graficos", "indicadores"].includes(req.query.p) ? req.query.p : "index";
  try {
    const r = await fetch(`https://raw.githubusercontent.com/pieroing27/alertas-tms/main/${p}.enc?ts=${Date.now()}`, { cache: "no-store" });
    if (!r.ok) throw new Error("origen " + r.status);
    const raw = Buffer.from((await r.text()).trim(), "base64");
    const key = Buffer.from(process.env.TMS_DATA_KEY || "", "hex");
    const d = crypto.createDecipheriv("aes-256-gcm", key, raw.subarray(0, 12));
    d.setAuthTag(raw.subarray(raw.length - 16));
    const html = Buffer.concat([d.update(raw.subarray(12, raw.length - 16)), d.final()]);
    res.statusCode = 200;
    res.setHeader("Content-Type", "text/html; charset=utf-8");
    return res.end(html);
  } catch (e) {
    res.statusCode = 502;
    res.setHeader("Content-Type", "text/plain; charset=utf-8");
    return res.end("Datos no disponibles por ahora. Intenta de nuevo en unos minutos.");
  }
};
