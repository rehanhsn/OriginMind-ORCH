(() => {
const brand = document.getElementById('brand');
brand.innerHTML = `

<svg id="mark" viewBox="0 0 101 101" fill="currentColor" aria-hidden="true">
<filter id="goo" x="-50%" y="-50%" width="200%" height="200%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="3.4"/><feColorMatrix values="1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 20 -9"/></filter>
<g id="ink"><path id="o"/></g>
</svg>
<svg id="originWord" viewBox="0 0 156 18" aria-hidden="true" fill="none"
  stroke="currentColor" stroke-width="1.48" stroke-linecap="round" stroke-linejoin="round">
  <path d="M8 2.2C4.4 2.2 2.8 4.9 2.8 9S4.4 15.8 8 15.8S13.2 13.1 13.2 9S11.6 2.2 8 2.2Z"/>
  <path d="M19 15.5V3.6Q19 2.5 20.1 2.5H23.9C29.7 2.5 29.6 9.6 23.9 9.6H19M23 9.6C25.6 9.6 26.5 13.7 28.5 15.5"/>
  <path d="M35.8 2.5H42.6M39.2 2.5V15.5M35.8 15.5H42.6"/>
  <path d="M59.1 4C58.1 2.8 56.8 2.2 55 2.2C51.3 2.2 49.4 5 49.4 9S51.3 15.8 55 15.8C57.4 15.8 59.6 14.7 59.6 12.8V10.5Q59.6 9.5 58.6 9.5H55.3"/>
  <path d="M67 2.5H73.8M70.4 2.5V15.5M67 15.5H73.8"/>
  <path d="M81.4 15.5V3.5Q81.4 1.7 82.4 3.3L89.6 14.7Q90.6 16.3 90.6 14.5V2.5"/>
  <path d="M95.6 15.5V3.5Q95.6 1.7 96.6 3.3L101.6 11L106.6 3.3Q107.6 1.7 107.6 3.5V15.5"/>
  <path d="M113.8 2.5H120.6M117.2 2.5V15.5M113.8 15.5H120.6"/>
  <path d="M128.2 15.5V3.5Q128.2 1.7 129.2 3.3L136.4 14.7Q137.4 16.3 137.4 14.5V2.5"/>
  <path d="M143.6 2.5H146.6C156 2.5 156 15.5 146.6 15.5H143.6Z"/>
</svg>`;
const wordmark = document.getElementById('originWord');
// The traced strokes are the final letters, each on the same 15.6-unit advance.
const type = [...wordmark.children];

// a nearly round ink drop: broad slow waves travel around the edge, the area stays the same
const o = document.getElementById('o');
const mark = document.getElementById('mark'), ink = document.getElementById('ink');
const make = tag => ink.appendChild(document.createElementNS('http://www.w3.org/2000/svg', tag));
const home = [0, 1, 2].flatMap(y => [0, 1, 2].map(x => [10.9 + x * 34.1, 10.9 + y * 34.1]));
const clamp = x => Math.min(1, Math.max(0, x));
const smooth = x => x * x * (3 - 2 * x);
const JOIN = [42, 52];
const add = (tag, attrs) => {  // outside the goo filter, so thin strokes stay sharp
  const e = mark.appendChild(document.createElementNS('http://www.w3.org/2000/svg', tag));
  Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
  return e;
};
const stroke = {fill: 'none', stroke: 'currentColor', 'stroke-width': 3.2, 'stroke-linecap': 'round'};
const lines = ['M49 57C47 68 55 77 52 85.5', 'M49 57C36 49 16 46 4 32', 'M49 57C43 40 31 28 27 13',
  'M49 57C50 40 50 22 52 7', 'M49 57C57 40 70 30 76 14', 'M49 57C63 50 84 46 97 35']
  .map(d => add('path', {...stroke, d, pathLength: 1, 'stroke-dasharray': '1 2', transform: 'translate(-7 -5)'}));

const mix = (a, b, k) => a + (b - a) * k;
const loopMark = [['M1060 328C1060 322 1061 317 1062 312C1068 245 1125 202 1196 202C1270 202 1328 247 1328 315C1328 395 1270 450 1183 450C1125 450 1078 420 1069 383', 1900, 1200],
  ['M1043 412L1069 382L1101 404', 3100, 250], ['M1129 310L1170 350L1246 269', 3350, 450]]
  .map(([d, from, len]) => ({from, len, p: add('path', {...stroke, d, 'stroke-width': 9, 'stroke-linejoin': 'round', pathLength: 1, 'stroke-dasharray': '1 2',
    transform: 'translate(45 45) scale(.35) translate(-1185 -326)'})}));
const waves = [[2, .055, 1.6], [3, .03, -2], [4, .008, 2.3]]  // bumps, depth, speed
  .map(([k, a, v]) => ({k, a, v, p: Math.random() * 6.28}));
const contour = Array.from({length:48},(_,i)=>{
  const angle=i*Math.PI/24;
  return {angle,x:Math.cos(angle),y:Math.sin(angle),r:1};
});
function draw(ms) {
  const s = ms / 1000;
  for (let j=0;j<waves.length;j++) {
    const w=waves[j];
    w.amplitude=w.a*(.75+.25*Math.sin(s*.9+j*2+w.p));
    w.phase=w.v*s+w.p;
  }
  let area = 0;
  for (const pt of contour) {
    pt.r=1;
    for (const w of waves) pt.r+=w.amplitude*Math.sin(w.k*pt.angle+w.phase);
    area+=pt.r*pt.r;
  }
  const fit = Math.sqrt(contour.length/area);
  let path='M';
  for(const pt of contour) path+=(50+42*fit*pt.r*pt.x).toFixed(2)+' '+(50+44*fit*pt.r*pt.y).toFixed(2)+' ';
  o.setAttribute('d',path+'Z');
}

const drops = home.map(() => ({tails: [make('circle'), make('circle')], body: make('ellipse')}));
const ODD = 7;  // the eighth dot is the odd one
const order = [0, 8, 2, 6, 1, 7, 3, 5];  // tear-off order; dot 4 is what remains of the drop
const spring = x => x >= 1 ? 1 : 1 - Math.exp(-5 * x) * Math.cos(10 * x);
const ripple = ms => ms > 0 ? Math.exp(-ms / 150) * Math.sin(ms / 55) : 0;
function velo(x) {
  if (x <= 0 || x >= 1) return clamp(x);
  let a = 0, b = 1, k;
  for (let i = 0; i < 14; i++) {
    k = (a + b) / 2;
    3 * k * (1 - k) * (1 - k) * .7 + 3 * k * k * (1 - k) * .2 + k * k * k < x ? a = k : b = k;
  }
  return k * k * (3 - 2 * k);
}
const ring = add('circle', {...stroke, cx: 45, cy: 93});
const dot = (e, x, y, r) => {
  e.removeAttribute('transform');
  e.setAttribute('cx', x); e.setAttribute('cy', y);
  e.setAttribute(e.tagName === 'circle' ? 'r' : 'rx', r);
  if (e.tagName !== 'circle') e.setAttribute('ry', r);
};
// Draw from the centre outwards. Each tip follows the exact curve of its stem.
const branches = lines.slice(1).map((path,i) => ({
  path, start: [1790,1470,1280,1540,1860][i], tip: drops[i].body
}));
let treeStage=-1, lastTreeTime=-1;
function tree(u) {
  if (u===lastTreeTime) return;
  lastTreeTime=u;
  const next=u<=0 ? 0 : u<1200 ? 1 : 2;
  if (treeStage!==next) {
    treeStage=next;
    if (next<2) branches.forEach(({path})=>path.style.opacity=0);
    ring.style.display=next ? '' : 'none';
    // Clear the previous shapes once when the eight drops become branches.
    if (next) drops.forEach(({body,tails},i)=>{
      if(next===1 && i!==ODD) return;
      dot(body,0,0,0);
      tails.forEach(e=>dot(e,0,0,0));
    });
  }
  const stem = stage(u,970,690);
  lines[0].setAttribute('stroke-dashoffset',1-stem);
  lines[0].style.opacity = stem;
  if (u <= 0) return;
  const k = smooth(clamp(u / 500));
  ring.setAttribute('r', mix(9.9, 7.5, k)); ring.setAttribute('cx', 45); ring.setAttribute('cy', mix(93, 88, k)); ring.setAttribute('stroke-width', mix(2.2, 3.2, k));
  let size = 0, hit = 0;
  if (u < 1200) {  // the eight solid dots run back together
    [0, 2, 6, 8, 1, 3, 5, 4].forEach((i, n) => {
      const q = clamp((u - n * 60) / 550), {body, tails} = drops[i];
      const pos = v => { const f=velo(v); return [mix(home[i][0],JOIN[0],f),mix(home[i][1],JOIN[1],f)]; };
      dot(body, ...pos(q), q < 1 ? 10.9 : 0);
      tails.forEach((e, j) => dot(e, ...pos(clamp(q - .1 * (j + 1))), q < 1 ? 10.9 * (.65 - j * .2) * Math.sin(Math.PI * q) : 0));
      size += smooth(clamp((q - .8) / .2)) / 8;
      hit += ripple(u - n * 60 - 540);
    });
    size = .62 * Math.sqrt(size);
  } else {
    let growth = 0;
    for (const branch of branches) {
      const {path, start, tip} = branch;
      const progress = stage(u,start,1640);
      growth += progress / branches.length;
      path.style.opacity = stage(progress,0,.12);
      path.setAttribute('stroke-dashoffset',1-progress);
      if (!progress) { dot(tip,0,0,0); continue; }
      branch.length ??= path.getTotalLength();
      const point = path.getPointAtLength(branch.length*progress);
      // Match the path group's translation into the ink coordinate system.
      const radius = 6*stage(progress,0,.26) + 1.4*Math.sin(Math.PI*progress);
      dot(tip,point.x-7,point.y-5,radius);
    }
    size = .62 * (1-growth);
  }
  const w = .1 * hit, scale = 1 - .08*Math.sin(Math.PI*stage(u,970,460));
  size *= scale;
  o.setAttribute('transform', `translate(${JOIN[0]} ${JOIN[1]}) scale(${size * (1 + w)} ${size * (1 - w)}) translate(-50 -50)`);
}

const stage = (t, start, duration) => smooth(clamp((t-start)/duration));
const leaves = n => 500 + n*130;
function reach(i,t) {
  return i===4 ? 0 : spring(clamp((t-leaves(order.indexOf(i)))/750));
}
function at(i,t) {
  const [x,y] = home[i], k = reach(i,t);
  return [45+(x-45)*k,45+(y-45)*k+(i===ODD ? 14*stage(t,1800,450) : 0)];
}
function splitDrop(t) {
  const drain = stage(t,2100,450);
  let ink8 = 0, sx = 0, sy = 0;
  order.forEach((i,n) => {
    const moment = leaves(n)+90;
    ink8 += 1-stage(t,leaves(n),260);
    const hit = ripple(t-moment)*.14, angle = Math.atan2(home[i][1]-45,home[i][0]-45);
    sx += hit*Math.cos(2*angle);
    sy += hit*Math.sin(2*angle);
  });
  const charge = Math.sin(Math.PI*clamp(t/500));
  const gone = stage(t,1650,200);
  const size = Math.sqrt(.064 + .936 * ink8 / 8) * (1 - .14 * charge) * (1 - gone);
  const stretch = Math.min(.4, Math.hypot(sx, sy)), turn = Math.atan2(sy, sx) * 90 / Math.PI;
  const shake = charge * Math.sin(t / 22) * 1.8;
  o.setAttribute('transform', `translate(${45 + shake} 45) rotate(${turn}) scale(${size * (1 + stretch)} ${size * (1 - stretch * .7)}) rotate(${-turn}) translate(-50 -50)`);
  drops.forEach(({body, tails}, i) => {
    const [x, y] = at(i, t), [px, py] = at(i, t - 30);
    const speed = Math.hypot(x - px, y - py), e = Math.min(.5, speed * .05), angle = Math.atan2(y - py, x - px) * 180 / Math.PI;
    const inside = reach(i, t) < .12;
    const r = i === 4 ? 10.9 * gone : inside && t < 1200 ? 0 : 10.9 - (i === ODD ? drain : 0);
    body.setAttribute('cx', x); body.setAttribute('cy', y);
    body.setAttribute('rx', r * (1 + e)); body.setAttribute('ry', r * (1 - e * .55));
    body.setAttribute('transform', `rotate(${angle} ${x} ${y})`);
    if (i === ODD) {
      body.setAttribute('fill-opacity', 1 - drain);
      body.setAttribute('stroke', 'currentColor');
      body.setAttribute('stroke-width', 2.2 * drain);
    }
    tails.forEach((tail, j) => {  // the liquid thread trailing each droplet
      const [tx, ty] = at(i, t - (j + 1) * 55);
      tail.setAttribute('cx', tx); tail.setAttribute('cy', ty);
      tail.setAttribute('r', r * (.68 - j * .2) * clamp(speed / 3));
    });
  });

}
const introEnd = 4800;
function intro(t) {
  const u = (t-1320)*3600/1500;
  const fold = stage(t,3050,340);
  const slide = stage(t,3390,240);
  const finish = stage(t,4380,420);
  const liquid = t < 990 || (u>0 && u<1200);
  if (liquid !== ink.hasAttribute("filter")) {
    if (liquid) ink.setAttribute('filter','url(#goo)');
    else ink.removeAttribute('filter');
  }
  if (u <= 0) {
    splitDrop(t*2);
  } else {
    tree(Math.min(u,3600)-2400*fold);
    ring.style.opacity = 1-fold;
    if (slide>0) {
      const x = mix(JOIN[0],1.25,slide);
      const y = mix(JOIN[1],45.7,slide);
      const size = mix(mix(.62,.15,slide),1,finish);
      o.setAttribute('transform',`translate(${mix(x,45,finish)} ${mix(y,45,finish)}) scale(${size}) translate(-50 -50)`);
    }
  }
  const w = 1900 + (t-3610)*1900/600;
  loopMark.forEach(({p,from,len}) => {
    const k = stage(w,from,len)*(1-stage(t,4380,300));
    p.setAttribute('stroke-dashoffset',1-k);
    p.style.opacity = k>0 ? 1 : 0;
  });
}
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let previous = null, frame = 0, compact = false, drift = 0, started;
let wake=0;
function scheduleDrop(delay) {
  clearTimeout(wake);
  wake=setTimeout(()=>{frame=requestAnimationFrame(floatDrop)},delay);
}
function opening(now) {
  if (started===undefined) {
    started=now;
    tree(0);
    brand.classList.remove('compact');
  }
  const t = now - started;
  previous = now;
  if (t >= introEnd) {
    useCompact();
    revealName();
    return;
  }
  draw(now);
  intro(t);
  frame = requestAnimationFrame(opening);
}
window.playIntro = () => {
  cancelAnimationFrame(frame); clearTimeout(wake);
  compact = false; started = undefined;

  frame = requestAnimationFrame(opening);
};
// Once the intro ends or is interrupted, only a fresh page load can play it again.
function useCompact() {
  if (compact) return;
  compact = true;
  ink.removeAttribute('filter');
  type.forEach(el => el.removeAttribute('style'));
  brand.classList.add('compact');
  brand.setAttribute('aria-label', 'Show ORIGINMIND');
  o.setAttribute('transform', 'translate(-5 -5)');
  drift = previous ?? 0;
  syncMotion();
}
function floatDrop(now) {
  if (previous !== null) drift += Math.min(now - previous, 100);
  previous = now;
  if (revealStart === null || now-revealStart < 640 || now-revealStart > spread+hold) draw(drift);
  if (revealStart !== null) renderReveal(now);
  if (revealStart === null) scheduleDrop(34);
  else if (settled && now < revealStart+spread+hold) scheduleDrop(revealStart+spread+hold-now);
  else frame = requestAnimationFrame(floatDrop);
}
function syncMotion() {
  const stop = reduced.matches;
  if (!compact) {
    if (stop) useCompact();
    return;
  }
  if (stop && revealStart !== null) resetReveal();
  cancelAnimationFrame(frame);
  clearTimeout(wake);
  if (document.hidden) return;
  previous = null;
  draw(drift);
  if (!stop) frame = requestAnimationFrame(floatDrop);
}
document.addEventListener('visibilitychange',syncMotion);
// The opening finale and clicks share one ink animation.
const spread = 1550, returnTime = 1200;
let hold = 3000;
const pen = document.createElementNS(mark.namespaceURI,'g');
pen.setAttribute('stroke','none');
pen.setAttribute('fill','currentColor');
wordmark.appendChild(pen);
const nibs = type.map(glyph => {
  const bead = document.createElementNS(mark.namespaceURI,'ellipse');
  pen.appendChild(bead);
  return {glyph,bead};
});

// Each drop flies to the start of one letter and follows its stroke.
function drawLetters(t) {
  const release = stage(t,140,500);
  const pulse = Math.sin(Math.PI*clamp(t/260));
  const stretch = 1 - .13*pulse + .36*Math.sin(Math.PI*release);
  const radius = Math.sqrt(1-release);
  o.setAttribute('transform',`translate(${45+10*release} 45) scale(${radius*stretch} ${radius/stretch}) translate(-50 -50)`);
  nibs.forEach(({glyph,bead,length,start},i) => {
    const launch = 155 + 24*i;
    const duration = 395 + 18*i;
    const flight = clamp((t-launch)/duration);
    const f = smooth(flight);
    const trace = stage(t,launch+duration,585);
    const point = trace ? glyph.getPointAtLength(length*trace) : start;
    const arc = Math.sin(Math.PI*flight);
    const x = mix(45/units,point.x,f);
    const y = mix(9,point.y,f) + arc*(i%2 ? 4 : -4);
    const speed = 1 + arc*(.25+.1*i);
    const r = stage(t,launch,145)*(3.8-2.85*Math.sqrt(trace))*(1-stage(trace,.88,.12));
    bead.setAttribute('cx',x);
    bead.setAttribute('cy',y);
    bead.setAttribute('rx',r*speed);
    bead.setAttribute('ry',r/speed);
    glyph.style.opacity = trace>0 ? 1 : 0;
    glyph.style.strokeDasharray = trace===1 ? 'none' : (trace*length)+' '+(length+1);
    glyph.style.strokeWidth = 1.48 + .55*Math.sin(Math.PI*trace);
  });
}
let revealStart = null, hideName, units, settled = false;
function resetReveal() {
  clearTimeout(hideName);
  pen.style.opacity = 0;
  revealStart = null;
  settled = false;
  o.removeAttribute('opacity');
  o.setAttribute('transform','translate(-5 -5)');
  type.forEach(glyph => glyph.removeAttribute('style'));
}
function renderReveal(now) {
  const elapsed = Math.max(0, now - revealStart);
  const back = elapsed - spread - hold;
  if (back >= returnTime) return resetReveal();
  if (back <= 0 && settled) return;
  settled = elapsed >= spread;
  const t = back > 0 ? 1 - back / returnTime : Math.min(1,elapsed/spread);
  drawLetters(t*spread);
}
function revealName() {
  const now = performance.now();
  if (revealStart !== null) {
    // A second tap closes the name, or reverses the return without a jump.
    const age = now - revealStart;
    const end = spread + hold;
    revealStart = age < end
      ? now - end - returnTime*(1-clamp(age/spread))
      : now - spread*(1-clamp((age-end)/returnTime));
    settled = false;
    syncMotion();
    return;
  }
  resetReveal();
  hold = window.introHold || 3000;
  if (reduced.matches) {
    o.setAttribute('opacity',0);
    type.forEach(glyph => glyph.style.opacity = 1);
    hideName = setTimeout(resetReveal, hold);
    return;
  }
  units = wordmark.getBoundingClientRect().width / 156 * 101 / mark.clientWidth;
  nibs.forEach(nib => {
    nib.length ??= nib.glyph.getTotalLength();
    nib.start ??= nib.glyph.getPointAtLength(0);
  });
  drawLetters(0);
  pen.style.opacity = 1;
  revealStart = now;
  syncMotion();
}
brand.addEventListener('click', e => {
  e.preventDefault();
  useCompact();
  revealName();
});
reduced.addEventListener('change',syncMotion);
useCompact();
})();
