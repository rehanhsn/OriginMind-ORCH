(() => {
  const el=id=>document.getElementById(id);
  const canvas=el('map'), panel=el('panel'), tip=el('tip'), query=el('query');
  const globe=createGlobe(canvas), hubs=globe.hubs;
  const quiet=matchMedia('(prefers-reduced-motion: reduce)');
  const compact=matchMedia('(max-width:740px)');
  const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
  const turn=a=>Math.atan2(Math.sin(a),Math.cos(a));
  const state={yaw:0,pitch:0,zoom:1,mix:0,mouse:null,hover:null,chosen:null,dragging:false};
  const target={yaw:0,pitch:0,zoom:1};
  const smooth=n=>{const t=clamp(n,0,1);return t*t*(3-2*t);};
  let opening=document.documentElement.classList.contains('intro');
  let exploring=false;
  const tools=el('tools'), views=el('views');
  let clearPreview=0;
  let mode='auto', phase=0, preview=null, lastStep=-1, pinnedPreview=null;
  const setMode=value=>{
    mode=value;
    for(const button of views.children)
      button.setAttribute('aria-pressed',String(button.dataset.mode===mode));
    pinnedPreview=null;
    wake();
  };
  for(const button of views.children) button.onclick=()=>{
    setMode(button.dataset.mode);
    // From the home screen, Network also zooms in so the links have room.
    if(mode==='network' && target.zoom<2.1){stopFlight();target.zoom=2.1;idle=performance.now()+2300;wake();}
  };
  state.reveals=new Float32Array(features.length);
  const advance=el('advance');
  const covered=[canvas,advance,el('brand')];
  const readout=createReadout(hubs);
  if(opening) covered.forEach(node=>node.inert=true);
  document.addEventListener('origin:reveal',()=>{
    opening=false;
    covered.forEach(node=>node.inert=false);
    measure();
  },{once:true});
  let open=false, slide=0, vw=0,vh=0,drawerW=0,drawerH=0,rail=0;
  let flight=null, previousView=null;
  let homeOpacity=-1;
  state.focus=0;
  function stopFlight() {
    if(!flight)return;
    flight=null;
    state.trip=null;
    for(const key of ['yaw','pitch','zoom'])target[key]=state[key];
  }
  // Rest after a minute without input, to save battery. Any input wakes it.
  let seen=performance.now();
  const resting=now=>now-seen>60000;
  for(const type of ['pointermove','pointerdown','keydown','wheel','touchstart'])
    addEventListener(type,()=>{const was=resting(performance.now());seen=performance.now();if(was)wake();},{passive:true});
  document.addEventListener('themechange',()=>wake());
  let vx=0,vy=0,idle=0,frame=0,last=0,dirtyUntil=0;
  function wake() {
    dirtyUntil=performance.now()+900;
    if(!opening && !frame && !document.hidden) frame=requestAnimationFrame(render);
  }
  function measure() {
    state.mouse=null;hover(null);
    globe.resize();
    vw=innerWidth;vh=innerHeight;
    const sheet=matchMedia('(max-width:740px) and (orientation:portrait)').matches;
    drawerW=sheet?0:panel.offsetWidth;
    drawerH=sheet?panel.offsetHeight:0;
    rail=compact.matches?0:clamp(vw*.20,218,315)+clamp(vw*.04,20,76)+18;
    wake();
  }
  function hover(p) {
    if(state.hover===p)return;
    state.hover=p;
    canvas.style.cursor=state.dragging?'grabbing':p?'pointer':'grab';
    clearTimeout(clearPreview);
    if(p && !open) pinnedPreview=p;
    else if(!exploring) clearPreview=setTimeout(()=>{pinnedPreview=null;wake();},650);
    wake();
  }
  function updatePreview() {
    let step=-1;
    for(let i=0;i<features.length;i++)if(state.reveals[i]>.52)step=i;
    if(step!==lastStep){lastStep=step;pinnedPreview=null;}
    const p=open || !exploring || flight?.home ? null : state.hover || pinnedPreview || (step>=0 ? hubs[0] : null);
    if(preview===p)return;
    preview=p;
    tip.hidden=!p;
    if(!p)return;
    const f=features[p.feature];
    el('preview-id').textContent=f.id+' / '+(p.topic<0?String(features.length).padStart(2,'0'):f.name);
    el('preview-name').textContent=p.name;
    el('preview-copy').textContent=p.topic<0?f.summary:f.topics[p.topic][1];
    if(!quiet.matches) {
      for(const node of tip.children)node.animate(
        [{opacity:0,transform:'translateY(5px)'},{opacity:1,transform:'translateY(0)'}],
        {duration:170,easing:'ease-out'});
    }
  }
  tip.onpointerenter=()=>clearTimeout(clearPreview);
  tip.onpointerleave=()=>{if(!exploring){pinnedPreview=null;wake();}};
  tip.onclick=()=>{ if(preview)focusPoint(preview); };
  const networkGoal=()=>mode==='auto'?clamp((state.zoom-1.05)/1.05,0,1):Number(mode==='network');
  function render(now) {
    frame=0;
    const dt=last?Math.min(.06,Math.max(.001,(now-last)/1000)):.016;
    const drift=!resting(now) && !flight && !quiet.matches && !open && !state.hover && !pointers.size && now>idle;
    const active=flight || now<dirtyUntil || pointers.size || Math.abs(target.zoom-state.zoom)>.002 || Math.abs(phase-networkGoal())>.001;
    if(!quiet.matches && last && now-last<(active?15:32)) {
      frame=requestAnimationFrame(render);return;
    }
    last=now;
    window.globeFrames=(window.globeFrames||0)+1;
    if(drift)target.yaw+=.085*dt/state.zoom;
    if(!pointers.size) {
      target.yaw+=vx*dt;
      target.pitch=clamp(target.pitch+vy*dt,-1.57,1.57);
      vx*=Math.exp(-5*dt);vy*=Math.exp(-5*dt);
    }
    const k=quiet.matches?1:1-Math.exp(-dt*(pointers.size?28:7));
    let returning=false;
    if(flight) {
      const t=quiet.matches?1:clamp((now-flight.start)/flight.duration,0,1);
      const trip=state.trip;
      const orbit=trip || flight.home ? t*t*t*(10+t*(-15+6*t)) : smooth(t/.88);
      const push=trip || flight.home ? orbit : smooth((t-.12)/.88);
      if(flight.home) {
        returning=true;
        phase=flight.phase*(1-smooth(t/.93));
      }
      if(trip)trip.progress=orbit;
      state.yaw=flight.yaw+(target.yaw-flight.yaw)*orbit;
      state.pitch=flight.pitch+(target.pitch-flight.pitch)*orbit+flight.bend*Math.sin(Math.PI*orbit);
      state.zoom=flight.zoom+(target.zoom-flight.zoom)*push;
      if(t===1) { flight=null; state.trip=null; dirtyUntil=now+650; }
    } else {
      for(const key of ['yaw','pitch']) state[key]+=(target[key]-state[key])*k;
      const zoomEase=quiet.matches?1:1-Math.exp(-dt*(pointers.size>1?13:4.8));
      state.zoom+=(target.zoom-state.zoom)*zoomEase;
    }
    state.focus+=(Number(!!state.chosen)-state.focus)*(quiet.matches?1:1-Math.exp(-dt*5));
    if(state.focus<.001)state.focus=0;
    // Limit the rate even when one wheel gesture crosses the whole range.
    const goal=networkGoal();
    const diff=goal-phase;
    if(!returning) phase=quiet.matches || Math.abs(diff)<.0005 ? goal :
      phase+clamp(diff*(1-Math.exp(-dt*7)),-dt*.74,dt*.74);
    state.mix=smooth(phase);
    for(let i=0;i<features.length;i++)state.reveals[i]=smooth((phase-.075-i*.75/(features.length-1))/.12);
    slide+=(Number(open)-slide)*k;
    const reserved=rail*smooth(phase/.38);
    state.limit=vw-reserved-(drawerW-reserved)*slide;
    state.bottom=vh-drawerH*slide;
    state.cx=state.limit/2;
    state.cy=state.bottom/2+(compact.matches?10:0);
    // Fade the corners with camera scale. Do not expose the controls mid-return.
    const opacity=open ? 0 : 1-smooth((Math.max(state.zoom,1+phase*.65)-1.035)/.215);
    if(Math.abs(opacity-homeOpacity)>.002 || (opacity!==homeOpacity && (opacity===0 || opacity===1))) {
      document.documentElement.style.setProperty('--home',opacity);
      document.body.classList.toggle('away',opacity<.025);
      homeOpacity=opacity;
    }
    const show=!returning && state.zoom>(exploring?1.14:1.23);
    if(show!==exploring) {
      exploring=show;
      document.body.classList.toggle('exploring',show);
      tools.inert=open; views.inert=open;
      if(!show && mode!=='auto')setMode('auto');
    }
    const base=Math.min(vw*.34,vh*(vw<=540 && vh<=700 ? .19 : .245),384);
    // Preserve a continuous increase in radius on narrow screens too.
    const fit=Math.max(base*1.1,Math.min(base*2.1,state.limit*.46,vh*.39));
    const zoomSpan=Math.min(1,(state.zoom-1)/1.1);
    state.r=base+(fit-base)*zoomSpan+base*Math.max(0,state.zoom-2.1);
    globe.draw(state,quiet.matches?1:dt);
    if(!returning && state.mouse && !pointers.size && !state.dragging) {
      const p=globe.hit(state.mouse.x,state.mouse.y);
      if(p!==state.hover)hover(p);
    }
    updatePreview();
    readout(now,state,opacity);
    const zoom=Math.round(state.zoom*100)+'%';
    if(el('zoom').value!==zoom)el('zoom').value=zoom;
    const changing=flight || Math.abs(state.focus-Number(!!state.chosen))>.001 || Math.abs(target.zoom-state.zoom)>.0005 || Math.abs(goal-phase)>.0005 || Math.abs(Number(open)-slide)>.001;
    if(!document.hidden && !frame && (changing || now<dirtyUntil || (!quiet.matches && !open && !state.hover && !resting(now)))) {
      frame=requestAnimationFrame(render);
    }
  }
  function display(show) {
    open=show;
    document.body.classList.toggle('open',show);
    panel.inert=!show;
    el('find').setAttribute('aria-expanded',show);
    state.mouse=null;hover(null);pinnedPreview=null;vx=vy=0;tools.inert=show; views.inert=show;
    wake();
  }
  function row(parent,name,note,action,current=false) {
    const b=document.createElement('button');
    b.className='row'+(current?' current':'');
    b.textContent=name;
    if(note) {
      const span=document.createElement('span');
      span.textContent=note;b.append(span);
    }
    b.onclick=action;
    parent.append(b);
  }
  const detail=el('detail');
  let detailMotion=null;
  function cancelDetails() {
    if(!detailMotion)return;
    detailMotion.onfinish=null;
    detailMotion.cancel();
    detailMotion=null;
  }
  // The address names the open feature (#feature-03, or #feature-03-2 for a topic),
  // so links can be shared and Back works.
  function address(p) {
    const want=p ? '#feature-'+features[p.feature].id+(p.topic<0?'':'-'+(p.topic+1)) : '';
    if(location.hash===want || (!p && !location.hash.startsWith('#feature-')))return;
    try { history.pushState(null,'',want || location.pathname+location.search); } catch {}
  }
  function route() {
    const m=/^#feature-(\d\d)(?:-([1-3]))?$/.exec(location.hash);
    const p=m && hubs.find(q=>features[q.feature].id===m[1] && q.topic===(m[2]?m[2]-1:-1));
    if(p) { if(state.chosen!==p)focusPoint(p); }
    else if(open)close();
  }
  addEventListener('popstate',route);
  addEventListener('hashchange',route);
  function focusPoint(p) {
    const from=state.chosen;
    if(!from)previousView={yaw:state.yaw,pitch:state.pitch,zoom:state.zoom};
    const delta=turn(-p.lon-state.yaw);
    const arc=Math.hypot(delta,p.lat-state.pitch);
    // Begin at the actual drawn position, including any partially completed move.
    state.trip=from && from!==p ? {
      from,progress:0,
      positions:hubs.map(node=>({x:node.u-state.cx,y:node.v-state.cy,depth:node.depth}))
    } : null;
    flight={start:performance.now(),duration:(from?760:950)+Math.min(540,arc*195),
      yaw:state.yaw,pitch:state.pitch,zoom:state.zoom,
      bend:from ? Math.sin(delta)*.075*Math.cos(p.lat)*Math.cos(state.pitch) : 0};
    target.yaw=state.yaw+delta;
    target.pitch=p.lat;
    target.zoom=from ? Math.max(state.zoom,Math.min(target.zoom,3.05)) :
      Math.min(6,Math.max(compact.matches?2.68:3.05,previousView.zoom*1.16));
    state.chosen=p;
    display(true);
    address(p);
    const style=getComputedStyle(detail);
    const start={opacity:style.opacity,transform:style.transform};
    cancelDetails();
    if(!from || quiet.matches) {
      fillDetails(p);
      return;
    }
    // Change the content and scroll position only while the old text is invisible.
    const direction=from.feature===p.feature ? 1 :
      (p.feature-from.feature+features.length)%features.length>features.length/2 ? -1 : 1;
    detailMotion=detail.animate([start,{opacity:0,transform:'translateY('+(-12*direction)+'px)'}],
      {duration:190,easing:'ease-in',fill:'forwards'});
    detailMotion.onfinish=()=>{
      cancelDetails();
      fillDetails(p);
      detailMotion=detail.animate([{opacity:0,transform:'translateY('+(20*direction)+'px)'},
        {opacity:1,transform:'translateY(0)'}],{duration:460,easing:'cubic-bezier(.2,.75,.25,1)'});
      detailMotion.onfinish=()=>{detailMotion=null;};
    };
  }
  function fillDetails(p) {
    el('directory').hidden=true;detail.hidden=false;
    const f=features[p.feature];
    el('number').textContent='Feature '+f.id+' / '+String(features.length).padStart(2,'0');
    el('title').textContent=f.name;
    el('summary').textContent=f.summary;
    el('lesson').href='https://github.com/rehanhsn/OriginMind-ORCH/blob/v0.6.0/docs/'+f.chapter+'.md';
    el('example').textContent=f.example;
    const topics=el('topics'),related=el('related');
    topics.replaceChildren();related.replaceChildren();
    f.topics.forEach(([name,note],i)=>{
      const pt=hubs.find(q=>q.feature===p.feature && q.topic===i);
      row(topics,name,note,()=>focusPoint(pt),p===pt);
    });
    for(const n of f.links)row(related,features[n].id+'  '+features[n].name+' ↗',features[n].summary,()=>focusPoint(hubs[n]));
    panel.scrollTop=0;
    el('title').focus({preventScroll:true});
    if(p.topic>=0) topics.querySelector('.current').scrollIntoView({block:'nearest'});
  }
  function results() {
    const list=el('results'),term=query.value.trim().toLowerCase();
    list.replaceChildren();
    // Every word must appear somewhere in the text; matches by name come first.
    const words=term.split(/\s+/);
    const found=hubs.filter(p=>{
      if(!term)return p.topic<0;
      const f=features[p.feature];
      const text=(p.topic<0 ? [f.name,f.alias,f.summary,f.example] : f.topics[p.topic]).join(' ').toLowerCase();
      return f.id===term && p.topic<0 || words.every(w=>text.includes(w));
    });
    found.sort((a,b)=>b.name.toLowerCase().includes(term)-a.name.toLowerCase().includes(term));
    for(const p of found) {
      const f=features[p.feature];
      row(list,f.id+'  '+p.name,p.topic<0?f.topics.map(a=>a[0]).join(' · '):f.name,()=>focusPoint(p));
    }
    if(!list.childElementCount)list.textContent='No matches. Try “review” or “API”.';
  }
  function leavePoint(restore=true) {
    cancelDetails();
    stopFlight();
    if(restore && previousView) {
      target.yaw=state.yaw+turn(previousView.yaw-state.yaw);
      target.pitch=previousView.pitch;
      target.zoom=previousView.zoom;
    }
    previousView=null;
    state.chosen=null;
  }
  function directory() {
    address(null);
    leavePoint();
    display(true);
    el('detail').hidden=true;el('directory').hidden=false;
    query.value='';results();panel.scrollTop=0;query.focus({preventScroll:true});
  }
  function close() {
    address(null);
    leavePoint(false);
    display(false);
    setMode('auto');
    clearTimeout(clearPreview);
    tip.hidden=true;
    preview=null;
    const start=performance.now();
    flight={home:true,start,duration:quiet.matches?0:1650,phase,
      yaw:state.yaw,pitch:state.pitch,zoom:state.zoom,bend:0};
    target.yaw=state.yaw+turn(-state.yaw);
    target.pitch=0;
    target.zoom=1;
    idle=start+flight.duration+1200;
    canvas.focus({preventScroll:true});
  }
  function zoom(factor,x=state.cx,y=state.cy) {
    if(flight?.home && factor<=1)return;
    stopFlight();
    const old=target.zoom;
    vx=vy=0;
    target.zoom=clamp(old*factor,1,6);
    if(target.zoom===1 && open){close();return;}
    if(!state.r) {wake();return;}
    const pull=1-old/target.zoom;
    target.yaw-=clamp((x-state.cx)/state.r,-1,1)*pull;
    target.pitch=clamp(target.pitch+clamp((y-state.cy)/state.r,-1,1)*pull,-1.57,1.57);
    idle=performance.now()+2200;wake();
  }
  el('find').onclick=el('index').onclick=directory;
  el('close').onclick=()=>close();el('reset').onclick=close;
  advance.onclick=()=>{
    stopFlight();
    target.zoom=2.1;
    canvas.focus({preventScroll:true});
    idle=performance.now()+2300;
    wake();
  };
  el('in').onclick=()=>zoom(1.3);el('out').onclick=()=>zoom(1/1.3);
  el('next').onclick=()=>focusPoint(hubs[(state.chosen.feature+1)%features.length]);
  el('previous').onclick=()=>focusPoint(hubs[(state.chosen.feature+features.length-1)%features.length]);
  query.oninput=results;
  query.onkeydown=e=>{if(e.key==='Enter')el('results').querySelector('button')?.click();};
  const pointers=new Map();
  let origin,pinch=0;
  function gap() {
    const [a,b]=pointers.values();
    return Math.hypot(a.x-b.x,a.y-b.y);
  }
  canvas.onpointerdown=e=>{
    if(e.button!==0)return;
    canvas.setPointerCapture(e.pointerId);
    const pt={x:e.clientX,y:e.clientY,time:e.timeStamp};
    if(!pointers.size)origin=pt;
    pointers.set(e.pointerId,pt);
    if(pointers.size===2){pinch=gap();state.dragging=true;}
    vx=vy=0;hover(null);state.mouse=null;
    wake();
  };
  canvas.onpointermove=e=>{
    const x=e.clientX,y=e.clientY,prev=pointers.get(e.pointerId);
    if(!prev) {
      if(!pointers.size && e.pointerType!=='touch'){state.mouse={x,y};wake();}
      return;
    }
    pointers.set(e.pointerId,{x,y,time:e.timeStamp});
    if(pointers.size>=2) {
      const dist=gap();
      if(pinch>0 && dist>0)zoom(dist/pinch);
      pinch=dist;vx=vy=0;return;
    }
    if(!state.dragging && Math.hypot(x-origin.x,y-origin.y)<4)return;
    stopFlight();
    state.dragging=true;canvas.style.cursor='grabbing';
    const rate=1/Math.max(110,state.r*.88);
    const dx=(x-prev.x)*rate,dy=(prev.y-y)*rate;
    target.yaw+=dx;target.pitch=clamp(target.pitch+dy,-1.57,1.57);
    const dt=Math.max(8,e.timeStamp-prev.time)/1000;
    vx=.6*vx+.4*clamp(dx/dt,-4,4);vy=.6*vy+.4*clamp(dy/dt,-4,4);
    wake();
  };
  function release(e) {
    const prev=pointers.get(e.pointerId);
    if(!prev)return;
    pointers.delete(e.pointerId);
    if(pointers.size) {
      const remaining=pointers.values().next().value;
      remaining.time=e.timeStamp;
      vx=vy=0;
      return;
    }
    if(!state.dragging && e.type==='pointerup') {
      const p=globe.hit(e.clientX,e.clientY,e.pointerType==='touch');
      if(p)focusPoint(p);else if(open)close();
    }
    if(quiet.matches || e.timeStamp-prev.time>85 || e.type!=='pointerup')vx=vy=0;
    state.dragging=false;canvas.style.cursor='grab';idle=performance.now()+2000;wake();
  }
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=release;
  canvas.onpointerleave=()=>{state.mouse=null;hover(null);wake();};
  window.addEventListener('wheel',e=>{
    if(opening || panel.contains(e.target) || e.metaKey || (e.ctrlKey && Math.abs(e.deltaY)>60))return;
    e.preventDefault();
    const delta=clamp(e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?vh:1),-180,180);
    const factor=Math.exp(delta*(e.ctrlKey?-.007:.0016));
    // Keep the intro centered if the wheel is over the corner text.
    if(Math.hypot(e.clientX-state.cx,e.clientY-state.cy)>state.r)zoom(factor);
    else zoom(factor,e.clientX,e.clientY);
  },{passive:false});
  addEventListener('keydown',e=>{
    if(opening || e.ctrlKey || e.altKey || e.metaKey)return;
    if(e.key==='Escape'){close();return;}
    if(e.target===query)return;
    if(e.key==='/'){e.preventDefault();directory();return;}
    if(e.key==='+'||e.key==='=')zoom(1.3);
    else if(e.key==='-')zoom(1/1.3);
    else if(e.key==='0')close();
    else if(e.key==='Enter' && e.target===canvas) {
      const nearest=hubs.filter(p=>p.depth>0).sort((a,b)=>b.depth-a.depth)[0];
      if(nearest)focusPoint(nearest);
    } else if(e.key.startsWith('Arrow') && !panel.contains(e.target)) {
      e.preventDefault();
      stopFlight();
      target.yaw+=e.key==='ArrowLeft'?-.26:e.key==='ArrowRight' ? .26:0;
      target.pitch=clamp(target.pitch+(e.key==='ArrowDown'?-.24:e.key==='ArrowUp' ? .24:0),-1.57,1.57);
      state.mouse=null;hover(null);idle=performance.now()+2000;wake();
    }
  });
  addEventListener('resize',measure);
  quiet.addEventListener('change',wake);
  document.addEventListener('visibilitychange',()=>{
    cancelAnimationFrame(frame);frame=last=0;wake();
  });
  measure();
  route();
})();
