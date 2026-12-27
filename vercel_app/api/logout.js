const { secHeaders } = require("./_lib");
module.exports = (req, res) => {
  secHeaders(res);
  res.setHeader("Set-Cookie", "sid=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0");
  res.statusCode = 302;
  res.setHeader("Location", "/");
  res.end();
};
