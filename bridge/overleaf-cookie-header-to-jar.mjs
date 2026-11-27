import fs from "node:fs";
const target = process.argv[2];
const header = process.env.OVERLEAF_COOKIE_HEADER || "";
if (!target || !header || /[\r\n\0]/.test(header) || Buffer.byteLength(header) > 8192) {
  throw new Error("Invalid per-user Overleaf cookie header");
}
const lines = ["# Netscape HTTP Cookie File", "# In-memory per-user MCP session"];
for (const part of header.split(";")) {
  const entry = part.trim();
  if (!entry) continue;
  const i = entry.indexOf("=");
  if (i <= 0) continue;
  const name = entry.slice(0, i).trim();
  const value = entry.slice(i + 1).trim();
  if (!/^[!#$%&'*+.^_`|~0-9A-Za-z-]+$/.test(name) || /[\t\r\n]/.test(value)) continue;
  lines.push(["overleaf.est1.dev", "FALSE", "/", "TRUE", "0", name, value].join("\t"));
}
if (lines.length < 3) throw new Error("No Overleaf cookies found");
fs.mkdirSync(new URL(".", "file://" + target).pathname, {recursive:true, mode:0o700});
fs.writeFileSync(target, lines.join("\n") + "\n", {mode:0o600});
fs.chmodSync(target, 0o600);
