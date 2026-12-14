#!/usr/bin/env python3
"""Build a single-file thumb-lens map of France (96 metropolitan + 5 overseas departments)."""
import json, math, re, html

R = 6371.0
D2R = math.pi / 180

# ---------- Lambert conformal conic (metropolitan frame) ----------
P0, P1, P2, L0 = 46.5, 44.0, 49.0, 2.5
n = math.log(math.cos(P1 * D2R) / math.cos(P2 * D2R)) / math.log(
    math.tan(math.pi / 4 + P2 * D2R / 2) / math.tan(math.pi / 4 + P1 * D2R / 2))
F = math.cos(P1 * D2R) * math.tan(math.pi / 4 + P1 * D2R / 2) ** n / n
rho0 = F / math.tan(math.pi / 4 + P0 * D2R / 2) ** n

def project(lon, lat):
    rho = F / math.tan(math.pi / 4 + lat * D2R / 2) ** n
    th = n * (lon - L0) * D2R
    return R * rho * math.sin(th), R * (rho0 - rho * math.cos(th))

def ring_area(coords):
    a = 0.0
    for i in range(len(coords) - 1):
        lon1, lat1 = coords[i][0] * D2R, coords[i][1] * D2R
        lon2, lat2 = coords[i + 1][0] * D2R, coords[i + 1][1] * D2R
        a += (lon2 - lon1) * (2 + math.sin(lat1) + math.sin(lat2))
    return a * R * R / 2

def rings_of(geom):
    return [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']

# ---------- sourced data ----------
geo = json.load(open('dep.geojson'))
dom = json.load(open('dom.geojson'))
deps_api = {d['code']: d for d in json.load(open('deps.json'))}
regions = {d['code']: d['region']['nom'] for d in deps_api.values()}
communes = json.load(open('communes.json'))

pop, commune_name, surf = {}, {}, {}
for c in communes:
    pop[c['codeDepartement']] = pop.get(c['codeDepartement'], 0) + c.get('population', 0)
    surf[c['codeDepartement']] = surf.get(c['codeDepartement'], 0) + (c.get('surface') or 0)
    commune_name[c['code']] = c['nom']

def make_item(f):
    code = f['properties']['code']
    nom = deps_api.get(code, {}).get('nom') or f['properties']['nom']
    polys = rings_of(f['geometry'])
    parts, area, best_ring, best_a = [], 0.0, None, -1
    minx = miny = 1e9
    maxx = maxy = -1e9
    for poly in polys:
        poly_area = abs(sum(ring_area(r) for r in poly))
        area += poly_area
        ra = abs(ring_area(poly[0]))
        if ra > best_a:
            best_a, best_ring = ra, poly[0]
        for ring in poly:
            pts = [(x, -y) for x, y in (project(lon, lat) for lon, lat in ring)]
            parts.append(pts)
            for x, y in pts:
                minx = min(minx, x); maxx = max(maxx, x)
                miny = min(miny, y); maxy = max(maxy, y)
    d = ''.join('M' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts) + 'Z'
                for pts in parts if len(pts) >= 3)

    cx = cy = apr = 0.0
    if best_ring:
        pr = [(x, -y) for x, y in (project(lon, lat) for lon, lat in best_ring)]
        for i in range(len(pr) - 1):
            x1, y1 = pr[i]; x2, y2 = pr[i + 1]
            cross = x1 * y2 - x2 * y1
            apr += cross
            cx += (x1 + x2) * cross
            cy += (y1 + y2) * cross
        if apr:
            cx /= 3 * apr; cy /= 3 * apr
    if not apr:
        cx, cy = (minx + maxx) / 2, (miny + maxy) / 2

    api = deps_api.get(code, {})
    return dict(code=code, nom=nom, region=regions.get(code, ''),
                pref=commune_name.get(api.get('chefLieu', ''), ''),
                pop=pop.get(code, 0), area=round(surf.get(code, 0) / 100) or round(area),
                den=round(pop.get(code, 0) / (surf.get(code, 0) / 100)) if surf.get(code, 0) else 0,
                d=d, x=minx, y=miny, w=maxx - minx, h=maxy - miny,
                cx=cx, cy=cy, dom=(code.startswith('97')))

items = [make_item(f) for f in geo['features']]
items.sort(key=lambda z: z['code'])
dom_items = [make_item(f) for f in dom['features'] if f['properties']['code'].startswith('97')]
dom_items.sort(key=lambda z: z['code'])
items += dom_items

ox = min(it['x'] for it in items if not it['dom'])
oy = min(it['y'] for it in items if not it['dom'])
W = max(it['x'] + it['w'] for it in items if not it['dom']) - ox
H = max(it['y'] + it['h'] for it in items if not it['dom']) - oy
print(f'metro box {W:.0f} x {H:.0f}  aspect {W/H:.3f}')
print('area total', sum(i['area'] for i in items), 'pop total', sum(i['pop'] for i in items))

for it in items:
    it['d'] = re.sub(r'(-?\d+\.\d),(-?\d+\.\d)',
                     lambda m: f'{float(m.group(1)) - ox:.1f},{float(m.group(2)) - oy:.1f}',
                     it['d'])
    it['x'] -= ox; it['cx'] -= ox
    it['y'] -= oy; it['cy'] -= oy

PAD = 6
VB = f'-{PAD} -{PAD} {W + 2 * PAD:.1f} {H + 2 * PAD:.1f}'

paths_html, labels_html, insets_html = [], [], []
for i, it in enumerate(items):
    if it['dom']:
        vbx = f'{it["x"] - 2:.1f} {it["y"] - 2:.1f} {it["w"] + 4:.1f} {it["h"] + 4:.1f}'
        insets_html.append(
            f'<button class="ins" data-i="{i}" aria-label="{html.escape(it["nom"])}">'
            f'<svg viewBox="{vbx}" preserveAspectRatio="xMidYMid meet">'
            f'<path class="dept" data-i="{i}" d="{it["d"]}" fill-rule="evenodd" aria-hidden="true"/></svg>'
            f'<span>{it["nom"]}</span></button>')
        continue
    paths_html.append(
        f'<path class="dept" data-i="{i}" d="{it["d"]}" fill-rule="evenodd" '
        f'aria-label="{html.escape(it["nom"])}"></path>')
    if it['w'] > W * 0.055 and it['h'] > H * 0.045:
        labels_html.append(
            f'<text class="lbl" data-i="{i}" x="{it["cx"]:.1f}" y="{it["cy"]:.1f}">{it["code"]}</text>')

data_js = json.dumps([{
    'n': it['nom'], 'c': it['code'], 'r': it['region'], 'p': it['pref'],
    'pop': it['pop'], 'a': it['area'], 'd': it['den'],
    'vb': f'{it["x"] - 3:.1f} {it["y"] - 3:.1f} {it["w"] + 6:.1f} {it["h"] + 6:.1f}',
} for it in items], ensure_ascii=False, separators=(',', ':'))

import datetime
tpl = open('template.html').read()
out = (tpl
       .replace('__VB__', VB)
       .replace('__PATHS__', '\n'.join(paths_html))
       .replace('__LABELS__', '\n'.join(labels_html))
       .replace('__INSETS__', '\n'.join(insets_html))
       .replace('__DATA__', data_js)
       .replace('__BUILD__', datetime.datetime.now().strftime('%d %H:%M:%S')))
open('index.html', 'w').write(out)
print('wrote index.html', len(out) // 1024, 'KB')
