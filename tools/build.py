#!/usr/bin/env python3
"""Copy content/site.json into index.html so the first paint is already complete.

Run after every edit to content/site.json:   python3 tools/build.py
Check only (exit 1 if out of date):          python3 tools/build.py --check
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE, DATA = ROOT / 'index.html', ROOT / 'content' / 'site.json'
NAV_TARGETS = {'ventures': 'hip-hop-cabin', 'releases': 'work', 'roster': 'work'}


def esc(x):  # same escaping as esc() in index.html
    x = '' if x is None else str(x)
    for a, b in (('&', '&amp;'), ('<', '&lt;'), ('>', '&gt;'), ('"', '&quot;'), ("'", '&#39;')):
        x = x.replace(a, b)
    return x


def intro(text):  # same highlighting as render() in index.html
    t = re.sub(r'\b(artists|labels|brands)\b', r'<em>\1</em>', esc(text), count=1, flags=re.I)
    for word in ('labels', 'brands'):
        t = re.sub(r'(</em>[^<]*?)\b(%s)\b' % word, r'\1<em>\2</em>', t, count=1, flags=re.I)
    return t


def fill(html, tag, id_, inner):
    pat = re.compile(r'(<%s\b[^>]*\bid="%s"[^>]*>).*?(</%s>)' % (tag, id_, tag), re.S)
    html, n = pat.subn(lambda m: m[1] + inner + m[2], html)
    assert n == 1, f'expected one <{tag} id="{id_}">, found {n}'
    return html


def build(html, d):
    nav = ''
    for n in d['header']['nav']:
        h = esc(NAV_TARGETS.get(n['target'], n['target'] or 'top'))
        nav += f'<li><a href="#{h}" data-h="{h}">{esc(n["label"])}</a></li>'
    html = fill(html, 'ul', 'navlist', nav)
    html = fill(html, 'h1', 'h-head', esc(d['hero']['headline']))
    html = fill(html, 'p', 'h-intro', intro(d['hero']['intro']))
    stats = ''.join(f'<div class="fig"><b>{esc(s["value"])}</b>{esc(s["label"])}</div>' for s in d['work']['stats'])
    # the figures contain <div>s, so match up to </header> instead of the first </div>
    html, n = re.subn(r'(<div class="after herostats" id="stats">).*?(</div>\s*</header>)',
                      lambda m: m[1] + stats + m[2], html, flags=re.S)
    assert n == 1, 'stats block not found'
    lines = html.split('\n')
    at = [i for i, l in enumerate(lines) if l.startswith('SITE={"theme"')]
    assert len(at) == 1, 'SITE line not found'
    line = lines[at[0]]
    _, end = json.JSONDecoder().raw_decode(line[5:])
    lines[at[0]] = 'SITE=' + json.dumps(d, ensure_ascii=False).replace('</', '<\\/') + line[5 + end:]
    return '\n'.join(lines)


if __name__ == '__main__':
    old = PAGE.read_text(encoding='utf-8')
    new = build(old, json.loads(DATA.read_text(encoding='utf-8')))
    if '--check' in sys.argv:
        sys.exit('index.html is out of date: run python3 tools/build.py' if new != old else 0)
    PAGE.write_text(new, encoding='utf-8')
    print('index.html updated' if new != old else 'index.html already up to date')
