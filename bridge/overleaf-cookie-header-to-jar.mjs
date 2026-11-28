import fs from "node:fs";
import path from "node:path";
import { URL } from "node:url";

const target = process.argv[2];
const header = process.env.OVERLEAF_COOKIE_HEADER || "";
const baseUrl = process.env.OVERLEAF_BASE_URL || "https://www.overleaf.com";

if (!target) throw new Error("A cookie-jar target path is required");
if (!header || /[\r\n\0]/.test(header) || Buffer.byteLength(header) > 8192) {
  throw new Error("Invalid Overleaf cookie header");
}

let origin;
try {
  origin = new URL(baseUrl);
} catch {
  throw new Error("OVERLEAF_BASE_URL must be a valid HTTP(S) URL");
}
if (!["http:", "https:"].includes(origin.protocol) || !origin.hostname || origin.username || origin.password) {
  throw new Error("OVERLEAF_BASE_URL must be an HTTP(S) origin without credentials");
}
if (origin.pathname !== "/" || origin.search || origin.hash) {
  throw new Error("OVERLEAF_BASE_URL must contain only an origin, without a path, query, or fragment");
}

const secure = origin.protocol === "https:" ? "TRUE" : "FALSE";
const lines = ["# Netscape HTTP Cookie File", "# Private runtime copy; do not commit"];
for (const part of header.split(";")) {
  const entry = part.trim();
  if (!entry) continue;
  const i = entry.indexOf("=");
  if (i <= 0) continue;
  const name = entry.slice(0, i).trim();
  const value = entry.slice(i + 1).trim();
  if (!/^[!#$%&'*+.^_`|~0-9A-Za-z-]+$/.test(name) || /[\t\r\n]/.test(value)) continue;
  lines.push([origin.hostname, "FALSE", "/", secure, "0", name, value].join("\t"));
}
if (lines.length < 3) throw new Error("No valid Overleaf cookies found");

fs.mkdirSync(path.dirname(target), { recursive: true, mode: 0o700 });
fs.writeFileSync(target, lines.join("\n") + "\n", { mode: 0o600 });
fs.chmodSync(target, 0o600);
