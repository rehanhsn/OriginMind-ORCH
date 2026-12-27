// Black ink snaps into a drop, ripples, then flies into the logo.
(() => {
  const root = document.documentElement, drop = document.getElementById('o');
  // Play once per visit (this tab). Storage can be blocked, so never depend on it.
  try { if (sessionStorage.getItem('om-intro')) return; sessionStorage.setItem('om-intro','1'); } catch {}
  if (location.hash==='#reunion' || location.hash.startsWith('#feature-') || location.hash === '#intelligence' || location.hash === '#discovery' || matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  // Bound temporary backing stores on large and high-density screens.
  const small = navigator.deviceMemory <= 4 || navigator.hardwareConcurrency <= 4;
  const budget = small ? 1500000 : 4000000;
  function fit(canvas,w,h) {
    const scale=Math.min(devicePixelRatio,2,Math.sqrt(budget/Math.max(1,w*h)));
    const width=Math.round(w*scale), height=Math.round(h*scale);
    if(canvas.width!==width) canvas.width=width;
    if(canvas.height!==height) canvas.height=height;
    return scale;
  }
  // Limit full-screen repaints on high-refresh displays. The clock still
  // controls every phase, including the final frame.
  function play(render) {
    let due=0;
    function tick(now) {
      if (now>=due-1) {
        due=Math.max(due+1000/60,now+1000/120);
        if (!render(now)) return;
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }
  const c = document.createElement('canvas'), ctx = c.getContext('2d');
  c.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;z-index:10;background:#000';
  c.setAttribute('aria-hidden','true');
  document.body.appendChild(c);
  root.classList.add('intro');
  const clamp = x => Math.max(0,Math.min(1,x));
  const ease = x => { x=clamp(x); return x*x*x*(x*(x*6-15)+10); };
  let done=false;
  const skipEvents=['pointerdown','keydown','wheel'];
  function skip(event) {
    if(event.ctrlKey || event.metaKey || event.altKey) return; // keep browser shortcuts
    if(event.cancelable) event.preventDefault();
    event.stopImmediatePropagation();
    finish(false);
  }
  // Wait until every deferred script is listening for origin:reveal.
  document.addEventListener('DOMContentLoaded',()=>{
    if(!done) for(const type of skipEvents) addEventListener(type,skip,{capture:true,passive:false});
  },{once:true});
  function finish(animate) {
    if(done) return;
    done=true;
    for(const type of skipEvents) removeEventListener(type,skip,{capture:true});
    if(animate) {
      sweep(); // measures the dot before the logo starts to move
      window.introHold = 900; // shorter pause on ORIGIN than on click
      window.playIntro();      // the logo now plays beside the usable page
      setTimeout(() => { window.introHold = 0; }, 5000);
    }
    c.remove();
    c.width=c.height=1;
    if(!animate) {
      root.classList.remove('intro');
      document.dispatchEvent(new Event('origin:reveal'));
    }
  }
  // see-through liquid ripple from the dot; page 1 appears behind it
  function sweep() {
    const v = document.createElement('canvas'), g = v.getContext('2d');
    v.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;z-index:10;pointer-events:none';
    v.setAttribute('aria-hidden','true');
    const circle=Array.from({length:121},(_,i)=>{
      const a=i/120*6.2832;
      return [Math.cos(a),Math.sin(a),Math.sin(5*a),Math.cos(5*a),Math.sin(9*a),Math.cos(9*a)];
    });
    let begin;
    const box = drop.getBoundingClientRect(), x = box.x+box.width/2, y = box.y+box.height/2;
    function wave(now) {
      begin ??= now;
      const k = (now-begin)/900, w = innerWidth, h = innerHeight;
      if (k >= 1) {
        v.remove();
        v.width=v.height=1;
        return;
      }
      const s=fit(v,w,h);
      const band = Math.max(w,h)*.22, e = k*k*(3-2*k);
      const R = box.width + e*(Math.hypot(w-x,h-y)*1.12+band);
      const edge = (r, shift) => {
        const a=k*9+shift, b=shift-k*13;
        const ca=.045*Math.cos(a), sa=.045*Math.sin(a), cb=.025*Math.cos(b), sb=.025*Math.sin(b);
        for (let i=0;i<circle.length;i++) {
          const p=circle[i], q=r*(1+p[2]*ca+p[3]*sa+p[4]*cb+p[5]*sb);
          if(i) g.lineTo(x+q*p[0],y+q*p[1]);
          else g.moveTo(x+q*p[0],y+q*p[1]);
        }
        g.closePath();
      };
      g.setTransform(s,0,0,s,0,0); g.clearRect(0,0,w,h);
      // still hidden ahead of the ripple
      g.fillStyle = '#FEF7EB'; g.beginPath(); g.rect(0,0,w,h); edge(R,0); g.fill('evenodd');
      for (let n=0;n<4;n++) { // thin layers of glassy ink
        g.fillStyle = `rgba(16,15,13,${.035*(1-k*k)})`;
        g.beginPath(); edge(R,n*.7); edge(Math.max(0,R-band*(n+1)/4),n*.9+1); g.fill('evenodd');
        g.strokeStyle = `rgba(16,15,13,${.16*(1-k)})`; g.lineWidth = 1; g.beginPath(); edge(Math.max(0,R-band*n/4),n*.7); g.stroke();
      }
      return true;
    }
    document.body.appendChild(v);
    wave(performance.now());
    play(wave);
    root.classList.remove('intro');
    document.dispatchEvent(new Event('origin:reveal'));
  }
  // Reuse the same slightly irregular contour for both sides of the wave.
  // The displacement travels around the rim as the ripple loses energy.
  const rim = Array.from({length:160},(_,i)=>{
    const a = Math.PI*2*i/160;
    return [Math.cos(a),Math.sin(a),Math.sin(3*a),Math.cos(3*a),Math.sin(5*a),Math.cos(5*a)];
  });
  function edge(x,y,r,phase,amount) {
    const a=Math.cos(phase), b=Math.sin(phase), d=.45*Math.cos(phase*1.4), e=.45*Math.sin(phase*1.4);
    for (let i=0;i<rim.length;i++) {
      const p=rim[i], q=r*(1+amount*(p[2]*a+p[3]*b+p[4]*d-p[5]*e));
      if(i) ctx.lineTo(x+p[0]*q,y+p[1]*q);
      else ctx.moveTo(x+p[0]*q,y+p[1]*q);
    }
    ctx.closePath();
  }
  function impact(x,y,r,reach,age) {
    for(let i=0;i<3;i++) {
      const u=(age-i*.095)/1.06;
      if(u<=0 || u>=1) continue;
      const strength=(1-u)**2/(1+i*.6);
      const radius=r+reach*(1-(1-u)**2.1)*(1-.12*i);
      const width=Math.min(radius-r,2+radius*.04);
      ctx.beginPath();
      edge(x,y,radius,age*4,.014);
      ctx.strokeStyle='rgba(16,15,13,'+(.56*strength)+')';
      ctx.lineWidth=.8+strength*1.8;
      ctx.stroke();
      edge(x,y,radius-width,age*4+.35,.014);
      ctx.fillStyle='rgba(16,15,13,'+(.14*strength)+')';
      ctx.fill('evenodd');
    }
  }
  let start, outline, path;
  function frame(now) {
    if (done) return;
    start ??= now;
    const t = (now-start)*1.25/1000; // whole intro is about 3 s
    if (t < .32) return true;
    if (t >= 2.62) return finish(true);
    const w=c.clientWidth, h=c.clientHeight, cx=w/2, cy=h/2;
    const s=fit(c,w,h);
    const m=drop.getScreenCTM(), r=43*m.a, age=t-.90;
    ctx.setTransform(s,0,0,s,0,0);
    ctx.fillStyle='#FEF7EB';
    ctx.fillRect(0,0,w+1,h+1);
    if (age<0) {
      const u=clamp((t-.32)/.58);
      const radius=r*.65+Math.hypot(cx,cy)*1.08*(1-u*u)**2.5;
      ctx.beginPath();
      edge(cx,cy,radius,5*u,.036);
      ctx.fillStyle='#000';
      ctx.fill();
      return true;
    }
    impact(cx,cy,r,Math.min(w,h)*.52,age);
    // A damped rebound at impact, then a short wind-up and arcing flight.
    const bounce=1-.35*Math.exp(-age*7)*Math.cos(age*24);
    const u=clamp((age-.62)/.82), progress=ease(u);
    const dx=m.e+50*m.a-cx, dy=m.f+50*m.d-cy;
    const pull=.035*ease((age-.40)/.22)*(1-progress);
    const arc=4*progress*(1-progress);
    const x=cx+dx*(progress-pull), y=cy+dy*(progress-pull)+h*.10*arc;
    // Stretch along the velocity vector, keeping the area of the ink fixed.
    const angle=Math.atan2(dy+h*.40*(1-2*progress),dx);
    const velocity=30*u*u*(1-u)*(1-u)/.82;
    const stretch=1+Math.min(1.45,velocity*Math.hypot(dx,dy)/1150);
    const d=drop.getAttribute('d');
    if(d!==outline) { outline=d; path=new Path2D(d); }
    ctx.translate(x,y);
    ctx.rotate(angle);
    ctx.scale(stretch,1/stretch);
    ctx.rotate(-angle);
    ctx.scale(m.a*bounce,m.d*bounce);
    ctx.translate(-50,-50);
    ctx.fillStyle='#100F0D';
    ctx.fill(path);
    return true;
  }
  play(frame);
})();
