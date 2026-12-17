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
  const alphabet = '01<>/{}+=*アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホ';
  const glyph = () => alphabet[Math.floor(Math.random() * alphabet.length)];
  let columns = [];
  let width, height, timer;
  let visible = true;

  function paint() {
    ctx.clearRect(0, 0, width, height);
    ctx.font = '13px monospace';
    for (const column of columns) {
      const {x, cells, speed, brightness} = column;
      for (let i = 0; i < cells.length; i++) {
        const y = column.y - i * 17;
        if (y < 0 || y > height + 17) continue;
        ctx.globalAlpha = brightness * (1 - i / cells.length) ** 1.6;
        ctx.fillStyle = i === 0 ? '#eafff6' : i < 4 ? '#59ffa0' : '#0de581';
        ctx.fillText(cells[i], x, y);
      }
      column.y += speed;
      if (column.y - cells.length * 17 > height) column.y = -Math.random() * 70;
      if (Math.random() < .18) cells[Math.floor(Math.random() * cells.length)] = glyph();
    }
  }
  function animate() {
    clearInterval(timer);
    if (visible && !document.hidden && !reduced.matches) timer = setInterval(paint, 50);
  }
  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    const scale = Math.min(devicePixelRatio, 2);
    canvas.width = width * scale;
    canvas.height = height * scale;
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    columns = Array.from({length: Math.ceil(width / 16)}, (_, index) => ({
      x: index * 16, y: Math.random() * (height + 200),
      speed: 1.1 + Math.random() * 3, brightness: .36 + Math.random() * .64,
      cells: Array.from({length: 9 + Math.floor(Math.random() * 15)}, glyph)
    }));
    paint();
  }
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    animate();
  }).observe(canvas);
  reduced.addEventListener('change', animate);
  document.addEventListener('visibilitychange', animate);
})();
