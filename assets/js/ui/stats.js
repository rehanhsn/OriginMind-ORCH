// Live details from the visitor's own browser. Nothing is sent anywhere.
(() => {
  const box=document.createElement('div');
  box.className='readout';
  box.setAttribute('aria-hidden','true');
  document.body.append(box);
  let count=0,since=performance.now(),fps=null;
  function sample() {
    if(document.hidden)return;
    const now=performance.now(),total=window.globeFrames||0;
    fps=(total-count)*1000/(now-since);
    count=total;since=now;
    show();
  }
  function show() {
    const seconds=Math.floor(performance.now()/1000);
    box.textContent=[
      fps!==null && (fps>=1?'Globe '+Math.round(fps)+' fps':'Globe resting'),
      'Screen '+innerWidth+' × '+innerHeight,
      'Local time '+new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}),
      'On this page '+Math.floor(seconds/60)+'m '+seconds%60+'s'
    ].filter(Boolean).join('\n');
  }
  document.addEventListener('visibilitychange',()=>{count=0;since=performance.now();});
  show();
  setInterval(sample,1000);
})();
