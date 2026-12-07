// Screenshots the real dashboard/rstack.html with Remotion's own headless Chrome. Throws on a blank or tiny image.
import { openBrowser } from "@remotion/renderer";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export const shootDashboard = async (htmlPath, route, outPng, d) => {
  const browser = await openBrowser("chrome", { logLevel: "error" });
  try {
    const page = await browser.newPage({ context: undefined, logLevel: "error", indent: false, pageIndex: 0, onBrowserLog: null, onLog: () => {} });
    await page.setViewport({ width: d.width, height: d.height, deviceScaleFactor: 1 });
    await page.goto({ url: pathToFileURL(htmlPath).href, timeout: d.timeoutMs });
    let hash = route;
    if (route.endsWith("@first")) {
      const key = await page.evaluate(() => (typeof FIGS !== "undefined" && FIGS[0] ? FIGS[0].key : ""));
      if (!key) throw new Error(`route ${route}: the dashboard has no figure`);
      hash = route.replace("@first", encodeURIComponent(key));
    }
    if (hash) await page.evaluate((h) => { location.hash = h; }, hash);
    await sleep(d.settleMs);
    const title = await page.evaluate(() => document.title);
    const shot = await page._client().send("Page.captureScreenshot", { format: "png" });
    const png = Buffer.from(shot.value.data, "base64");
    if (png.length < d.minPngBytes) throw new Error(`${outPng}: screenshot is ${png.length} bytes, below ${d.minPngBytes}; the dashboard looks blank`);
    writeFileSync(outPng, png);
    return { route: hash, bytes: png.length, title };
  } finally {
    await browser.close({ silent: true });
  }
};
