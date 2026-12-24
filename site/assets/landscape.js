// A stippled height field, plotted back to front. Each row is a slice of terrain.
(() => {
  const area = document.querySelector('.landscape');
  const canvas = area.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const redraw = area.querySelector('button');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let seed = 1;
  let resizeFrame;
  const {sin, cos, floor, exp, PI} = Math;
  function randomSequence(n) {
    return () => {
      n = (Math.imul(n, 1664525) + 1013904223) >>> 0;
      return n / 4294967296;
    };
  }
  const rand = randomSequence(99492);
  const noiseTable = Float32Array.from({length: 65536}, () => rand() * 2 - 1);
  const ease = t => t * t * (3 - 2 * t);
  function noise(x, y) {
    const a = floor(x), b = floor(y);
    const u = ease(x - a), v = ease(y - b);
    const k = a + b * 256;
    const left = noiseTable[k & 65535] * (1 - v) + noiseTable[(k + 256) & 65535] * v;
    const right = noiseTable[(k + 1) & 65535] * (1 - v) + noiseTable[(k + 257) & 65535] * v;
    return left + (right - left) * u;
  }
  function relief(x, z) {
    return noise(x, z) * 21 + noise(2.1*x, 2*z) * 10 + noise(4*x, 4*z) * 6 +
      noise(8*x, 8*z) * 3 + noise(16*x, 16*z)*1.8 + noise(32*x, 32*z);
  }
  const hill = (x, mid, spread) => exp(-(((x - mid) / spread) ** 2));
  function draw() {
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    const factor = Math.max(1.5, Math.min(2.5, window.devicePixelRatio || 1));
    canvas.width = Math.round(width * factor);
    canvas.height = Math.round(height * factor);
    const colors = getComputedStyle(area);
    const paper = colors.getPropertyValue('--paper').trim();
    const ink = colors.getPropertyValue('--plot-ink').trim();
    const random = randomSequence(seed + 91);
    const offset = 12.18 * seed;
    const H = 520;
    const W = H * width / height;
    const scale = canvas.height / H;
    ctx.setTransform(scale,0,0,scale,0,0);
    const sunX = W * (.656 + .036 * sin(seed * 3.2));
    const sunY = 161 + 16 * cos(seed*1.47);
    const sunR = 81;
    // The disk is behind the far shore. Fine grain softens the solid pigment.
    ctx.fillStyle = colors.getPropertyValue('--sun').trim();
    ctx.beginPath();
    ctx.arc(sunX,sunY,sunR,0,PI*2);
    ctx.fill();
    ctx.save();
    ctx.clip();
    ctx.fillStyle = paper;
    ctx.globalAlpha = .18;
    for(let i=0;i<12000;i++) ctx.fillRect(sunX+(random()-.5)*166,sunY+(random()-.5)*166,.64,.64);
    ctx.restore();
    // Separate horizons share a projected grid. Rear points disappear below
    // each new crest and the nearer rows widen towards the viewer.
    const layers = [
      {sky:255, relief:1.55, alpha:.36, rows:53, step:2.1,
        profile:x=> -66*hill(x,.39,.13)-64*hill(x,.57,.086)-84*hill(x,.94,.17)},
      {sky:324, relief:1.15, alpha:.69, rows:70, step:2.25,
        profile:x=> -54*hill(x,.27,.17)-102*hill(x,.495,.105)-135*hill(x,.93,.23)},
      {sky:376, relief:.86, alpha:.96, rows:91, step:2.55,
        profile:x=> -61*hill(x,.4,.15)-179*hill(x,.755,.145)-104*hill(x,.978,.108)},
      {sky:434, relief:.56, alpha:1, rows:77, step:3.05,
        profile:x=> -63*hill(x,.27,.14)-104*hill(x,.55,.13)-141*hill(x,1,.2)}
    ];
    for (const [index,layer] of layers.entries()) {
      const {sky,alpha,rows,step,profile} = layer;
      const shift = index*159 + offset;
      const surface = (x,t) => {
        const f = x + .048*sin(t*4 + index) + .065*t + noise(shift,3)*.035;
        const crest = profile(f) + layer.relief * relief(f*15+shift,t*1.75+index*3);
        return sky + t*(index===3 ? 145 : 121) + crest*(1-t*.55) + t*16*sin(x*17+shift+t);
      };
      ctx.beginPath();
      ctx.moveTo(0,H);
      for (let i=0;i<=W+1;i+=1) ctx.lineTo(i,surface(i/W,0));
      ctx.lineTo(W,H);
      ctx.closePath();
      ctx.globalAlpha = 1;
      ctx.fillStyle = paper;
      ctx.fill();
      ctx.fillStyle = ink;
      for(let j=0;j<rows;j++) {
        const t = j/rows;
        const dist = step * (1+t*.16);
        for(let i=-W*.08;i<W*1.1;i+=dist) {
          const px = i - t*27 + 5*sin(i*.021+t*2.8);
          const x = px/W;
          const y = surface(x,t);
          if(y>H || x<0 || x>1) continue;
          const shade = (.68 + .38*noise(x*12+shift,t*2.8)+.14*sin(x*30+index));
          const mist = (1-t**1.35) * Math.min(1, Math.max(0,(H-y)/85));
          const grain = random();
          const scatter = (index<2 ? 2 : .55) + t*t*4;
          ctx.globalAlpha = Math.min(1, alpha*mist*(.66+grain*.46));
          const radius = Math.max(.2,(.34 + grain*.64 + shade*.86) * (1-t*.44));
          ctx.fillRect(px+(random()-.5)*scatter,y+(random()-.5)*scatter,radius,radius);
        }
      }
    }
    // Keep the type area open and let the foreground dissolve into the sheet.
    ctx.globalCompositeOperation = 'destination-in';
    ctx.globalAlpha = 1;
    const fade = ctx.createLinearGradient(0,0,W,0);
    fade.addColorStop(0,'transparent');
    fade.addColorStop(.12,'rgba(0,0,0,.12)');
    fade.addColorStop(.32,'#000');
    ctx.fillStyle = fade;
    ctx.fillRect(0,0,W,H);
    ctx.globalCompositeOperation = 'source-over';
  }
  // A handful of moving pen strokes above the ridge. Keep the terrain
  // cached on the canvas so flight never triggers another terrain draw.
  const flock = document.createElementNS('http://www.w3.org/2000/svg','svg');
  flock.setAttribute('aria-hidden','true');
  flock.setAttribute('class','flock');
  flock.setAttribute('viewBox','0 0 118 50');
  for (const [x,y,size,tilt] of [[12,9,.72,-11],[35,21,.9,8],[65,32,1,-6],[70,12,.59,10],[100,23,.68,6]]) {
    const bird = document.createElementNS(flock.namespaceURI,'path');
    bird.setAttribute('d','M-10 -4Q-3 -4 0 0Q4 -5 11 -5Q4 -3 0 2Q-4 -2 -10 -4');
    bird.setAttribute('transform', `translate(${x} ${y}) rotate(${tilt}) scale(${size})`);
    flock.append(bird);
  }
  area.insertBefore(flock,redraw);
  function schedule() {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(draw);
  }
  new ResizeObserver(schedule).observe(canvas);
  new MutationObserver(schedule).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  redraw.addEventListener('click', () => {
    seed++;
    area.querySelector('output').value = String(seed).padStart(2,'0');
    if (!reduced.matches) canvas.animate([{opacity:.18},{opacity:1}], {duration:650});
    draw();
  });
  draw();
})();
