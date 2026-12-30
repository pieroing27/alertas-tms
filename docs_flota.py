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
def _fusion(rs):
    """Une filas repetidas de una misma placa/persona: por documento queda la fecha más reciente."""
    m = {}
    for r in rs:
        for k, x in r["docs"].items():
            a = m.setdefault(k, {"f": None, "v": False})
            if x["f"] and (not a["f"] or x["f"] > a["f"]): a["f"] = x["f"]
            a["v"] = a["v"] or x["v"]
    return {"docs": m}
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
