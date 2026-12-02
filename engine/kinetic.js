/* =====================================================================================
   Kinetic typography engine v1  (see engine/README.md)
   Song page loads, in this order:
     <link rel="stylesheet" href="../../engine/kinetic.css">
     <script src="timings.js"></script>
     <script src="../../engine/kinetic.js"></script>
     <script> kinetic({...}); ...scenes...; kineticStart({...}); </script>
   Everything is a pure function of time t (no state, no Math.random) so it can be
   rendered frame by frame (?render=1&t=12.5).
   Rule for changes: add new options / new effect names; never change what an existing
   one does (older songs depend on it). Bigger rework → engine/v2/.
   ===================================================================================== */

/* =========================== timing data (timings.js → window.TIMINGS) */
const TM = window.TIMINGS;
if(!TM){
  document.addEventListener('DOMContentLoaded',()=>{ document.body.innerHTML = '<p style="padding:40px;font:20px sans-serif;color:#fff;background:#111">Brak pliku timings.js obok strony - uruchom sync_lyrics.py albo zapisz czasy w editor.html.</p>'; });
  throw new Error('timings.js missing');
}
const LN = TM.lines;
const T  = (l,w) => LN[l].words[w].start;               // start of word w in line l
const E  = (l,w) => LN[l].words[w].end ?? (T(l,w)+0.3);  // end of that word
const D  = (l,w) => Math.max(0.05, E(l,w)-T(l,w));      // sung length
const LS = l => LN[l].words[0].start;                   // line start
const BEATS = TM.beats || [], BSTR = TM.beat_strength || [];
const DUR = TM.duration;
const spread = (dur,n) => i => i*Math.min(0.09, Math.max(0.035, dur*0.85/n));   // letter delays across a word

/* =========================== helpers */
const rnd = s => { const x = Math.sin(s*12.9898+78.233)*43758.5453; return x-Math.floor(x); };
const clamp = (v,a=0,b=1) => Math.max(a,Math.min(b,v));
const lerp = (a,b,p) => a+(b-a)*p;
const eOutCubic = p => 1-Math.pow(1-p,3);
const eOutExpo = p => p>=1 ? 1 : 1-Math.pow(2,-10*p);
const eOutBack = p => { const c1=1.9, c3=c1+1; return 1+c3*Math.pow(p-1,3)+c1*Math.pow(p-1,2); };
const eOutBounce = p => { const n=7.5625,d=2.75;
  if(p<1/d) return n*p*p; if(p<2/d) return n*(p-=1.5/d)*p+.75;
  if(p<2.5/d) return n*(p-=2.25/d)*p+.9375; return n*(p-=2.625/d)*p+.984375; };
const eInOut = p => p<.5 ? 4*p*p*p : 1-Math.pow(-2*p+2,3)/2;
const div = (cls,html='') => { const e=document.createElement('div'); e.className=cls; e.innerHTML=html; return e; };

/* =========================== config + DOM skeleton */
const K = {
  audio: null,                 // e.g. 'Song%20Name.mp3'
  fonts: [],                   // CSS font strings to wait for before measuring, e.g. '100px "Anton"'
  overlays: ['vignette'],      // any of 'grain','grain2','vignette' (flash is always there)
  hud: null,                   // {left:'▶ SIDE A', right:'92 BPM'} → chips with timecode + beat dot
  onScene: null,               // (bgElement, scene) => {} decorate every scene background
  ransom: {                    // letters({ransom:true}) cut-out letters
    fonts: ['anton'],
    palette: [['#141210','#ebe3cf'],['#f2c311','#141210']],
  },
  cam: { on:true, zmax:1.07, fx:.4, fy:.22, move:1.1, reveal:.9, focusSize:180, revealBefore:.95 },
  rowCx: 540,                  // default horizontal centre of row(...)
  sceneExit: .16,              // seconds of the scene exit transition
  flashAlpha: .55,
};
const scenes = [], items = [], fx = [];
let stage, camera, hudT, dot, grain, grain2, flash, audio, seek, tc, playBtn, startEl;

function kinetic(cfg={}){
  Object.assign(K, cfg, {ransom:{...K.ransom,...(cfg.ransom||{})}, cam:{...K.cam,...(cfg.cam||{})}});
  const ov = K.overlays.map(o=>`<div id="${o}"></div>`).join('');
  const hud = K.hud ? `<div id="hud"><div class="chip" id="hudL">${K.hud.left||''}&nbsp;&nbsp;<span id="hudT">00:00</span></div><div class="chip" id="hudR">${K.hud.right||''}<span id="dot"></span></div></div>` : '';
  document.body.insertAdjacentHTML('afterbegin', `
<div id="viewport"><div id="stage"><div id="camera"></div>${ov}<div id="flash"></div>${hud}</div></div>
<div id="start"><span>▶ PLAY</span></div>
<div id="controls"><button id="play">PLAY</button><input id="seek" type="range" min="0" max="${DUR}" step="0.01" value="0"><span id="tc">0.00 s</span></div>
<audio id="audio" preload="auto"></audio>`);
  const $ = id => document.getElementById(id);
  stage=$('stage'); camera=$('camera'); hudT=$('hudT'); dot=$('dot'); grain=$('grain'); grain2=$('grain2'); flash=$('flash');
  audio=$('audio'); seek=$('seek'); tc=$('tc'); playBtn=$('play'); startEl=$('start');
  if(K.audio) audio.src = K.audio;
}

/* =========================== building blocks */
// scene(start, end, bgClass, exit, opts)  exit: 'up' | 'left' | 'down' | null    opts: {revealAt}
function scene(start,end,bg,exit,opts={}){
  const el = div('scene'), b = div('bg '+bg), c = div('content');
  el.append(b,c); camera.appendChild(el);
  const s = {start,end,el,bg:b,content:c,exit,idx:scenes.length,opts};
  if(K.onScene) K.onScene(b,s);
  el.style.zIndex = 100-s.idx;
  scenes.push(s); return s;
}

/* a positioned, animated element.
   o: x,y,size,font,cls,color,css,rot,enter,maxw,z,update,t1,e,grow,exit,focus,el */
function word(s,t0,html,o={}){
  const el = o.el || div('w '+(o.font??'anton')+' '+(o.cls||''), html);
  if(o.el) el.classList.add('w');
  if(o.size) el.style.fontSize = o.size+'px';
  if(o.color) el.style.color = o.color;
  if(o.css) Object.assign(el.style,o.css);
  const x = o.x??540;
  if(o.z!=null) el.style.zIndex = o.z;
  s.content.appendChild(el);
  const it = {s,t0,el,x,y:o.y,rot:o.rot||0,enter:o.enter||'slam',maxw:o.maxw??920,fit:1,update:o.update,t1:o.t1,e:o.e,grow:o.grow||.28,
    exit:o.exit, focus:o.focus ?? (!o.el && (o.size||160)>=K.cam.focusSize)};
  items.push(it); return it;
}

/* word bound to the lyrics: starts and ends with word w of line l (pulses while sung) */
const wd = (s,l,w,html,o={}) => word(s,T(l,w),html,{...o,e:E(l,w)});

/* word made of individually animated letters.
   o.ransom → random cut-out letters (K.ransom fonts/palette); else plain letters with class o.lcls
   o.lanim: 'slam' | 'pour' | 'pop' | 'type'      o.delay: i => seconds (default i*stagger) */
function letters(s,t0,text,o={}){
  const seed = o.seed ?? Math.round(t0*100);
  const delay = o.delay || (i => i*(o.stagger??0.05));
  const RF = o.fonts || K.ransom.fonts, RP = o.palette || K.ransom.palette;
  let html = '';
  [...text].forEach((ch,i)=>{
    if(o.ransom){
      if(ch===' '){ html += '<span class="rl sp">&nbsp;</span>'; return; }
      const r = k => rnd(seed+i*7.13+k*1.7);
      const f = RF[Math.floor(r(1)*RF.length)];
      const p = RP[Math.floor(r(2)*RP.length)];
      html += `<span class="rl ${f}" style="background:${p[0]};color:${p[1]};font-size:${(0.82+r(4)*0.32).toFixed(2)}em" data-r="${((r(3)-.5)*16).toFixed(1)}" data-dy="${((r(5)-.5)*0.14).toFixed(2)}">${ch}</span>`;
    } else {
      html += `<span class="pl ${o.lcls||''}" data-r="0" data-dy="0">${ch===' '?'&nbsp;':ch}</span>`;
    }
  });
  const anim = o.lanim || 'slam';
  const it = word(s,t0,html,{...o,enter:o.enter||'none',update:(it,lt,t)=>{
    it.letters.forEach((L,i)=>{
      const d = lt-delay(i);
      L.style.opacity = d>=0 ? 1 : 0;
      if(d<0) return;
      let sc=1, dy=0;
      if(anim==='slam'){ const p=clamp(d/.08); sc=lerp(1.9,1,eOutCubic(p)); }
      else if(anim==='pour'){ const p=clamp(d/.32); dy=-420*(1-eOutBounce(p)); }
      else if(anim==='pop'){ sc=eOutBack(clamp(d/.16)); }
      let extra='';
      if(it.exit && it.exit.type==='scatter' && t>=it.exit.at){   // letters fly apart
        const et=t-it.exit.at, vx=(rnd(i*3.1+it.t0)-.5)*1500, vy=-450-rnd(i*5.3+it.t0)*650;
        extra=` translate(${vx*et}px,${vy*et+2600*et*et}px) rotate(${(rnd(i*7.7)-.5)*900*et}deg)`;
      }
      L.style.transform = `translateY(${(+L.dataset.dy)}em) translateY(${dy}px)${extra} rotate(${L.dataset.r}deg) scale(${sc})`;
    });
    if(o.update) o.update(it,lt,t);
  }});
  it.letters = [...it.el.children];
  return it;
}

/* free decoration element inside a scene (moved by an fx function) */
function fxEl(s,html,cls='fxl'){ const e=div(cls,html); s.content.appendChild(e); return e; }
const place = (e,x,y,rot=0,sc=1,extra='') => { e.style.transform=`translate(${x}px,${y}px) translate(-50%,-50%) rotate(${rot}deg) scale(${sc}) ${extra}`; };

/* =========================== rows: words laid out side by side after fonts load (measured widths)
   row(y, [items], gap=30, maxw=960, cx=K.rowCx) → sets y now, x of each item in kineticStart */
const ROWS = [];
function row(y, its, gap=30, maxw=960, cx){ its.forEach(it=>it.y=y); ROWS.push({its,gap,maxw,cx}); return its; }
function layoutRows(){
  ROWS.forEach(r=>{
    const ws = r.its.map(it=>it.el.offsetWidth*it.fit), cx = r.cx ?? K.rowCx;
    const tot = ws.reduce((a,b)=>a+b,0) + r.gap*(ws.length-1), k = tot>r.maxw ? r.maxw/tot : 1;
    let x = cx - tot*k/2;
    r.its.forEach((it,i)=>{ it.fit*=k; it.x = x + ws[i]*k/2; x += (ws[i]+r.gap)*k; });
  });
}
/* append a transform to an item inside its update(): addT(it,'rotate(5deg)') */
const addT = (it,str) => { it.el.style.transform += ' '+str; };

/* =========================== beats as a function of time */
const beatIdx = t => { let lo=0,hi=BEATS.length-1,k=-1; while(lo<=hi){ const m=(lo+hi)>>1; if(BEATS[m]<=t){k=m;lo=m+1;} else hi=m-1; } return k; };
const beatPulse = (t,dec=7) => { const k=beatIdx(t); return k<0 ? 0 : Math.exp(-(t-BEATS[k])*dec)*(0.55+0.45*(BSTR[k]??.5)); };   // 1 on a beat → 0

/* =========================== neon line drawing: a full-frame SVG layer inside a scene
   neonSvg(s, markup, {z, blur}) → <svg> 1080x1920; write filter="GLOW" on groups that should glow.
   byId(svg,'id') finds an element inside it (ids may repeat between scenes). */
let _neonN = 0;
function neonSvg(s, inner, o={}){
  const id = 'ngl'+(_neonN++), b = o.blur ?? 7;
  const e = fxEl(s, `<svg width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke-linecap="round" stroke-linejoin="round" style="overflow:visible"><defs><filter id="${id}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="${b}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>${inner.split('"GLOW"').join(`"url(#${id})"`)}</svg>`);
  e.style.zIndex = o.z ?? 1;
  return e.firstChild;
}
const byId = (root,id) => root.querySelector('#'+id);

/* =========================== stick figure (neon line character)
   const f = stick(svgOrGroup, {h:320, color:'#c6ff3a', width:9});
   stickPose(f, pose, x, groundY)   pose = POSE.stand | mixPose(a,b,p) | walkPose(phase) | {...}
   angles in degrees, 0 = hanging straight down, + = towards the right of the screen.
   pose keys: lean (torso), head (tilt), la1/la2 ra1/ra2 (upper/fore arm), ll1/ll2 rl1/rl2 (thigh/shin),
              mouth 0..1, dy (jump, px, negative = up), face (+1 right / -1 left: mouth side)
   After posing: f.pts = {hip, sh, head, lh, rh (hands), lf, rf (feet)} for attaching props. */
const POSE = {
  stand:  {lean:0, head:0, la1:-10, la2:-4, ra1:10, ra2:4, ll1:-5, ll2:0, rl1:5, rl2:0},
  hips:   {lean:0, head:0, la1:-40, la2:75, ra1:40, ra2:-75, ll1:-7, ll2:0, rl1:7, rl2:0},
  armsUp: {lean:0, head:0, la1:-155, la2:-10, ra1:155, ra2:10, ll1:-8, ll2:0, rl1:8, rl2:0},
  hail:   {lean:-3, head:0, la1:-10, la2:-4, ra1:150, ra2:15, ll1:-5, ll2:0, rl1:5, rl2:0},
  dance1: {lean:-7, head:-12, la1:-140, la2:-30, ra1:40, ra2:70, ll1:-18, ll2:0, rl1:22, rl2:-35},
  dance2: {lean:7, head:12, la1:-40, la2:-70, ra1:140, ra2:30, ll1:-22, ll2:35, rl1:18, rl2:0},
  step:   {lean:4, head:0, la1:-20, la2:-10, ra1:22, ra2:10, ll1:-14, ll2:0, rl1:28, rl2:-30},
};
const mixPose = (a,b,p) => { const o={}; new Set([...Object.keys(a),...Object.keys(b)]).forEach(k=>o[k]=lerp(a[k]??0,b[k]??0,p)); return o; };
// walk cycle, ph in radians (advance ph = 2π per two steps)
const walkPose = (ph,amp=1) => { const s=Math.sin(ph);
  return {lean:3*amp, head:0, la1:-8-22*s*amp, la2:-15*amp, ra1:8-22*s*amp, ra2:15*amp,
          ll1:26*s*amp, ll2:-28*amp*Math.max(0,Math.sin(ph-1.2)), rl1:-26*s*amp, rl2:-28*amp*Math.max(0,Math.sin(ph+Math.PI-1.2)),
          dy:-6*amp*Math.abs(Math.cos(ph))}; };
function stick(parent, o={}){
  const NS='http://www.w3.org/2000/svg', mk=(n,a)=>{ const e=document.createElementNS(NS,n); for(const k in a) e.setAttribute(k,a[k]); return e; };
  const c=o.color||'#c6ff3a', w=o.width||Math.max(4,(o.h||320)/34);
  const g=mk('g',{}), body=mk('path',{stroke:c,'stroke-width':w,fill:'none'}), head=mk('circle',{stroke:c,'stroke-width':w,fill:o.fill||'#0d0f14'}), mouth=mk('ellipse',{fill:c,stroke:'none'});
  g.append(body,head,mouth); parent.appendChild(g);
  return {g,body,head,mouth,h:o.h||320,pts:{}};
}
function stickPose(f,P,x,ground){
  const h=f.h, TH=.24*h, SH=.24*h, TO=.30*h, NE=.05*h, R=.085*h, UA=.16*h, FA=.15*h, r=Math.PI/180;
  const v=(p,len,a)=>[p[0]+len*Math.sin(a*r), p[1]+len*Math.cos(a*r)];
  const leg=(a1,a2)=>({ext:TH*Math.cos(a1*r)+SH*Math.cos((a1+a2)*r)});
  const ext=Math.max(leg(P.ll1||0,P.ll2||0).ext, leg(P.rl1||0,P.rl2||0).ext);
  const hip=[x+(P.dx||0), ground-ext+(P.dy||0)];
  const lk=v(hip,TH,P.ll1||0), lf=v(lk,SH,(P.ll1||0)+(P.ll2||0)), rk=v(hip,TH,P.rl1||0), rf=v(rk,SH,(P.rl1||0)+(P.rl2||0));
  const sh=v(hip,TO,180+(P.lean||0)), hc=v(sh,NE+R,180+(P.lean||0)+(P.head||0));
  const le=v(sh,UA,P.la1||0), lh=v(le,FA,(P.la1||0)+(P.la2||0)), re=v(sh,UA,P.ra1||0), rh=v(re,FA,(P.ra1||0)+(P.ra2||0));
  const p=q=>q[0].toFixed(1)+' '+q[1].toFixed(1);
  f.body.setAttribute('d',`M${p(lf)} L${p(lk)} L${p(hip)} L${p(rk)} L${p(rf)} M${p(hip)} L${p(sh)} M${p(lh)} L${p(le)} L${p(sh)} L${p(re)} L${p(rh)}`);
  f.head.setAttribute('cx',hc[0].toFixed(1)); f.head.setAttribute('cy',hc[1].toFixed(1)); f.head.setAttribute('r',R.toFixed(1));
  const face=P.face??1, m=clamp(P.mouth||0);
  f.mouth.setAttribute('cx',(hc[0]+face*R*.38).toFixed(1)); f.mouth.setAttribute('cy',(hc[1]+R*.35).toFixed(1));
  f.mouth.setAttribute('rx',(R*.22).toFixed(1)); f.mouth.setAttribute('ry',(R*.06+m*R*.26).toFixed(1));
  f.pts={hip,sh,head:hc,lh,rh,lf,rf,R};
}

/* =========================== camera: shake on beats/hits + 2D follow inside scenes */
let HITS = [], FLASHES = [];
function shake(t){
  let x=0,y=0,r=0,z=0;
  HITS.forEach(([h,a],i)=>{
    const d=t-h; if(d<0||d>.45) return;
    const k=a*Math.exp(-d*12), ang=rnd(i*3.3)*Math.PI*2, w=Math.cos(d*48);
    x+=Math.cos(ang)*k*w; y+=Math.sin(ang)*k*w; r+=(rnd(i*5.1)-.5)*k*.05*w;
    z+=(a>11?.018:.008)*Math.exp(-d*10);
  });
  return {x,y,r,z};
}
const mixCam = (a,b,p) => ({z:lerp(a.z,b.z,p), x:lerp(a.x,b.x,p), y:lerp(a.y,b.y,p)});
function camTarget(f){
  const C=K.cam, z = Math.max(1, Math.min(C.zmax, 1010/Math.max(1,f.w)));
  return {z, x:clamp(-(f.x-540)*z*C.fx, -(z-1)*540-30, (z-1)*540+30), y:clamp(-(f.y-960)*z*C.fy, -(z-1)*960-60, (z-1)*960+60)};
}
function buildCams(){
  scenes.forEach((s,si)=>{
    s.focus = items.filter(it=>it.s===s && it.focus).map(it=>({t0:it.t0, x:it.x, y:it.y, w:it.el.offsetWidth*it.fit})).sort((a,b)=>a.t0-b.t0);
    const last = s.focus.length ? s.focus[s.focus.length-1].t0 : s.start;
    s.revealAt = s.opts.revealAt ?? (si===scenes.length-1 ? DUR-1.6 : Math.max(last+0.45, s.end-K.cam.revealBefore));
  });
}
function sceneCam(s,t){
  const F=s.focus||[], id={z:1,x:0,y:0};
  if(!K.cam.on || !F.length) return id;
  let k=-1; for(let i=0;i<F.length;i++) if(F[i].t0<=t) k=i;
  let c = camTarget(F[Math.max(0,k)]);
  if(k>0) c = mixCam(camTarget(F[k-1]), c, eInOut(clamp((t-F[k].t0)/K.cam.move)));
  if(t>s.revealAt) c = mixCam(c, id, eInOut(clamp((t-s.revealAt)/K.cam.reveal)));
  return c;
}

/* =========================== render (pure function of t) */
function renderAt(t){
  t = clamp(t,0,DUR);
  const SX = K.sceneExit;
  scenes.forEach(s=>{
    const last = s.idx===scenes.length-1;
    const vis = t>=s.start-(SX+0.01) && (last || t<s.end);
    s.el.style.display = vis?'block':'none';
    if(!vis) return;
    let e = last ? 0 : clamp((t-(s.end-SX))/SX), ee=e*e, tr='none';
    if(e>0){
      if(s.exit==='up') tr=`translateY(${-2150*ee}px) rotate(${-5*e}deg)`;
      else if(s.exit==='left') tr=`translateX(${-1350*ee}px) rotate(${4*e}deg)`;
      else if(s.exit==='down') tr=`translateY(${2150*ee}px) rotate(${4*e}deg)`;
      else if(s.exit==='feed') tr=`translateY(${-1920*eInOut(e)}px)`;           // phone feed: straight up, no tilt
    }
    // the scene after a 'feed' exit is pushed in from below (both scroll together)
    const pv = scenes[s.idx-1];
    if(tr==='none' && pv && pv.exit==='feed' && t<pv.end)
      tr = `translateY(${1920*(1-eInOut(clamp((t-(pv.end-SX))/SX)))}px)`;
    s.el.style.transform = tr;
    const c = sceneCam(s,t);
    s.content.style.transform = `translate(${c.x}px,${c.y}px) scale(${c.z})`;
  });

  for(const it of items){
    const lt = t-it.t0;
    const vis = lt>=0 && (it.t1==null || t<it.t1);
    if(!vis){ it.el.style.visibility='hidden'; continue; }
    it.el.style.visibility='visible';
    let sx=1, sy=1, dx=0, dy=0, rot=it.rot, op=1, skew=0, clip=null;
    // ---- entrances
    switch(it.enter){
      case 'slam': { const p=clamp(lt/.09); const s=lerp(1.9,1,eOutCubic(p)) + (p>=1 ? .05*Math.exp(-(lt-.09)*16) : 0); sx=sy=s; break; }
      case 'pop':  { sx=sy=eOutBack(clamp(lt/.16)); break; }
      case 'drop': { dy=-900*(1-eOutBounce(clamp(lt/.38))); break; }
      case 'slideR': { const p=clamp(lt/.22); dx=1400*(1-eOutExpo(p)); skew=-28*(1-p); break; }
      case 'stamp': { const p=clamp(lt/.1); sx=sy=lerp(3.2,1,p*p); op=lerp(0,1,p); break; }
      case 'growX': { sx=eOutCubic(clamp(lt/it.grow)); break; }
      case 'growY': { sy=eOutCubic(clamp(lt/it.grow)); break; }
      case 'cut':  { op = lt<.07 ? (Math.floor(lt*60)%2) : 1; break; }
      case 'wipe': { clip = `inset(-20% ${(1-eOutCubic(clamp(lt/.3)))*120-10}% -20% -20%)`; break; }   // revealed like tape pulled off
    }
    // ---- individual exits
    let gone=false;
    if(it.exit && t>=it.exit.at){
      const et=t-it.exit.at, dir=it.exit.dir ?? (rnd(it.t0*7.3)>.5?1:-1);
      switch(it.exit.type){
        case 'fall': dy += -170*et + 2900*et*et; dx += dir*140*et; rot += dir*240*et; gone = et>1.1; break;          // peeled sticker drops
        case 'float': dy += -230*et - 300*et*et; dx += Math.sin(et*6+it.t0)*34; op *= clamp(1-et/1.1); sx*=1+.18*et; sy*=1+.18*et; gone = et>1.1; break;
        case 'erase': clip = `inset(-20% -20% -20% ${clamp(et/.32)*120-10}%)`; gone = et>.4; break;                    // wiped off left to right
        case 'crumple': { const q=clamp(et/.28); sx*=lerp(1,.1,q); sy*=lerp(1,.2,q); rot+=dir*q*340;
          if(et>.28){ const f=et-.28; dy+=-200*f+2900*f*f; dx+=dir*260*f; } gone = et>1.3; break; }
      }
    }
    if(gone){ it.el.style.visibility='hidden'; continue; }
    if(it.usesClip) it.el.style.clipPath = clip || 'none';
    // while the word is being sung it stays slightly 'pumped', then settles
    if(it.e!=null && lt>.12){ const on = t<it.e ? 1 : clamp(1-(t-it.e)/.18); const k=1+0.035*on*(0.6+0.4*Math.cos((t-it.t0)*9)); sx*=k; sy*=k; }
    it.el.style.opacity = op;
    it.el.style.transform = `translate(${it.x+dx}px,${it.y+dy}px) translate(-50%,-50%) rotate(${rot}deg) skewX(${skew}deg) scale(${sx*it.fit},${sy*it.fit})`;
    if(it.update) it.update(it,lt,t);
  }
  fx.forEach(f=>f(t));

  const sh = shake(t);
  camera.style.transform = `translate(${sh.x}px,${sh.y}px) rotate(${sh.r}deg) scale(${1+sh.z})`;

  const f = Math.floor(t*15);
  if(grain)  grain.style.transform  = `translate(${Math.floor(rnd(f)*300)-150}px,${Math.floor(rnd(f+.5)*300)-150}px)`;
  if(grain2) grain2.style.transform = `translate(${Math.floor(rnd(f+.2)*240)-120}px,${Math.floor(rnd(f+.7)*240)-120}px)`;
  let fl=0; FLASHES.forEach(h=>{const d=t-h; if(d>=0&&d<.12) fl=Math.max(fl,K.flashAlpha*(1-d/.12));});
  flash.style.opacity = fl;

  if(hudT){
    hudT.textContent = `00:${String(Math.floor(t)).padStart(2,'0')}`;
    let lb=-9; for(const b of BEATS){ if(b<=t) lb=b; else break; }
    dot.style.opacity = (0.25+0.75*Math.exp(-(t-lb)*6)).toFixed(2);
  }
}

/* =========================== start: shake list, fonts → fit widths → camera, player
   opts: {hits:[[time,amp],...], flashes:[time,...], beatAmp: strength => amp} */
function kineticStart(opts={}){
  const beatAmp = opts.beatAmp || (s => 3+7*s);
  HITS = [...BEATS.map((b,i)=>[b, beatAmp(BSTR[i]??0.4)]), ...(opts.hits||[])];
  FLASHES = opts.flashes || [];
  window.renderAt = renderAt;

  const fitAll = () => {
    scenes.forEach(s=>s.el.style.display='block');
    items.forEach(it=>{ const w=it.el.offsetWidth; it.fit = w>it.maxw ? it.maxw/w : 1; it.usesClip = it.enter==='wipe' || (it.exit && it.exit.type==='erase'); });
    if(ROWS.length) layoutRows();
    buildCams();
  };
  const params = new URLSearchParams(location.search);
  window.ready = (async()=>{
    await document.fonts.ready;
    await Promise.all(K.fonts.map(f=>document.fonts.load(f)));
    fitAll(); renderAt(+(params.get('t')||0)); return true;
  })();

  let PT = +(params.get('t')||0);
  if(params.has('render')){ document.body.classList.add('render'); return; }

  const resize = () => { const v=document.getElementById('viewport'); const k=Math.min(v.clientWidth/1080, v.clientHeight/1920); stage.style.transform=`scale(${k})`; };
  addEventListener('resize',resize); resize();
  // playback clock: follows the audio when it plays, otherwise runs on its own (silent) clock
  let playing=false, useAudio=true, clock0=0, t0=0, msg='';
  const setAudioTime = v => { try{ audio.currentTime=v; }catch(e){} };
  const start = () => {
    if(PT>=DUR-.05) PT=0;
    playing=true; playBtn.textContent='PAUSE'; startEl.style.display='none';
    clock0=performance.now(); t0=PT;
    if(useAudio){
      setAudioTime(PT);
      const p = audio.play();
      if(p && p.catch) p.catch(err=>{ useAudio=false; msg=' · no audio: '+err.name; clock0=performance.now(); t0=PT; });
    }
  };
  const stop = () => { playing=false; playBtn.textContent='PLAY'; audio.pause(); };
  const toggle = () => playing ? stop() : start();
  audio.onerror = () => { useAudio=false; msg=' · mp3 not loaded'; };
  audio.onended = () => stop();
  startEl.onclick = toggle; playBtn.onclick = toggle;
  const jump = v => { PT=clamp(v,0,DUR); clock0=performance.now(); t0=PT; if(useAudio) setAudioTime(PT); };
  seek.oninput = () => jump(+seek.value);
  addEventListener('keydown',e=>{
    if(e.code==='Space'){ e.preventDefault(); toggle(); }
    if(e.code==='ArrowRight') jump(PT+2);
    if(e.code==='ArrowLeft') jump(PT-2);
  });
  window.ready.then(()=>{
    const loop = () => {
      if(playing){
        if(useAudio && !audio.paused && audio.readyState>=2) PT = audio.currentTime;
        else if(!useAudio || audio.readyState<2) PT = t0 + (performance.now()-clock0)/1000;
        if(PT>=DUR){ PT=DUR; stop(); }
      }
      seek.value = PT; tc.textContent = PT.toFixed(2)+' s'+msg;
      renderAt(PT); requestAnimationFrame(loop);
    };
    loop();
  });
}
