#!/usr/bin/env python3
'''Sekcja Hotele z najnowszego hotel-monitor/state-*.json (wszystkie hotele). Uzycie: python3 hotels.py plik.html [...]'''
import sys, os, re, json, html, glob, datetime
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'hotel-monitor')
NAMES = {'carynska':'Caryńska Resort','bachledka':'Grand Hotel Bachledka','poziom511':'Poziom 511','muczne':'CPL Muczne','pieniny_grand':'Pieniny Grand','rzepiskaview':'RzepiskaView','bachleda_kasprowy':'Bachleda Kasprowy','orlik':'Pensjonat Orlik','novotel_gdl':'Novotel Paris Gare de Lyon'}

def latest():
    files, dead = {}, set()
    for p in glob.glob(os.path.join(ROOT, 'state-*.json')):
        m = re.match('state-([0-9]{4}-[0-9]{2}-[0-9]{2})([a-z]*)[.]json$', os.path.basename(p))
        if not m: continue
        files[os.path.basename(p)] = (m.group(1), len(m.group(2)), m.group(2), p)
        try:
            s = json.load(open(p, encoding='utf-8')).get('supersedes')
        except ValueError:
            continue
        for x in (s if isinstance(s, list) else [s]):
            if x: dead.add(os.path.basename(str(x)))
    ok = [v for k, v in files.items() if k not in dead and k[:-5] not in dead]
    return json.load(open(max(ok)[3], encoding='utf-8'))

def span(d):
    a = datetime.date.fromisoformat(d); b = a + datetime.timedelta(days=2)
    left = str(a.day) if a.month == b.month else '%d.%02d' % (a.day, a.month)
    return '%s-%d.%02d' % (left, b.day, b.month)

def zl(x): return '{:,.0f} zł'.format(x).replace(',', ' ')

def card(key, h, seq, today):
    sure, maybe = [], []
    own = h.get('weekends_own_site_effective') or h.get('weekends_own_site') or {}
    for label, data in (('Booking', h.get('weekends_booking') or {}), ('strona własna', own)):
        for d, v in data.items():
            if d >= today and isinstance(v, (int, float)): sure.append((v, d, label))
    for d, v in (h.get('weekends_aggregators') or {}).items():
        if d >= today and isinstance(v, dict) and isinstance(v.get('price'), (int, float)):
            label = str(v.get('seller'))
            if v.get('board') == 'half_board': label += ', śniadanie i kolacja'
            (sure if v.get('status') == 'zweryfikowana' else maybe).append((v['price'], d, label))
    name = NAMES.get(key, key.replace('_', ' ').title())
    if not sure:
        return (9e9, '<div class="card"><span class="tag">brak</span><div class="t">%s</div><div class="d">Brak potwierdzonej ceny.</div></div>' % name)
    price, date, label = min(sure)
    dates = sorted({d for v, d, l in sure if v == price})
    rec = (h.get('hotel_record') or {})
    record = rec.get('set_on_run', 0) >= seq - 1 and rec.get('value') == price
    delta = str((h.get('delta_vs_previous_run') or {}).get(date, '0'))
    drop = delta.startswith('-') and float(delta.strip('-%').replace(',', '.')) >= 10
    low = min(maybe) if maybe else None
    cls, tag, tcls = '', 'cena', ''
    if low and low[0] < price * 0.97: cls, tag = ' alert', 'sprawdź'
    if drop: cls, tag, tcls = ' good', 'taniej', ' good'
    if record: cls, tag, tcls = ' hot', 'rekord', ' hot'
    more = '' if len(dates) == 1 else ' (ta sama cena w innych terminach: %d)' % (len(dates) - 1)
    info = '%s%s. ' % (html.escape(label), more)
    if key == 'novotel_gdl': info += 'Cena z kartą ALL. '
    if key == 'rzepiskaview': info += 'Cały dom, bez śniadania. '
    if drop: info += '<strong>Zmiana %s.</strong> ' % delta
    if low and low[0] < price * 0.97:
        info += '<strong>Niepotwierdzone taniej: %s</strong> (%s, %s).' % (zl(low[0]), html.escape(low[2]), span(low[1]))
    extra = []
    for d, dv in sorted((h.get("delta_vs_previous_run") or {}).items()):
        dv = str(dv)
        if d <= today or d == date or not dv.startswith("-") or float(dv.strip("-%").replace(",", ".")) < 10: continue
        on = [v for v, dd, l in sure if dd == d]
        if on: extra.append("%s za %s (%s)" % (span(d), zl(min(on)), dv))
    if extra:
        info += " <strong>Spadek: %s.</strong>" % ", ".join(extra)
        if not record: cls, tag, tcls = " good", "taniej", " good"
    return (price, '<div class="card%s"><span class="tag%s">%s</span><div class="t">%s, %s: %s</div><div class="d">%s</div></div>' % (cls, tcls, tag, name, span(date), zl(price), info.strip()))

def section():
    s = latest(); today = datetime.date.today().isoformat()
    cards = sorted(card(k, h, s.get('run_seq', 0), today) for k, h in s['hotels'].items())
    r = s['run_date']
    head = '<section>\n  <h2>Hotele <span class="n">pomiar z %s.%s, %d hoteli</span></h2>\n' % (r[8:10], r[5:7], len(cards))
    return head + ''.join('  ' + c + '\n' for p, c in cards) + '  <div class="note">Za 2 noce Pt-Nd, 2+1. Od najtańszego.</div>\n</section>'

new = section()
for path in sys.argv[1:]:
    src = open(path, encoding='utf-8').read()
    out, n = re.subn('<section[^>]*>(?:(?!</section>).)*?<h2>Hotele.*?</section>', lambda m: new, src, flags=re.S)
    if not n:
        out = src.replace('<footer>', new + '\n<footer>')
    open(path, 'w', encoding='utf-8').write(out)
    print(path, 'hotele:', new.count('<div class=' + chr(34) + 'card'))
