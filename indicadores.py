import os, sys, json, re, datetime as dt, tempfile, urllib.request
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import alertas_uva as A
import cifrar

RAW_HIST = "https://raw.githubusercontent.com/pieroing27/alertas-tms/main/historial.enc"
DIAS_NUEVOS = int(os.environ.get("TMS_DIAS", "10"))
DESDE = "2026-09-01"  # el historial se conserva desde septiembre (si el API/TMS tiene datos)
# Dias de transito maritimo REFERENCIALES por puerto de destino (supuesto, editar con datos reales)
TRANSITO = {"LONG BEACH": 24, "PHILADELPHIA": 20, "GLOUCESTER": 20, "ALGECIRAS": 24, "MANZANILLO": 12,
            "ROTTERDAM": 28, "VALENCIA": 26, "NEW YORK": 20, "HOUSTON": 18, "SHANGHAI": 38}
FIN = ("FINALIZADA",)
EXCL = ("ANULADA", "CANCELADA", "INACTIVA")

def mm(v):
 return v.strftime("%Y-%m-%dT%H:%M") if v else None
def corto(t):
 t = (t or "").strip().upper()
 return re.sub(r"\s+(S\.?A\.?C\.?|S\.?R\.?L\.?|S\.?A\.?|SOCIEDAD ANONIMA|E\.?I\.?R\.?L\.?)\s*$", "", t).strip() or "SIN DATO"
def slim(o):
 cita = A.fecha(o.get("FHPosicionInicial"))
 if not cita or (o.get("Estado") or "").upper() in EXCL:
  return None
 hi = A.hitos(o)
 return {
  "id": o.get("OTId"), "p": o.get("SerieNumero") or "", "c": mm(cita), "l": mm(hi["garita"] or hi["pack_in"]),
  "ai": mm(hi["alm_in"]), "ao": mm(hi["alm_out"]), "po": mm(hi["pack_out"]), "st": (o.get("Estado") or "").upper(),
  "op": A.opl_corto(o.get("D_OPL")) if o.get("D_OPL") else "SIN DATO",
  "nv": corto(o.get("D_PL_naviera") or o.get("Naviera")), "cl": corto(o.get("Cliente")),
  "tr": corto(o.get("D_Transportista")), "pol": corto(o.get("D_PL_almacen_portuario")),
  "ds": (o.get("D_PL_puerto_destino") or "SIN DATO").strip().upper(),
  "ch": (o.get("D_Chofer") or "").strip().upper(), "tc": (o.get("D_Vehiculo1") or "").strip().upper(),
  "al": (o.get("D_AlmacenRetiro") or "").strip().upper(), "ct": 1 if o.get("NContenedor") else 0,
  "ei": mm(A.fecha(o.get("FechaEIR"))), "fr": mm(A.fecha(o.get("FechaFrio"))), "ef": 1 if o.get("EncFrio") else 0, "rc": mm(A.fecha(o.get("UltimaFecha_Contenedor"))), "rp": mm(A.fecha(o.get("UltimaFecha_CitaPuerto"))), "rt": 0 if (o.get("Retransmision") or "Con retransmisión").lower().startswith("con") else 1,
  "bk": (o.get("NBooking") or "").strip().upper(), "cn": (o.get("NContenedor") or "").strip().upper(), "ca": (o.get("D_Vehiculo2") or "").strip().upper(),
 }
def leer_hist():
 try:
  raw = urllib.request.urlopen(RAW_HIST + "?t=" + str(int(dt.datetime.now().timestamp())), timeout=60).read()
  t = cifrar.descifrar_texto(raw.strip())
  t = t.decode("utf-8") if isinstance(t, bytes) else t
  return {r["id"]: r for r in json.loads(t)}
 except Exception as e:
  print("sin historial previo:", e)
  return {}

hoy = A.AHORA.date()
hist = leer_hist()
proy = hist.pop("__proy__", None)  # proyeccion por OPL y semana (viaja cifrada dentro de historial.enc)
if os.path.exists(os.path.join(AQUI, "proyeccion.json")):  # archivo local opcional para actualizarla
 proy = json.load(open(os.path.join(AQUI, "proyeccion.json"), encoding="utf-8"))
if os.path.exists(os.path.join(AQUI, "ots_hist.json")) and os.environ.get("TMS_SEMILLA"):
 ots = json.load(open(os.path.join(AQUI, "ots_hist.json")))
else:
 ots = A.descargar_ots((hoy - dt.timedelta(days=DIAS_NUEVOS)).isoformat(), (hoy + dt.timedelta(days=2)).isoformat())
ids_bajados = set()
for o in ots:
 ids_bajados.add(o.get("OTId"))
 r = slim(o)
 if r:
  hist[r["id"]] = r
 elif o.get("OTId") in hist:
  hist.pop(o.get("OTId"))  # la OT quedo INACTIVA/ANULADA/CANCELADA: ya no cuenta
# OTs del historial dentro de la ventana consultada que el TMS ya no devuelve (reprogramadas o recreadas con otro id)
if "TMS_SEMILLA" not in os.environ and len(ots) >= 20:
 ini_v = (hoy - dt.timedelta(days=DIAS_NUEVOS)).isoformat()
 fin_v = (hoy + dt.timedelta(days=2)).isoformat()
 ventana = [k for k, v in hist.items() if ini_v <= v["c"][:10] <= fin_v]
 sobran = [k for k in ventana if k not in ids_bajados]
 if sobran and len(sobran) <= max(30, int(0.05 * len(ventana))):
  for k in sobran:
   hist.pop(k)
  print(f"historial: {len(sobran)} OTs eliminadas (ya no existen en el TMS)")
 elif sobran:
  print(f"AVISO: {len(sobran)} OTs del historial no vinieron del TMS; no se eliminan (verificar)")
lim = DESDE
hist = {k: v for k, v in hist.items() if v["c"][:10] >= lim}
tmp = os.path.join(tempfile.gettempdir(), "historial.json")
json.dump(list(hist.values()) + ([proy] if proy else []), open(tmp, "w"), ensure_ascii=False, separators=(",", ":"))
cifrar.cifrar(tmp, "historial.enc")

trk = {}
try:
 for t in A.descargar_tracking():
  trk[t.get("OTId")] = t
except Exception as e:
 print("sin tracking:", e)
dia_ok = (hoy.isoformat(), (hoy + dt.timedelta(days=1)).isoformat())
hoy_rows = []
for o in ots:
 r = slim(o)
 if not r or r["st"] in FIN or r["c"][:10] not in dia_ok:
  continue
 t = trk.get(o.get("OTId")) or {}
 eta = A.fecha(t.get("FHEta"))
 r["eta"] = mm(eta)
 r["vel"] = t.get("LastVel")
 r["gps"] = t.get("GpsUpdated") or ""
 hoy_rows.append(r)

gen = A.AHORA.strftime("%Y-%m-%d %H:%M")
datos = json.dumps({"generado": gen, "hist": list(hist.values()), "proy": (proy or {}).get("proy", []), "hoy": hoy_rows, "transito": TRANSITO},
                   ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
tpl = open(os.path.join(AQUI, "indicadores_plantilla.html"), encoding="utf-8").read()
html = (tpl.replace("/*__CSS__*/", open(os.path.join(AQUI, "estilo.css"), encoding="utf-8").read())
 .replace("/*__COMUN__*/", open(os.path.join(AQUI, "comun.js"), encoding="utf-8").read()).replace("__DATOS__", datos))
for p in [A.API_KEY, A.TG_TOKEN, A.TG_TOKEN.split(":")[-1], "tmscontrolvg", "api.telegram.org", "x-api-key"]:
 if p.lower() in html.lower():
  sys.exit("BLOQUEADO: la pagina contiene datos sensibles")
open("indicadores.html", "w", encoding="utf-8").write(html)
print(f"indicadores.html: {len(hist)} OTs en historial, {len(hoy_rows)} vigentes, generado {gen}")
