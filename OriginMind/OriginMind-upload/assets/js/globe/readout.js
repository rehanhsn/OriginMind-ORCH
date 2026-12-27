// Shows the feature currently facing the visitor.
function createReadout(hubs) {
  const el=id=>document.getElementById(id);
  const place=el('place-name'),copy=el('place-copy'),quiet=matchMedia('(prefers-reduced-motion:reduce)');
  const primary=hubs.filter(p=>p.topic<0);
  let front=null,shown=null,lastText=-Infinity;
  function note(p) {
    if(p===shown)return;
    shown=p;
    const feature=features[p.feature];
    el('place-topics').textContent='Inside this point\n'+feature.topics.map(t=>'+ '+t[0]).join('\n');
    el('place-count').textContent='Point '+Number(feature.id)+' of '+features.length+' · '+features.reduce((n,f)=>n+f.topics.length,0)+' topics in all';
    place.textContent=feature.id+' / '+p.name;
    copy.textContent=p.topic<0?feature.summary:feature.topics[p.topic][1];
    if(!quiet.matches)place.parentElement.animate(
      [{transform:'translateY(3px)',filter:'blur(1px)'},{transform:'translateY(0)',filter:'blur(0)'}],
      {duration:320,easing:'ease-out'});
  }
  return (now,state,opacity)=>{
    if(opacity<=0 || now-lastText<140)return;
    lastText=now;
    const nearest=primary.reduce((a,b)=>a.depth>b.depth?a:b);
    if(!front || nearest.depth>front.depth+.065)front=nearest;
    note(state.hover || front);
  };
}
