(() => {
  const arrow=document.getElementById('advance');
  // Build the optional 12 by 6 alignment grid only when requested.
  addEventListener('keydown',event=>{
    if (event.target.matches('input') || event.key!=='g' || event.repeat) return;
    const frame=arrow.parentElement;
    if (!frame.querySelector('#guides')) {
      const grid=document.createElement('div');
      grid.id='guides';
      grid.setAttribute('aria-hidden','true');
      for(let i=0;i<72;i++) grid.append(document.createElement('i'));
      frame.prepend(grid);
    }
    frame.classList.toggle('show');
  });
  // A stationary pointer keeps the ink breathing. Fading never changes letter metrics.
  const still = matchMedia('(prefers-reduced-motion:reduce)');
  function letterInk(block) {
    for (const node of [...block.childNodes]) {
      if (node.nodeType !== Node.TEXT_NODE) continue;
      const parts = node.data.split(/(\s+)/).map(text => {
        if (!text.trim()) return text;
        const word = document.createElement('span');
        word.className = 'ink-word';
        for (const char of text) {
          const cell = document.createElement('span');
          cell.className = 'ink-letter';
          cell.textContent = char;
          word.append(cell);
        }
        return word;
      });
      node.replaceWith(...parts);
    }
  }
  // Touch screens zoom by tapping this; swiping rotates the globe.
  if (matchMedia('(hover:none) and (pointer:coarse)').matches)
    document.querySelector('#advance>.ui').textContent='Tap to discover ↓';
  document.querySelectorAll('.manifesto h2,.manifesto p,.credits p,#advance>.ui').forEach(letterInk);
  const movingInk = new WeakMap();
  function breathe(event) {
    const cell = event.target;
    if (!cell.classList.contains('ink-letter') || event.pointerType==='touch' || still.matches) return;
    const opacity = Number(getComputedStyle(cell).opacity);
    movingInk.get(cell)?.cancel();
    if (event.type==='pointerout') {
      movingInk.set(cell,cell.animate([{opacity},{opacity:1}],{duration:1150,easing:'ease-out'}));
    } else if (!event.buttons) {
      const fade = cell.animate([{opacity},{opacity:.16}],{duration:115,fill:'forwards'});
      movingInk.set(cell,fade);
      fade.onfinish = () => {
        if (movingInk.get(cell)!==fade) return;
        fade.cancel();
        movingInk.set(cell,cell.animate([{opacity:.16},{opacity:.8}],{
          duration:1100,iterations:Infinity,direction:'alternate',easing:'ease-in-out'
        }));
      };
    }
  }
  document.addEventListener('pointerover',breathe);
  document.addEventListener('pointerout',breathe);
  still.addEventListener('change',()=>{
    for (const cell of document.querySelectorAll('.ink-letter')) {
      movingInk.get(cell)?.cancel();
      movingInk.delete(cell);
    }
  });
})();

(() => {
  const enabled = matchMedia('(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)');
  const scene = document.getElementById('depth');
  const ns = 'http://www.w3.org/2000/svg';
  const planes = [];
  let frame = 0, previous = 0, x = 0, y = 0, aimX = 0, aimY = 0;
  let vx = 0, vy = 0;
  function build() {
    // Keep each grain in the same place after a resize.
    let seed = 1+Math.floor(Math.random()*2147483645);
    const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    for (const [depth,count,size] of [[-1,265,.95],[-.4,110,1.4],[.68,40,2.1]]) {
      const layer = document.createElementNS(ns,'svg');
      const bins = Array(8).fill('');
      for (let n=0;n<count;n++) {
        const u = random(), v = random();
        if ((v < .34 && (u>.72 || u<.23)) || (v>.73 && u<.23)) continue;
        const bucket=Math.floor(random()*bins.length);
        bins[bucket]+=`M${(u*1000).toFixed(1)} ${(v*700).toFixed(1)}h.01`;
      }
      layer.setAttribute('viewBox','0 0 1000 700');
      layer.setAttribute('preserveAspectRatio','none');
      bins.forEach((d,i)=>{
        const path=document.createElementNS(ns,'path');
        path.setAttribute('d',d);
        path.setAttribute('fill','none');
        path.setAttribute('stroke','#30291f');
        path.setAttribute('stroke-linecap','round');
        path.setAttribute('vector-effect','non-scaling-stroke');
        path.setAttribute('stroke-width',size*(.7+2.1*((i%4+.5)/4)**2));
        path.setAttribute('opacity',.2+.34*Math.floor(i/4));
        layer.append(path);
      });
      scene.append(layer);
      planes.push({layer,depth});
    }
  }
  function move(now) {
    const dt = previous ? Math.min(64,now-previous) : 16;
    previous = now;
    // A critically damped spring preserves velocity through changes of direction.
    const rate = 1/105, decay = Math.exp(-rate*dt);
    const ax = vx + rate*(x-aimX), ay = vy + rate*(y-aimY);
    x = aimX + (x-aimX+ax*dt)*decay;
    y = aimY + (y-aimY+ay*dt)*decay;
    vx = (vx-rate*ax*dt)*decay;
    vy = (vy-rate*ay*dt)*decay;
    const done = Math.hypot(aimX-x,aimY-y,vx/rate,vy/rate)<.0005;
    if (done) { x=aimX; y=aimY; vx=vy=0; }
    const dx=x*Math.min(innerWidth*.052,88), dy=y*Math.min(innerHeight*.062,60);

    for (const {layer,depth} of planes) {
      layer.style.transform = `translate3d(${dx*depth}px,${dy*depth}px,0)`;
    }
    frame = done ? 0 : requestAnimationFrame(move);
    if (done) previous=0;
  }
  function aim(a,b) {
    if (!enabled.matches || document.hidden) return;
    aimX=a; aimY=b;
    if (!frame) frame=requestAnimationFrame(move);
  }
  function configure() {
    if (enabled.matches) {
      if (!planes.length) build();
      scene.hidden=false;
    } else {
      cancelAnimationFrame(frame);
      frame=previous=x=y=aimX=aimY=vx=vy=0;
      scene.hidden=true;

      for (const {layer} of planes) layer.style.transform='';
    }
  }
  enabled.addEventListener('change',configure);
  configure();
  addEventListener('pointermove',e => {
    if (e.pointerType==='touch' || e.buttons) return;
    aim(2*e.clientX/innerWidth-1,2*e.clientY/innerHeight-1);
  },{passive:true});
  document.documentElement.addEventListener('pointerleave',()=>aim(0,0));
  addEventListener('blur',()=>aim(0,0));
})();
