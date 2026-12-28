// A warm slow chord, a little air and soft taps. All sound is generated locally.
(() => {
  const Context=window.AudioContext || window.webkitAudioContext;
  if(!Context)return;
  let audio,level,sleep,muted=false; // on by default; browsers wait for the first tap or key
  function create() {
    audio=new Context();
    level=audio.createGain();
    level.gain.value=0;
    // Gently holds back swells, so high device volume stays comfortable.
    const calm=audio.createDynamicsCompressor();
    calm.threshold.value=-30;
    calm.knee.value=18;
    calm.ratio.value=3;
    calm.attack.value=.08;
    calm.release.value=.6;
    level.connect(calm).connect(audio.destination);
    // A short shared noise buffer keeps the memory cost independent of play time.
    const wind=audio.createBuffer(1,Math.floor(audio.sampleRate*5),audio.sampleRate);
    const data=wind.getChannelData(0);
    for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
    function air(hz,rate,amount,pan,speed) {
      const source=audio.createBufferSource();
      source.buffer=wind;
      source.loop=true;
      source.playbackRate.value=speed;
      const filter=audio.createBiquadFilter();
      filter.type='bandpass';
      filter.frequency.value=hz;
      filter.Q.value=.85;
      const movement=audio.createOscillator();
      movement.frequency.value=rate;
      const range=audio.createGain();
      range.gain.value=hz*.32;
      movement.connect(range).connect(filter.frequency);
      const gain=audio.createGain();
      gain.gain.value=amount;
      source.connect(filter).connect(gain);
      if(audio.createStereoPanner) {
        const space=audio.createStereoPanner();
        space.pan.value=pan;
        gain.connect(space).connect(level);
      } else gain.connect(level);
      source.start(0,Math.random()*4);movement.start();
    }
    air(145,.057,.3,-.32,.83);
    air(365,.039,.11,.38,1.07);
    // Low open chord (A, E, A, B, E). Each note swells at its own slow pace.
    const soft=audio.createBiquadFilter();
    soft.type='lowpass';
    soft.frequency.value=500;
    soft.connect(level);
    [[110,.031,.22],[164.81,.047,.15],[220,.023,.11],[246.94,.037,.06],[329.63,.029,.045]].forEach(([hz,rate,amount])=>{
      const gain=audio.createGain();
      gain.gain.value=amount*.4;
      const swell=audio.createOscillator(), range=audio.createGain();
      swell.frequency.value=rate;
      range.gain.value=amount*.2;
      swell.connect(range).connect(gain.gain);
      swell.start();
      for(const detune of [-4,4]) {
        const tone=audio.createOscillator();
        tone.frequency.value=hz;
        tone.detune.value=detune;
        tone.connect(gain);
        tone.start();
      }
      gain.connect(soft);
    });
  }
  // A short, low, rounded tone: soft start, quick fade, nothing piercing.
  function tap(from=260,to=180,peak=.035,length=.12) {
    if(muted || !audio || audio.state!=='running')return;
    const now=audio.currentTime;
    const tone=audio.createOscillator(), gain=audio.createGain();
    tone.frequency.setValueAtTime(from,now);
    tone.frequency.exponentialRampToValueAtTime(to,now+length);
    gain.gain.setValueAtTime(.0001,now);
    gain.gain.exponentialRampToValueAtTime(peak,now+.012);
    gain.gain.exponentialRampToValueAtTime(.0001,now+length);
    tone.connect(gain).connect(audio.destination);
    tone.start(now);
    tone.stop(now+length+.02);
  }
  // A crisp tick for the feature list: a tiny filtered noise burst.
  function tick(peak) {
    if(muted || !audio || audio.state!=='running')return;
    const length=Math.floor(audio.sampleRate*.022);
    const buffer=audio.createBuffer(1,length,audio.sampleRate);
    const data=buffer.getChannelData(0);
    for(let i=0;i<length;i++)data[i]=(Math.random()*2-1)*(1-i/length)**4;
    const source=audio.createBufferSource(), filter=audio.createBiquadFilter(), gain=audio.createGain();
    source.buffer=buffer;
    filter.type='bandpass';
    filter.frequency.value=1500;
    filter.Q.value=1.1;
    gain.gain.value=peak;
    source.connect(filter).connect(gain).connect(audio.destination);
    source.start();
  }
  document.addEventListener('click',event=>{
    if(event.target.closest('.row')){tick(.32);tap(240,190,.03,.08);}
    else if(event.target.closest('button,a'))tap();
  });
  // A quieter tick as the pointer moves onto each row.
  document.addEventListener('pointerover',event=>{
    const row=event.target.closest('.row');
    if(row && event.pointerType==='mouse' && !row.contains(event.relatedTarget))tick(.1);
  });
  // A slightly fuller note when the feature panel opens.
  let wasOpen=false;
  new MutationObserver(()=>{
    const open=document.body.classList.contains('open');
    if(open && !wasOpen)tap(196,220,.03,.45);
    wasOpen=open;
  }).observe(document.body,{attributes:true,attributeFilter:['class']});
  const button=document.createElement('button');
  button.type='button';
  button.id='sound';
  button.className='ui';
  function label() {
    button.textContent=muted ? 'Sound off' : 'Sound on';
    button.setAttribute('aria-pressed',String(!muted));
  }
  function sync() {
    label();
    if(!audio)return;
    clearTimeout(sleep);
    const playing=!muted && !document.hidden;
    if(playing && audio.state!=='running')audio.resume().catch(()=>{});
    level.gain.setTargetAtTime(playing ? .032 : 0,audio.currentTime,playing ? .9 : .14);
    if(!playing)sleep=setTimeout(()=>audio.suspend().catch(()=>{}),900);
  }
  function toggle() {
    muted=!muted;
    if(!audio && !muted)create();
    sync();
  }
  button.onclick=toggle;
  function unlock() {
    if(muted)return;
    if(!audio)create();
    if(audio.state!=='running')sync();
  }
  for(const type of ['pointerdown','pointerup','keydown','click'])addEventListener(type,unlock,true);
  label();
  document.body.append(button);
  unlock(); // plays at once where the browser allows it
  addEventListener('keydown',event=>{
    if(event.repeat || event.metaKey || event.altKey || event.ctrlKey || event.target.matches('input,textarea'))return;
    if(event.key.toLowerCase()==='m')toggle();
  });
  document.addEventListener('visibilitychange',sync);
})();
