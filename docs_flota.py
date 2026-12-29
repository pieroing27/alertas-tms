"""Alerta DOCUMENTACIÓN VENCIDA: cruza las OTs vigentes con flota.enc (Excel FLOTA TOTAL cifrado)."""
import os, re, json, unicodedata, datetime as dt
import cifrar
RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flota.enc")
if not os.path.exists(RUTA): RUTA = "/home/claude/app/flota.enc"
CH = ("SCTR", "Brevete", "Cert. Médico", "Antecedentes / CUL", "Examen toxicológico", "Ficha Salud y Capacitación")
def _n(s): return set(re.findall(r"[a-z]+", unicodedata.normalize("NFD", (s or "").lower()).encode("ascii", "ignore").decode()))
def _venc(r, hoy, filtro):
    out = []
    for d, x in r["docs"].items():
        if not filtro(d): continue
        if x["f"] and dt.date.fromisoformat(x["f"]) < hoy: out.append((d, dt.date.fromisoformat(x["f"]).strftime("%d/%m/%Y")))
        elif x["v"] and not x["f"]: out.append((d, "sin fecha"))
    return out
def agregar(alertas, ots, hoy, hora_peru):
    """Agrega filas a 'alertas' y suma 1 a ots[].alertas. Devuelve cuántas OTs. No falla la corrida si falta el archivo."""
    try:
        data = json.loads(cifrar.descifrar(RUTA)); reg = data["reg"]
    except Exception as e:
        print("AVISO docs vencidos:", e); return 0
    bt, bc = {}, {}
    for r in reg:
        bt.setdefault(r["tracto"], []).append(r); bc.setdefault(r["carreta"], []).append(r)
    k = 0
    for o in ots:
        t = (o["tracto"] or "").strip().upper(); c = (o["carreta"] or "").strip().upper(); out = []
        for r in bt.get(t, []): out += [f"Tracto {d}: {f}" for d, f in _venc(r, hoy, lambda d: "Tracto" in d or d in ("SOAT", "Tarjeta de Circulación"))]
        for r in bc.get(c, []): out += [f"Carreta {d}: {f}" for d, f in _venc(r, hoy, lambda d: "Carreta" in d)]
        cn = _n(o["conductor"])
        if cn:
            for r in reg:
                if len(cn & _n(r["chofer"])) >= 2: out += [f"Conductor {d}: {f}" for d, f in _venc(r, hoy, lambda d: d in CH)]
        out = sorted(set(out))
        if out:
            k += 1; o["alertas"] = o.get("alertas", 0) + 1
            alertas.append({"tipo": "DOCUMENTACIÓN VENCIDA", "icono": "🗂️", "orden": 14, "dia": o["dia"], "pedido": o["pedido"], "operador": o["operador"],
                            "tracto": o["tracto"], "cita": o["cita"], "bk": o["bk"], "detalle": "; ".join(out), "lat": None, "lng": None, "generado": hora_peru})
    return k
