import { copyFile, mkdir, readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";
import postcss from "postcss";
import tailwind from "@tailwindcss/postcss";

const root = new URL("../../chrome-extension/", import.meta.url);
const output = new URL("dist/", root);
const frontend = new URL("../", import.meta.url);
const api = new URL(process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1");
const web = new URL(process.env.NEXT_PUBLIC_WEB_URL ?? "http://localhost:3000");
const ws = new URL(process.env.NEXT_PUBLIC_WS_URL ?? "/ws", api);
if (ws.protocol === "http:") ws.protocol = "ws:";
if (ws.protocol === "https:") ws.protocol = "wss:";
if (!["http:", "https:"].includes(api.protocol) || !["http:", "https:"].includes(web.protocol) || !["ws:", "wss:"].includes(ws.protocol)) {
  throw new Error("Use HTTP(S) for API and web URLs and WS(S) for the WebSocket URL.");
}
for (const url of [api, web, ws]) {
  if (url.username || url.password || url.search || url.hash) throw new Error("Use public endpoint URLs without credentials, query, or fragment.");
}

const manifest = JSON.parse(await readFile(new URL("manifest.json", root), "utf8"));
manifest.host_permissions = [`${api.origin}/*`];
manifest.content_security_policy.extension_pages = `script-src 'self'; object-src 'self'; connect-src ${api.origin} ${ws.origin}`;
await mkdir(output, { recursive: true });
const css = new URL("app/globals.css", frontend);
const result = await postcss([tailwind({ base: fileURLToPath(frontend) })]).process(await readFile(css, "utf8"), { from: fileURLToPath(css) });
await Promise.all([
  build({
    absWorkingDir: fileURLToPath(frontend),
    entryPoints: ["features/extension/panel.tsx"],
    bundle: true,
    minify: true,
    platform: "browser",
    target: "chrome116",
    outfile: fileURLToPath(new URL("panel.js", output)),
    define: {
      "process.env.NODE_ENV": JSON.stringify("production"),
      "process.env.NEXT_PUBLIC_API_URL": JSON.stringify(api.href),
      "process.env.NEXT_PUBLIC_WS_URL": JSON.stringify(ws.href),
      "process.env.NEXT_PUBLIC_WEB_URL": JSON.stringify(web.href.replace(/\/$/, "")),
    },
  }),
  copyFile(new URL("public/classsync.svg", frontend), new URL("classsync.svg", output)),
  copyFile(new URL("background/index.js", root), new URL("background.js", output)),
  copyFile(new URL("sidepanel/index.html", root), new URL("panel.html", output)),
  copyFile(createRequire(import.meta.url).resolve("@fontsource-variable/geist/files/geist-latin-wght-normal.woff2"), new URL("geist.woff2", output)),
  writeFile(new URL("panel.css", output), result.css + '\n@font-face{font-family:"Geist Variable";font-style:normal;font-weight:100 900;font-display:swap;src:url("./geist.woff2") format("woff2")}\n'),
  writeFile(new URL("manifest.json", output), JSON.stringify(manifest, null, 2) + "\n"),
]);
