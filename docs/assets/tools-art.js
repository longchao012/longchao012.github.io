// Draw each plate once. The same pair of envelopes produces three distinct traces.
(() => {
  const svg = document.querySelector('.signal-study');
  if (!svg) return;
  const plate = svg.dataset.plot;
  const pi = Math.PI;
  const draw = (name, attrs) => {
    const element = document.createElementNS(svg.namespaceURI, name);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    svg.append(element);
  };
  const depth = { lab: 2.4, chat: 1.8, review: 3.2 }[plate];
  const wave = (x, offset) => {
    const envelope = Math.sin(x * pi) ** .84;
    const phase = depth * pi * (x - .48) + offset * 1.8;
    return 60 + envelope * (37 * Math.sin(phase) + 16 * Math.cos(3 * pi * x + offset * 2.7));
  };
  draw('path', { d: 'M0 60h460M230 4v112', stroke: 'currentColor', 'stroke-dasharray': '2 4', opacity: .33 });
  for (let stripe = 0; stripe <= 32; stripe++) {
    const offset = stripe / 16 - 1;
    const line = Array.from({length: 181}, (_, n) => {
      const t = n / 180;
      return (n ? 'L' : 'M') + (8 + 444 * t).toFixed(1) + ',' + wave(t, offset).toFixed(1);
    });
    const vermilion = stripe >= 23;
    draw('path', { d: line.join(''), stroke: vermilion ? 'var(--accent)' : 'currentColor',
                   'stroke-width': vermilion ? 1 : .8, opacity: vermilion ? .93 : .72 });
  }
  for (const t of [.17, .76]) {
    draw('circle', { cx: 8 + 444 * t, cy: wave(t, 1), r: 4, fill: 'var(--accent)' });
  }
  draw('path', { d: 'M2 8h12M8 2v12M446 112h12m-6 -6v12', stroke: 'currentColor' });
})();
