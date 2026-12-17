(() => {
  const root = document.querySelector('.digest-page');
  const links = [...root.querySelectorAll('.trend-nav a')];
  const panels = [...root.querySelectorAll('section')];
  const aliases = {mainline: 'today', detail: 'today', topics: 'video', insights: 'today'};

  function selectPanel() {
    const key = location.hash.slice(1);
    const active = panels.find(panel => panel.id === (aliases[key] || key)) || panels[0];
    for (const panel of panels) panel.hidden = panel !== active;
    for (const link of links) {
      if (link.hash === '#' + active.id) {
        link.setAttribute('aria-current', 'location');
        const strip = link.parentElement;
        strip.scrollLeft = link.offsetLeft - (strip.clientWidth - link.offsetWidth) / 2;
      } else {
        link.removeAttribute('aria-current');
      }
    }
  }
  for (const link of links) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (location.hash !== link.hash) history.pushState(null, '', link.hash);
      selectPanel();
      const panel = panels.find(item => !item.hidden);
      const bottom = root.querySelector('.trend-nav').getBoundingClientRect().bottom;
      const offset = panel.getBoundingClientRect().top - bottom;
      if (offset < -1) window.scrollBy(0, offset);
    });
  }
  selectPanel();
  window.addEventListener('hashchange', selectPanel);

  const canvas = root.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  // Keep every glyph on an ASCII grid. Only the light travels down each column.
  const alphabet = '01010123456789ABCDEFabcdef{}[]<>/+=*-:;.#';
  const glyph = () => alphabet[Math.floor(Math.random() * alphabet.length)];
  let columns = [], width, height, frame, last = 0;
  let visible = true;

  function paint(dt) {
    ctx.clearRect(0, 0, width, height);
    for (const col of columns) {
      const {x, step, cells, length, speed, light} = col;
      const period = cells.length + length;
      const previous = Math.floor(col.head);
      col.head = (col.head + dt * speed) % period;
      const row = Math.floor(col.head);
      if (row !== previous && row < cells.length) cells[row] = glyph();
      ctx.font = (step - 2) + 'px ui-monospace, Menlo, monospace';
      // Draw just the active trail, even on tall screens.
      for (let i = Math.max(0, Math.floor(col.head - length)); i < Math.min(row + 2, cells.length); i++) {
        const distance = col.head - i;
        const tail = distance < 0 ? 0 : Math.max(0, 1 - distance / length) ** 2;
        const glow = Math.exp(-distance * distance * 1.8);
        const alpha = light * (.55 * tail + .52 * glow);
        if (alpha < .025) continue;
        const y = i * step + step - 2;
        ctx.globalAlpha = Math.min(1, alpha);
        ctx.fillStyle = glow > .45 ? '#006549' : tail > .55 ? '#009565' : '#12ba81';
        if (glow > .2 && light > .5) ctx.shadowBlur = 9;
        ctx.fillText(cells[i], x, y);
        ctx.shadowBlur = 0;
      }
    }
  }
  function tick(now) {
    if (now - last >= 32) {
      paint(Math.min(now - last, 80) / 1000);
      last = now;
    }
    frame = requestAnimationFrame(tick);
  }
  function animate() {
    cancelAnimationFrame(frame);
    if (visible && !document.hidden && !reduced.matches) {
      last = performance.now();
      frame = requestAnimationFrame(tick);
    }
  }
  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    const scale = Math.min(devicePixelRatio, 1.5);
    canvas.width = width * scale;
    canvas.height = height * scale;
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.shadowColor = '#39ffad';
    columns = [];
    for (let x = 4; x < width; x += 14) {
      const near = Math.random() < .46;
      const step = near ? 16 : 13;
      const cells = Array.from({length: Math.ceil(height / step)}, glyph);
      const length = 12 + Math.random() * 22;
      columns.push({
        x, step, cells, length, head: Math.random() * (cells.length + length),
        speed: (near ? 4 : 2) + Math.random() * 4,
        light: (near ? .62 : .16) + Math.random() * .36
      });
    }
    paint(0);
  }
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    animate();
  }).observe(canvas);
  reduced.addEventListener('change', animate);
  document.addEventListener('visibilitychange', animate);
})();
