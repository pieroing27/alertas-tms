const { sign, secHeaders, checkPassword, TTL_MS } = require("./_lib");
const crypto = require("crypto");
const intentos = new Map();
const MAX = 5, VENTANA = 15 * 60 * 1000;
module.exports = async (req, res) => {
  secHeaders(res);
  if (req.method !== "POST") return res.status(405).json({ error: "Método no permitido" });
  const origin = req.headers.origin;
  if (origin && new URL(origin).host !== req.headers.host) return res.status(403).json({ error: "Origen no permitido" });
  const ip = String(req.headers["x-forwarded-for"] || "x").split(",")[0].trim();
  const now = Date.now();
  let a = intentos.get(ip);
  if (!a || now - a.t > VENTANA) a = { n: 0, t: now };
  if (a.n >= MAX) return res.status(429).json({ error: "Demasiados intentos. Espera 15 minutos." });
  const { user, password } = req.body || {};
  const ok = checkPassword(user || "", password || "");
  if (!ok) {
    a.n++; intentos.set(ip, a);
    await new Promise((r) => setTimeout(r, 600));
    return res.status(401).json({ error: "Usuario o contraseña incorrectos." });
  }
  intentos.delete(ip);
  const tok = sign({ u: "admin", exp: now + TTL_MS, n: crypto.randomBytes(8).toString("hex") });
  res.setHeader("Set-Cookie", `sid=${tok}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=${TTL_MS / 1000}`);
  return res.status(200).json({ ok: true });
};
