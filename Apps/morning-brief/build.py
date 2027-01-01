#!/usr/bin/env python3
"""Uklad gazetowy briefu: wstawia brief.css, dzieli sekcje na kolumny, rysuje mape z pinezkami.
Uzycie: python3 build.py plik.html [plik2.html ...]
Pinezka (dowolne miejsce w HTML): <!-- pin: lat,lon|Miejsce|co sie stalo|war albo news -->"""
import sys, re, json, math, html, os
D = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(D, 'map-base.json')))
CSS = open(os.path.join(D, 'brief.css'), encoding='utf-8').read()

def proj(lat, lon):
    rho = M['F'] / math.tan(math.pi/4 + math.radians(lat)/2) ** M['n']
    th = M['n'] * math.radians(lon - M['l0'])
    return M['w']/2 + M['K']*rho*math.sin(th), M['h']/2 + M['K']*(rho*math.cos(th) - M['rho0'])

def make_map(pins):
    land = ''
    for name, d in M['paths']:
        cls = ' ru' if name in ('Russia', 'Belarus') else ' hl' if name == 'Poland' else ''
        land += '<path class="land%s" d="%s"/>' % (cls, d)
    marks, legend, placed = '', '', []
    for i, (lat, lon, place, what, kind) in enumerate(pins, 1):
        x, y = proj(lat, lon)
        inside = 12 <= x <= M['w']-12 and 12 <= y <= M['h']-12
        if inside:
            for _ in range(20):
                if all(math.hypot(x-a, y-b) >= 23 for a, b in placed): break
                x += 17; y += 9
            placed.append((x, y))
            marks += ('<g class="pin %s"><circle cx="%.0f" cy="%.0f" r="12"/><text x="%.0f" y="%.0f">%d</text></g>'
                      % (kind, x, y, x, y+4.5, i))
        legend += '<div class="%s"><b>%d</b> <strong>%s</strong>: %s%s</div>' % (
            kind, i, html.escape(place), html.escape(what), '' if inside else ' (poza mapą)')
    return ('<figure class="map"><svg viewBox="0 0 %d %d" role="img" aria-label="Mapa zdarzeń">%s%s</svg>'
            '<figcaption>%s</figcaption></figure>') % (M['w'], M['h'], land, marks, legend)

def build(path):
    src = open(path, encoding='utf-8').read()
    src = re.sub(r'<section class="s-map">.*?</section>\s*', '', src, flags=re.S)
    head = src[:src.index('</head>')]
    head = re.sub(r'<style>.*?</style>\s*', '', head, flags=re.S)
    header = re.search(r'<header>.*?</header>', src, re.S).group(0)
    footer = re.search(r'<footer>.*?</footer>', src, re.S)
    footer = footer.group(0) if footer else ''
    keys = [('Na co', 'att'), ('Lista', 'todo'), ('Zrobione', 'done'), ('Kalendarz', 'cal'),
            ('Poczta', 'mail'), ('Nota', 'nato'), ('Hotele', 'hot'), ('Prasówka', 'news')]
    sec = {}
    for s in re.findall(r'<section[^>]*>.*?</section>', src, re.S):
        h = re.search(r'<h2>\s*([^<]*)', s).group(1).strip()
        k = next((k for p, k in keys if h.startswith(p)), None)
        if k is None: sys.exit('Nieznana sekcja: ' + h)
        extra = ' news' if k == 'news' else ''
        sec[k] = re.sub(r'^<section[^>]*>', '<section class="s-%s%s">' % (k, extra), s)
    pins = []
    for lat, lon, place, what, kind in re.findall(
            r'<!--\s*pin:\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\|([^|]*)\|([^|]*)\|\s*(war|news)\s*-->', src):
        pins.append((float(lat), float(lon), place.strip(), what.strip(), kind))
    comments = ''.join('<!-- pin: %s,%s|%s|%s|%s -->\n' % p for p in pins)
    src_clean = lambda s: re.sub(r'<!--\s*pin:.*?-->\s*', '', s, flags=re.S)
    sec = {k: src_clean(v) for k, v in sec.items()}
    if pins:
        m = ('<section class="s-map"><h2>Mapa <span class="n">czerwone: War Risk, niebieskie: prasówka</span></h2>'
             + make_map(pins) + '</section>')
    else:
        m = ''
    def row(*groups):
        h = ''
        for keys_, cls in groups:
            inner = ''.join(m if k == 'map' else sec.get(k, '') for k in keys_)
            if inner: h += '<div class="col%s">%s</div>' % (cls, inner)
        return '<div class="row">%s</div>\n' % h if h else ''
    body = row((['att', 'cal', 'done'], ''), (['todo'], ''), (['mail'], ' wide'))
    body += row((['nato'], ''), (['map'], ' wide'), (['hot'], ''))
    body += sec.get('news', '')
    out = '%s<style>%s</style>\n</head>\n<body>\n<div class="wrap">\n%s\n%s%s%s\n</div>\n</body>\n</html>\n' % (
        head, CSS, header, comments, body, footer)
    open(path, 'w', encoding='utf-8').write(out)
    print(path, len(out), 'B, pinezki:', len(pins), 'sekcje:', ','.join(sec))

for p in sys.argv[1:]:
    build(p)
