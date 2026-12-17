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
  // 玄奘译《般若波罗蜜多心经》。每列按经文顺序从上往下读。
  const sutra = '般若波罗蜜多心经' +
    '观自在菩萨行深般若波罗蜜多时照见五蕴皆空度一切苦厄' +
    '舍利子色不异空空不异色色即是空空即是色受想行识亦复如是' +
    '舍利子是诸法空相不生不灭不垢不净不增不减' +
    '是故空中无色无受想行识无眼耳鼻舌身意无色声香味触法无眼界乃至无意识界' +
    '无无明亦无无明尽乃至无老死亦无老死尽无苦集灭道无智亦无得' +
    '以无所得故菩提萨埵依般若波罗蜜多故心无挂碍无挂碍故无有恐怖远离颠倒梦想究竟涅槃' +
    '三世诸佛依般若波罗蜜多故得阿耨多罗三藐三菩提' +
    '故知般若波罗蜜多是大神咒是大明咒是无上咒是无等等咒能除一切苦真实不虚' +
    '故说般若波罗蜜多咒即说咒曰揭谛揭谛波罗揭谛波罗僧揭谛菩提萨婆诃';
  const palette = ['#e13954', '#ef711c', '#d9a000', '#039ad6', '#3766ef', '#6045df', '#aa3ed5', '#de388d'];
  const randomColor = () => palette[Math.floor(Math.random() * palette.length)];
  let columns = [], width, height, frame, last = 0;
  let visible = true;

  function paint(dt) {
    ctx.clearRect(0, 0, width, height);
    for (const col of columns) {
      const {x, step, rows, length, speed, light} = col;
      col.head += dt * speed;
      if (col.head >= rows + length) {
        col.head -= rows + length;
        col.start = (col.start + rows) % sutra.length;
        col.color = randomColor();
      }
      const row = Math.floor(col.head);
      ctx.fillStyle = col.color;
      ctx.shadowColor = col.color;
      ctx.font = (step - 4) + 'px "Songti SC", "Noto Serif CJK SC", SimSun, serif';
      // Draw just the active trail, even on tall screens.
      for (let i = Math.max(0, Math.floor(col.head - length)); i < Math.min(row + 2, rows); i++) {
        const distance = col.head - i;
        const tail = distance < 0 ? 0 : Math.max(0, 1 - distance / length) ** 2;
        const glow = Math.exp(-distance * distance * 1.8);
        const alpha = light * (.55 * tail + .52 * glow);
        if (alpha < .025) continue;
        const y = i * step + step - 2;
        ctx.globalAlpha = Math.min(1, alpha);
        if (glow > .2 && light > .5) ctx.shadowBlur = 9;
        ctx.fillText(sutra[(col.start + i) % sutra.length], x, y);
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
    columns = [];
    for (let x = 4; x + 16 <= width; x += 21) {
      const near = Math.random() < .46;
      const step = near ? 20 : 17;
      const rows = Math.ceil(height / step);
      const length = 20 + Math.random() * 36;
      columns.push({
        x, step, rows, length, start: Math.floor(Math.random() * sutra.length),
        head: Math.random() * (rows + length),
        color: randomColor(),
        speed: ((near ? 3 : 2) + Math.random() * 2) * .65,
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
