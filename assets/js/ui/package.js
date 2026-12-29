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
    const top = .48 - layer * .35;
    for (let i = 0; i < 6800; i++) {
      const x = random() - .5, z = random() - .5;
      const y = top - random() * .245;
      const radius = Math.hypot(x, z);
      // Leave a narrow paper halo around the circular mark on the lid.
      const mark = !layer && radius < .17;
      if (mark || ((layer || radius > .22) && random() < .36)) {
        dots.push(x, top, z, mark ? 2.7 : 1.65);
      }
      if (i < 2150) dots.push(x, y, .5, 1.85);
      if (i < 850) dots.push(.5, y, z, 1.7);
    }
    layers.push(new Float32Array(dots));
  }
  const rest = .74;
  let angle = rest, frame = 0;
  function draw() {
    frame = 0;
    const c = 510 * Math.cos(angle), s = 510 * Math.sin(angle);
    const projectX = (x,z) => 400 + x*c - z*s;
    const projectY = (x,y,z) => 400 + .46*(x*s + z*c) - 510*.888*y;
    ctx.clearRect(0, 0, 800, 800);
    ctx.fillStyle = getComputedStyle(canvas).color;
    // Erase the hidden part of each layer before drawing the one above it.
    for (let layer = 2; layer >= 0; layer--) {
      const top = .48 - layer * .35, bottom = top - .245;
      ctx.globalCompositeOperation = 'destination-out';
      ctx.beginPath();
      for (const [x,y,z] of [[-.5,top,-.5],[.5,top,-.5],[.5,bottom,-.5],
                            [.5,bottom,.5],[-.5,bottom,.5],[-.5,top,.5]]) {
        ctx.lineTo(projectX(x,z),projectY(x,y,z));
      }
      ctx.closePath();
      ctx.fill();
      ctx.lineWidth = 15;
      ctx.stroke();
      ctx.globalCompositeOperation = 'source-over';
      // Project directly from packed x, y, z, radius values without allocating per dot.
      const dots = layers[layer];
      for (let i = 0; i < dots.length; i += 4) {
        const x = dots[i], y = dots[i+1], z = dots[i+2], r = dots[i+3];
        ctx.fillRect(projectX(x,z)-r,projectY(x,y,z)-r,2*r,2*r);
      }
    }
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(draw);
  }
  function turn(next = rest) {
    if (next === angle) return;
    angle = next;
    schedule();
  }
  cover.addEventListener('pointermove', e => {
    if (!quiet.matches && e.pointerType === 'mouse') turn(rest + .5 * (e.clientX / innerWidth - .5));
  });
  cover.addEventListener('pointerleave', () => turn());
  quiet.addEventListener('change', () => turn());
  document.addEventListener('themechange', schedule);
  schedule();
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
