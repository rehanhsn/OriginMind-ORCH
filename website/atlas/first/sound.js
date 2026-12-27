// Two softly moving bands of air. All sound is generated locally.
(() => {
  const Context=window.AudioContext || window.webkitAudioContext;
  if(!Context)return;
  let audio,level,sleep,muted=true; // silent until the visitor asks
  function create() {
    audio=new Context();
    level=audio.createGain();
    level.gain.value=0;
    level.connect(audio.destination);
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
    air(145,.057,.85,-.32,.83);
    air(365,.039,.35,.38,1.07);
    air(940,.072,.075,.08,.61);
  }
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
    level.gain.setTargetAtTime(playing ? .115 : 0,audio.currentTime,playing ? 1.15 : .14);
    if(!playing)sleep=setTimeout(()=>audio.suspend().catch(()=>{}),900);
  }
  function toggle() {
    muted=!muted;
    if(!audio && !muted)create();
    sync();
  }
  button.onclick=toggle;
  label();
  document.body.append(button);
  addEventListener('keydown',event=>{
    if(event.repeat || event.metaKey || event.altKey || event.ctrlKey || event.target.matches('input,textarea'))return;
    if(event.key.toLowerCase()==='m')toggle();
  });
  document.addEventListener('visibilitychange',sync);
})();
