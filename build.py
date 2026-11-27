#!/usr/bin/env python3
"""Static build for the portfolio. Python 3 stdlib only; safe to run any number of times (idempotent).

  python3 build.py

What it writes (all at the repo root, all committed; GitHub Pages still serves the repo as-is):
  index.html         the model-work section between <!-- build:models --> markers (panel.py render_models, from
                     content/models.json), the instrument panel and the measurements ledger between <!-- build:work --> markers inside
                     #work (panel.py), and the evidence strip between <!-- build:evidence --> markers: seven tiles,
                     each one link, in their finished state, so crawlers and no-JS readers get the whole index;
                     site.js only adds motion
  content/runlog.json  aggregates of ~/anime-pipeline/logs/runs.jsonl (read-only; kept as is when the log is absent)
  case/<slug>/       one share page per project: a copy of case.html with <base href="../../">, window.SLUG, and the
                     project's own <title>, description, canonical and Open Graph tags, plus its text as a static
                     fallback inside #case
  lab/index.html     the lab board, the private model research and the started projects (lab.json research and
                     progress: cards with no case page, each with an id the ledger links to) and the finished
                     experiments between <!-- build:lab --> markers, from lab/lab.json, content/*.json and
                     previews/<slug>/meta.json (accent and display face)
  sitemap.xml        the index, the font library, the lab and every case page
  robots.txt         keeps Disallow: /review/ and /dive/ and adds the Sitemap line
  site.js            the CASE_JS line (which projects ship previews/<slug>/case.js) and the LAB line (lab board order)
  drawing.js         the REV line (short SHA of the last source commit) for the Drawing mode title block
  fonts/**/index.html  an absolute og:image when the generated page has none (fonts/ itself comes from
                     secret-sauce/tools/font/foundry/library.py; only this tag is added)

Order follows site.js: GROUPS for the files, CATS for sections, then `order`, then slug.
"""
import html
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent
SITE = 'https://davidghatley.github.io/'
DEFAULT_IMAGE = 'public/media/anime-pipeline/sh13-duel-final.jpg'
STALE_IMAGES = ('public/media/meguri/hero.jpg',)   # never used again: the stair shot (David, 2026-10-28)
RUNLOG = pathlib.Path.home() / 'anime-pipeline' / 'logs' / 'runs.jsonl'   # read-only; only aggregates are written


def sync_runlog():
    """The case page quotes the same run log the home tile draws: rewrite those lines from content/runlog.json."""
    import datetime
    R = json.loads((ROOT / 'content' / 'runlog.json').read_text())
    n = lambda v: format(v, ',')
    last = datetime.date.fromisoformat(R['last']); span = 'Oct 12 to %d, %d' % (last.day, last.year)
    f = ROOT / 'content' / 'anime.json'; s = f.read_text()
    s = re.sub(r'"value": "[\d,]+",(\s+"source": "run log, read )[\d-]+: Oct 12 to \d+, \d+; [\d,]+ succeeded, [\d,]+ failed to submit',
               lambda m: '"value": "%s",%s%s: %s; %s succeeded, %s failed to submit' % (n(R['runs']), m.group(1), R['last'], span, n(R['succeeded']), n(R['runs'] - R['succeeded'])), s)
    s = re.sub(r'"value": "[\d.]+",(\s+"source": "run log, read )[\d-]+: summed run time, Oct 12 to \d+, \d+',
               lambda m: '"value": "%s",%s%s: summed run time, %s' % (R['gpu_hours'], m.group(1), R['last'], span), s)
    s = re.sub(r'run log, read [\d-]+: all [\d,]+ rows, Oct 12 to \d+, \d+', 'run log, read %s: all %s rows, %s' % (R['last'], n(R['runs']), span), s)
    s = re.sub(r'[\d,]+ runs logged by Oct \d+, \d+', '%s runs logged by Oct %d, %d' % (n(R['runs']), last.day, last.year), s)
    s = re.sub(r'"when": "2026-10-11 to [\d-]+"', '"when": "2026-10-11 to %s"' % R['last'], s)
    write(f, s)
    f = ROOT / 'previews' / 'anime-pipeline' / 'case.js'; s = f.read_text()
    s = re.sub(r"\['[\d.]+', 'GPU hours'\]", "['%s', 'GPU hours']" % R['gpu_hours'], s)
    s = re.sub(r'held across all [\d,]+ successful runs', 'held across all %s successful runs' % n(R['succeeded']), s)
    s = re.sub(r'the full log to Oct \d+ sums to [\d.]+', 'the full log to Oct %d sums to %s' % (last.day, R['gpu_hours']), s)
    s = re.sub(r"'[\d,]+ rows, Oct 12 to \d+ \(read Oct \d+\): 0 CUDA out-of-memory errors, [\d.]+ GPU hours'",
               "'%s rows, Oct 12 to %d (read Oct %d): %d CUDA out-of-memory errors, %s GPU hours'" % (n(R['runs']), last.day, last.day, R['cuda_oom'], R['gpu_hours']), s)
    write(f, s)


def write(p, s):
    """Write only when the text changes, so a second run touches nothing."""
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists() or p.read_text() != s:
        p.write_text(s)
        print('wrote', p.relative_to(ROOT))


def js_list(src, name):
    m = re.search(r'var ' + name + r' = \[([^\]]*)\]', src)
    return re.findall(r"'([^']*)'", m.group(1))


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def projects(site_js):
    groups, cats = js_list(site_js, 'GROUPS'), js_list(site_js, 'CATS')
    ps = []
    for g in groups:
        f = ROOT / 'content' / (g + '.json')
        if f.exists():
            ps += [p for p in json.loads(f.read_text()) if p and p.get('slug')]

    def cat(p):
        c = str(p.get('category') or '').lower()
        return cats.index(c) if c in cats else len(cats)
    ps.sort(key=lambda p: (cat(p), p.get('order') or 99, p['slug']))
    return ps, cats, cat


def between(s, name, body):
    a, b = '<!-- build:%s -->' % name, '<!-- /build:%s -->' % name
    i, j = s.index(a) + len(a), s.index(b)
    return s[:i] + body + s[j:]


def set_meta(s, attr, key, value):
    """Replace the content of <meta attr="key" ...>, or add it before </head>."""
    tag = '<meta %s="%s" content="%s">' % (attr, key, esc(value))
    pat = re.compile(r'<meta %s="%s" content="[^"]*">' % (attr, re.escape(key)))
    return pat.sub(lambda m: tag, s, count=1) if pat.search(s) else s.replace('</head>', tag + '\n</head>', 1)


def image_of(p):
    src = (p.get('hero') or {}).get('src') or DEFAULT_IMAGE
    if not (ROOT / src).exists():
        src = DEFAULT_IMAGE
    return SITE + src


def static_case(p):
    out = ['\n<div class="static">', '<h1>%s</h1>' % esc(p.get('title')), '<p>%s</p>' % esc(p.get('oneliner'))]
    out += ['<p>%s</p>' % esc(t) for t in (p.get('body') or [])]
    links = [l for l in (p.get('links') or []) if l.get('url')]
    if links:
        out.append('<ul>' + ''.join('<li><a href="%s">%s</a></li>' % (esc(l['url']), esc(l.get('label'))) for l in links) + '</ul>')
    out.append('</div>\n')
    return '\n'.join(out)


def case_page(tpl, p):
    slug = p['slug']
    url = SITE + 'case/%s/' % slug
    title = '%s · David Hatley' % p.get('title')
    desc = p.get('oneliner') or ''
    s = tpl.replace('<head>', '<head>\n<base href="../../">', 1)
    s = re.sub(r'<title>[^<]*</title>', lambda m: '<title>%s</title>' % esc(title), s, count=1)
    s = set_meta(s, 'name', 'description', desc)
    s = set_meta(s, 'property', 'og:title', title)
    s = set_meta(s, 'property', 'og:description', desc)
    s = set_meta(s, 'property', 'og:url', url)
    s = set_meta(s, 'property', 'og:type', 'article')
    s = set_meta(s, 'property', 'og:image', image_of(p))
    s = s.replace('</head>', '<link rel="canonical" href="%s">\n</head>' % url, 1)
    s = s.replace('<script>window.PAGE="case"</script>', '<script>window.PAGE="case";window.SLUG=%s</script>' % json.dumps(slug), 1)
    return between(s, 'case', static_case(p))


def fonts_og():
    for f in sorted((ROOT / 'fonts').glob('**/index.html')):
        s = f.read_text()
        if 'property="og:image"' in s:
            for old in STALE_IMAGES:
                if SITE + old in s:
                    write(f, s.replace(SITE + old, SITE + DEFAULT_IMAGE))
            continue
        rel = f.parent.relative_to(ROOT).as_posix() + '/'
        add = '<meta property="og:image" content="%s">\n' % (SITE + DEFAULT_IMAGE)
        if 'property="og:url"' not in s:
            add += '<meta property="og:url" content="%s">\n' % (SITE + rel)
        write(f, s.replace('</head>', add + '</head>', 1))



def svg_cells(rows, n, cls, extra=''):
    out, i = [], 0
    for y, r in enumerate(rows or []):
        for x in range(n):
            if x < len(r) and r[x] == 'X':
                out.append('<rect x="%d" y="%d" width="1" height="1" style="--i:%d"/>' % (x, y, i))
                i += 1
    return ('<svg class="%s" viewBox="0 0 %d %d" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true"%s>%s</svg>'
            % (cls, n, n, extra, ''.join(out)))


def meta_of(slug):
    f = ROOT / 'previews' / slug / 'meta.json'
    try:
        return json.loads(f.read_text())
    except (OSError, ValueError):
        return {}


def acc_style(m):
    st = []
    if m.get('accent'):
        st.append('--acc-l:%s' % m['accent'])
    if m.get('accent_dark'):
        st.append('--acc-d:%s' % m['accent_dark'])
    if m.get('font_display'):
        st.append('--font-title:%s' % m['font_display'].replace('"', "'"))
    return ';'.join(st)


def lab_title(p, href):
    t = str(p.get('title'))
    chs = ''.join('<span class="ch">%s</span>' % esc(c) for c in t)
    return ('<h3 class="lc__t"><a href="%s"><span class="sr-only">%s</span><span class="lc__chs" aria-hidden="true">%s</span></a></h3>'
            % (esc(href), esc(t), chs))


def lab_evidence(it, href):
    if it.get('img'):
        im = it['img']
        return ('<a class="lc__fig" href="%s" tabindex="-1" style="aspect-ratio:%s"><img src="%s" alt="%s" loading="lazy" decoding="async" style="object-position:%s"></a>'
                % (esc(href), esc(im.get('ratio', '4 / 3')), esc(im['src']), esc(im['alt']), esc(im.get('pos', '50% 50%'))))
    if it.get('chart'):
        c = it['chart']
        gs, said = [], []
        for g in c['groups']:
            rows = ''.join('<div class="lc__cr"><span>%s</span><span class="lc__cb"><i style="width:%.1f%%"></i></span><span>%s</span></div>'
                           % (esc(a), b * 100, esc(v)) for a, b, v in g['rows'])
            gs.append('<div class="lc__cg"><p class="lc__cap">%s</p>%s</div>' % (esc(g['label']), rows))
            said.append('%s: %s' % (g['label'], ', '.join('%s %s' % (a, v) for a, b, v in g['rows'])))
        return ('<div class="lc__fig lc__fig--data" role="img" aria-label="%s"><p class="lc__cap lc__cap--h">%s</p>%s<p class="lc__cap">%s</p></div>'
                % (esc(c['label'] + '. ' + '; '.join(said) + '. ' + c['foot']), esc(c['label']), ''.join(gs), esc(c['foot'])))
    if it.get('log'):
        lg = it['log']
        return ('<figure class="lc__fig lc__fig--data"><figcaption class="lc__cap lc__cap--h">from <a href="%s">the recorded demo log</a></figcaption><pre>%s</pre></figure>'
                % (esc(lg['src']), '\n'.join(esc(l) for l in lg['lines'])))
    if it.get('file'):
        fl = it['file']
        rows = ''.join('<tr><td>%s</td><td>%s</td></tr>' % (esc(a), esc(b)) for a, b in fl['rows'])
        return ('<figure class="lc__fig lc__fig--data"><figcaption class="lc__cap lc__cap--h">%s</figcaption>'
                '<table class="lc__tbl"><thead><tr><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table><p class="lc__cap">%s</p></figure>'
                % (esc(fl['label']), esc(fl['head'][0]), esc(fl['head'][1]), rows, esc(fl['foot'])))
    return ''


def lab_card(it, p):
    slug = p['slug']
    m = meta_of(slug)
    steps = it['steps']
    done = sum(1 for s in steps if s[0])
    href = 'case/%s/' % slug
    o = ['<article class="lc acc" id="%s" style="%s">' % (esc(slug), esc(acc_style(m)))]
    o.append('<div class="lc__head">%s%s<span class="lc__n">%d/%d</span></div>' % (svg_cells(p.get('glyph'), 5, 'glyph'), lab_title(p, href), done, len(steps)))
    o.append(lab_evidence(it, href))
    o.append('<p class="lc__what">%s</p>' % esc(it['what']))
    cells = ''.join('<i class="%s"></i>' % ' '.join(c for c in ('is-done' if s[0] else '', 'is-bar' if k == len(steps) - 1 else '') if c)
                    for k, s in enumerate(steps))
    o.append('<div class="lc__foot">')
    o.append('<div class="lc__track" role="img" aria-label="%d of %d steps done toward the demo bar">%s</div>' % (done, len(steps), cells))
    lis = ''.join('<li%s><span>%s</span></li>' % (' class="is-done"' if s[0] else '', esc(s[1])) for s in steps)
    o.append('<details class="lc__more" open><summary>%d of %d steps done</summary><ol class="lc__steps">%s</ol></details>' % (done, len(steps), lis))
    o.append('<p class="lc__bar"><span class="lc__k">Graduates when</span><span class="lc__bt">%s</span></p>' % esc(it['bar']))
    o.append('</div></article>')
    return '\n'.join(o)


def lab_exp(p):
    slug = p['slug']
    m = meta_of(slug)
    note = re.sub(r'^Experiment, finished\.\s*', '', p.get('status_note') or '')
    o = ['<article class="lc lc--x acc" id="%s" style="%s">' % (esc(slug), esc(acc_style(m)))]
    o.append('<div class="lc__head">%s%s</div>' % (svg_cells(p.get('glyph'), 5, 'glyph'), lab_title(p, 'case/%s/' % slug)))
    o.append('<p class="lc__what">%s</p>' % esc(p.get('oneliner')))
    if p.get('became'):
        o.append('<p class="lc__to"><span class="tag tag--to">&rarr; %s</span><span>%s</span></p>' % (esc(p['became']), esc(note)))
    o.append('</article>')
    return '\n'.join(o)


def lab_page(ps):
    f = ROOT / 'lab' / 'lab.json'
    if not f.exists():
        return
    d = json.loads(f.read_text())
    by = {p['slug']: p for p in ps}
    o = ['\n<p class="lab-intro">%s</p>' % esc(d['intro']), '<div class="board">']
    for g in d['groups']:
        items = [it for it in g['items'] if it['slug'] in by]
        o.append('<section class="lane" id="%s" style="--k:%d" aria-labelledby="h-%s"><div class="cat__head"><h2 class="cat__label" id="h-%s">%s</h2><span class="cat__n">%d</span></div>'
                 % (esc(g['id']), len(items), esc(g['id']), esc(g['id']), esc(g['title']), len(items)))
        o.append('<p class="lane__note">%s</p><div class="lane__cards">' % esc(g['note']))
        o += [lab_card(it, by[it['slug']]) for it in items]
        o.append('</div></section>')
    o.append('</div>')
    for key in ('research', 'progress'):
        sec = d.get(key)
        if not sec:
            continue
        o.append('<section class="lane lane--x" id="%s" aria-labelledby="h-%s"><div class="cat__head"><h2 class="cat__label" id="h-%s">%s</h2><span class="cat__n">%d</span></div>'
                 % (key, key, key, esc(sec['title']), len(sec['items'])))
        o.append('<p class="lane__note">%s</p><div class="xgrid">' % esc(sec['note']))
        for it in sec['items']:
            stk = '<p class="lc__stk">%s</p>' % esc(it['stack']) if it.get('stack') else ''
            lks = ''.join('<a class="lc__a" href="%s" target="_blank" rel="noopener">%s<span aria-hidden="true"> ↗</span></a>' % (esc(l['url']), esc(l['label'])) for l in it.get('links') or [])
            o.append('<article class="lc lc--x lc--n acc" id="%s" style="%s"><div class="lc__head">%s<h3 class="lc__t">%s</h3></div><p class="lc__what">%s</p>%s<p class="lc__to"><span class="tag">%s</span>%s</p></article>'
                     % (esc(it.get('slug') or it['title']), esc(';'.join(x for x in ('--acc-l:%s' % it['accent'] if it.get('accent') else '', '--acc-d:%s' % it['accent_dark'] if it.get('accent_dark') else '') if x)), svg_cells(it.get('glyph'), 5, 'glyph'), esc(it['title']), esc(it['what']), stk, esc(it['state']), lks))
        o.append('</div></section>')
    x = d['experiments']
    exps = [by[s] for s in x['slugs'] if s in by]
    o.append('<section class="lane lane--x" id="experiments" aria-labelledby="h-x"><div class="cat__head"><h2 class="cat__label" id="h-x">%s</h2><span class="cat__n">%d</span></div>'
             % (esc(x['title']), len(exps)))
    o.append('<p class="lane__note">%s</p><div class="xgrid">' % esc(x['note']))
    o += [lab_exp(p) for p in exps]
    o.append('</div></section>\n')
    idx = ROOT / 'lab' / 'index.html'
    write(idx, between(idx.read_text(), 'lab', '\n'.join(o)))


CSS_FACES = '''@font-face{font-family:"IBM Plex Mono";src:url(public/fonts/plex/IBMPlexMono-400.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"IBM Plex Mono";src:url(public/fonts/plex/IBMPlexMono-500.woff2) format("woff2");font-weight:500;font-display:swap}
@font-face{font-family:"IBM Plex Mono";src:url(public/fonts/plex/IBMPlexMono-600.woff2) format("woff2");font-weight:600;font-display:swap}
@font-face{font-family:"Newsreader";src:url(public/fonts/Newsreader-Italic-400.woff2) format("woff2");font-style:italic;font-weight:400;font-display:swap}
@font-face{font-family:"Stem 7";src:url(fonts/files/Stem7-Regular.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Hoop";src:url(fonts/files/Hoop-Regular.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Hoop";src:url(fonts/files/Hoop-Bold.woff2) format("woff2");font-weight:700;font-display:swap}
'''


def css_rules(css):
    """Split CSS into top-level (prelude, body) pairs; body None for statements."""
    out, i, n = [], 0, len(css)
    while i < n:
        j = i
        while j < n and css[j] not in '{;':
            j += 1
        if j >= n:
            break
        if css[j] == ';':
            out.append((css[i:j].strip(), None)); i = j + 1; continue
        d, k = 1, j + 1
        while k < n and d:
            d += {'{': 1, '}': -1}.get(css[k], 0); k += 1
        out.append((css[i:j].strip(), css[j + 1:k - 1])); i = k
    return out


def css_prune(css, words):
    """Keep what the site can use: drop @font-face (CSS_FACES and fonts.css own those) and selectors naming a class
    that no source file mentions."""
    out = []
    for pre, body in css_rules(css):
        if body is None:
            out.append(pre + ';')
        elif pre.startswith('@font-face'):
            continue
        elif pre.startswith(('@media', '@supports', '@layer', '@container')):
            inner = css_prune(body, words)
            if inner:
                out.append(pre + '{' + inner + '}')
        elif pre.startswith('@'):
            out.append(pre + '{' + body + '}')
        else:
            keep = [p for p in re.split(r',(?![^()]*\))', pre) if all(c in words for c in re.findall(r'\.(-?[_a-zA-Z][\w-]*)', p))]
            if keep:
                out.append(','.join(keep) + '{' + body + '}')
    return ''.join(out)


def css_min(s):
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    s = re.sub(r'\s+', ' ', s)
    return re.sub(r'\s*([{};,>])\s*', r'\1', s).replace(';}', '}')


def css_bundle():
    """bundle.css: tokens, the components the site uses and site.css, as one file. The sources stay as they are."""
    corpus = ''
    for pat in ('*.js', '*.py', '*.html', 'lab/*', 'previews/**/*.js', 'content/*.json', 'gc/live.js', 'gc/*.mjs'):
        for f in ROOT.glob(pat):
            if f.is_file() and f.name != 'bundle.css':
                corpus += f.read_text(errors='ignore')
    words = set(re.findall(r'[-_a-zA-Z][\w-]*', corpus))
    parts = [css_min((ROOT / 'public' / n).read_text()) for n in ('tokens.css', 'components.css')] + [css_min((ROOT / 'site.css').read_text())]
    write(ROOT / 'bundle.css', CSS_FACES + ''.join(css_prune(p, words) for p in parts) + '\n')


FONT_SAMPLES = {'Stem 7 Wide': 'STEM 7 WIDE'}   # site-side sample lines; the library's generator still carries its old one


def fonts_samples():
    """fonts/ is generated in secret-sauce. Re-apply the site's sample lines after any regeneration, and say so when
    the event name is back in the library's own pages, instead of letting it arrive unnoticed."""
    f = ROOT / 'fonts' / 'files' / 'families.json'; fams = json.loads(f.read_text()); changed = False
    for x in fams:
        if x.get('name') in FONT_SAMPLES and x.get('sample') != FONT_SAMPLES[x['name']]:
            x['sample'] = FONT_SAMPLES[x['name']]; changed = True
    if changed:
        write(f, json.dumps(fams, indent=2, ensure_ascii=False) + '\n')
    left = [str(p.relative_to(ROOT)) for p in (ROOT / 'fonts').glob('**/index.html') if 'DIVE CLUB' in p.read_text()]
    if left:
        print('note: library pages still set the old sample line:', ', '.join(left))


def gc_sources():
    """gc/SOURCES.md as a plain page in the site's type, so the figure's Sources link opens in the browser."""
    inline = lambda t: re.sub(r'(https?://[^\s)|]+)', r'<a href="\1">\1</a>', re.sub(r'`([^`]+)`', r'<code>\1</code>', esc(t).replace('&quot;', '"')))
    out, table = [], False
    for ln in (ROOT / 'gc' / 'SOURCES.md').read_text().splitlines():
        if ln.startswith('|'):
            if re.match(r'^\|[-| ]+\|$', ln):
                continue
            tag = 'td' if table else 'th'
            if not table:
                out.append('<table>'); table = True
            out.append('<tr>' + ''.join('<%s>%s</%s>' % (tag, inline(c.strip()), tag) for c in ln.strip('|').split('|')) + '</tr>')
            continue
        if table:
            out.append('</table>'); table = False
        m = re.match(r'(#+) (.*)', ln)
        if m:
            k = min(len(m.group(1)), 2); out.append('<h%d>%s</h%d>' % (k, inline(m.group(2)), k))
        elif ln.startswith('- '):
            out.append('<p>%s</p>' % inline(ln[2:]))
        elif ln.strip():
            out.append('<p>%s</p>' % inline(ln))
    if table:
        out.append('</table>')
    write(ROOT / 'gc' / 'sources.html', '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gas chromatograph sources · David Hatley</title>
<meta name="description" content="Where every fact on the gas chromatograph figure comes from.">
<base href="../"><link rel="stylesheet" href="bundle.css">
<style>body{padding:24px 16px}main{max-width:72ch;margin:0 auto}table{border-collapse:collapse;width:100%%;font:400 13px/20px var(--font-mono)}td,th{border-top:1px solid var(--rule);padding:4px 8px 4px 0;text-align:left;vertical-align:top;overflow-wrap:anywhere}a{color:inherit}p{overflow-wrap:anywhere}</style>
</head><body><main><p><a href="index.html#background">Back to the site</a></p>
%s
</main></body></html>
''' % '\n'.join(out))


def main():
    import sys
    sys.path.insert(0, str(ROOT))
    import panel
    write(ROOT / 'content' / 'runlog.json', panel.runlog_json(RUNLOG, ROOT / 'content' / 'runlog.json'))
    sync_runlog()
    css_bundle()
    gc_sources()
    fonts_samples()
    sjs = ROOT / 'site.js'
    site_js = sjs.read_text()
    ps, cats, cat = projects(site_js)   # cats and cat order the case pages (prev/next)

    # site.js: which projects have a bespoke case.js
    have = sorted(d.parent.name for d in (ROOT / 'previews').glob('*/case.js') if not d.parent.name.startswith('_'))
    line = 'var CASE_JS = [%s]; // build.py: case.js list' % ', '.join("'%s'" % h for h in have)
    write(sjs, re.sub(r'var CASE_JS = \[[^\]]*\]; // build\.py: case\.js list', lambda m: line, site_js, count=1))

    idx = ROOT / 'index.html'
    # the home instrument panel (panel.py); it is also the no-JS index. Loaded by path: python3 -I drops the script dir
    import importlib.util
    spec = importlib.util.spec_from_file_location('panel', ROOT / 'panel.py'); panel = importlib.util.module_from_spec(spec); spec.loader.exec_module(panel)
    write(ROOT / 'content' / 'runlog.json', panel.runlog_json(RUNLOG, ROOT / 'content' / 'runlog.json'))
    write(idx, between(idx.read_text(), 'work', panel.render(ROOT, ps)))
    write(idx, between(idx.read_text(), 'evidence', panel.render_evidence(ROOT)))
    write(idx, between(idx.read_text(), 'models', panel.render_models(ROOT, ps)))

    tpl = (ROOT / 'case.html').read_text()
    slugs = [p['slug'] for p in ps]
    for p in ps:
        write(ROOT / 'case' / p['slug'] / 'index.html', case_page(tpl, p))
    # drop pages for projects that no longer exist
    for d in sorted((ROOT / 'case').iterdir()):
        if d.is_dir() and d.name not in slugs:
            for f in d.iterdir():
                f.unlink()
            d.rmdir()
            print('removed', d.relative_to(ROOT))

    lab_page(ps)
    lab = ROOT / 'lab' / 'lab.json'
    if lab.exists():
        d = json.loads(lab.read_text())
        order = [it['slug'] for g in d['groups'] for it in g['items']] + list(d['experiments']['slugs'])
        site_js = sjs.read_text()
        line = 'var LAB = [%s]; // build.py: lab order' % ', '.join("'%s'" % s for s in order)
        write(sjs, re.sub(r'var LAB = \[[^\]]*\]; // build\.py: lab order', lambda m: line, site_js, count=1))

    urls = [SITE, SITE + 'lab/', SITE + 'fonts/'] + [SITE + 'case/%s/' % s for s in slugs]
    write(ROOT / 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + ''.join('  <url><loc>%s</loc></url>\n' % u for u in urls) + '</urlset>\n')
    write(ROOT / 'robots.txt', 'User-agent: *\nDisallow: /review/\nDisallow: /dive/\n\nSitemap: %ssitemap.xml\n' % SITE)

    fonts_og()


    # drawing.js: REV is the last commit that changed the source. Generated copies and the stamp commits themselves don't count, so
    # committing a build leaves the tree clean and building again writes nothing.
    try:
        rev = subprocess.run(['git', 'log', '-1', '--format=%h', '--abbrev=7', '--invert-grep', '--grep=^Stamp REV', '--', '.', ':!review', ':!dive'],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        rev = ''
    dj = ROOT / 'drawing.js'
    if rev and dj.exists():
        write(dj, re.sub(r"var REV = '[^']*'; // build\.py: git rev", lambda m: "var REV = '%s'; // build.py: git rev" % rev, dj.read_text(), count=1))


if __name__ == '__main__':
    main()
