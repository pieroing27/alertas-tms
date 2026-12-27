import sys, os, json, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude")
import alertas_uva as A
hoy = A.AHORA.date()
ots = A.descargar_ots((hoy - dt.timedelta(days=8)).isoformat(), (hoy + dt.timedelta(days=3)).isoformat())
trk = {t.get("OTId"): t for t in A.descargar_tracking()}
f = lambda v: v.strftime("%Y-%m-%dT%H:%M") if v else None
def h8(o, hi):
 pts = o.get("RPoints") or []
 if isinstance(pts, str):
  try:
   pts = json.loads(pts)
  except Exception:
   pts = []
 alm = (o.get("D_AlmacenRetiro") or "").strip().upper()
 r = [0] * 8
 ref = hi["pack_out"] or hi["garita"]
 for p in pts:
  g = (p.get("Geofence") or "").strip().upper()
  t1, t2 = A.unix(p.get("tin1")), A.unix(p.get("tin2"))
  if alm and g == alm:
   r[0] |= int(bool(t1)); r[1] |= int(bool(t2))
  elif "GARITA" in g and "SALIDA" not in g:
   r[2] |= int(bool(t1)); r[3] |= int(bool(t2))
  elif "PACKING" in g and "SALIDA" not in g:
   r[4] |= int(bool(t1)); r[5] |= int(bool(t2))
  elif "SALIDA" in g and "PACKING" in g:
   r[5] |= int(bool(t1))
  elif any(k in g for k in A.PUERTOS) and t1 and (ref is None or t1 >= ref):
   r[6] = 1; r[7] |= int(bool(t2))
 return "".join(map(str, r))
def sd(v):
 v = (v or "").strip().upper()
 return v or "SIN DATO"
def pol(o):
 t = (o.get("D_PL_almacen_portuario") or "").upper()
 return "PARACAS" if "PARACAS" in t else ("CALLAO" if t else "SIN DATO")
def term(o):
 t = (o.get("D_PL_almacen_portuario") or "").upper()
 for k, v in [("PARACAS", "TP PARACAS"), ("APM", "APM TERMINALS"), ("DP WORLD CALLAO", "DP WORLD CALLAO"), ("DP WORLD LOGISTICS", "DP WORLD LOGISTICS")]:
  if k in t: return v
 return t[:24] or "SIN DATO"
rows = []
for o in ots:
 cita = A.fecha(o.get("FHPosicionInicial")); est = (o.get("Estado") or "").upper()
 if not cita or est in ("ANULADA", "CANCELADA"):
  continue
 hi = A.hitos(o)
 llegada = hi["garita"] or hi["pack_in"]
 if hi["puerto"]: etapa = "En puerto"
 elif hi["pack_out"]: etapa = "Salió de planta"
 elif llegada: etapa = "En planta"
 elif hi["alm_out"]: etapa = "En ruta a planta"
 elif hi["alm_in"]: etapa = "En alm. vacío"
 else: etapa = "Por iniciar"
 rows.append({
  "p": o.get("SerieNumero"), "d": cita.date().isoformat(), "c": f(cita), "o": A.opl_corto(o.get("D_OPL")),
  "s": o.get("Estado"), "e": etapa, "ai": int(bool(hi["alm_in"])), "ao": int(bool(hi["alm_out"])),
  "lg": int(bool(llegada)), "po": int(bool(hi["pack_out"])), "pu": int(bool(hi["puerto"])),
  "m": round((llegada - cita).total_seconds() / 60) if llegada else None,
  "eir": int(bool(o.get("FechaEIR"))), "ct": int(bool(o.get("NContenedor"))),
  "cp": int(bool(o.get("UltimaFecha_CitaPuerto"))), "fr": int(o.get("EncFrio") is True),
  "as": int(bool(o.get("D_Vehiculo1") and o.get("D_Chofer"))),
  "nv": sd(o.get("Naviera") or o.get("D_PL_naviera")), "pl": pol(o), "tm": term(o), "ds": sd(o.get("D_PL_puerto_destino")),
  "cl": sd(o.get("Cliente")), "tr": sd(o.get("D_Transportista")), "na": sd(o.get("D_PL_nave")),
  "hs": h8(o, hi), "b": o.get("NBooking") or "", "t": o.get("D_Vehiculo1") or "",
  "cr": f(A.fecha(o.get("FHRecojoContenedor"))), "cu": f(A.fecha(o.get("UltimaFecha_CitaPuerto"))),
 })
gen = A.AHORA.strftime("%Y-%m-%d %H:%M")
datos = json.dumps({"generado": gen, "rows": rows}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = open(os.path.join(AQUI, "plantilla.html"), encoding="utf-8").read().replace("/*__CSS__*/", open(os.path.join(AQUI, "estilo.css"), encoding="utf-8").read()).replace("/*__COMUN__*/", open(os.path.join(AQUI, "comun.js"), encoding="utf-8").read()).replace("__DATOS__", datos)
for p in [A.API_KEY, A.TG_TOKEN, A.TG_TOKEN.split(":")[-1], "tmscontrolvg", "api.telegram.org", "x-api-key"]:
 if p.lower() in html.lower():
  sys.exit("BLOQUEADO: la pagina contiene datos sensibles")
open("graficos.html", "w", encoding="utf-8").write(html)
print(f"graficos.html: {len(rows)} OTs, generado {gen}")
