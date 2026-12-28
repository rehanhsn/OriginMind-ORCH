// Orthographic projection. All labels, hit targets and branches share the same rotation.
function createGlobe(canvas) {
  const ctx=canvas.getContext('2d'), tau=Math.PI*2;
  let ink='#161510', paper='#fef7eb';
  let seed=2026;
  const random=()=> (seed=seed*16807%2147483647)/2147483647;
  const clamp=x=>Math.min(1,Math.max(0,x));
  const vectors=[], hubs=[], edges=[];
  const paint=createEngraving();
  function point(lon,lat) {
    const v={lon,lat,x:Math.sin(lon)*Math.cos(lat),y:Math.sin(lat),z:Math.cos(lon)*Math.cos(lat)};
    vectors.push(v);
    return v;
  }
  function hub(p,i,j) {
    p.id=hubs.length;
    p.feature=i;
    p.topic=j;
    p.name=j<0?features[i].name:features[i].topics[j][0];
    p.caption=p.name.toUpperCase();
    p.weight=0;
    p.spores=[];
    hubs.push(p);
  }
  const positions=[[-.12,.08],[-.97,-.33],[.06,-.89],[.98,-.36],[.96,.41],[-.89,.55],[.06,.91]];
  // Features beyond the hand-placed seven are spread by the golden angle.
  features.forEach((_,i)=>{const [x,y]=positions[i] || [i*2.399963,Math.sin(i*1.7)*.8];hub(point(x,y),i,-1);});
  // Fill the rest of the sphere with the most widely separated topic points.
  for(let i=0;i<features.length*3;i++) {
    let best=Infinity,lon,lat;
    for(let k=0;k<120;k++) {
      const a=random()*tau,b=Math.asin(2*random()-1);
      const x=Math.sin(a)*Math.cos(b),y=Math.sin(b),z=Math.cos(a)*Math.cos(b);
      let closest=-1;
      for(const p of hubs) closest=Math.max(closest,p.x*x+p.y*y+p.z*z);
      if(closest<best){best=closest;lon=a;lat=b;}
    }
    hub(point(lon,lat),i%features.length,Math.floor(i/features.length));
  }
  for(const p of hubs) {
    const main=p.topic<0;
    if(main) {
      for(const id of features[p.feature].links) if(id>p.feature) edges.push([p,hubs[id]]);
    } else edges.push([p,hubs[p.feature]]);
    const count=main?17:10;
    for(let i=0;i<count;i++) {
      const a=tau*(i+random()*.55)/count;
      const r=(.052+random()*.138)*(main?1:.81);
      p.spores.push(point(p.lon+Math.cos(a)*r/Math.max(.3,Math.cos(p.lat)),p.lat+Math.sin(a)*r));
    }
  }
  // A thin rear layer keeps the globe legible when the engraving dissolves.
  const dust=Array.from({length:490},(_,i)=>
    point(i*2.399963+.08*random(),Math.asin((i+random())/245-1)));
  let w,h,ratio;
  let labels=[];
  function resize() {
    w=innerWidth;h=innerHeight;
    ratio=Math.min(devicePixelRatio,2,Math.sqrt(3200000/(w*h)));
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
    ctx.setTransform(ratio,0,0,ratio,0,0);
  }
  function circle(x,y,r,ring=false) {
    ctx.beginPath();ctx.arc(x,y,r,0,tau);
    if(ring)ctx.stroke();else ctx.fill();
  }
  function hit(x,y,touch=false) {
    const caption=labels.find(box=>Math.abs(box.y-y)<=10 && x>=box.left-3 && x<=box.end+3);
    if(caption && caption.focused)return caption.node;
    let pick=null,dist=touch?26:16;
    for(const p of hubs) {
      if(p.depth<.025 || p.u<0 || p.u>w || p.v<0 || p.v>h)continue;
      const d=Math.hypot(x-p.u,y-p.v);
      if(d<dist){dist=d;pick=p;}
    }
    return pick || caption?.node || null;
  }
  // Pull direct neighbors into the visible area, including points on the far
  // side. Interpolate their screen offsets so a second click starts in place.
  function arrange(state,dt) {
    const {chosen,limit,bottom,r,cx,cy}=state;
    const links=chosen ? features[chosen.feature].links : [];
    const slots=links.length===2 ? [[-.57,-.31],[.57,.31]] :
      [[.09,-.64],[-.54,.4],[.54,.4]];
    const reachX=Math.min(r,limit*.5), reachY=Math.min(r,bottom*.49);
    const trip=state.trip;
    const pull=chosen ? state.focus*(trip?1:clamp((chosen.depth-.25)/.65)) : 0;
    const k=dt>=1 ? 1 : 1-Math.exp(-dt*9);
    for(const p of hubs) {
      const index=p.topic<0?links.indexOf(p.feature):-1;
      const slot=slots[index];
      const dx=slot ? (cx+reachX*slot[0]-p.u)*pull : 0;
      const dy=slot ? (cy+reachY*slot[1]-p.v)*pull : 0;
      if(trip && (p===chosen || slot)) {
        // Keep both ends of the clicked link on screen as the globe turns.
        const start=trip.positions[p.id], t=trip.progress;
        const endX=slot?reachX*slot[0]:0, endY=slot?reachY*slot[1]:0;
        const curve=4*t*(1-t)*(p===trip.from || p===chosen ? .2 : -.1);
        p.dx=cx+start.x*(1-t)+endX*t-(endY-start.y)*curve-p.u;
        p.dy=cy+start.y*(1-t)+endY*t+(endX-start.x)*curve-p.v;
        p.lift=slot ? Math.max(t,clamp(start.depth)*(1-t)) : 1-t;
      } else {
        p.dx=(p.dx||0)*(1-k)+dx*k;
        p.dy=(p.dy||0)*(1-k)+dy*k;
        p.lift=(p.lift||0)*(1-k)+(slot?pull:0)*k;
      }
      p.u+=p.dx; p.v+=p.dy;
      p.depth=trip && p===chosen?1:p.depth+(1-p.depth)*p.lift;
      for(const mark of p.spores){mark.u+=p.dx;mark.v+=p.dy;}
      p.neighbor=!!slot;
    }
  }
  function draw(state,dt) {
    const night=document.documentElement.classList.contains('dark');
    ink=night?'#efe8dc':'#161510';paper=night?'#12100d':'#fef7eb';
    const {yaw,pitch,cx,cy,r,hover,chosen,mix,mouse,dragging}=state;
    const a=Math.cos(yaw),b=Math.sin(yaw),c=Math.cos(pitch),d=Math.sin(pitch);
    for(const p of vectors) {
      const z=p.z*a-p.x*b;
      p.depth=z*c+p.y*d;
      p.u=cx+r*(p.x*a+p.z*b);
      p.v=cy+r*(p.y*c-z*d);
    }
    arrange(state,dt);
    ctx.clearRect(0,0,w,h);
    paint(ctx,state,dt,a,b,c,d);
    ctx.fillStyle=ctx.strokeStyle=ink;
    ctx.lineWidth=.65;
    if(mix>0) {
      ctx.globalAlpha=.26*mix;
      ctx.beginPath();
      for(const p of dust) {
        const size=.48+.45*p.depth*p.depth;
        ctx.moveTo(p.u+size,p.v);
        ctx.arc(p.u,p.v,size,0,tau);
      }
      ctx.fill();
    }
    if(mouse && !dragging && mix>0) {
      ctx.globalAlpha=.13*mix;
      ctx.beginPath();ctx.moveTo(mouse.x,0);ctx.lineTo(mouse.x,h);
      ctx.moveTo(0,mouse.y);ctx.lineTo(w,mouse.y);ctx.stroke();
    }
    const selected=chosen||hover;
    const density=Math.min(1.7,Math.sqrt(r/190));
    for(const p of hubs) {
      p.linked=!!selected && (selected===p || p.feature===selected.feature ||
        (p.topic<0 && features[selected.feature].links.includes(p.feature)));
      p.weight+=((p.linked?1:0)-p.weight)*Math.min(1,dt*10);
    }
    for(const [p,q] of edges) {
      // In focus view these connections are traced above the background.
      if(chosen && (p.neighbor && q===chosen || q.neighbor && p===chosen))continue;
      const hot=selected===p || selected===q;
      const strength=hot?Math.max(p.weight,q.weight):0;
      const fade=.18*mix+.82*clamp(.33+Math.min(p.depth,q.depth)*1.6);
      const alpha=fade*mix*(p.topic<0 ? .68:.36)*(selected ? .23:1)+strength*.92;
      if(alpha<.01)continue;
      ctx.globalAlpha=Math.min(1,alpha);
      ctx.beginPath();ctx.moveTo(p.u,p.v);ctx.lineTo(q.u,q.v);
      ctx.setLineDash([]);
      ctx.strokeStyle=paper;ctx.lineWidth=hot?3.2:2.1;ctx.stroke();
      ctx.strokeStyle=ink;
      ctx.setLineDash(hot?[2,3]:[1,3]);
      ctx.lineWidth=hot?1.15:.85;ctx.stroke();
    }
    ctx.setLineDash([]);
    if(chosen) {
      for(const p of hubs) {
        if(!p.neighbor || p.lift<.01)continue;
        const t=clamp(p.lift*1.45), dx=p.u-chosen.u,dy=p.v-chosen.v;
        const x=chosen.u+dx*t,y=chosen.v+dy*t;
        ctx.globalAlpha=clamp(p.lift*2);
        ctx.beginPath();ctx.moveTo(chosen.u,chosen.v);ctx.lineTo(x,y);
        ctx.lineWidth=3.6;ctx.strokeStyle=paper;ctx.stroke();
        ctx.setLineDash([3,3]);ctx.strokeStyle=ink;ctx.lineWidth=p===hover?1.8:1.15;ctx.stroke();
        ctx.setLineDash([]);
        if(t<1)circle(x,y,2.4);
      }
    }
    for(const p of hubs) {
      const front=.16*mix+(1-.16*mix)*clamp(p.depth*7);
      if(!front)continue;
      const main=p.topic<0;
      const active=selected===p;
      const intensity=front*(chosen ? (p===hover || active || p.neighbor ? 1 : p.feature===chosen.feature ? .54 : .18)
        : selected ? .48+.52*p.weight:1);
      const bloom=Math.max(mix,p.weight);
      if(bloom>.01) {
        ctx.globalAlpha=.78*intensity*bloom;
        ctx.lineWidth=.62;
        ctx.beginPath();
        for(const s of p.spores) {
          const x=(s.u-p.u)*bloom*(1+p.weight*.14),y=(s.v-p.v)*bloom*(1+p.weight*.14);
          ctx.moveTo(p.u,p.v);
          ctx.quadraticCurveTo(p.u+x*.56-y*.22,p.v+y*.56+x*.22,p.u+x,p.v+y);
        }
        ctx.strokeStyle=paper;ctx.lineWidth=1.9;ctx.stroke();
        ctx.strokeStyle=ink;ctx.lineWidth=.7;ctx.stroke();
      }
      ctx.globalAlpha=intensity*bloom;
      if(bloom>.01) for(const s of p.spores) {
        const k=bloom*(1+p.weight*.14);
        circle(p.u+(s.u-p.u)*k,p.v+(s.v-p.v)*k,density*(.9+.45*p.weight),false);
      }
      const size=(main?4.3:2.6)*(1+p.weight*.42)*Math.max(.82,density);
      ctx.globalAlpha=intensity*(main?1:.68+.32*bloom);
      ctx.fillStyle=paper;
      circle(p.u,p.v,size+1.6);
      ctx.lineWidth=1;
      circle(p.u,p.v,size,true);
      ctx.fillStyle=ink;
      if(main||active||p.weight>.3)circle(p.u,p.v,size*(active ? .75:.56));
      if(p.neighbor && p.lift>.05) {
        ctx.globalAlpha=p.lift;
        ctx.lineWidth=p===hover?2:1;
        circle(p.u,p.v,size+6,true);
      }
      if(active) {
        const rim=size+12+p.weight*9;
        ctx.setLineDash([1.5,3]);
        ctx.strokeStyle=paper;ctx.lineWidth=2.6;circle(p.u,p.v,rim,true);
        ctx.strokeStyle=ink;ctx.lineWidth=1.1;circle(p.u,p.v,rim,true);
        ctx.setLineDash([]);
      }
    }
    drawLabels(state,selected);
    if(chosen) {
      // Compact labels remain clickable even when the globe fills the window.
      ctx.font=(state.limit<370?'11':state.limit<660?'11':'13')+'px Plex,ui-monospace,Consolas,monospace';
      ctx.textAlign='left';
      ctx.textBaseline='middle';
      for(const p of hubs) {
        if(p!==chosen && !p.neighbor)continue;
        const alpha=p===chosen ? state.focus : clamp((p.lift-.24)/.62);
        if(alpha<.02)continue;
        const text=p.name;
        const width=ctx.measureText(text).width;
        const left=Math.max(6,Math.min(state.limit-width-6,p.u-width/2));
        const y=Math.max(16,Math.min(state.bottom-16,p.v+(p===chosen? -42:p.v<cy?-29:29)));
        ctx.globalAlpha=alpha;
        ctx.fillStyle=p===chosen||p===hover?ink:paper;
        ctx.fillRect(left-5,y-10,width+10,20);
        ctx.fillStyle=p===chosen||p===hover?paper:ink;
        ctx.fillText(text,left,y);
        if(alpha>.4)labels.unshift({left:left-5,end:left+width+5,y,node:p,focused:true});
      }
      ctx.fillStyle=ink;
    }
    ctx.globalAlpha=1;
  }
  function drawLabels(state,selected) {
    const {cx,cy,r,mix,limit,bottom}=state;
    const narrow=limit<680;
    const gap=narrow?19:23;
    const gutter=12, top=bottom<440?38:60;
    const floor=bottom-(bottom<440?40:66);
    ctx.font='11'+'px Plex,ui-monospace,Consolas,monospace';
    ctx.textBaseline='middle';
    labels=[];
    if(state.chosen)return;
    // Distribute the feature names on either side of the projected surface.
    // Resolve collisions in vertical order, keeping each leader on its node.
    const names=[];
    for(const side of [-1,1]) {
      const group=[];
      for(const p of hubs) {
        if(p.depth<.035 || (p.u<cx?-1:1)!==side) continue;
        const topic=p.topic>=0;
        const reveal=topic ? mix*clamp((state.zoom-2.12)*1.35) : state.reveals[p.feature];
        const emphasis=selected===p ? p.weight : 0;
        const light=clamp(p.depth*5)*Math.max(reveal,emphasis);
        if(light<.02 || p.u<0 || p.u>limit || p.v<0 || p.v>bottom)continue;
        const text=topic ? p.caption : features[p.feature].id+' / '+p.caption;
        const len=ctx.measureText(text).width;
        if(len>limit-2*gutter)continue;
        const spread=Math.sqrt(Math.max(0,r*r-(p.v-cy)**2));
        const offset=topic ? 16 : Math.max(18,spread-Math.abs(p.u-cx)+28);
        const x=p.u+side*offset;
        const left=Math.max(gutter,Math.min(limit-gutter-len,side<0?x-len:x));
        const aim=Math.max(top,Math.min(floor,p.v+(p.v-cy)*.14));
        group.push({node:p,left,end:left+len,y:aim,text,light,topic});
      }
      const count=Math.max(0,Math.floor((floor-top)/gap)+1);
      group.sort((a,b)=>a.topic-b.topic || b.light-a.light);
      if(group.length>count)group.length=count;
      group.sort((a,b)=>a.y-b.y);
      let last=top-gap;
      for(let i=0;i<group.length;i++) {
        const box=group[i],p=box.node;
        box.y=Math.min(floor-(group.length-i-1)*gap,Math.max(last+gap,box.y));
        last=box.y;
        if(labels.some(q=>Math.abs(q.y-box.y)<gap && q.left<box.end+4 && q.end>box.left-4))continue;
        if(box.light>.35)labels.push(box);
        const x=side<0?box.end+5:box.left-5;
        const y=box.y;
        const highlight=p.linked || selected===p;
        ctx.globalAlpha=box.light*(selected&&!highlight ? .36:1);
        ctx.beginPath();
        ctx.moveTo(p.u,p.v);
        const trace=clamp(box.light*1.8);
        ctx.lineTo(p.u+(x-side*10-p.u)*trace,p.v+(y-p.v)*trace);
        if(trace===1)ctx.lineTo(x,y);
        ctx.lineWidth=2.4;ctx.strokeStyle=paper;ctx.stroke();
        ctx.strokeStyle=ink;ctx.lineWidth=.68;ctx.stroke();
        names.push({box,y,alpha:ctx.globalAlpha*clamp((box.light-.18)/.82)});
      }
    }
    ctx.textAlign='left';
    ctx.fillStyle=paper;
    for(const {box,y,alpha} of names) {
      ctx.globalAlpha=alpha;
      ctx.fillRect(box.left-3,y-8,box.end-box.left+6,16);
    }
    ctx.fillStyle=ink;
    for(const {box,y,alpha} of names) {
      ctx.globalAlpha=alpha;
      ctx.fillText(box.text,box.left,y);
    }
  }
  resize();
  return {resize,draw,hubs,hit};
}
