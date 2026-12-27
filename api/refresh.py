import os, sys, io, json, time, hmac, hashlib, base64, runpy, contextlib, tempfile, urllib.request
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

RAW = "https://raw.githubusercontent.com/pieroing27/alertas-tms/code/"
ARCHIVOS = ["alertas_uva.py", "exportar_web.py", "publicar_web.py", "graficos.py", "cifrar.py", "plantilla.html", "estilo.css", "comun.js"]
ROOT = os.path.join(tempfile.gettempdir(), "tms_codigo")
CODIGO_T = [0]
LIM, VENTANA, TTL = 5, 3600, 120
USOS, CACHE = [], {"t": 0, "index": None, "graficos": None}

def b64u(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def sesion_ok(cookie):
    tok = ""
    for part in (cookie or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == "sid":
            tok = v
    secret = os.environ.get("SESSION_SECRET", "")
    if not tok or "." not in tok or not secret:
        return False
    p, s = tok.split(".", 1)
    exp = hmac.new(secret.encode(), p.encode(), hashlib.sha256).digest()
    try:
        if not hmac.compare_digest(b64u(s), exp):
            return False
        return json.loads(b64u(p)).get("exp", 0) > time.time() * 1000
    except Exception:
        return False

def bajar_codigo():
    if time.time() - CODIGO_T[0] < 600 and os.path.exists(os.path.join(ROOT, ARCHIVOS[0])):
        return
    os.makedirs(ROOT, exist_ok=True)
    for f in ARCHIVOS:
        data = urllib.request.urlopen(RAW + f + "?t=" + str(int(time.time())), timeout=60).read()
        open(os.path.join(ROOT, f), "wb").write(data)
    CODIGO_T[0] = time.time()

def ejecutar(nombre):
    sys.modules.pop("alertas_uva", None)
    sys.modules.pop("cifrar", None)
    try:
        runpy.run_path(os.path.join(ROOT, nombre), run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            raise RuntimeError(str(e.code))

def generar():
    bajar_codigo()
    os.makedirs(os.path.join(tempfile.gettempdir(), "tms_out"), exist_ok=True)
    os.chdir(os.path.join(tempfile.gettempdir(), "tms_out"))
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    with contextlib.redirect_stdout(io.StringIO()):
        for n in ("exportar_web.py", "publicar_web.py", "graficos.py"):
            ejecutar(n)
    CACHE["index"] = open("publico.html", "rb").read()
    CACHE["graficos"] = open("graficos.html", "rb").read()
    CACHE["t"] = time.time()

class handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/plain; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not sesion_ok(self.headers.get("Cookie")):
            return self._send(401, "Sesión requerida")
        q = parse_qs(urlparse(self.path).query)
        pag = "graficos" if q.get("p", [""])[0] == "graficos" else "index"
        ahora = time.time()
        USOS[:] = [t for t in USOS if ahora - t < VENTANA]
        quedan = LIM - len(USOS)
        fresco = CACHE[pag] is not None and ahora - CACHE["t"] < TTL
        if not fresco:
            if quedan <= 0:
                espera = int((VENTANA - (ahora - USOS[0])) / 60) + 1
                return self._send(429, f"Límite de {LIM} actualizaciones por hora. Podrás actualizar de nuevo en {espera} min.")
            USOS.append(ahora)
            quedan -= 1
            try:
                generar()
            except Exception as e:
                USOS.pop()
                return self._send(502, "No se pudo consultar el API ahora. Intenta de nuevo en unos minutos.")
        return self._send(200, CACHE[pag], "text/html; charset=utf-8", {"X-Refresh-Quedan": str(max(0, quedan)), "X-Refresh-Limite": str(LIM)})

    def log_message(self, *a):
        pass
