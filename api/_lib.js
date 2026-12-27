const crypto = require("crypto");
const SECRET = () => process.env.SESSION_SECRET || "";
const TTL_MS = 8 * 3600 * 1000;
function sign(payload) {
  const p = Buffer.from(JSON.stringify(payload)).toString("base64url");
  const s = crypto.createHmac("sha256", SECRET()).update(p).digest("base64url");
  return p + "." + s;
}
function verify(tok) {
  if (!tok || !SECRET()) return null;
  const [p, s] = String(tok).split(".");
  if (!p || !s) return null;
  const exp = crypto.createHmac("sha256", SECRET()).update(p).digest();
  let got;
  try { got = Buffer.from(s, "base64url"); } catch { return null; }
  if (got.length !== exp.length || !crypto.timingSafeEqual(got, exp)) return null;
  try {
    const d = JSON.parse(Buffer.from(p, "base64url").toString());
    return d.exp > Date.now() ? d : null;
  } catch { return null; }
}
function getCookie(req, name) {
  const h = req.headers.cookie || "";
  for (const part of h.split(";")) {
    const i = part.indexOf("=");
    if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return null;
}
function secHeaders(res) {
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("X-Frame-Options", "DENY");
  res.setHeader("Referrer-Policy", "no-referrer");
  res.setHeader("X-Robots-Tag", "noindex, nofollow, noarchive");
  res.setHeader("Strict-Transport-Security", "max-age=63072000; includeSubDomains");
  res.setHeader("Content-Security-Policy",
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");
}
function checkPassword(user, password) {
  const sha = (x) => crypto.createHash("sha256").update(String(x)).digest();
  const userOk = crypto.timingSafeEqual(sha(user), sha(process.env.ADMIN_USER || ""));
  const parts = String(process.env.ADMIN_PASS_HASH || "").split("$");
  let passOk = false;
  if (parts.length === 6 && parts[0] === "scrypt") {
    const [, N, r, p, salt, hash] = parts;
    const want = Buffer.from(hash, "hex");
    const got = crypto.scryptSync(String(password), Buffer.from(salt, "hex"), want.length, { N: +N, r: +r, p: +p });
    passOk = got.length === want.length && crypto.timingSafeEqual(got, want);
  }
  return userOk && passOk;
}
module.exports = { sign, verify, getCookie, secHeaders, checkPassword, TTL_MS };
