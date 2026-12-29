// Project three stippled layers in the same ink as the globe.
(() => {
  const canvas = document.getElementById('parcel');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const quiet = matchMedia('(prefers-reduced-motion: reduce)');
  const cover = document.querySelector('.cover');
  const layers = [];
  let seed = 318;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let layer = 0; layer < 3; layer++) {
    const dots = [];
    layers.push(dots);
    const top = .48 - layer * .35;
    for (let i = 0; i < 6800; i++) {
      const x = random() - .5, z = random() - .5;
      const y = top - random() * .245;
      const radius = Math.hypot(x, z);
      // Leave a narrow paper halo around the circular mark on the lid.
      const mark = !layer && radius < .17;
      if (mark || ((layer || radius > .22) && random() < .36)) {
        dots.push([x, top, z, mark ? 2.7 : 1.65]);
      }
      if (i < 2150) dots.push([x, y, .5, 1.85]);
      if (i < 850) dots.push([.5, y, z, 1.7]);
    }
  }
  function draw(angle = .74) {
    const c = Math.cos(angle), s = Math.sin(angle);
    ctx.clearRect(0, 0, 800, 800);
    ctx.fillStyle = getComputedStyle(canvas).color;
    // Erase the hidden part of each layer before drawing the one above it.
    for (let layer = 2; layer >= 0; layer--) {
      const project = (x, y, z) => [
        400 + 510 * (x * c - z * s),
        400 + 510 * (.46 * (x * s + z * c) - .888 * y)
      ];
      const top = .48 - layer * .35, bottom = top - .245;
      ctx.globalCompositeOperation = 'destination-out';
      ctx.beginPath();
      for (const corner of [[-.5,top,-.5],[.5,top,-.5],[.5,bottom,-.5],
                            [.5,bottom,.5],[-.5,bottom,.5],[-.5,top,.5]]) {
        ctx.lineTo(...project(...corner));
      }
      ctx.closePath();
      ctx.fill();
      ctx.lineWidth = 15;
      ctx.stroke();
      ctx.globalCompositeOperation = 'source-over';
      for (const [x,y,z,r] of layers[layer]) {
        const [u,v] = project(x,y,z);
        ctx.fillRect(u-r,v-r,2*r,2*r);
      }
    }
  }
  let frame;
  function turn(angle) {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => draw(angle));
  }
  cover.addEventListener('pointermove', e => {
    if (!quiet.matches && e.pointerType === 'mouse') turn(.74 + .5 * (e.clientX / innerWidth - .5));
  });
  cover.addEventListener('pointerleave', () => turn());
  document.addEventListener('themechange', () => turn());
  draw();
})();

// Keep every command selectable even on browsers without clipboard access.
if (navigator.clipboard?.writeText) {
  document.querySelectorAll('.command').forEach(line => {
    const code = line.querySelector('code');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Copy';
    button.setAttribute('aria-label', 'Copy ' + code.textContent);
    button.setAttribute('aria-live', 'polite');
    let timer;
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        button.textContent = 'Copied';
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        button.textContent = 'Selected';
      }
      clearTimeout(timer);
      timer = setTimeout(() => { button.textContent = 'Copy'; }, 1800);
    };
    line.append(button);
  });
}
