// The globe's stippled surface, cropped to the viewport
// so zooming in never requires a texture the size of the entire globe.
function createEngraving() {
  const buffer=document.createElement('canvas');
  const ctx=buffer.getContext('2d');
  const c=Math.cos(.54),s=Math.sin(.54),ct=Math.cos(.22),st=Math.sin(.22);
  const quiet=matchMedia('(prefers-reduced-motion:reduce)');
  const rows=78, stride=8;
  const points=new Float32Array(7800*stride);
  const tau=Math.PI*2;
  let seed=397, length=0, seconds=0;
  const noise=()=> (seed=seed*16807%2147483647)/2147483647-.5;
  for(let i=0;i<rows;i++) {
    const latitude=Math.PI*((i+.5)/rows-.5);
    const count=Math.round(152*Math.cos(latitude));
    const phase=noise()*tau;
    for(let j=0;j<count;j++) {
      const lon=phase+tau*(j+.78*noise())/count;
      const lat=latitude+.027*noise(), wave=2*lon+lat*3.2;
      const b=lat+Math.cos(lat)*(.095*Math.sin(wave)+.035*Math.cos(lon*3-lat*4));
      const grain=.96+1.05*noise(), wobble=wave+noise()*.65;
      points[length++]=Math.sin(lon);
      points[length++]=Math.cos(lon);
      points[length++]=Math.sin(b);
      points[length++]=Math.cos(b);
      points[length++]=.011*Math.cos(lat)*Math.sin(wobble);
      points[length++]=.011*Math.cos(lat)*Math.cos(wobble);
      points[length++]=grain;
      points[length++]=noise();
    }
  }
  const clearInk=new Uint32Array(new Uint8Array([16,15,13,0]).buffer)[0];
  const nightInk=new Uint32Array(new Uint8Array([239,232,220,0]).buffer)[0];
  let image,words,lens=null,power=0;
  return function paint(out,state,dt,cy,sy,cp,sp) {
    if(!quiet.matches) seconds+=dt;
    if(state.hover) lens=state.hover;
    power+=((state.hover?1:0)-power)*Math.min(1,dt*10);
    if(power<.001) lens=null;
    // The fully opened network no longer needs a second full-size texture.
    if(state.mix>=1)return;
    const {cx,cy:middle,r:extent}=state;
    const left=Math.max(0,Math.floor(cx-extent*1.05));
    const top=Math.max(0,Math.floor(middle-extent*1.05));
    const right=Math.min(innerWidth,Math.ceil(cx+extent*1.05));
    const bottom=Math.min(innerHeight,Math.ceil(middle+extent*1.05));
    const sw=right-left, sh=bottom-top;
    if(sw<=0 || sh<=0) return;
    const scale=Math.min(2,Math.sqrt(1100000/(sw*sh)));
    const width=64*Math.ceil(sw*scale/64), height=64*Math.ceil(sh*scale/64);
    if(!image || buffer.width!==width || buffer.height!==height) {
      buffer.width=width; buffer.height=height;
      image=ctx.createImageData(width,height);
      words=new Uint32Array(image.data.buffer);
    }
    const pixels=image.data, radius=extent*scale;
    const centerX=(cx-left)*scale-.5, centerY=(middle-top)*scale-.5;
    const wc=Math.cos(seconds*.72),ws=Math.sin(seconds*.72);
    const night=document.documentElement.classList.contains('dark');
    words.fill(night?nightInk:clearInk);
    for(let i=0;i<length;i+=stride) {
      // The breathing displacement is below .011 radians. Rotate once per
      // frame, using the small-angle approximation for each mark's wobble.
      const delta=points[i+4]*wc+points[i+5]*ws;
      const v=points[i+2]+delta*points[i+3], r=points[i+3]-delta*points[i+2];
      const front=r*points[i+1];
      const facing=front*ct+v*st;
      const u=r*points[i], w=v*ct-front*st;
      // Put the original engraving into the atlas coordinate system before
      // applying the same free rotation used for the interactive features.
      const ox=u*c+w*s, oy=w*c-u*s;
      const depth=facing*cy-ox*sy;
      const z=depth*cp+oy*sp;
      if(z<=0) continue;
      let px=ox*cy+facing*sy, py=oy*cp-depth*sp;
      let magnify=1;
      if(lens && lens.depth>0) {
        const dx=px-(lens.u-state.cx)/state.r, dy=py-(lens.v-state.cy)/state.r;
        const falloff=Math.max(0,1-(dx*dx+dy*dy)/.095);
        const bulge=power*falloff*falloff;
        px+=dx*.32*bulge; py+=dy*.32*bulge;
        magnify+=.32*bulge;
      }
      const light=-.59*px-.68*py+.43*z;
      const dark=Math.max(0,Math.min(1,(night?.3+.65*light:.64-.65*light)+.24*points[i+7]));
      const ink=magnify*radius*(.0046+.0142*dark*dark)*points[i+6]*Math.min(1,z*30);
      const x=centerX+radius*px, y=centerY+radius*py;
      if(x+ink<-1 || y+ink<-1 || x-ink>width || y-ink>height)continue;
      // Stamp directly into one reusable alpha plane. No per-dot path objects.
      const edge=ink+.5, inner=Math.max(0,ink-.5);
      const outer2=edge*edge, inner2=inner*inner, opacity=255*Math.min(1,2*ink);
      const x0=Math.max(0,Math.ceil(x-edge)), x1=Math.min(width-1,x+edge);
      const y0=Math.max(0,Math.ceil(y-edge)), y1=Math.min(height-1,y+edge);
      for(let j=y0;j<=y1;j++){
        const dy2=(j-y)*(j-y);
        let index=(j*width+x0)*4+3;
        for(let k=x0;k<=x1;k++,index+=4) {
          const d2=(k-x)*(k-x)+dy2;
          if(d2>=outer2) continue;
          const alpha=d2<inner2 ? 255 : opacity*(edge-Math.sqrt(d2));
          if(alpha>pixels[index]) pixels[index]=alpha;
        }
      }
    }
    ctx.putImageData(image,0,0);
    out.save();
    out.globalAlpha=1-state.mix;
    out.drawImage(buffer,left,top,width/scale,height/scale);
    out.restore();
  };
}
