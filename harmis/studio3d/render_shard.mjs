#!/usr/bin/env node
/**
 * Standalone Zero-Laptop Cloud 3D PBR Shard Renderer (GitHub Actions Matrix Ready).
 * Usage:
 *   node harmis/studio3d/render_shard.mjs <projectRelPath> <shardIdx> <numShards> <outShardMp4> [fps=30] [workers=2] [maxFrames=0]
 */
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { spawn, execFileSync } from "node:child_process";
import { chromium } from "playwright-core";

const [projArg, shardIdxArg, numShardsArg, outMp4Arg, fpsArg, workersArg, maxFramesArg] = process.argv.slice(2);
const repoRoot = process.cwd();
const projRel = (projArg || "harmis/studio3d/scooter_dogs_3d").replace(/^\/+|\/+$/g, "");
const shardIdx = Number(shardIdxArg || 0);
const numShards = Math.max(1, Number(numShardsArg || 1));
const outMp4 = path.resolve(outMp4Arg || `/tmp/shard_${shardIdx}.mp4`);
const fps = Number(fpsArg || 30);
const numWorkers = Math.max(1, Number(workersArg || 2));
const maxFrames = Number(maxFramesArg || 0);

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".woff2": "font/woff2",
};

const srv = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  const safePath = path.resolve(repoRoot, "." + urlPath);
  if (!safePath.startsWith(repoRoot) || !fs.existsSync(safePath) || fs.statSync(safePath).isDirectory()) {
    if (!urlPath.endsWith("favicon.ico")) console.error("[HTTP 404]", urlPath, "->", safePath);
    res.writeHead(404);
    res.end("Not found");
    return;
  }
  const ext = path.extname(safePath).toLowerCase();
  res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream", "Cache-Control": "no-cache" });
  fs.createReadStream(safePath).pipe(res);
});

await new Promise((r) => srv.listen(0, "127.0.0.1", r));
const port = srv.address().port;
const pageUrl = `http://127.0.0.1:${port}/${projRel}/index.html`;

const chromeCandidates = [
  process.env.CHROME_PATH,
  "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable",
  "/usr/bin/chromium-browser",
  "/usr/bin/chromium",
].filter(Boolean);
const executablePath = chromeCandidates.find((p) => fs.existsSync(p));

const browser = await chromium.launch({
  headless: true,
  executablePath,
  args: [
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-dev-shm-usage",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    "--font-render-hinting=none",
    "--hide-scrollbars",
    "--mute-audio",
  ],
});

const probe = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
probe.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") console.error(`[probe:${m.type()}]`, m.text()); });
probe.on("pageerror", (e) => console.error("[probe:pageerror]", e.message));
probe.on("requestfailed", (r) => console.error("[probe:404]", r.url(), r.failure()?.errorText));
await probe.goto(pageUrl);
await probe.waitForFunction(() => window.READY === true, null, { timeout: 25000 });
const dur = await probe.evaluate(() => window.DUR);
await probe.close();

const totalFrames = maxFrames > 0 ? maxFrames : Math.ceil(dur * fps);
const framesPerShard = Math.ceil(totalFrames / numShards);
const shardStart = shardIdx * framesPerShard;
const shardEnd = Math.min(totalFrames, shardStart + framesPerShard);

if (shardStart >= shardEnd) {
  console.log(`Shard ${shardIdx}/${numShards}: empty range (${shardStart}..${shardEnd}), exiting.`);
  await browser.close();
  srv.close();
  process.exit(0);
}

const shardCount = shardEnd - shardStart;
console.log(`Shard ${shardIdx}/${numShards}: frames [${shardStart}..${shardEnd - 1}] (${shardCount} frames) via ${numWorkers} workers...`);
const t0 = Date.now();
const subParts = [];

async function runWorker(wIdx, fStart, fEnd) {
  const subMp4 = `/tmp/sub_${shardIdx}_${wIdx}.mp4`;
  subParts[wIdx] = subMp4;
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on("pageerror", (e) => console.error(`[S${shardIdx}:W${wIdx}] pageerror:`, e.message));
  await page.goto(pageUrl);
  await page.waitForFunction(() => window.READY === true, null, { timeout: 180000 });

  const ff = spawn("ffmpeg", [
    "-y", "-loglevel", "error",
    "-f", "image2pipe", "-framerate", String(fps), "-c:v", "mjpeg", "-i", "-",
    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
    subMp4,
  ], { stdio: ["pipe", "inherit", "inherit"] });

  const BATCH = 6;
  for (let f = fStart; f < fEnd; f += BATCH) {
    const times = [];
    for (let k = f; k < Math.min(fEnd, f + BATCH); k++) times.push(k / fps);
    const b64List = await page.evaluate((ts) => ts.map((s) => window.captureFrameB64(s, 0.93)), times);
    for (const b64 of b64List) {
      const buf = Buffer.from(b64, "base64");
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
    }
    const done = Math.min(fEnd, f + BATCH) - fStart;
    if (done % 48 < BATCH || done === fEnd - fStart) {
      console.log(`[S${shardIdx}:W${wIdx}] ${done}/${fEnd - fStart} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    }
  }
  ff.stdin.end();
  await new Promise((resolve, reject) => {
    ff.on("close", (c) => (c === 0 ? resolve() : reject(new Error(`ffmpeg exited ${c}`))));
  });
  await page.close();
}

const perW = Math.ceil(shardCount / numWorkers);
const jobs = [];
for (let w = 0; w < numWorkers; w++) {
  const s = shardStart + w * perW;
  const e = Math.min(shardEnd, s + perW);
  if (s < e) jobs.push(runWorker(w, s, e));
}
await Promise.all(jobs);

fs.mkdirSync(path.dirname(outMp4), { recursive: true });
if (subParts.filter(Boolean).length === 1) {
  fs.copyFileSync(subParts[0], outMp4);
} else {
  const listFile = `/tmp/concat_${shardIdx}.txt`;
  fs.writeFileSync(listFile, subParts.filter(Boolean).map((p) => `file '${p}'`).join("\n") + "\n");
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listFile, "-c", "copy", outMp4], { stdio: "inherit" });
}

console.log(`Shard ${shardIdx} DONE -> ${outMp4} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
await browser.close();
srv.close();
process.exit(0);
