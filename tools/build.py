#!/usr/bin/env python3
"""Build index.html, work.html and hip-hop-cabin.html from content/site.json and tools/template.html.

Run after every edit to either file:   python3 tools/build.py
Check only (exit 1 if out of date):    python3 tools/build.py --check
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://www.savvyyute.com'
PAGES = {'home': ('index.html', '/'), 'work': ('work.html', '/work'), 'hip-hop-cabin': ('hip-hop-cabin.html', '/hip-hop-cabin')}
COLOURS = {'--bg': 'background', '--ink': 'text', '--red': 'accent', '--w1': 'workStart', '--w2': 'workMiddle',
           '--w3': 'workEnd', '--wink': 'workText', '--ask': 'contactBackground', '--askink': 'contactText'}


def esc(x):
    x = '' if x is None else str(x)
    for a, b in (('&', '&amp;'), ('<', '&lt;'), ('>', '&gt;'), ('"', '&quot;'), ("'", '&#39;')):
        x = x.replace(a, b)
    return x


def https(u):
    assert str(u).startswith('https://'), f'links must start with https:// ({u})'
    return esc(u)


def join(items, fn):
    return ''.join(fn(x) for x in items)


def split(text):
    return [x.strip() for x in (text or '').split(',') if x.strip()]


def photo(path, widths, sizes):  # resized by Netlify Image CDN
    at = lambda w: f'/.netlify/images?url=/{path}&amp;w={w}'
    return f'src="{at(widths[-1])}" srcset="{", ".join(f"{at(w)} {w}w" for w in widths)}" sizes="{sizes}"'


def marquee(tag, id_, text, cls=''):
    t = esc(text)
    return (f'<{tag} id="{id_}" class="marq{cls}"><span class="sr">{t}</span>'
            f'<div aria-hidden="true">{f"""<i data-t="{t}"></i><span>·</span>""" * 10}</div></{tag}>')


def highlight(text):
    t = esc(text)
    for word in ('artists', 'labels', 'brands'):
        t = re.sub(r'\b%s\b' % word, f'<em>{word}</em>', t, count=1)
    return t


def hero(d):
    h = d['hero']
    stats = join(d['work']['stats'], lambda s: f'<div class="fig"><b>{esc(s["value"])}</b>{esc(s["label"])}</div>')
    return f'''<header class="band hero" id="hero">
  <h1 id="h-head">{esc(h["headline"])}</h1>
  <p id="h-intro">{highlight(h["intro"])}</p>
  <div class="ctas"><a class="btn" href="#contact">Start a project</a><a class="btn ghost" href="/work">See our work</a></div>
  <div class="after herostats" id="stats">{stats}</div>
</header>'''


def services(d):
    s = d['services']
    items = ''.join(
        f'<li><span class="n">{i:02d}</span><div><h3>{esc(x["title"])}</h3><div class="for">'
        f'{join(split(x["who"]), lambda w: f"<b>{esc(w)}</b>")}</div></div><p>{esc(x["text"])}</p></li>\n'
        for i, x in enumerate(s['items'], 1))
    return f'''<section id="services" aria-labelledby="svc-h">
  {marquee('h2', 'svc-h', s['title'])}
  <div class="band" style="padding-top:8px">
    <ol class="svc" id="svc">
{items}    </ol>
  </div>
</section>'''


def card(w):
    cover = f'<img {photo(w["cover"], [320, 640], "(max-width:900px) 90vw, 320px")} alt="{esc(w.get("coverAlt") or w["name"])}" width="640" height="640" loading="lazy">'
    did = join(split(w['did']), lambda x: f'<b>{esc(x)}</b>')
    res = join(w['results'], lambda x: f'<li>{esc(x)}</li>')
    listen = ''.join(
        f'<a class="listen" href="{https(w[k])}" target="_blank" rel="noopener" aria-label="Listen to {esc(w["name"])} on {n}">Listen on {n} ↗</a>'
        for k, n in (('listen', 'Apple Music'), ('spotify', 'Spotify')) if w.get(k))
    listen += join(w.get('socials', []), lambda s: f'<a class="listen" href="{https(s["url"])}" target="_blank" rel="noopener" aria-label="{esc(w["name"])} on {esc(s["platform"])}">{esc(s["platform"])} ↗</a>')
    return (f'<article class="card"><div class="cover art">{cover}</div><span class="kind">{esc(w["kind"])}</span>'
            f'<div class="who"><h3>{esc(w["name"])}</h3><p class="proj">{esc(w["projects"])}</p></div>'
            + (f'<div class="did">{did}</div>' if did else '') + (f'<ul class="res">{res}</ul>' if res else '')
            + (f'<div class="listens">{listen}</div>' if listen else '') + '</article>\n')


def work(d, page):
    w = d['work']
    after = '<p class="more"><a href="/work">See all our work →</a></p>' if page == 'home' else (
        f'<div class="lists"><div style="grid-column:1/-1"><h3>{esc(w["eventsTitle"])}</h3>'
        f'<div class="chips">{join(w["events"], lambda e: f"<span>{esc(e)}</span>")}</div></div></div>')
    return f'''<section class="work" id="work" aria-labelledby="work-h">
  {marquee('h2' if page == 'home' else 'h1', 'work-h', w['title'], ' light')}
  <p class="workintro">{esc(w["intro"])}</p>
  <div class="cards" id="cards">
{join(w["cards"], card)}  </div>
  {after}
</section>'''


def cabin(d, page):
    v = d['ventures']['items'][0]
    tag = 'h2' if page == 'home' else 'h1'
    social = join(v['socials'], lambda s: f'<a href="{https(s["url"])}" target="_blank" rel="noopener">{esc(s["platform"])} @{esc(s["url"].rstrip("/").split("/")[-1].lstrip("@"))} ↗</a>')
    left = (f'<div><{tag}>{esc(v["name"])}</{tag}><span class="vtag">{esc(v["tag"])}</span><p class="lead">{esc(v["about"])}</p>'
            f'<div class="links vsoc">{social}</div>')
    if page == 'home':
        left += f'<p class="more" style="padding:0;margin:14px 0 0"><a href="/hip-hop-cabin">More on {esc(v["name"])} →</a></p></div>'
        right = ''
    else:
        f = v['feature']
        left += '</div>'
        right = (f'<div class="pcol"><div class="feat"><span>{esc(f["label"])}</span><b>{esc(f["name"])}</b><p>{esc(f["text"])}</p></div>'
                 f'<h2 style="font-size:22px;margin-bottom:14px">{esc(v["partnersTitle"])}</h2><ul class="plist">'
                 + join(v['partners'], lambda p: f'<li><b>{esc(p["name"])}</b><span>{esc(p["when"])}</span></li>') + '</ul></div>')
    return f'''<section class="band hhc" id="ventures">
  <div class="wrap">
    <div class="grid venture" id="hip-hop-cabin">{left}{right}</div>
  </div>
</section>'''


def head(d, page):
    seo, url = d['seo']['pages'][page], SITE + PAGES[page][1]
    v = d['ventures']['items'][0]
    company = {'@type': 'Organization', '@id': SITE + '/#company', 'name': 'Savvy Yute', 'url': SITE + '/'}
    media = {'@type': 'Organization', '@id': SITE + '/hip-hop-cabin#media', 'name': v['name'], 'url': SITE + '/hip-hop-cabin',
             'foundingDate': '2020', 'description': v['about'], 'sameAs': [s['url'] for s in v['socials']]}
    if page == 'hip-hop-cabin':
        data = {**media, 'parentOrganization': company}
    else:
        data = {**company, 'logo': SITE + '/images/icon.png', 'foundingDate': '2021', 'email': d['contact']['email'],
                'areaServed': ['Lagos, Nigeria', 'Accra, Ghana'], 'description': d['seo']['pages']['home']['description'],
                'subOrganization': {k: media[k] for k in ('@type', '@id', 'name', 'url')}}
        if d['contact']['socials']:
            data['sameAs'] = [s['url'] for s in d['contact']['socials']]
    ld = json.dumps({'@context': 'https://schema.org', **data}, ensure_ascii=False).replace('</', '<\\/')
    t, desc = esc(seo['title']), esc(seo['description'])
    return f'''<title>{t}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="Savvy Yute">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{SITE}/{seo["image"]}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="192x192" href="/images/icon.png">
<link rel="apple-touch-icon" href="/images/icon.png">
<script type="application/ld+json">{ld}</script>'''


def nav(d, page):
    links = {'services': '#services' if page == 'home' else '/#services', 'work': '/work', 'ventures': '/hip-hop-cabin', 'contact': '#contact'}
    here = {'work': 'work', 'hip-hop-cabin': 'ventures'}.get(page)
    return join(d['header']['nav'], lambda n: f'<li><a href="{links[n["target"]]}"{" aria-current=page" if n["target"] == here else ""}>{esc(n["label"])}</a></li>')


def build(template, d, page):
    c, note = d['contact'], re.match(r'(.+?[.!?])\s+(.+)$', d['contact']['note'], re.S)
    assert not d['releases']['items'] and not d['roster']['items'] and not d['work']['projectArtists'], 'this section has no page yet'
    sections = {'home': lambda: [hero(d), services(d), work(d, page), cabin(d, page)],
                'work': lambda: [work(d, page)], 'hip-hop-cabin': lambda: [cabin(d, page)]}[page]()
    parts = {
        'HEAD': head(d, page), 'VIEW': page, 'TOP': '#top' if page == 'home' else '/', 'NAV': nav(d, page),
        'SECTIONS': '\n\n'.join(sections), 'ASKHEAD': esc(note[1]), 'ASKNOTE': esc(note[2]),
        'PICKS': join(d['services']['items'], lambda s: f'<label><input type="checkbox" value="{esc(s["title"])}">{esc(s["title"])}</label>'),
        'LOCATIONS': esc(c['locations']), 'EMAIL': esc(c['email']),
        'SOCIALS': f'<div class="extra"><div class="links socials">{join(c["socials"], lambda s: f"""<a href="{https(s["url"])}" target="_blank" rel="noopener">{esc(s["platform"])} ↗</a>""")}</div></div>' if c['socials'] else '',
        # older links used /#work and /#hip-hop-cabin
        'REDIRECT': "if(['#work','#hip-hop-cabin'].includes(location.hash))location.replace('/'+location.hash.slice(1));\n" if page == 'home' else '',
    }
    html = template.replace('/*COLOURS*/', ''.join(f'{k}:{d["theme"]["colors"][v]};' for k, v in COLOURS.items()))
    html = re.sub(r'<!--([A-Z]+)-->', lambda m: parts[m[1]], html)
    return html


if __name__ == '__main__':
    data = json.loads((ROOT / 'content/site.json').read_text(encoding='utf-8'))
    tpl = (ROOT / 'tools/template.html').read_text(encoding='utf-8')
    stale = []
    for page, (name, _) in PAGES.items():
        out, new = ROOT / name, build(tpl, data, page)
        if not out.exists() or out.read_text(encoding='utf-8') != new:
            stale.append(name)
            if '--check' not in sys.argv:
                out.write_text(new, encoding='utf-8')
    if '--check' in sys.argv:
        sys.exit(f'out of date: {", ".join(stale)}. Run python3 tools/build.py' if stale else 0)
    print('updated: ' + ', '.join(stale) if stale else 'already up to date')
