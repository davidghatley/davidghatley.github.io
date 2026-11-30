"""The home page's instrument panel: seven projects as small working instruments, rendered at build time.

build.py calls render() and writes the result between the <!-- build:work --> markers in index.html. Every tile is
one link to its case page and is drawn in its finished state (the payoff), so the panel is complete with no JS,
under reduced motion and for crawlers. site.js only adds motion: the clip plays, the run log scans, the token bar
packs, the cover plate draws itself, the specimen cycles faces and the schedule rows find their place on the page.

Data, all read here and nowhere else:
  content/panel.json             the tiles: order, result lines, the lmr packing example, the vaasf schedule rows
  content/models.json            the model-work section under the tiles, directly above the ledger (render_models)
  content/ledger.json            the measurements ledger under the tiles (ledger()): groups, rows, numbers, answers, sources
  content/recipes.json           the 3060-recipes rows, for the lead tile's bar chart
  content/evidence.json          the evidence strip under the index (render_evidence)
  lab/lab.json                   counted for the Lab line
  content/runlog.json            aggregates of the anime pipeline run log (runlog_json(); the log itself is never copied)
  public/media/tasty_tunez/songs.json   pitch and loudness per song, for the cover plates
  fonts/files/families.json      the font library, for the specimen
  previews/<slug>/meta.json      accent, accent_dark, font_display, font_weight
"""
import html
import json
import collections
import datetime

VRAM_TOTAL = 12288   # MiB on the RTX 3060 12 GB (BRIEF.md: peak 11,868 of 12,288 MiB)
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
ARROW = ['...X...', '....X..', '.....X.', 'XXXXXXX', '.....X.', '....X..', '...X...']


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def n(v):
    return '{:,}'.format(v)


# ---------- the run log: aggregates only ----------
def runlog_json(log, out):
    """Aggregate ~/anime-pipeline/logs/runs.jsonl (read-only) into per-day counts and totals. When the log is not
    on this machine, keep the last aggregates as they are."""
    if not log.exists():
        return out.read_text() if out.exists() else '{}\n'
    rs = [json.loads(l) for l in log.read_text().splitlines() if l.strip()]
    days, peak = collections.Counter(), collections.defaultdict(int)
    for r in rs:
        d = r['time'][:10]; days[d] += 1; peak[d] = max(peak[d], r.get('peak_vram_mib') or 0)
    d0 = datetime.date.fromisoformat(min(days)); d1 = datetime.date.fromisoformat(max(days))
    span = [(d0 + datetime.timedelta(k)).isoformat() for k in range((d1 - d0).days + 1)]
    oom = sum(1 for r in rs if any('out of memory' in str(e).lower() for e in (r.get('errors') or [])))
    o = {
        'source': 'anime-pipeline/logs/runs.jsonl, aggregated by build.py (panel.py runlog_json)',
        'runs': len(rs),
        'succeeded': sum(1 for r in rs if r.get('status') == 'success'),
        'cuda_oom': oom,
        'gpu_hours': round(sum(r.get('seconds') or 0 for r in rs) / 3600, 1),
        'peak_vram_mib': max(r.get('peak_vram_mib') or 0 for r in rs),
        'vram_total_mib': VRAM_TOTAL,
        'first': span[0], 'last': span[-1],
        'days': [{'d': d, 'runs': days.get(d, 0), 'peak_mib': peak.get(d, 0)} for d in span],
    }
    return json.dumps(o, indent=1) + '\n'


# ---------- small drawing helpers ----------
def glyph(rows, cls='glyph'):
    out, i = [], 0
    for y, r in enumerate(rows or []):
        for x, c in enumerate(r[:5]):
            if c == 'X':
                out.append('<rect x="%d" y="%d" width="1" height="1" style="--i:%d"/>' % (x, y, i)); i += 1
    return ('<svg class="%s" viewBox="0 0 5 5" shape-rendering="crispEdges" fill="currentColor" aria-hidden="true">%s</svg>'
            % (cls, ''.join(out)))


def parrow():
    rs = ''.join('<rect x="%d" y="%d" width="1" height="1"/>' % (x, y) for y, r in enumerate(ARROW) for x, c in enumerate(r) if c == 'X')
    return '<svg class="parrow" viewBox="0 0 7 7" shape-rendering="crispEdges" fill="currentColor" aria-hidden="true">%s</svg>' % rs


def name_html(t, faces=None):
    """The tile name: real text for assistive tech, one aria-hidden span per character for the stepped swap."""
    chs = []
    for k, c in enumerate(t):
        st = ' style="--f:&quot;%s&quot;"' % esc(faces[k % len(faces)]) if faces and c != ' ' else ''
        chs.append('<span class="ch"%s>%s</span>' % (st, esc(c)))
    return '<span class="tt" aria-hidden="true">%s</span>' % ''.join(chs)


def style_vars(m):
    v = []
    if m.get('accent'): v.append('--acc-l:%s' % m['accent'])
    if m.get('accent_dark'): v.append('--acc-d:%s' % m['accent_dark'])
    if m.get('font_display'): v.append('--font-title:%s' % m['font_display'])
    if m.get('font_weight'): v.append('--to-w:%s' % m['font_weight'])
    return esc(';'.join(v))


# ---------- tasty_tunez: the cover plate, from the song's own pitch and loudness (port of the preview's prep) ----------
def plate(s, cols=26):
    dig = lambda t: [(int(c) + 0.5) / 10 for c in t]
    def bin_(row):
        out = []
        for i in range(cols):
            a = (i * len(row)) // cols; b = max(a + 1, ((i + 1) * len(row)) // cols)
            out.append(max(row[a:b]))
        return out
    chroma = [bin_(dig(r)) for r in s['chroma']]; energy = bin_(dig(s['energy'])); pe = max(energy)
    top = [[p for _, p in sorted([(chroma[p][c], p) for p in range(12)], key=lambda x: -x[0])[:3]] for c in range(cols)]
    peak, pv = (0, 0), -1
    for c in range(cols):
        if energy[c] / pe <= 0.15: continue
        for p in top[c]:
            v = chroma[p][c] * energy[c] / pe
            if v > pv: pv, peak = v, (c, p)
    C, D = 8, 6   # cell and dot, in viewBox units
    W, gy, ly = cols * C, 0, 12 * C + 6
    H = ly + 6 * 4
    box = lambda x, y, w, h: 'M%d %dh%dv%dh-%dz' % (x, y, w, h, w)
    dots, cols_g = [], []
    for c in range(cols):
        live = energy[c] / pe > 0.15
        on, pk = [], ''
        for j in range(12):
            p = 11 - j; x, y = c * C, gy + j * C
            if live and p in top[c]:
                if (c, p) == peak: pk = '<path class="pk" d="%s"/>' % box(x, y, D, D)
                else: on.append(box(x, y, D, D))
            else:
                dots.append(box(x + 2, y + 2, 2, 2))
        k = max(1, round(energy[c] / pe * 6))
        ld = ''.join(box(c * C, ly + (5 - q) * 4, D, 3) for q in range(k))
        cols_g.append('<g style="--i:%d"><path d="%s"/>%s<path class="ld" d="%s"/></g>' % (c, ''.join(on), pk, ld))
    mm = lambda v: '%d:%02d' % (v // 60, v % 60)
    pk_t = mm(int((peak[0] + 0.5) / cols * s['duration']))
    svg = ('<svg class="tz-plate" viewBox="0 -2 %d %d" shape-rendering="crispEdges" aria-hidden="true">'
           '<path class="off" d="%s"/><g class="on">%s</g></svg>' % (W, H + 2, ''.join(dots), ''.join(cols_g)))
    return svg, NOTES[peak[1]], pk_t


# ---------- tiles ----------
def head(p, t, k, faces=None):
    return ('<div class="t-head">%s<h2 class="t-name"><a class="t-link" href="case/%s/" aria-describedby="res-%s"><span class="sr-only">%s</span>%s</a></h2><span class="t-n">%02d</span></div>'
            % (glyph(p.get('glyph')), esc(t['slug']), esc(t['slug']), esc(t.get('label') or t['name']), name_html(t['name'], faces), k))


def res(t):
    return '<p class="t-res" id="res-%s"%s>%s</p>' % (esc(t['slug']), ' data-draft="true"' if t.get('draft') else '', esc(t['result']))


ARROWS = '<svg viewBox="0 0 11 5" shape-rendering="crispEdges" fill="currentColor"><rect x="0" y="2" width="1" height="1"/><rect x="1" y="1" width="1" height="1"/><rect x="1" y="2" width="1" height="1"/><rect x="1" y="3" width="1" height="1"/><rect x="2" y="0" width="1" height="1"/><rect x="2" y="1" width="1" height="1"/><rect x="2" y="2" width="1" height="1"/><rect x="2" y="3" width="1" height="1"/><rect x="2" y="4" width="1" height="1"/><rect x="8" y="0" width="1" height="1"/><rect x="8" y="1" width="1" height="1"/><rect x="8" y="2" width="1" height="1"/><rect x="8" y="3" width="1" height="1"/><rect x="8" y="4" width="1" height="1"/><rect x="9" y="1" width="1" height="1"/><rect x="9" y="2" width="1" height="1"/><rect x="9" y="3" width="1" height="1"/><rect x="10" y="2" width="1" height="1"/></svg>'   # pixel double arrow on the wipe handle


SIZES = '(max-width: 639px) calc(100vw - 32px), (max-width: 1023px) calc(100vw - 56px), 548px'


def srcset(jpg):
    b = jpg.rsplit('.', 1)[0]
    return esc('%s-720.webp 720w, %s-1152.webp 1152w' % (b, b))


def compare(c):
    """Previz over final with a wipe the visitor drags. Without JS the two stills split at --x; site.js swaps in the
    looping clip (one stacked file, drawn to a canvas) once the tile is on screen."""
    return (
        '<figure class="an-vid"><div class="an-frame cmp" data-src="%s" style="--x:%d%%">'
        '<img class="cmp-a" src="%s" srcset="%s" sizes="%s" width="1152" height="658" alt="%s" loading="lazy" decoding="async">'
        '<div class="cmp-b"><img src="%s" srcset="%s" sizes="%s" width="1152" height="658" alt="%s" decoding="async" fetchpriority="low"></div>'
        '<video class="cmp-v" muted loop playsinline preload="none" hidden aria-hidden="true"></video><canvas class="cmp-c" width="1152" height="658" hidden aria-hidden="true"></canvas>'
        '<span class="cmp-h" aria-hidden="true"><i>' + ARROWS + '</i></span>'
        '<span class="cmp-l cmp-l--b" aria-hidden="true">previz</span><span class="cmp-l cmp-l--a" aria-hidden="true">final</span>'
        '<input class="cmp-r" type="range" min="0" max="100" value="%d" step="1" aria-label="Wipe between the previz and the finished shot" aria-valuetext="%d%% previz, %d%% final">'
        '</div>'
    ) % (esc(c['video']), c['x'], esc(c['final']), srcset(c['final']), SIZES, esc(c['alt_final']), esc(c['previz']), srcset(c['previz']), SIZES, esc(c['alt_previz']), c['x'], c['x'], 100 - c['x'])


def anime_body(t, R):
    a, _, b = t['caption'].partition('. ')   # phones show the first sentence only (the tile height guide)
    cap = esc(a + '.') + ('<span class="cap-x"> %s</span>' % esc(b) if b else '')
    days, mx = R['days'], max(d['runs'] for d in R['days'])
    cells, i = [], 0
    for k, d in enumerate(days):
        h = 0 if not d['runs'] else max(1, -(-d['runs'] * 10 // mx))   # ceil to 10 cells
        x = k * 10
        if not h:
            cells.append('<rect class="z" x="%d" y="39" width="8" height="1"/>' % x)
        for q in range(h):
            cells.append('<rect x="%d" y="%d" width="8" height="3" style="--i:%d"/>' % (x, 36 - q * 4, k + q)); i += 1
    spark = ('<svg class="ro-spark" viewBox="0 0 %d 40" preserveAspectRatio="none" shape-rendering="crispEdges" aria-hidden="true">'
             '<rect class="scan" x="%d" y="0" width="8" height="40"/>%s</svg>' % (len(days) * 10 - 2, 10 * max(range(len(days)), key=lambda k: days[k]['runs']), ''.join(cells)))
    total, peak = R['vram_total_mib'], R['peak_vram_mib']
    NC = 48; fill = int(peak / total * NC)
    vr = ''.join('<rect%s x="%d" y="0" width="3" height="8" style="--i:%d"/>' % ('' if q < fill else ' class="e"', q * 4, q) for q in range(NC))
    vram = ('<svg class="ro-vram" viewBox="0 -2 %d 12" preserveAspectRatio="none" shape-rendering="crispEdges" aria-hidden="true">%s'
            '<rect class="ceil" x="%d" y="-2" width="1" height="12"/></svg>' % (NC * 4, vr, NC * 4 - 1))
    d0 = datetime.date.fromisoformat(R['first']); d1 = datetime.date.fromisoformat(R['last'])
    top = max(days, key=lambda d: d['runs'])
    dd = esc(json.dumps([[datetime.date.fromisoformat(d['d']).strftime('%b %-d').upper(), d['runs'], d['peak_mib']] for d in days]))
    return (
        '<div class="t-body an">'
        '%s<figcaption class="t-cap">%s</figcaption></figure>'
        '<div class="an-ro" data-days="%s">'
        '<p class="ro-k"><span>run log</span><span>%s–%s, %s</span></p>'
        '<p class="ro-big"><b data-count="%d">%s</b><span>runs on one 12 GB GPU</span></p>'
        '%s'
        '<p class="ro-axis"><span>%s</span><span class="ro-scanl">%s · %s runs · peak %s MiB</span><span>%s</span></p>'
        '<dl class="ro-cells"><div><dt>succeeded</dt><dd data-count="%d">%s</dd></div><div><dt>CUDA OOM</dt><dd>%d</dd></div><div><dt>GPU hours</dt><dd>%s</dd></div></dl>'
        '<p class="ro-k ro-vk"><span>peak VRAM</span><span><b>%s</b> / %s MiB</span></p>%s'
        '</div></div>'
    ) % (compare(t['compare']), cap, dd,
         d0.strftime('%b %-d'), d1.strftime('%-d'), d1.year, R['runs'], n(R['runs']), spark,
         d0.strftime('%b %-d').upper(), datetime.date.fromisoformat(top['d']).strftime('%b %-d').upper(), n(top['runs']), n(top['peak_mib']), d1.strftime('%b %-d').upper(),
         R['succeeded'], n(R['succeeded']), R['cuda_oom'], R['gpu_hours'],
         n(peak), n(total), vram)


def lmr_body(t):
    B, used, segs = t['budget'], 0, []
    for k, tok in enumerate(t['packed']):
        segs.append('<i class="seg" style="left:%.1f%%;width:%.1f%%;--i:%d"><span>%s</span></i>' % (used / B * 100, tok / B * 100, k, tok if tok > 150 else ''))
        used += tok
    return (
        '<div class="t-body lm">'
        '<p class="lm-q">“%s”</p>'
        '<div class="lm-pack"><span class="lm-nofit">next ~280 tok: no fit</span><div class="lm-bar">%s</div>'
        '<p class="lm-scale"><span>0</span><span>%s used, %d left</span><span>%s tokens</span></p></div>'
        '<div class="lm-stats"><p><b>70 / 73</b><span>needed paragraphs search found</span></p><p><b>54 / 73</b><span>reach the model</span></p><p data-draft="true"><b>65 / 73</b><span>reach it after reranking</span></p></div>'
        '</div>'
    ) % (esc(t['question']), ''.join(segs), n(used), B - used, n(B))


def tasty_body(songs):
    plates = []
    mm = lambda v: '%d:%02d' % (v // 60, v % 60)
    for k, s in enumerate(songs):
        svg, pn, pt = plate(s)
        ro = [('tempo', '%d BPM' % round(s['bpm'])), ('key', s['key'].upper()), ('model', s['model']), ('peak', '%s · %s' % (pn, pt)), ('length', mm(int(s['duration'])))]
        plates.append(
            '<div class="tz-song"%s data-i="%d"><p class="tz-top"><b class="tz-title">%s</b><span class="ro-k"><span>song <b>%d</b> / %d</span></span></p>%s<div class="tz-side">'
            '<dl class="tz-ro">%s</dl></div></div>'
            % ('' if k == 0 else ' hidden', k, esc(s['title']), k + 1, len(songs), svg,
               ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (esc(a), esc(b)) for a, b in ro)))
    return '<div class="t-body tz"><div class="tz-stack">%s</div></div>' % ''.join(plates)


def ty_row(k, f, on=False):
    px = ' is-px' if f.get('grid') or 'Pixel' in (f.get('cats') or []) else ''
    return ('<li class="ty-row%s%s"><span class="ty-i">%02d</span><span class="ty-m">%s<br><i>%s · %s</i></span>'
            '<span class="ty-s" style="font-family:&quot;%s&quot;, var(--font-mono)">%s</span></li>'
            % (' on' if on else '', px, k + 1, esc(f['name']), esc((f.get('cats') or [''])[0]), f.get('glyphs') or '', esc(f['name']), esc(f.get('sample') or f['name'])))


def type_body(t, fams, sauce, fonts_p, lib=None):
    W = 4   # rows in the window
    strip = ''.join('<i%s></i>' % (' class="on"' if k == 0 else (' class="w"' if k < W else '')) for k in range(len(fams)))
    lint = next((s['value'] for s in sauce.get('spec', []) if s['label'] == 'lint rules'), '')
    glyphs = next((s['value'] for s in fonts_p.get('spec', []) if s['label'] == 'glyphs drawn'), '')   # content/tools.json, not a sum of the specimen counts
    data = [[x['name'], (x.get('cats') or [''])[0], x.get('glyphs') or '', x.get('sample') or x['name'], bool(x.get('grid') or 'Pixel' in (x.get('cats') or []))] for x in fams]
    return (
        '<div class="t-body ty" data-fams="%s">'
        '<p class="ro-k"><span>specimen · each face sets its own line</span><span class="ty-n"><b>01</b> / %d</span></p>'
        '<ol class="ty-rows">%s</ol>'
        '<p class="ty-strip" aria-hidden="true" style="grid-template-columns:repeat(%d,minmax(0,1fr))">%s</p>'
        '<p class="ro-k ty-sum"><span>%d families · %s glyphs drawn · OFL</span><span>secret sauce · %s lint rules</span></p>'
        '</div>'
    ) % (esc(json.dumps(data)), len(fams), ''.join(ty_row(k, fams[k], k == 0) for k in range(W)), len(fams), strip, lib or len(fams), glyphs, lint)


def vaasf_body(t):
    rows = ''.join('<li style="--i:%d"><span>%s %s</span>%s</li>' % (k, esc(r['d']), esc(r['t']), esc(r['e'])) for k, r in enumerate(t['rows']))
    boxes = ''.join('<i style="left:%s%%;top:%s%%;width:%s%%;height:%s%%;--i:%d"></i>' % (r['box'][0], r['box'][1], r['box'][2], r['box'][3], k) for k, r in enumerate(t['rows']))
    return (
        '<div class="t-body va">'
        '<img class="va-cover" src="public/media/vaasf/hero-340.webp" width="850" height="1100" loading="lazy" decoding="async" alt="Cover of the 2026 VAASF program, Canciones Españolas.">'
        '<div class="va-flow"><p class="ro-k"><span>16 pages from data</span><span>schedule → page 2</span></p>'
        '<div class="va-map"><ol class="va-rows">%s</ol>%s'
        '<div class="va-page"><img src="public/media/vaasf/schedule-340.webp" width="680" height="880" loading="lazy" decoding="async" alt="Program page 2: the schedule of events for all three festival days.">%s</div></div></div>'
        '</div>'
    ) % (rows, parrow(), boxes)


def rc_line(r):
    """The readout line for one recipe, the same text site.js writes while it scans."""
    t = '%s %s · %s' % (r['name'], r['params'], ('%g GB' % r['gb']) if r.get('gb') else r['quant'])
    t += ' · %g tok/s' % r['decode']
    if r.get('stock'): t += ' · stock %g' % r['stock']
    return t


def recipes_body(t, D):
    rows, mx = D['rows'], D['max']
    lis = []
    for k, r in enumerate(rows):
        st = r.get('stock')
        bar = ('<i class="rc-s" style="width:%.2f%%"></i>' % (st / mx * 100) if st else '') + \
              '<i class="rc-t" style="left:%.2f%%;width:%.2f%%;--i:%d"></i>' % ((st or 0) / mx * 100, (r['decode'] - (st or 0)) / mx * 100, k)
        lis.append('<li%s><span class="rc-m">%s <i>%s</i></span><span class="rc-b">%s</span><b>%g</b>%s</li>'
                   % (' class="on"' if r['id'] == t['focus'] else '', esc(r['name']), esc(r['params']), bar, r['decode'], '<span class="sr-only">, stock %g</span>' % st if st else ''))
    said = '; '.join('%s %s: %g tokens a second%s' % (r['name'], r['params'], r['decode'], (', stock %g' % r['stock']) if r.get('stock') else '') for r in rows)
    mp, c = D['map'], D['counts']
    parts = ''.join('<i class="rc-p%d" style="flex:%d"></i>' % (min(k, 2), p[1]) for k, p in enumerate(mp['parts']))
    leg = ''.join('<span><i class="rc-p%d"></i>%s %s</span>' % (min(k, 2), esc(p[0]), esc(p[2])) for k, p in enumerate(mp['parts']))
    data = [[rc_line(r)] for r in rows]
    foc = next(r for r in rows if r['id'] == t['focus'])
    return (
        '<div class="t-body rc">'
        '<div class="rc-chart"><p class="ro-k"><span>decode, tokens a second</span><span class="rc-leg"><i class="rc-ks"></i>stock <i class="rc-kt"></i>my recipe</span></p>'
        '<ol class="rc-rows" aria-label="%s">%s</ol>'
        '<p class="rc-axis" aria-hidden="true"><span>0</span><span>%d</span><span>%d tok/s</span></p></div>'
        '<div class="rc-ro" data-rows="%s">'
        '<p class="ro-k"><span>recipes</span><span>one RTX 3060, %d GB</span></p>'
        '<p class="ro-big"><b data-count="%d">%d</b><span>measured recipes</span></p>'
        '<p class="rc-scan">%s</p>'
        '<dl class="ro-cells"><div><dt>findings</dt><dd>%d</dd></div><div><dt>merged upstream</dt><dd>%d</dd></div><div><dt>agent skills</dt><dd>%d</dd></div></dl>'
        '<p class="ro-k ro-vk"><span>%s</span></p>'
        '<div class="rc-map" aria-hidden="true">%s</div><p class="rc-mapl">%s</p>'
        '</div></div>'
    ) % (esc('Decode speed of %d recipes, tokens a second' % len(rows)), ''.join(lis), mx // 2, mx, esc(json.dumps(data)), D['vram_gb'], len(rows), len(rows),
         esc(rc_line(foc)), c['findings'], c['merged'], c['skills'], esc(mp['label']), parts, leg)


def selfheal_body(t):
    f = t['field']; COLS = 23; C = 16
    total, batch, single = f['total'], f['batch'], f['single']
    cells = []
    for k in range(total):
        cls = 'b' if k < batch else ('s' if k < batch + single else 'f')
        cells.append('<rect class="%s" x="%d" y="%d" width="12" height="12" style="--i:%d"/>' % (cls, (k % COLS) * C, (k // COLS) * C, k // 6))
    rows = -(-total // COLS)
    svg = ('<svg class="sh-field" viewBox="0 0 %d %d" shape-rendering="crispEdges" role="img" aria-label="%s">%s</svg>'
           % (COLS * C - 4, rows * C - 4, esc('%d repeated values: %d became tokens in batches, %d one at a time, %d faded.' % (total, batch, single, total - batch - single)), ''.join(cells)))
    vs = ''.join('<li class="%s"><span>%s</span><b>%s</b></li>' % ('open' if v[1] == 'open' else '', esc(v[0]), esc(v[1])) for v in t['verdicts'])
    st = ''.join('<p><b>%s</b><span>%s</span></p>' % (esc(a), esc(b)) for a, b in t['stats'])
    return (
        '<div class="t-body sh">'
        '<p class="sh-code"><code>%s</code><span>%s</span><code>%s</code></p>'
        '<div class="sh-a"><p class="ro-k"><span>%d repeated values · %d design systems</span><span><b>%d</b> became tokens</span></p>%s'
        '<p class="sh-leg"><span><i class="b"></i>%d in batches</span><span><i class="s"></i>%d one at a time</span><span><i class="f"></i>%d faded</span></p></div>'
        '<div class="sh-b"><p class="ro-k"><span>four tests</span><span>verdict</span></p><ol class="sh-v">%s</ol>'
        '<div class="lm-stats sh-stats">%s</div></div>'
        '</div>'
    ) % (esc(t['code'][0]), esc(t['code'][1]), esc(t['code'][2]), total, f['systems'], batch + single, svg, batch, single, total - batch - single, vs, st)


def render_evidence(root):
    """The strip between the index and About: checkable facts only, each one a link to its evidence."""
    E = json.loads((root / 'content' / 'evidence.json').read_text())
    lis = ''.join('<li><b class="ev__n">%s</b><span class="ev__t">%s</span><a class="ev__a" href="%s" target="_blank" rel="noopener">%s<span aria-hidden="true"> ↗</span></a></li>'
                  % (esc(i['n']), esc(i['text']), esc(i['url']), esc(i['link'])) for i in E['items'])
    return '\n<h2 class="h2">%s</h2>\n<ul class="ev__list">%s</ul>\n' % (esc(E['title']), lis)


def render_models(root, ps):
    """The model-work section under the tiles, directly above the ledger (content/models.json): one row per training or optimisation project, each
    with what was built, the stack, its numbers against their baselines and one outbound link."""
    M = json.loads((root / 'content' / 'models.json').read_text())
    by = {p['slug']: p for p in ps}
    L = json.loads((root / 'content' / 'ledger.json').read_text())
    lg = {g['slug']: g for g in L['groups']}
    lab = {it.get('slug'): it for it in json.loads((root / 'lab' / 'lab.json').read_text()).get('research', {}).get('items', [])}
    o = ['\n<div class="t-head">%s<h2 class="t-name" id="mw-h">%s</h2></div>' % (glyph(M['glyph']), esc(M['name'])),
         '<p class="t-res">%s</p>' % esc(M['result']), '<ol class="mw-list">']
    for it in M['items']:
        s = it['slug']; p = by.get(s, {}); g = lg.get(s, {}); x = lab.get(s, {})
        mp = root / 'previews' / s / 'meta.json'
        m = json.loads(mp.read_text()) if mp.exists() else {}
        acl = it.get('accent') or g.get('accent') or x.get('accent') or m.get('accent')
        acd = it.get('accent_dark') or g.get('accent_dark') or x.get('accent_dark') or m.get('accent_dark')
        st = ';'.join(v for v in ('--acc-l:%s' % acl if acl else '', '--acc-d:%s' % acd if acd else '') if v)
        gl = it.get('glyph') or g.get('glyph') or x.get('glyph') or p.get('glyph')
        lk = it['link']
        nums = ''.join('<li class="mw-x"><b>%s</b><span class="mw-c">%s%s</span></li>'
                       % (esc(n['v']), led_fig(n) if n.get('pair') else '', esc(n['cmp'])) for n in it['nums'])
        note = '<p class="mw-note">%s</p>' % esc(it['note']) if it.get('note') else ''
        o.append(
            '<li class="mw-r acc" id="m-%s" style="%s">'
            '<h3 class="mw-p">%s<span class="mw-pn">%s</span></h3>'
            '<a class="mw-a" href="%s" target="_blank" rel="noopener">%s<span aria-hidden="true"> ↗</span></a>'
            '<div class="mw-b"><p class="mw-what">%s</p><p class="mw-stk">%s</p>%s</div>'
            '<ul class="mw-nums">%s</ul></li>'
            % (esc(s), esc(st), glyph(gl), esc(s), esc(lk['url']), esc(lk['label']),
               esc(it['what']), esc(it['stack']), note, nums))
    o.append('</ol>\n')
    return '\n'.join(o)


def lab_text(root):
    d = json.loads((root / 'lab' / 'lab.json').read_text())
    a = sum(len(g['items']) for g in d['groups']) + len(d.get('progress', {}).get('items', []))
    b = len(d.get('research', {}).get('items', []))
    c = len(d['experiments']['slugs'])
    return 'Lab: %d projects in progress, %d model studies, %d finished experiments' % (a, b, c)


# ---------- the measurements ledger: one row per question tested (content/ledger.json) ----------
MARKS = {   # 5x5 answer marks: filled is yes, a cross is no, hollow is still open
    'held': ['XXXXX', 'XXXXX', 'XXXXX', 'XXXXX', 'XXXXX'],
    'open': ['XXXXX', 'X...X', 'X...X', 'X...X', 'XXXXX'],
    'no':   ['X...X', '.X.X.', '..X..', '.X.X.', 'X...X'],
}
VERDICT = {'held': 'yes', 'open': 'open', 'no': 'no'}


def led_fig(r):
    """The row's small figure, drawn from the same numbers the row prints: a before/after pair on one scale, or a
    part of a whole. Rows with a single number have none."""
    W = 120
    if r.get('pair'):
        a, b = r['pair'][0], r['pair'][1]; mx = max(a, b)
        wa, wb = max(2, round(a / mx * W)), max(2, round(b / mx * W))
        return ('<svg class="led-fig" viewBox="0 0 %d 16" preserveAspectRatio="none" shape-rendering="crispEdges" aria-hidden="true">'
                '<rect class="was" x="0" y="1" width="%d" height="5"/><rect class="now" x="0" y="10" width="%d" height="5"/></svg>' % (W, wa, wb))
    if r.get('of'):
        a, b = r['of']; w = max(2, round(a / b * W))
        return ('<svg class="led-fig" viewBox="0 0 %d 16" preserveAspectRatio="none" shape-rendering="crispEdges" aria-hidden="true">'
                '<rect class="trk" x="0" y="5" width="%d" height="6"/><rect class="now" x="0" y="5" width="%d" height="6"/></svg>' % (W, W, w))
    return '<span class="led-fig"></span>'


def ledger(root, by, k):
    f = root / 'content' / 'ledger.json'
    if not f.exists():
        return ''
    L = json.loads(f.read_text())
    rows = [r for g in L['groups'] for r in g['rows']]
    cnt = collections.Counter(r['verdict'] for r in rows)
    tally = ''.join('<span class="led-vd led-vd--%s">%s<b>%d</b> %s</span>' % (v, glyph(MARKS[v], 'led-m'), cnt[v], VERDICT[v]) for v in ('held', 'no', 'open') if cnt[v])
    o = ['<section class="led" id="measurements" aria-labelledby="led-h">',
         '<div class="t-head">%s<h2 class="t-name" id="led-h">%s</h2><span class="t-n">%02d</span></div>' % (glyph(L['glyph']), esc(L['name']), k),
         '<p class="t-res">%s</p>' % esc(L['result']),
         '<div class="led-top"><p class="led-tally"><span><b>%d</b> questions</span>%s</p></div>' % (len(rows), tally),
         '<p class="led-cols" aria-hidden="true"><span>project</span><span>question</span><span>measured</span><span>%s</span><span>answer</span></p>' % esc(L['fig_key'])]
    for g in L['groups']:
        p = by.get(g['slug'], {})
        m = json.loads((root / 'previews' / g['slug'] / 'meta.json').read_text()) if (root / 'previews' / g['slug'] / 'meta.json').exists() else {}
        g = dict(g, accent=g.get('accent') or m.get('accent'), accent_dark=g.get('accent_dark') or m.get('accent_dark'))
        o.append('<div class="led-grp acc" style="%s">' % esc(';'.join(x for x in ('--acc-l:%s' % g['accent'] if g.get('accent') else '', '--acc-d:%s' % g['accent_dark'] if g.get('accent_dark') else '') if x)))
        o.append('<h3 class="led-p"><a href="%s">%s<span class="led-pn">%s</span></a><span class="led-pk">%s</span></h3>'
                 % (esc(g['href']), glyph(g.get('glyph') or p.get('glyph')), esc(g['name']), esc(g['kind'])))
        o.append('<ol class="led-rows">')
        for r in g['rows']:
            o.append(
                '<li class="led-r"><a href="%s"><span class="led-q">%s</span>'
                '<span class="led-v"><b>%s</b><i>%s</i></span>'
                '<span class="led-f">%s<i>%s</i></span>'
                '<span class="led-vd led-vd--%s">%s<span><span class="sr-only">%s: </span>%s</span></span>%s</a></li>'
                % (esc(r.get('href') or g['href']), esc(r['q']), esc(r['v']), '', led_fig(r), esc(r.get('cmp', '')),
                   r['verdict'], glyph(MARKS[r['verdict']], 'led-m'), VERDICT[r['verdict']].capitalize(), esc(r['note']), parrow()))
        o.append('</ol></div>')
    o.append('</section>')
    return '\n'.join(o)


def render(root, ps):
    cfg = json.loads((root / 'content' / 'panel.json').read_text())
    R = json.loads((root / 'content' / 'runlog.json').read_text())
    songs = json.loads((root / 'public' / 'media' / 'tasty_tunez' / 'songs.json').read_text())
    fams = json.loads((root / 'fonts' / 'files' / 'families.json').read_text())
    by = {p['slug']: p for p in ps}
    meta = lambda s: json.loads((root / 'previews' / s / 'meta.json').read_text()) if (root / 'previews' / s / 'meta.json').exists() else {}
    lib = len(fams)   # the library's size, for the '16 families' line
    fams = [f for f in fams if f['name'] not in cfg.get('specimen_skip', [])]   # faces kept out of the home specimen and name scramble
    faces = [f['name'] for f in fams if not f.get('grid')] or None
    out = ['\n<ol class="pnl">']
    for k, t in enumerate(cfg['tiles'], 1):
        s = t['slug']; p = by.get(s, {}); m = meta(s)
        if s == 'anime-pipeline': body = anime_body(t, R)
        elif s == '3060-recipes': body = recipes_body(t, json.loads((root / 'content' / 'recipes.json').read_text()))
        elif s == 'selfheal': body = selfheal_body(t)
        elif s == 'lmr': body = lmr_body(t)
        elif s == 'tasty_tunez': body = tasty_body(songs)
        elif s == 'fonts': body = type_body(t, fams, by.get('secret-sauce', {}), p, lib)
        else: body = vaasf_body(t)
        # the tile's one link is its name, stretched over the tile (.t-link::after), so a reader hears the name and the
        # result, not every number in the tile; a control of its own (the previz wipe) sits above the stretch
        lead = '<div class="t-a">'
        out.append(
            '<li class="tile t-%s acc%s" id="%s" style="%s" data-fonts="%s">%s%s%s%s%s</li>'
            % (s, ' has-l' if s in ('tasty_tunez', 'selfheal', 'vaasf') else '', s, style_vars(m), esc(' '.join(m.get('fonts') or [])),
               lead, head(p, t, k, faces if s == 'fonts' else None), res(t), body, '</div>'))
    out.append('</ol>')
    out.append('<section class="mw" id="models" aria-labelledby="mw-h">%s</section>' % render_models(root, ps))
    out.append(ledger(root, by, len(cfg['tiles']) + 1))
    lab = cfg['lab']
    out.append('<p class="lab-line"><a href="%s"><span>%s</span>%s</a></p>\n' % (esc(lab['href']), esc(lab_text(root)), parrow()))
    return '\n'.join(out)
