// node photo3d/video/record.mjs tour_shots.json [onlyShotIndex]   -> splat/rec/frames/<NN>/<ffff>.jpg
// Needs the viewer running (photo3d/serve.sh) and Google Chrome. PREVIEW=1 records 3 frames per shot to check framing.
import puppeteer from 'puppeteer-core';
import fs from 'fs';
const FPS = 30, W = 1920, H = 1080;
const SHOTS = JSON.parse(fs.readFileSync(process.argv[2] || 'tour_shots.json'));
const only = process.argv[3] != null ? Number(process.argv[3]) : null;
const ROOT = process.env.PROJECT_ROOT || process.cwd();
const URL_ = process.env.VIEWER_URL || 'http://localhost:5241';
const PREVIEW = process.env.PREVIEW === '1';
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: 'new', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', `--window-size=${W},${H}`, '--disable-background-timer-throttling', '--disable-renderer-backgrounding'],
  defaultViewport: { width: W, height: H, deviceScaleFactor: 1 }, protocolTimeout: 600000,
});
const page = await browser.newPage();
page.on('console', m => { if (m.type() === 'error') console.log('PAGE', m.text()) });
await page.goto(URL_ + '/tour.html', { waitUntil: 'load' });
await page.waitForFunction('window.READY === true', { timeout: 120000 });
for (let i = 0; i < SHOTS.length; i++) {
  if (only != null && i !== only) continue;
  const s = SHOTS[i]; const dir = `${ROOT}/splat/rec/frames/${String(i).padStart(2, '0')}/`;
  fs.mkdirSync(dir, { recursive: true });
  const t0 = Date.now();
  await page.evaluate((n, o) => window.prep(n, o), s.id, s);
  const N = PREVIEW ? 3 : Math.round(s.dur * FPS);
  for (let f = 0; f < N; f++) {
    const k = N === 1 ? 0 : f / (N - 1);
    await page.evaluate(k => window.frame(k), k);
    await page.screenshot({ path: `${dir}${String(f).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 92 });
  }
  console.log('shot', i, s.id, N, 'frames', ((Date.now() - t0) / 1000).toFixed(1) + 's');
}
await browser.close();
console.log('REC_DONE');
