#!/usr/bin/env node
/* Render a kinetic page to MP4 (1080x1920): headless Chrome draws every frame with window.renderAt(t),
   the frames go straight into ffmpeg together with the song's mp3.

     node render.js "songs/future built slow/kinetic.html"            # whole song, 30 fps
     node render.js "songs/future built slow/kinetic.html" --fps 60
     node render.js "songs/x/kinetic.html" --from 10 --to 14          # quick test of a fragment
     node render.js "songs/x/kinetic.html" --out "C:/somewhere/test.mp4"
     --tabs 4    how many Chrome tabs draw frames in parallel (default 4; frames are a pure function of t)
     --png       lossless PNG frames instead of JPEG 95 (about 3x slower, practically the same result)
     --afade in,out   audio fade in / out in seconds. Fragments (--from/--to) get 0.05,0.4 by default so the
                      music does not cut mid-note; whole song: none.
                      --afade 0 = no fade.

   Output (default): next to the page, named after the mp3 (e.g. "Future Built slow.mp4").
   No npm packages: talks to Chrome over the DevTools protocol with Node's built-in WebSocket. */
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
const args = process.argv.slice(2);
const FLAGS_WITH_VALUE = ['--fps', '--from', '--to', '--out', '--tabs', '--afade'];
const opt = (name, def) => { const i = args.indexOf('--'+name); return i >= 0 ? args[i+1] : def; };
const page = args.find((a, i) => !a.startsWith('--') && !FLAGS_WITH_VALUE.includes(args[i-1]));
if (!page || !fs.existsSync(page)) { console.error('Usage: node render.js <page.html> [--fps 30] [--from s] [--to s] [--out file.mp4] [--tabs 4] [--png]'); process.exit(1); }
const FPS = +opt('fps', 30), TABS = Math.max(1, +opt('tabs', 4)), PNG = args.includes('--png');

async function main() {
  // ---- start Chrome and connect to it
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'kinetic-render-'));
  const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--hide-scrollbars', '--window-size=1080,1920', '--force-device-scale-factor=1', '--mute-audio', 'about:blank']);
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
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => {
    const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params, sessionId })); });

  // ---- one tab with the page in render mode
  const url = pathToFileURL(path.resolve(page)).href + '?render=1&t=0';
  async function openTab() {
    const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
    const S = (m, p) => send(m, p, sessionId);
    await S('Page.enable');
    await S('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
    await S('Page.navigate', { url });
    const evalJs = async expr => {
      const r = await S('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
      return r.result.value;
    };
    for (let k = 0; k < 300; k++) { try { if (await evalJs('!!window.ready')) break; } catch (e) {} await new Promise(r => setTimeout(r, 100)); }
    await evalJs('window.ready');
    const shot = async t => {
      await evalJs(`renderAt(${t.toFixed(5)}); true`);
      const { data } = await S('Page.captureScreenshot', PNG ? { format: 'png' } : { format: 'jpeg', quality: 95 });
      return Buffer.from(data, 'base64');
    };
    return { evalJs, shot };
  }
  const tabs = await Promise.all(Array.from({ length: TABS }, openTab));
  const info = await tabs[0].evalJs('({dur: DUR, audio: K.audio})');

  const t0 = Math.max(0, +opt('from', 0)), t1 = Math.min(info.dur, +opt('to', info.dur));
  const nFrames = Math.max(1, Math.round((t1 - t0) * FPS));
  const audio = info.audio ? path.join(path.dirname(path.resolve(page)), decodeURIComponent(info.audio)) : null;
  const part = opt('from') || opt('to') ? `_${t0}-${t1}` : '';
  const out = opt('out', path.join(path.dirname(path.resolve(page)),
    (audio ? path.basename(audio, path.extname(audio)) : path.basename(page, '.html')) + part + '.mp4'));
  console.log(`${page}: ${(t1-t0).toFixed(2)} s, ${nFrames} klatek @ ${FPS} fps, ${TABS} kart → ${out}`);
  // audio fades (fragments only, unless --afade says otherwise)
  const [fin, fout] = String(opt('afade', part ? '0.05,0.4' : '0')).split(',').map(v => Math.max(0, +v || 0));
  const afade = [fin > 0 ? `afade=t=in:st=0:d=${fin}` : '', (fout ?? fin) > 0 ? `afade=t=out:st=${Math.max(0, t1 - t0 - (fout ?? fin)).toFixed(3)}:d=${fout ?? fin}` : ''].filter(Boolean).join(',');

  // ---- ffmpeg: image frames from stdin + the mp3 (cut to the same fragment)
  const ff = spawn('ffmpeg', ['-y', '-hide_banner', '-loglevel', 'error',
    '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', PNG ? 'png' : 'mjpeg', '-i', '-',
    ...(audio && fs.existsSync(audio) ? ['-ss', String(t0), '-t', String(t1 - t0), '-i', audio, '-map', '0:v', '-map', '1:a', ...(afade ? ['-af', afade] : []), '-c:a', 'aac', '-b:a', '192k'] : []),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-r', String(FPS),
    '-movflags', '+faststart', '-shortest', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const ffDone = new Promise((res, rej) => ff.on('exit', c => c === 0 ? res() : rej(new Error('ffmpeg exit ' + c))));

  // ---- frames: tabs take the next free frame number; frames are written to ffmpeg strictly in order
  const started = Date.now(), done = new Map();
  let next = 0, written = 0;
  const progress = () => {
    const el = (Date.now() - started) / 1000, left = el / written * (nFrames - written);
    process.stdout.write(`\r  ${written}/${nFrames} klatek  (${el.toFixed(0)} s, zostalo ~${left.toFixed(0)} s)   `);
  };
  const flush = async () => {
    while (done.has(written)) {
      const buf = done.get(written); done.delete(written); written++;
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (written % FPS === 0 || written === nFrames) progress();
    }
  };
  let flushing = Promise.resolve();
  await Promise.all(tabs.map(async tab => {
    while (next < nFrames) {
      const i = next++;
      done.set(i, await tab.shot(t0 + i / FPS));
      flushing = flushing.then(flush);
      while (done.size > TABS * 8) await flushing;   // do not run too far ahead of ffmpeg
    }
  }));
  await flushing; await flush();
  ff.stdin.end();
  await ffDone;
  console.log(`\nGotowe: ${out}  (${((Date.now() - started) / 1000).toFixed(0)} s)`);
  ws.close(); chrome.kill();
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {}
}
main().catch(e => { console.error('\nBlad:', e.message); process.exit(1); });
