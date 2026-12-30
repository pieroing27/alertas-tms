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
# ---- Documentación vencida (Excel FLOTA TOTAL cifrado en flota.enc); autocontenido: si algo falla solo avisa ----
import os, unicodedata
def _leer_flota():
    import cifrar, urllib.request
    for r in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "flota.enc"), "/home/claude/app/flota.enc", "flota.enc"):
        if os.path.exists(r): return cifrar.descifrar(r)
    txt = urllib.request.urlopen("https://raw.githubusercontent.com/pieroing27/alertas-tms/code/flota.enc", timeout=60).read().decode()
    return cifrar.descifrar_texto(txt)
"""Alerta DOCUMENTACIÓN VENCIDA: cruza las OTs vigentes con flota.enc (Excel FLOTA TOTAL cifrado)."""
CH = ("SCTR", "Brevete", "Cert. Médico", "Antecedentes / CUL", "Examen toxicológico", "Ficha Salud y Capacitación")
def _n(s): return set(re.findall(r"[a-z]+", unicodedata.normalize("NFD", (s or "").lower()).encode("ascii", "ignore").decode()))
def _venc(r, hoy, filtro):
    out = []
    for d, x in r["docs"].items():
        if not filtro(d): continue
        if x["f"] and dt.date.fromisoformat(x["f"]) < hoy: out.append((d, dt.date.fromisoformat(x["f"]).strftime("%d/%m/%Y")))
        elif x["v"] and not x["f"]: out.append((d, "sin fecha"))
    return out
def _fusion(rs):
    """Une filas repetidas de una misma placa/persona: por documento queda la fecha más reciente."""
    m = {}
    for r in rs:
        for k, x in r["docs"].items():
            a = m.setdefault(k, {"f": None, "v": False})
            if x["f"] and (not a["f"] or x["f"] > a["f"]): a["f"] = x["f"]
            a["v"] = a["v"] or x["v"]
    return {"docs": m}
def _agregar_docs(alertas, ots, hoy, hora_peru):
    """Agrega filas a 'alertas' y suma 1 a ots[].alertas. Devuelve cuántas OTs. No falla la corrida si falta el archivo."""
    try:
        data = json.loads(_leer_flota()); reg = data["reg"]
    except Exception as e:
        print("AVISO docs vencidos:", e); return 0
    bt, bc = {}, {}
    for r in reg:
        bt.setdefault(r["tracto"], []).append(r); bc.setdefault(r["carreta"], []).append(r)
    k = 0
    for o in ots:
        t = (o["tracto"] or "").strip().upper(); c = (o["carreta"] or "").strip().upper(); docs = []
        for r in ([_fusion(bt[t])] if t in bt else []): docs += [{"de": "Tracto", "id": t, "nom": "", "dni": "", "doc": d, "f": f} for d, f in _venc(r, hoy, lambda d: "Tracto" in d or d in ("SOAT", "Tarjeta de Circulación"))]
        for r in ([_fusion(bc[c])] if c in bc else []): docs += [{"de": "Carreta", "id": c, "nom": "", "dni": "", "doc": d, "f": f} for d, f in _venc(r, hoy, lambda d: "Carreta" in d)]
        cn = _n(o["conductor"]); cond = {}
        if cn:
            cand = [(len(cn & _n(r["chofer"])), r) for r in reg]
            mx = max([x for x, _ in cand] + [0])
            sel = [r for x, r in cand if x >= 2 and x == mx]          # solo la(s) persona(s) con mejor coincidencia de nombre
            if any(r["dni"] for r in sel): sel = [r for r in sel if r["dni"]]  # duplicado del Excel sin DNI: se descarta
            grp = {}
            for r in sel: grp.setdefault(r["dni"] or r["chofer"].lower(), []).append(r)
            for g in grp.values():
                r0 = g[0]; cond[r0["chofer"]] = r0["dni"] or "sin dato"
                docs += [{"de": "Conductor", "id": r0["chofer"], "nom": r0["chofer"], "dni": r0["dni"] or "sin dato", "doc": d, "f": f} for d, f in _venc(_fusion(g), hoy, lambda d: d in CH)]
        vistos = set(); u = []
        for x in docs:
            kk = (x["de"], x["id"] if x["de"] != "Conductor" else x["dni"], x["doc"], x["f"])
            if kk not in vistos: vistos.add(kk); u.append(x)
        docs = sorted(u, key=lambda x: ("Tracto", "Carreta", "Conductor").index(x["de"]))
        if docs:
            k += 1; o["alertas"] = o.get("alertas", 0) + 1
            nom = " / ".join(f"{n} (DNI {v})" for n, v in sorted(cond.items())) or (o["conductor"] or "sin dato").strip()
            lin = [f'{x["de"]} {x["id"]}' + (f' (DNI {x["dni"]})' if x["dni"] else "") + f' · {x["doc"]} venció {x["f"]}' for x in docs]
            alertas.append({"tipo": "DOCUMENTACIÓN VENCIDA", "icono": "🗂️", "orden": 14, "dia": o["dia"], "pedido": o["pedido"], "operador": o["operador"],
                            "tracto": o["tracto"], "cita": o["cita"], "bk": o["bk"], "carreta": c, "conductor": " / ".join(sorted(cond)) or (o["conductor"] or "sin dato").strip(), "dni": " / ".join(cond[n] for n in sorted(cond)) or "sin dato", "docs": docs,
                            "detalle": f'Tracto {t or "sin dato"} · Carreta {c or "sin dato"} · Conductor {nom}\n' + "\n".join("• " + x for x in lin),
                            "lat": None, "lng": None, "generado": hora_peru})
    return k
try:
    ndoc = _agregar_docs(alertas, ots, A.AHORA.date(), hora_peru)
except Exception as ex:
    ndoc = 0; print('AVISO docs vencidos:', str(ex)[:150])
meta = [{"label": "Generado", "value": f"{hora_peru} (hora Perú)"}, {"label": "Fuente", "value": "API TMS vanguard.tmscontrolvg.com, lógica de alertas_uva.py"}]
json.dump({"rows": alertas, "meta": meta}, open("alertas_web.json", "w"), ensure_ascii=False)
json.dump({"rows": ots, "meta": meta}, open("ots_web.json", "w"), ensure_ascii=False)
print(json.dumps({"generado_utc": gen, "hora_peru": hora_peru, "alertas": len(alertas), "ots": len(ots)}))
