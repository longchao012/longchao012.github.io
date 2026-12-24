"""Small vector plates for the project index. All units are in viewBox coordinates."""
from math import cos, pi, sin


def sheets():
    guides = '<path d="M-80 -36v79M80 -36v79M0 -83V84" stroke-dasharray="2 3"/>'
    layers = []
    for y in (36, 0, -36):
        pigment = 'var(--sun)' if not y else 'var(--paper)'
        hatch = ''.join(f'M{x} {40 - abs(x) / 2}v6' for x in range(-78, 79, 3))
        mesh = ''.join(f'M{x} {abs(x)/2-40}l80 40M{x} {40-abs(x)/2}l80 -40' for x in range(-70, 0, 10))
        layers.append(f'''<g transform="translate(0 {y})" fill="{pigment}">
        <path d="M-80 0v6l80 40 80-40v-6"/><path d="{hatch}" stroke-width=".8"/>
        <path d="M-80 0l80-40 80 40-80 40Z"/><path d="{mesh}" fill="none" stroke-width=".58" opacity=".72"/></g>''')
    return guides + ''.join(layers)


def modules():
    tiles = []
    for x, y, edge in [(0,-43,28), (-57,-13,26), (57,-13,26), (-53,35,23), (53,35,23), (0,0,37)]:
        s = edge
        pigment = 'var(--sun)' if x == y else 'var(--paper)'
        hatch = ''.join(f'M{i} {i*.52}v{s*1.08}' for i in range(-s+2, 0, 2))
        tiles.append(f'''<g transform="translate({x} {y})" fill="{pigment}">
        <path d="M{-s} {-s*.52}l{s} {-s*.52} {s} {s*.52}v{s*1.08}l{-s} {s*.52} {-s} {-s*.52}Z"/>
        <path d="M{-s} {-s*.52}L0 0 {s} {-s*.52}M0 0v{s*1.08}{hatch}" fill="none"/></g>''')
    return '<path d="M0 77l-105-55L0-33 105 22ZM-97-51L97 51M-97 51L97-51M0 77V0" stroke-dasharray="3 3"/>' + ''.join(tiles)


def coil():
    loops = []
    for i in range(43):
        t = i / 42
        x, y = 77*(2*t-1), 20*sin(2*pi*t)
        angle = 144*t - 72
        ink = 'var(--sun)' if 16 <= i <= 26 else 'currentColor'
        loops.append(f'<ellipse cx="0" cy="0" rx="23" ry="63" transform="translate({x:.2f} {y:.2f}) rotate({angle:.2f})" stroke="{ink}"/>')
    return ''.join(loops)


def plate(slug):
    shapes = {'rag-project-retrospective': sheets, 'agent-platform': modules, 'rpa-finance': coil}
    return f'''<svg class="drawing" aria-hidden="true" viewBox="-165 -100 330 200" stroke="currentColor" fill="none" stroke-width="1.25" stroke-linejoin="round">{shapes[slug]()}</svg>'''
