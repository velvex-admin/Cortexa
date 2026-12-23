// Draws apps/web/public/hangar/*.webp. Needs a running server and `pnpm dev` (CORTEXA_COOKIE set).
const { chromium } = require("playwright");
const fs = require("fs");
(async () => {
  const b = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const p = await b.newPage({ deviceScaleFactor: 1 });
  p.on("pageerror", (e) => console.log(e.message));
  await p.goto("http://127.0.0.1:5173/pictures.html");
  await p.waitForFunction(() => window.draw);
  for (const f of fs.readdirSync(`${__dirname}/../hangar`)) {
    const key = f.replace(".json", "");
    const data = await p.evaluate((k) => window.draw(k), key);
    fs.writeFileSync(`${__dirname}/../apps/web/public/hangar/${key}.webp`, Buffer.from(data.split(",")[1], "base64"));
  }
  await b.close();
})();
