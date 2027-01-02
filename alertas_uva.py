import json, subprocess, sys, time, os, shutil, datetime as dt, collections
sys.path.insert(0, "/home/claude")
try:
 from secretos import API_KEY, TG_TOKEN, TG_CHAT
except ImportError:
 API_KEY = os.environ["TMS_API_KEY"]
 TG_TOKEN = "sin-token:sin-token"
 TG_CHAT = "0"
BASE = "https://vanguard.tmscontrolvg.com/api"
HORAS_TRANSITO = 7
HORAS_CONTENEDOR = 0
HORAS_CITA_PUERTO = 1
MIN_AVISO_CITA_PUERTO_PDP = 30
HORAS_ALERTA_DENTRO_ALM = 3
MIN_SALIDA_FALSA = 15
HORAS_AVISO_SALIDA_FALSA = 2
PUERTOS = ("DPW", "DP WORLD", "APM", "PUERTO", "PARACAS", "CHANCAY", "PDP")
AHORA = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=5)
def curl_json(url, headers=None, tries=3):
 last = ""
 for i in range(tries):
  try:
   if shutil.which("curl"):
    cmd = ["curl", "-sS", "-m", "180"]
    for k, v in (headers or {}).items():
     cmd += ["-H", f"{k}: {v}"]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
     return json.loads(r.stdout)
    except Exception:
     last = (r.stdout or r.stderr)[:300]
   else:
    import urllib.request
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=180) as r:
     return json.loads(r.read().decode("utf-8"))
  except Exception as e:
   last = str(e)[:300]
  time.sleep(5)
 raise RuntimeError(f"Fallo consultando {url}: {last}")
def tg_send(*a, **k):
 return
def fecha(v):
 if not v:
  return None
 try:
  return dt.datetime.fromisoformat(str(v)[:19])
 except Exception:
  return None
def unix(v):
 try:
  return dt.datetime(1970, 1, 1) + dt.timedelta(seconds=int(v)) if v else None
 except Exception:
  return None
def esc(t):
 return str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def opl_corto(o):
 o = (o or "").upper()
 for k, v in [("MAERSK", "MAERSK"), ("GAMMA", "GAMMA"), ("DOGANA", "DOGANA"), ("CITITRANS", "CITITRANS"),
    ("DP WORLD", "DP WORLD"), ("ANTARES", "ANTARES"), ("TALPA", "TALPA"), ("PORT LOG", "PORT LOGISTICS"),
    ("TERMINALES PORTUARIOS", "TPP"), ("COSMOS", "COSMOS"), ("RANSA", "RANSA")]:
  if k in o:
   return v
 return o[:18] or "SIN OPL"
def h(x):
 return f"{x:.1f} h"
import math
GEOS = {
 "DPWL GAMBETA 1 - ALM VACIO 01": (-11.953083, -77.133155),
 "ALMACEN VACIOS - ALCONSA 1": (-11.956262, -77.128320),
 "IMUPESA": (-11.968869, -77.131395),
 "RANSA (SC)": (-12.015334, -77.132918),
 "PDP - ALM VACIO": (-13.802544, -76.293635),
 "PDP - ALM RETORNO": (-13.801526, -76.293606),
 "LOV INGRESO PACKING": (-13.923883, -75.854357),
 "DPWC": (-12.054152, -77.150797),
 "APM - ALM RETORNO": (-12.049888, -77.141830),
 "PUERTO GENERAL SAN MARTIN PARACAS": (-13.8153, -76.3005),
}
RADIO_ALM_KM = 1.0
RADIO_PLANTA_KM = 2.0
RADIO_GEOCERCA_KM = 1.5
def norm(n):
 return " ".join((n or "").upper().split())
def cargar_geos(hitos_resumidos):
 for g in hitos_resumidos or []:
  if g.get("ShortName") and g.get("Lat") and g.get("Lng"):
   GEOS[norm(g["ShortName"])] = (g["Lat"], g["Lng"])
def dist_km(a, b):
 la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
 x = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
 return 6371 * 2 * math.asin(math.sqrt(x))
def pos(t):
 return (t["LastLat"], t["LastLng"]) if t and t.get("LastLat") and t.get("LastLng") else None
def ubic(t):
 partes = [t.get(k) for k in ("LastDepartamento", "LastProvincia", "LastDistrito")] if t else []
 txt = " / ".join(p for p in partes if p)
 return esc(txt) if txt else "sin ubicación"
def ubic_corta(t):
 if not t:
  return "📍 sin ubicación"
 partes = [t.get(k) for k in ("LastDistrito", "LastProvincia") if t.get(k)]
 txt = esc(", ".join(dict.fromkeys(p.title() for p in partes))) or "sin ubicación"
 p = pos(t)
 mapa = f' · <a href="https://maps.google.com/?q={p[0]},{p[1]}">mapa</a>' if p else ""
 return f"📍 {txt}{mapa}"
def cerca(t, nombre, radio):
 p, g = pos(t), GEOS.get(norm(nombre))
 if not p or not g:
  return None
 return dist_km(p, g) <= radio
def en_alm(t, alm_nom):
 r = cerca(t, alm_nom, RADIO_ALM_KM)
 if r is not None:
  return r
 if not t or not (t.get("LastDistrito") or t.get("LastDepartamento")):
  return None
 if "PDP" in alm_nom or "PARACAS" in alm_nom:
  return (t.get("LastDistrito") or "").upper() == "PARACAS"
 return (t.get("LastDepartamento") or "").upper() == "CALLAO"
def en_planta(t):
 r = cerca(t, "LOV INGRESO PACKING", RADIO_PLANTA_KM)
 if r is not None:
  return r
 return bool(t) and (t.get("LastDistrito") or "").upper() == "SALAS"
def en_puerto(t):
 p = pos(t)
 if not p:
  return False
 for nombre, g in GEOS.items():
  if (any(k in nombre for k in PUERTOS) or "RETORNO" in nombre) and "ALM VACIO" not in nombre:
   if dist_km(p, g) <= RADIO_GEOCERCA_KM:
    return True
 return False
def en_alguna_geocerca(t):
 p = pos(t)
 return bool(p) and any(dist_km(p, g) <= RADIO_GEOCERCA_KM for g in GEOS.values())
def descargar_ots(ini, fin):
 ots, p = [], 1
 while True:
  url = f"{BASE}/OT/integracion/getall?Page={p}&PageSize=20&fechaInicio={ini}&fechaFin={fin}"
  j = curl_json(url, {"x-api-key": API_KEY})
  data = j.get("Data") or []
  ots += data
  total = j.get("TotalCount") or 0
  if len(data) < 20 or len(ots) >= total:
   break
  p += 1
 return ots
def descargar_tracking():
 j = curl_json(f"{BASE}/ot/integracion/tracking", {"x-api-key": API_KEY})
 if isinstance(j, dict):
  cargar_geos(j.get("HitosResumidos"))
  return j.get("Items", [])
 return j
def hitos(ot):
 pts = ot.get("RPoints") or []
 if isinstance(pts, str):
  try:
   pts = json.loads(pts)
  except Exception:
   pts = []
 alm_nom = (ot.get("D_AlmacenRetiro") or "").strip().upper()
 r = dict(alm_in=None, alm_out=None, garita=None, pack_in=None, pack_out=None, puerto=None)
 for p in pts:
  g = (p.get("Geofence") or "").strip().upper()
  t1, t2 = unix(p.get("tin1")), unix(p.get("tin2"))
  if alm_nom and g == alm_nom and r["alm_in"] is None:
   r["alm_in"], r["alm_out"] = t1, t2
  elif "GARITA" in g and "SALIDA" not in g:
   r["garita"] = r["garita"] or t1
  elif "PACKING" in g and "SALIDA" not in g:
   r["pack_in"], r["pack_out"] = r["pack_in"] or t1, t2 or r["pack_out"]
  elif "SALIDA" in g and "PACKING" in g:
   r["pack_out"] = t1 or r["pack_out"]
 ref = r["pack_out"] or r["garita"]
 for p in pts:
  g = (p.get("Geofence") or "").strip().upper()
  t1 = unix(p.get("tin1"))
  if any(k in g for k in PUERTOS) and g != alm_nom and t1 and (ref is None or t1 >= ref):
   r["puerto"] = t1
 return r
def alerta_eir(o, t, hi):
 if o.get("FechaEIR"):
  return None
 alm_nom = norm(o.get("D_AlmacenRetiro"))
 aun_en_alm = en_alm(t, alm_nom) is True and hi["garita"] is None and hi["pack_in"] is None
 salio_alm = ((hi["alm_out"] is not None or (hi["alm_in"] is not None and en_alm(t, alm_nom) is False))
    and not aun_en_alm) or hi["garita"] is not None or hi["pack_in"] is not None
 if not salio_alm:
  return None
 if hi["alm_out"]:
  desde = f"salió del alm. vacío {hi['alm_out']:%d/%m %H:%M}"
 elif hi["garita"] or hi["pack_in"]:
  desde = "ya pasó por planta"
 else:
  desde = "salió del alm. vacío (sin hito de salida)"
 return f"{desde} · sin registro de EIR"
HITOS8 = ["ingreso alm. vacío", "salida alm. vacío", "ingreso garita", "salida garita", "ingreso packing", "salida packing", "ingreso puerto", "salida puerto"]
def hitos8(o, hi):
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
  t1, t2 = unix(p.get("tin1")), unix(p.get("tin2"))
  if alm and g == alm:
   r[0] |= int(bool(t1)); r[1] |= int(bool(t2))
  elif "GARITA" in g and "SALIDA" not in g:
   r[2] |= int(bool(t1)); r[3] |= int(bool(t2))
  elif "PACKING" in g and "SALIDA" not in g:
   r[4] |= int(bool(t1)); r[5] |= int(bool(t2))
  elif "SALIDA" in g and "PACKING" in g:
   r[5] |= int(bool(t1))
  elif any(k in g for k in PUERTOS) and t1 and (ref is None or t1 >= ref):
   r[6] = 1; r[7] |= int(bool(t2))
 return r
# --- Aviso de encendido de frio (generador del contenedor) ---
FRIO_ADELANTO_MIN = 120   # la alerta sale hasta 2 h antes (las corridas son cada hora); el texto dice a que hora/donde encender
KM_FRIO = 60              # el generador se enciende ~1 h antes de llegar a planta (a ~60 km/h de promedio = ~60 km de ruta)
RUTA_FRIO = [("Lima", -12.05, -77.10), ("Lurín", -12.275, -76.87), ("Chilca", -12.52, -76.74), ("Asia", -12.79, -76.54),
             ("Cañete", -13.08, -76.39), ("Chincha", -13.41, -76.13), ("Pisco", -13.71, -76.20), ("San Andrés", -13.83, -76.14),
             ("Salas", -13.905, -76.035), ("la planta", -13.923883, -75.854357)]
def frio_info(p):
 """p=(lat,lng) de la unidad. Devuelve (km_a_planta, lugar_de_encendido o None si ya debe estar encendido, km_hasta_ese_lugar) o None si esta fuera de la ruta."""
 if not p:
  return None
 pts = [(la, lo) for _, la, lo in RUTA_FRIO]
 seg = [dist_km(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
 acum = [0.0]
 for d in seg:
  acum.append(acum[-1] + d)
 mejor = None
 for i in range(len(pts) - 1):
  la0, lo0 = pts[i]; la1, lo1 = pts[i + 1]
  kx = math.cos(math.radians((la0 + la1) / 2))
  ax, ay, bx, by = lo0 * kx, la0, lo1 * kx, la1
  px, py = p[1] * kx, p[0]
  dx, dy = bx - ax, by - ay
  t = 0 if dx == 0 and dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
  q = (la0 + t * (la1 - la0), lo0 + t * (lo1 - lo0))
  d = dist_km(p, q)
  if mejor is None or d < mejor[0]:
   mejor = (d, acum[i] + t * seg[i])
 if mejor is None or mejor[0] > 25:
  return None
 total = acum[-1]
 resta = max(0.0, total - mejor[1])
 s_obj = total - KM_FRIO
 if s_obj <= mejor[1]:
  return resta, None, 0.0
 i = max(j for j in range(len(acum) - 1) if acum[j] <= s_obj)
 t = (s_obj - acum[i]) / seg[i] if seg[i] else 0
 q = (pts[i][0] + t * (pts[i + 1][0] - pts[i][0]), pts[i][1] + t * (pts[i + 1][1] - pts[i][1]))
 lugar = min(RUTA_FRIO[:-1], key=lambda w: dist_km(q, (w[1], w[2])))[0]
 return resta, lugar, s_obj - mejor[1]
def texto_frio(o, t, cita, eta, p):
 ref = max(cita, eta) if eta else cita
 hora_enc = ref - dt.timedelta(minutes=60)
 info = frio_info(p)
 if info is None:
  if p and GEOS.get("LOV INGRESO PACKING"):
   km = dist_km(p, GEOS["LOV INGRESO PACKING"]) * 1.25
   dnd = f"a ~{km:.0f} km de la planta" 
  else:
   dnd = "sin posición GPS"
  return f"Encender el generador de frío a más tardar a las {hora_enc:%H:%M} (1 h antes de {'su ETA' if eta and eta > cita else 'la cita'}) · {dnd}"
 resta, lugar, km_pto = info
 if lugar is None:
  return f"Encender el generador de frío AHORA · está a ~{resta:.0f} km de la planta (menos de 1 h)"
 mins = int(round(km_pto / 60 * 60))
 tpo = f"{mins} min" if mins < 60 else f"{mins // 60} h {mins % 60:02d} min"
 return f"Encender el generador de frío a la altura de {lugar} (a ~{km_pto:.0f} km, ~{tpo} de aquí) · ahora a ~{resta:.0f} km de la planta · llegada prevista a planta {ref:%H:%M}"
def modo_hora():
 hoy = AHORA.date()
 ots = descargar_ots((hoy - dt.timedelta(days=2)).isoformat(), (hoy + dt.timedelta(days=2)).isoformat())
 tracking = descargar_tracking()
 trk = {t.get("OTId"): t for t in tracking}
 vigentes = []
 for o in ots:
  cita = fecha(o.get("FHPosicionInicial"))
  est = (o.get("Estado") or "").upper()
  if not cita or est in ("FINALIZADA", "ANULADA", "CANCELADA"):
   continue
  if cita.date() not in (hoy, hoy + dt.timedelta(days=1)):
   continue
  vigentes.append(o)
 grupos = collections.OrderedDict((k, []) for k in [
  "🔴 NO LLEGÓ A SU CITA", "🟠 RIESGO DE CITA", "⛔ DETENIDA FUERA DE GEOCERCA", "📡 SIN RETRANSMISIÓN",
  "🏭 EN ALM. VACÍO SIN SALIDA", "🚪 SALIDA DE ALM. VACÍO NO MARCADA", "🧭 HITO NO MARCADO", "⚠️ VALIDAR POSIBLE SALIDA FALSA",
  "📄 SALIÓ DEL ALM. VACÍO SIN EIR", "🚢 SALIÓ DE PLANTA SIN CITA PUERTO", "📦 SALIÓ DEL ALM. VACÍO SIN CONTENEDOR",
  "🚨 EN PISCO SIN CONTENEDOR", "📝 OT SIN UNIDAD / CONDUCTOR", "🚛 PLACA DUPLICADA", "🕕 LLEGADA TARDÍA (ETA > 18:00)",
  "❄️ ENCENDER FRÍO"])
 for o in vigentes:
  cita = fecha(o.get("FHPosicionInicial"))
  hi = hitos(o)
  t = trk.get(o.get("OTId")) or {}
  ped = esc(o.get("SerieNumero"))
  opl = opl_corto(o.get("D_OPL"))
  placa = esc(o.get("D_Vehiculo1") or t.get("D_Vehiculo1") or "sin placa")
  bk = esc(o.get("NBooking") or "-")
  base = f"<b>{ped}</b> · {opl} · {placa} · cita {cita:%d/%m %H:%M} · BK {bk}"
  eta = fecha(t.get("FHEta"))
  dentro_planta = bool(t) and en_planta(t)
  alm_nom = norm(o.get("D_AlmacenRetiro"))
  gps_txt = f"GPS: {ubic(t)}"
  if hi["garita"] is None and hi["pack_in"] is None:
   if AHORA > cita:
    pass  # sin marca de garita/packing aún no hay alerta de llegada tarde
   elif hi["alm_out"] is None and o.get("D_Vehiculo1") and (cita - AHORA).total_seconds()/3600 < HORAS_TRANSITO:
    grupos["🟠 RIESGO DE CITA"].append(
     f"{base} · aún no sale del alm. vacío, faltan {h((cita - AHORA).total_seconds()/3600)} (tránsito {HORAS_TRANSITO} h)")
   elif eta and eta > cita:
    grupos["🟠 RIESGO DE CITA"].append(f"{base} · ETA {eta:%H:%M} ({int((eta-cita).total_seconds()/60)} min tarde)")
  else:
   llegada = min(x for x in (hi["garita"], hi["pack_in"]) if x)
   if llegada > cita:
    grupos["🔴 NO LLEGÓ A SU CITA"].append(
     f"{base} · llegó tarde: {'ingreso garita' if hi['garita'] and hi['garita'] == llegada else 'ingreso packing'} {llegada:%d/%m %H:%M} · {h((llegada - cita).total_seconds()/3600)} de retraso")
  if t:
   mov = (t.get("MovementStatus") or "").lower()
   gps = (t.get("GpsUpdated") or "").lower()
   lat, lng = t.get("LastLat"), t.get("LastLng")
   mapa = f' · <a href="https://maps.google.com/?q={lat},{lng}">mapa</a>' if lat and lng else ""
   if gps in ("not updated", "not connected") and not dentro_planta:
    grupos["📡 SIN RETRANSMISIÓN"].append(f"{base} · GPS {esc(gps)} · última posición: {ubic(t)}{mapa} · {ubic_corta(t)}")
   elif mov in ("stopped", "parked") and pos(t) and not dentro_planta and not en_alguna_geocerca(t):
    grupos["⛔ DETENIDA FUERA DE GEOCERCA"].append(
     f"{base} · {esc(mov)} en {ubic(t)}{mapa} · {ubic_corta(t)}")
  dentro_alm = en_alm(t, alm_nom) if t else None
  posterior = hi["garita"] is not None or hi["pack_in"] is not None
  if hi["alm_in"] and not hi["alm_out"]:
   if posterior or dentro_alm is False:
    if posterior:
     donde = "ya llegó a planta"
    else:
     g_alm, p_u = GEOS.get(alm_nom), pos(t)
     km = f" a {dist_km(p_u, g_alm):.1f} km" if g_alm and p_u else ""
     donde = f"el GPS ya la ubica fuera del depósito{km}"
    grupos["🚪 SALIDA DE ALM. VACÍO NO MARCADA"].append(
     f"{base} · ingresó {hi['alm_in']:%d/%m %H:%M} · {donde} ({gps_txt}) · no marcó hito de salida")
   else:
    dentro_h = (AHORA - hi["alm_in"]).total_seconds() / 3600
    if dentro_h >= HORAS_ALERTA_DENTRO_ALM:
     grupos["🏭 EN ALM. VACÍO SIN SALIDA"].append(
      f"{base} · ingresó {hi['alm_in']:%d/%m %H:%M} · lleva {h(dentro_h)} dentro ({gps_txt})")
  elif hi["alm_in"] and hi["alm_out"]:
   min_est = (hi["alm_out"] - hi["alm_in"]).total_seconds() / 60
   reciente = (AHORA - max(hi["alm_in"], hi["alm_out"])).total_seconds() / 3600 <= HORAS_AVISO_SALIDA_FALSA
   volvio = dentro_alm is True and not posterior
   if (min_est < MIN_SALIDA_FALSA and reciente) or (volvio and min_est < MIN_SALIDA_FALSA):
    det_txt = "salida anterior al ingreso (registro inconsistente)" if min_est < 0 else f"solo {int(round(min_est))} min dentro"
    extra = f" · el GPS aún la ubica en el depósito ({gps_txt})" if volvio else f" · {gps_txt}"
    grupos["⚠️ VALIDAR POSIBLE SALIDA FALSA"].append(
     f"{base} · ingresó {hi['alm_in']:%H:%M}, salida {hi['alm_out']:%H:%M} · {det_txt}{extra}")
  h8v = hitos8(o, hi)
  ult = max((i for i in range(8) if h8v[i]), default=-1)
  faltan = [HITOS8[i] for i in range(ult) if not h8v[i]]
  if hi["alm_in"] and not hi["alm_out"] and (posterior or dentro_alm is False):
   faltan = [x for x in faltan if x != "salida alm. vacío"]
  if faltan:
   grupos["🧭 HITO NO MARCADO"].append(f"{base} · ya registró {HITOS8[ult]} · no marcó: {', '.join(faltan)}")
  txt = alerta_eir(o, t, hi)
  if txt:
   grupos["📄 SALIÓ DEL ALM. VACÍO SIN EIR"].append(f"{base} · {txt}")
  es_pdp = "PDP" in alm_nom or (o.get("D_Ruta") or "").upper().startswith("PDP")
  min_aviso = MIN_AVISO_CITA_PUERTO_PDP if es_pdp else 0
  if (hi["pack_out"] and not dentro_planta and not o.get("UltimaFecha_CitaPuerto") and not o.get("FHEntregaContenedor")
    and (AHORA - hi["pack_out"]).total_seconds() / 60 >= min_aviso):
   hrs = (AHORA - hi["pack_out"]).total_seconds() / 3600
   plazo = " · ⏰ fuera de plazo (+1 h)" if hrs > HORAS_CITA_PUERTO else ""
   estado = "ya en zona de puerto" if (t and en_puerto(t)) else "en ruta a puerto"
   grupos["🚢 SALIÓ DE PLANTA SIN CITA PUERTO"].append(
    f"{base} · salió {hi['pack_out']:%H:%M} (hace {h(hrs)}){plazo} · {estado} · {gps_txt}")
  if hi["alm_out"] and not o.get("NContenedor") and (AHORA - hi["alm_out"]).total_seconds()/3600 >= HORAS_CONTENEDOR:
   grupos["📦 SALIÓ DEL ALM. VACÍO SIN CONTENEDOR"].append(f"{base} · salió del alm. vacío {hi['alm_out']:%H:%M}")
  salio_alm = hi["alm_out"] is not None or (hi["alm_in"] is not None and dentro_alm is False)
  if (salio_alm and not posterior and not o.get("NContenedor") and dentro_alm is not True
    and (t.get("LastProvincia") or "").upper() == "PISCO"):
   grupos["🚨 EN PISCO SIN CONTENEDOR"].append(f"{base} · {ubic_corta(t)}")
  if AHORA < cita:
   falta = [n for n, k in (("unidad", "D_Vehiculo1"), ("conductor", "D_Chofer")) if not o.get(k)]
   if falta:
    grupos["📝 OT SIN UNIDAD / CONDUCTOR"].append(base)
  if o.get("EncFrio") is True and not posterior and not dentro_planta:
   ref_f = max(cita, eta) if eta else cita
   if AHORA >= ref_f - dt.timedelta(minutes=FRIO_ADELANTO_MIN):
    p_f = pos(t)
    mapa_f = f' · <a href="https://maps.google.com/?q={p_f[0]},{p_f[1]}">mapa</a>' if p_f else ""
    grupos["❄️ ENCENDER FRÍO"].append(f"{base} · {texto_frio(o, t, cita, eta, p_f)}{mapa_f}")
  if eta and not posterior and not dentro_planta and eta >= AHORA and eta >= dt.datetime.combine(hoy, dt.time(18, 0)):
   vel = t.get("LastVel")
   vtxt = f"{vel:.0f} km/h" if isinstance(vel, (int, float)) else "s/d"
   grupos["🕕 LLEGADA TARDÍA (ETA > 18:00)"].append(f"{base} · ETA {eta:%d/%m %H:%M} · vel {vtxt}")
 usos = {}
 for o in vigentes:
  for campo, rol in (("D_Vehiculo1", "tracto"), ("D_Vehiculo2", "remolque")):
   pl = (o.get(campo) or "").strip().upper()
   if pl:
    usos.setdefault((pl, rol, fecha(o.get("FHPosicionInicial")).date()), []).append(o)  # duplicada solo si es el mismo dia de cita
 for (pl, rol, _dia), lst in usos.items():
  if len(lst) < 2:
   continue
  for o in lst:
   cita = fecha(o.get("FHPosicionInicial"))
   otros = ", ".join(f"{esc(x.get('SerieNumero'))} ({fecha(x.get('FHPosicionInicial')):%d/%m %H:%M})" for x in lst if x is not o)
   grupos["🚛 PLACA DUPLICADA"].append(
    f"<b>{esc(o.get('SerieNumero'))}</b> · {opl_corto(o.get('D_OPL'))} · {esc(o.get('D_Vehiculo1') or 'sin placa')} · cita {cita:%d/%m %H:%M} · BK {esc(o.get('NBooking') or '-')} · {rol} {esc(pl)} repetido en {len(lst)} OTs vigentes, también en {otros}")
 total = sum(len(v) for v in grupos.values())
 print(f"OTs vigentes: {len(vigentes)} | alertas: {total}")
def tg_api(metodo, **params):
 cmd = ["curl", "-sS", "-m", "60", "-X", "POST", f"https://api.telegram.org/bot{TG_TOKEN}/{metodo}"]
 for k, v in params.items():
  cmd += ["--data-urlencode", f"{k}={v}"]
 r = subprocess.run(cmd, capture_output=True, text=True)
 try:
  return json.loads(r.stdout)
 except Exception:
  return {"ok": False, "raw": r.stdout[:300]}
def modo_mensajes():
 w = tg_api("getWebhookInfo")
 if (w.get("result") or {}).get("url"):
  print(json.dumps({"webhook_activo": True, "pendientes": []})); return
 j = tg_api("getUpdates", timeout=0)
 pendientes, ultimo = [], None
 for u in j.get("result", []):
  ultimo = u["update_id"]
  m = u.get("message") or {}
  if str((m.get("chat") or {}).get("id")) != TG_CHAT or not m.get("text"):
   continue
  if m["text"].strip().lower() in ("/start", "/help"):
   continue
  pendientes.append({"update_id": u["update_id"], "message_id": m["message_id"],
      "fecha_peru": (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=m["date"] - 5 * 3600)).strftime("%d/%m %H:%M"),
      "texto": m["text"]})
 print(json.dumps({"ultimo_update_id": ultimo, "pendientes": pendientes}, ensure_ascii=False, indent=1))
def modo_datos():
 hoy = AHORA.date()
 ots = descargar_ots((hoy - dt.timedelta(days=2)).isoformat(), (hoy + dt.timedelta(days=2)).isoformat())
 trk = {t.get("OTId"): t for t in descargar_tracking()}
 filas = []
 for o in ots:
  cita = fecha(o.get("FHPosicionInicial"))
  if not cita or abs((cita.date() - hoy).days) > 1:
   continue
  hi = hitos(o)
  t = trk.get(o.get("OTId")) or {}
  filas.append({
   "pedido": o.get("SerieNumero"), "estado": o.get("Estado"), "operador": opl_corto(o.get("D_OPL")),
   "tracto": o.get("D_Vehiculo1"), "carreta": o.get("D_Vehiculo2"), "conductor": o.get("D_Chofer"),
   "booking": o.get("NBooking"), "contenedor": o.get("NContenedor"), "naviera": o.get("Naviera"),
   "cliente": o.get("Cliente"), "ruta": o.get("D_Ruta"), "alm_retiro": o.get("D_AlmacenRetiro"),
   "cita_packing": o.get("FHPosicionInicial"), "cita_retiro": o.get("FHRecojoContenedor"),
   "cita_puerto": o.get("UltimaFecha_CitaPuerto"), "eir": o.get("FechaEIR"),
   "m_contenedor": o.get("UltimaFecha_Contenedor"), "frio": o.get("FechaFrio"),
   **{k: (v.strftime("%Y-%m-%d %H:%M") if v else None) for k, v in hi.items()},
   "gps_estado": t.get("GpsUpdated"), "movimiento": t.get("MovementStatus"),
   "ubicacion": ubic(t) if t else None, "lat": t.get("LastLat"), "lng": t.get("LastLng"),
   "en_planta": en_planta(t) if t else None, "eta": t.get("FHEta"), "status_tms": t.get("StatusTMS"),
  })
 json.dump({"hora_peru": AHORA.strftime("%Y-%m-%d %H:%M"), "ots": filas}, open("datos_tms.json", "w"), ensure_ascii=False, indent=1)
 print(f"datos_tms.json: {len(filas)} OTs")
def modo_responder(message_id, archivo):
 texto = open(archivo, encoding="utf-8").read().strip()
 r = tg_api("sendMessage", chat_id=TG_CHAT, text=texto[:3900], parse_mode="HTML",
   reply_to_message_id=message_id, disable_web_page_preview="true")
 if not r.get("ok"):
  r = tg_api("sendMessage", chat_id=TG_CHAT, text=texto[:3900], reply_to_message_id=message_id)
 print("enviado" if r.get("ok") else f"ERROR: {r}")
def modo_confirmar(update_id):
 tg_api("getUpdates", offset=int(update_id) + 1, timeout=0)
 print("confirmado")
if __name__ == "__main__":
 args = [a for a in sys.argv[1:] if not a.startswith("--")]
 modo = args[0] if args else "hora"
 if modo == "mensajes":
  modo_mensajes(); sys.exit()
 if modo == "datos":
  modo_datos(); sys.exit()
 if modo == "responder":
  modo_responder(args[1], args[2]); sys.exit()
 if modo == "confirmar":
  modo_confirmar(args[1]); sys.exit()
 try:
  modo_hora()
 except Exception as e:
  print("ERROR:", e)
  tg_send(f"⚠️ <b>Alertas TMS UVA</b>: no se pudo completar la revisión ({esc(str(e)[:300])})")
  raise
