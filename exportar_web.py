import json, re, sys, types, collections, datetime as dt
sys.path.insert(0, "/home/claude")
import alertas_uva as A
capt = {}
class OD(collections.OrderedDict):
 def __init__(self, *a, **k):
  super().__init__(*a, **k)
  if "grupos" not in capt and any("NO LLEG" in str(x) for x in self.keys()):
   capt["grupos"] = self
A.collections = types.SimpleNamespace(OrderedDict=OD)
A.time = types.SimpleNamespace(sleep=lambda s: None)
orig_desc = A.descargar_ots
def desc(*a):
 capt["ots"] = orig_desc(*a)
 return capt["ots"]
A.descargar_ots = desc
orig_trk = A.descargar_tracking
def trk():
 capt["trk"] = orig_trk()
 return capt["trk"]
A.descargar_tracking = trk
A.modo_hora()
grupos = capt.get("grupos") or {}
tag = re.compile(r"<[^>]+>")
gen = (dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds").replace("+00:00", "Z")
hora_peru = A.AHORA.strftime("%Y-%m-%d %H:%M")
alertas = []
for orden, (titulo, items) in enumerate(grupos.items(), 1):
 emoji, nombre = titulo.split(" ", 1)
 for it in items:
  m = re.search(r"maps\.google\.com/\?q=([-\d.]+),([-\d.]+)", it)
  partes = it.split(" · ")
  bk = partes[4][3:] if len(partes) > 4 and partes[4].startswith("BK ") else ""
  detalle = " · ".join(p for p in partes[5:] if not p.startswith('<a href') and not p.startswith("📍"))
  detalle = tag.sub("", detalle).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").strip()
  dia = "hoy" if partes[3].replace("cita ", "")[:5] == f"{A.AHORA:%d/%m}" else "mañana"
  alertas.append({
   "tipo": nombre, "icono": emoji, "orden": orden, "dia": dia,
   "pedido": tag.sub("", partes[0]), "operador": partes[1], "tracto": tag.sub("", partes[2]),
   "cita": partes[3].replace("cita ", ""), "bk": bk, "detalle": detalle,
   "lat": float(m.group(1)) if m else None, "lng": float(m.group(2)) if m else None,
   "generado": hora_peru,
  })
trkd = {t.get("OTId"): t for t in capt.get("trk", [])}
nal = collections.Counter(a["pedido"] for a in alertas)
ots = []
for o in capt.get("ots", []):
 cita = A.fecha(o.get("FHPosicionInicial"))
 est = (o.get("Estado") or "").upper()
 if not cita or est in ("FINALIZADA", "ANULADA", "CANCELADA") or cita.date() not in (A.AHORA.date(), A.AHORA.date() + dt.timedelta(days=1)):
  continue
 hi = A.hitos(o)
 t = trkd.get(o.get("OTId")) or {}
 eta = A.fecha(t.get("FHEta"))
 f = lambda v: v.strftime("%d/%m %H:%M") if v else None
 if hi["puerto"]: etapa = "En puerto"
 elif hi["pack_out"]: etapa = "Salió de planta"
 elif hi["pack_in"] or hi["garita"]: etapa = "En planta"
 elif hi["alm_out"]: etapa = "En ruta a planta"
 elif hi["alm_in"]: etapa = "En alm. vacío"
 else: etapa = "Por iniciar"
 ped = str(o.get("SerieNumero") or "")
 ots.append({
  "dia": "hoy" if cita.date() == A.AHORA.date() else "mañana",
  "pedido": ped, "bk": o.get("NBooking") or "", "operador": A.opl_corto(o.get("D_OPL")), "tracto": o.get("D_Vehiculo1") or "",
  "cita": f"{cita:%d/%m %H:%M}", "cita_iso": cita.strftime("%Y-%m-%dT%H:%M"), "etapa": etapa,
  "alm_retiro": o.get("D_AlmacenRetiro") or "", "ruta": o.get("D_Ruta") or "",
  "contenedor": o.get("NContenedor") or "", "carreta": o.get("D_Vehiculo2") or "", "conductor": o.get("D_Chofer") or "", "naviera": o.get("Naviera") or "", "eir": "Sí" if o.get("FechaEIR") else "No",
  "cita_puerto": "Sí" if o.get("UltimaFecha_CitaPuerto") else "No",
  "alm_in": f(hi["alm_in"]), "alm_out": f(hi["alm_out"]), "pack_in": f(hi["pack_in"] or hi["garita"]),
  "pack_out": f(hi["pack_out"]), "gps": t.get("GpsUpdated") or "", "movimiento": t.get("MovementStatus") or "",
  "ubicacion": A.ubic(t) if t else "", "lat": t.get("LastLat"), "lng": t.get("LastLng"),
  "alertas": nal.get(ped, 0), "generado": hora_peru,
  "eta": f"{eta:%d/%m %H:%M}" if eta else "", "eta_iso": eta.strftime("%Y-%m-%dT%H:%M") if eta else "", "vel": t.get("LastVel"),
 })
ots.sort(key=lambda r: r["cita_iso"])
import docs_flota
ndoc = docs_flota.agregar(alertas, ots, A.AHORA.date(), hora_peru)
meta = [{"label": "Generado", "value": f"{hora_peru} (hora Perú)"}, {"label": "Fuente", "value": "API TMS vanguard.tmscontrolvg.com, lógica de alertas_uva.py"}]
json.dump({"rows": alertas, "meta": meta}, open("alertas_web.json", "w"), ensure_ascii=False)
json.dump({"rows": ots, "meta": meta}, open("ots_web.json", "w"), ensure_ascii=False)
print(json.dumps({"generado_utc": gen, "hora_peru": hora_peru, "alertas": len(alertas), "ots": len(ots)}))
