"""Convierte la hoja FLOTA TOTAL del Excel de control de flota en flota.enc (cifrado AES-GCM).
Uso: python3 cargar_flota.py <excel.xlsx> [salida=flota.enc]. Guarda fechas de TODOS los documentos
(el vencimiento se calcula en cada corrida contra la fecha actual)."""
import sys, json, datetime as dt, tempfile, os
sys.path.insert(0, "/home/claude")
import openpyxl, cifrar
def main(xlsx, out="flota.enc"):
    rows = list(openpyxl.load_workbook(xlsx, data_only=True, read_only=True)["FLOTA TOTAL"].iter_rows(values_only=True))
    hdr = rows[2]
    reg = []
    for i in range(3, len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        if a[12] == "Status" and b[12] == "Fechas":
            docs = {}
            for j in range(13, 29):
                f = b[j]
                docs[hdr[j]] = {"f": f.strftime("%Y-%m-%d") if isinstance(f, dt.datetime) else None, "v": a[j] == "VENCIDO"}
            reg.append({"tracto": (a[5] or "").strip().upper(), "carreta": (a[6] or "").strip().upper(), "chofer": (a[10] or "").strip(), "dni": (lambda v: v.zfill(8) if v.isdigit() and len(v) < 8 else v)(str(int(a[11])) if isinstance(a[11], (int, float)) else str(a[11] or "").strip()), "docs": docs})
    tmp = tempfile.mktemp(suffix=".json")
    json.dump({"cargado": dt.date.today().isoformat(), "reg": reg}, open(tmp, "w"), ensure_ascii=False)
    cifrar.cifrar(tmp, out); os.remove(tmp)
    print(f"flota: {len(reg)} registros -> {out}")
if __name__ == "__main__":
    main(*sys.argv[1:])
