#!/usr/bin/env node
/* Fast screenshots of song pages for regress.py and sheet.py.
   One headless Chrome for the whole run; every page is loaded once (?render=1) and each frame is drawn with
   window.renderAt(t), exactly like render.js draws the MP4 (frames are a pure function of t).

     node engine/shoot.js jobs.json

   jobs.json: { "tabs": 4,
                "jobs": [ { "page": "C:/.../kinetic.html", "query": "&safe=1",
                            "frames": [ {"t": 12.5, "out": "C:/tmp/f0.png"}, ... ] }, ... ] }
   Pages are spread over the tabs; full 1080x1920 PNGs are written to "out" (scale them in Python).
   Repeatable bit for bit (tested: two runs over all songs, 0 differing pixels) thanks to: software rendering,
   a full repaint before every frame and full-size screenshots. Do NOT let Chrome scale the screenshot
   (captureScreenshot clip.scale): that output differs a little from run to run.
   Prints one line per page: "OK <page>" or "ERR <page>: <reason>". Exit code 1 if any page failed.
   No npm packages: DevTools protocol over Node's built-in WebSocket (Node 22+). */
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const { pathToFileURL } = require('url');

// Chrome: CHROME_PATH env var, else the usual install locations (Windows, macOS, Linux)
const CHROME = process.env.CHROME_PATH || [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  path.join(os.homedir(), 'AppData/Local/Google/Chrome/Application/chrome.exe'),
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
].find(p => fs.existsSync(p)) || 'chrome';
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const TABS = Math.max(1, Math.min(spec.tabs || 4, spec.jobs.length));
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function main() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'kinetic-shoot-'));
  const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--hide-scrollbars', '--window-size=1080,1920', '--force-device-scale-factor=1', '--mute-audio',
    // software rendering: GPU rasterization is not bit-for-bit repeatable (edges differ between runs), regress.py needs that
    '--disable-gpu',
    // every tab in its own window and never throttled: background tabs in headless Chrome may stop drawing frames
    '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding',
    'about:blank']);
  const wsUrl = await new Promise((res, rej) => {
    let buf = '';
    chrome.stderr.on('data', d => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) res(m[1]); });
    chrome.on('exit', c => rej(new Error('Chrome exited: ' + c)));
    setTimeout(() => rej(new Error('Chrome did not start')), 20000);
  });
  const ws = new WebSocket(wsUrl);
  await new Promise(r => ws.addEventListener('open', r));
  let id = 0; const pending = new Map();
  ws.addEventListener('message', ev => { const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); } });
  const send = (method, params = {}, sessionId, ms = 30000) => new Promise((res, rej) => {
    const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params, sessionId }));
    setTimeout(() => { if (pending.has(i)) { pending.delete(i); rej(new Error(method + ': no answer in ' + ms / 1000 + ' s')); } }, ms); });

  async function openTab() {
    const { targetId } = await send('Target.createTarget', { url: 'about:blank', newWindow: true });
    const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
    const S = (m, p, ms) => send(m, p, sessionId, ms);
    await S('Page.enable');
    await S('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
    const evalJs = async expr => {
      const r = await S('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
      return r.result.value;
    };
    return { S, evalJs };
  }

  async function shootPage(tab, job) {
    const url = pathToFileURL(path.resolve(job.page)).href + '?render=1&t=0' + (job.query || '');
    await tab.S('Page.navigate', { url });
    await sleep(150);                                   // let the old document go before polling the new one
    let ok = false;
    for (let k = 0; k < 300; k++) {                     // up to 30 s for fonts + layout
      try { if (await tab.evalJs('document.readyState==="complete" && !!window.ready')) { ok = true; break; } } catch (e) {}
      await sleep(100);
    }
    if (!ok) throw new Error('page did not get ready (JS error or missing timings.js?)');
    await tab.evalJs('window.ready');
    for (const f of job.frames) {
      // repaint from scratch: hide the page for one frame so Chrome drops its old raster tiles (otherwise pixels on tile
      // seams depend on the frames drawn before), then draw t and wait for two painted frames
      await tab.evalJs(`document.documentElement.style.display='none'; new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))`);
      await tab.evalJs(`document.documentElement.style.display=''; renderAt(${(+f.t).toFixed(5)}); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))`);
      const cap = () => tab.S('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true }, 15000);   // lossless, faster encoder
      let r;
      try { r = await cap(); }
      catch (e) { await tab.S('Page.bringToFront'); r = await cap(); }   // one retry, then the page is reported as failed
      const { data } = r;
      fs.writeFileSync(f.out, Buffer.from(data, 'base64'));
    }
  }

  const tabs = await Promise.all(Array.from({ length: TABS }, openTab));
  let next = 0, failed = 0;
  await Promise.all(tabs.map(async tab => {
    while (next < spec.jobs.length) {
      const job = spec.jobs[next++];
      try { await shootPage(tab, job); console.log('OK ' + job.page); }
      catch (e) { failed++; console.log('ERR ' + job.page + ': ' + e.message); }
    }
  }));
  ws.close(); chrome.kill();
  await sleep(300);
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {}
  process.exit(failed ? 1 : 0);
}
main().catch(e => { console.error('ERR ' + e.message); process.exit(1); });
