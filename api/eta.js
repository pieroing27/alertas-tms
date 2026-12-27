const { put, get } = require("@vercel/blob");
const { verify, getCookie, secHeaders } = require("./_lib");
const RUTA = "eta_manual.json";
const MAX_EDAD = 48 * 3600 * 1000;
async function leer() {
  try {
    const r = await get(RUTA, { access: "private", useCache: false });
    if (!r || !r.stream) return {};
    return JSON.parse(await new Response(r.stream).text()) || {};
  } catch (e) { return {}; }
}
function limpiar(m) {
  const lim = Date.now() - MAX_EDAD, out = {};
  for (const [k, v] of Object.entries(m)) if (v && v.t > lim && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(v.eta || "")) out[k] = v;
  return out;
}
module.exports = async (req, res) => {
  secHeaders(res);
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  if (!verify(getCookie(req, "sid"))) return res.status(401).json({ error: "Sesión requerida" });
  if (req.method === "GET") return res.status(200).json({ eta: limpiar(await leer()) });
  if (req.method !== "POST") return res.status(405).json({ error: "Método no permitido" });
  const origin = req.headers.origin;
  if (origin && new URL(origin).host !== req.headers.host) return res.status(403).json({ error: "Origen no permitido" });
  const { pedido, eta } = req.body || {};
  if (typeof pedido !== "string" || !/^[A-Za-z0-9._-]{1,40}$/.test(pedido)) return res.status(400).json({ error: "Pedido no válido." });
  const quitar = eta === "" || eta === null;
  if (!quitar) {
    if (typeof eta !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(eta) || isNaN(Date.parse(eta + ":00Z"))) return res.status(400).json({ error: "Fecha y hora no válidas." });
  }
  const m = limpiar(await leer());
  if (quitar) delete m[pedido]; else m[pedido] = { eta, t: Date.now() };
  try {
    await put(RUTA, JSON.stringify(m), { access: "private", allowOverwrite: true, addRandomSuffix: false, contentType: "application/json" });
  } catch (e) { return res.status(500).json({ error: "No se pudo guardar. Intenta de nuevo." }); }
  return res.status(200).json({ eta: m });
};
