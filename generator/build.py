#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""Build Lokalo v5 from index.html (Polish source) + i18n.py + the old site's SEO heads.
Usage: build.py            -> dist/ (production tree)
       build.py --preview  -> dist_preview/ (claude.ai artifact tree, relative links, form inert)
"""
import glob, html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n import *

ROOT = os.path.dirname(os.path.abspath(__file__))
OLD = f'{ROOT}/old'   # optional: SEO heads / legal pages of a previous site version
HAVE_OLD = os.path.isdir(OLD)
PREVIEW = '--preview' in sys.argv
OUT = f'{ROOT}/../site_preview' if PREVIEW else f'{ROOT}/../site'
VER = 'v5c'
# GSAP / ScrollTrigger are loaded from a CDN (not bundled: GreenSock license, see THIRD_PARTY.md)
GSAP_CDN = 'https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist'
SITE = 'https://lokalo.earlyedge.cc'
SWITCH = {'pl': 'Język', 'en': 'Language', 'de': 'Sprache', 'fr': 'Langue'}
PL_WA = 'https://wa.me/0000000000?text=Dzie%C5%84%20dobry%2C%20interesuje%20mnie%20strona%20od%20Lokalo'

def read(p):
    with open(p, encoding='utf8') as f:
        return f.read()

def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf8') as f:
        f.write(s)
    os.replace(p + '.tmp', p)

src = read(f'{ROOT}/index.html')
css = re.search(r'<style>(.*?)</style>', src, re.S).group(1)
js = re.search(r'<script src="https://unpkg\.com/lenis[^>]*></script>\s*<script>(.*?)</script>', src, re.S).group(1)
body = src[src.index('</style>') + 8:src.index('<script id="lokalo-cfg">')].strip()
plcfg = re.search(r'<script id="lokalo-cfg">window\.LOKALO=(\{.*?\});</script>', src, re.S).group(1)

def wa_url(lang):
    if lang == 'pl' or not HAVE_OLD:
        return PL_WA
    return re.search(r'https://wa\.me/[^"]+', read(f'{OLD}/{lang}/index.html')).group(0).replace('&amp;', '&')

def translate(s, lang):
    if lang == 'pl':
        return s
    idx = LANGS.index(lang)
    rows = sorted(T, key=lambda r: -len(r[0]))
    for n, r in enumerate(rows):
        if r[0] not in s:
            raise SystemExit(f'PAIR NOT FOUND: {r[0][:70]!r}')
        s = s.replace(r[0], f'\x00{n}\x01')
    return re.sub(r'\x00(\d+)\x01', lambda m: rows[int(m.group(1))][idx], s)

def old_head(path, lang, home=False):
    s = read(path)
    h = s[s.index('<head>') + 6:s.index('</head>')]
    keep = re.findall(r'<title>.*?</title>|<meta\b[^>]*>|<link\b[^>]*>|<script[^>]*ld\+json[^>]*>.*?</script>', h, re.S)
    out = []
    for t in keep:
        if t.startswith('<meta') and ('charset' in t or 'name="viewport"' in t):
            continue
        if t.startswith('<link') and not re.search(r'rel="(canonical|alternate)"', t):
            continue
        out.append(t)
    r = '\n'.join(out)
    if home:
        r = r.replace('assets/img/og.jpg"', f'assets/img/og-{lang}.jpg"')
        r = r.replace(BUSINESS_DESC[lang][0], BUSINESS_DESC[lang][1])
    return r

def lang_nav(lang, cur_path, depth_links):
    links = ''.join(f'<a href="{depth_links[l]}" hreflang="{l}" lang="{l}"{" aria-current=\"true\"" if l == lang else ""}>{l.upper()}</a>' for l in LANGS)
    return f'<nav class="lang" aria-label="{SWITCH[lang]}">{links}</nav>'

def lang_dd(lang, ln):
    caret = '<svg viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m1.500 3.500 3.500 3.500 3.500-3.500"/></svg>'
    return f'<div class="lang-dd"><button class="lang-cur" type="button" aria-haspopup="true" aria-label="{SWITCH[lang]}: {lang.upper()}">{lang.upper()}{caret}</button>{ln}</div>'

def seo_row():
    return '<div class="wrap foot-seo">' + ''.join(f'<a href="{u}">{t}</a>' for u, t in SEO_LINKS) + '</div>\n  '

def head_open(lang, extra):
    v = VARS[lang]
    sty = ';'.join(f'{k}:{x}' for k, x in v.items())
    return f'''<!doctype html><html lang="{lang}" style="{sty}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#12101f">
{extra}'''

def preloads(a):
    return f'<link rel="preload" as="font" type="font/woff2" crossorigin href="{a}fonts/saira-var-latin.woff2">'

def cfg(lang):
    if lang == 'pl':
        return plcfg.replace('lead:null', 'lead:' + ('null' if PREVIEW else '"/lokalo/lead"'))
    d = dict(CFG[lang])
    d['lead'] = None if PREVIEW else '/lokalo/lead'
    return json.dumps(d, ensure_ascii=False, separators=(',', ':'))

def home(lang):
    b = translate(body, lang)
    if PREVIEW:
        here = lambda l: ('' if l == 'pl' else f'{l}/index.html') if lang == 'pl' else ('../index.html' if l == 'pl' else f'../{l}/index.html')
        links = {l: (here(l) or 'index.html') for l in LANGS}
        asset = 'assets/v5/' if lang == 'pl' else '../assets/v5/'
    else:
        links = {l: f'/{l}/' for l in LANGS}
        asset = '/assets/v5/'
    ln = lang_nav(lang, None, links)
    b = b.replace('<!--LANG-->', lang_dd(lang, ln)).replace('<!--LANGM-->', ln)
    b = b.replace(PL_WA, wa_url(lang))
    b = b.replace('name="lang" value="pl"', f'name="lang" value="{lang}"')
    b = b.replace(f'{SITE}/pl/', f'{SITE}/{lang}/')
    if not PREVIEW:
        b = re.sub(rf'href="{SITE}(/{lang}/(?:privacy|imprint)\.html)" target="_blank" rel="noopener"', r'href="\1"', b)
    if lang == 'en' and HAVE_OLD:
        b = b.replace('<span class="foot-w gilt"', seo_row() + '<span class="foot-w gilt"')
    scripts = (f'<script>window.LOKALO={cfg(lang)};</script>\n'
               f'<script defer src="{GSAP_CDN}/gsap.min.js"></script>\n<script defer src="{GSAP_CDN}/ScrollTrigger.min.js"></script>\n'
               f'<script defer src="{asset}lenis.min.js"></script>\n<script defer src="{asset}site.js?v={VER}"></script>')
    if PREVIEW and lang == 'pl':  # artifact page: the host supplies the document skeleton
        h = f'<title>Lokalo</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<script>document.documentElement.classList.add("js")</script>\n<link rel="stylesheet" href="{asset}site.css?v={VER}">'
        return f'{h}\n{b}\n{scripts}\n'
    meta = old_head(f'{OLD}/{lang}/index.html', lang, home=True) if (HAVE_OLD and not PREVIEW) else f'<title>Lokalo {lang.upper()}</title>'
    extra = (f'{meta}\n<link rel="icon" href="/assets/img/favicon.svg?v={VER}" type="image/svg+xml">\n' if not PREVIEW else f'{meta}\n')
    extra += f'<script>document.documentElement.classList.add("js")</script>\n{preloads(asset)}\n<link rel="stylesheet" href="{asset}site.css?v={VER}"></head><body>'
    return f'{head_open(lang, extra)}\n{b}\n{scripts}\n</body></html>\n'

def subpage(path, rel, lang, lang_links):
    s = read(path)
    m = re.search(r'<main\b[^>]*>(.*)</main>', s, re.S).group(1).strip()
    if rel.endswith('privacy.html'):
        if COOKIE_OLD[lang] not in m:
            raise SystemExit('cookie text missing in ' + rel)
        m = m.replace(COOKIE_OLD[lang], COOKIE_NEW[lang])
    cut = min(i for i in (m.find('<h2'), m.find('<dl')) if i >= 0)
    top, rest = m[:cut], m[cut:]
    x = SHELL[lang]
    ln = lang_nav(lang, None, lang_links)
    nav = ''.join(f'<a href="/{lang}/#{k}">{x[k]}</a>' for k in ('work', 'services', 'process', 'pricing', 'faq'))
    a = '/assets/v5/'
    extra = (old_head(path, lang) + f'\n<link rel="icon" href="/assets/img/favicon.svg?v={VER}" type="image/svg+xml">\n{preloads(a)}\n'
             f'<link rel="stylesheet" href="{a}site.css?v={VER}"><link rel="stylesheet" href="{a}sub.css?v={VER}"></head><body class="sub-page">')
    wa_icon = re.search(r'<a id="wafab".*?(<svg.*?</svg>)</a>', body, re.S).group(1)
    seo = seo_row() if lang == 'en' else ''
    return f'''{head_open(lang, extra)}
<a class="skip" href="#main">{x['skip']}</a>
<header class="nav" id="nav"><div class="nav-in">
<a class="logo" href="/{lang}/" aria-label="{x['home']}"><span class="plate">Lokalo</span></a>
<nav class="menu" aria-label="{x['nav']}">{nav}</nav>
<div class="nav-r">{lang_dd(lang, ln)}<a class="btn" href="/{lang}/#contact"><span class="btn-t" data-t="{x['quote']}"><span>{x['quote']}</span></span></a><button class="burger" id="burger" aria-label="Menu" aria-expanded="false" aria-controls="mmenu"><i></i><i></i></button></div>
</div></header>
<nav class="mmenu" id="mmenu" aria-label="{x['mnav']}">{nav}<a href="/{lang}/#contact">{x['contact']}</a>{ln}</nav>
<main id="main">
<header class="sub-hero"><div class="sub-in">{top}</div></header>
<div class="sub-body"><div class="sub-in">{rest}</div></div>
</main>
<footer class="foot"><div class="wrap foot-n"><p>© 2026 Lokalo. {x['rights']}</p><div>{nav}<a href="/{lang}/privacy.html">{x['privacy']}</a><a href="/{lang}/imprint.html">{x['imprint']}</a></div></div>
{seo}<span class="foot-w gilt" aria-hidden="true">Lokalo</span></footer>
<a id="wafab" href="{wa_url(lang)}" target="_blank" rel="noopener" aria-label="{x['wa']}">{wa_icon}</a>
<script defer src="{a}sub.js?v={VER}"></script>
</body></html>
'''

def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    a = f'{OUT}/assets/v5'
    os.makedirs(a + '/fonts')
    for f in glob.glob(f'{ROOT}/vendor/fonts/*.woff2'):
        shutil.copy(f, a + '/fonts/')
    for f in glob.glob(f'{ROOT}/vendor/js/*.js'):
        shutil.copy(f, a)
    extra_css = '''
.foot-seo{display:flex;flex-wrap:wrap;gap:6px 22px;margin-top:14px;font-size:14px;opacity:.8}.foot-seo a{text-decoration:none}.foot-seo a:hover{color:var(--gilt)}
'''
    write(f'{a}/site.css', read(f'{ROOT}/vendor/fonts.css') + css + extra_css)
    write(f'{a}/site.js', js)
    shutil.copy(f'{ROOT}/sub.css', a)
    shutil.copy(f'{ROOT}/sub.js', a)
    for l in LANGS:
        target = f'{OUT}/index.html' if PREVIEW and l == 'pl' else f'{OUT}/{l}/index.html'
        write(target, home(l))
    if PREVIEW:
        return
    img = f'{OUT}/assets/img'
    os.makedirs(img)
    write(f'{img}/favicon.svg', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="32" height="32"><rect width="32" height="32" rx="6" fill="#2c3a9e"/><rect x="2.500" y="2.500" width="27" height="27" rx="4" fill="none" stroke="#f6f7f2" stroke-width="1.4"/><path d="M11.500 8.500v15h10" fill="none" stroke="#f6f7f2" stroke-width="3.400" stroke-linecap="square"/></svg>\n')
    if not HAVE_OLD:
        print('built', OUT, '(standalone: no old/ tree, subpages and SEO extras skipped)')
        return
    shutil.copy(f'{OLD}/assets/img/og.jpg', img)
    for l in LANGS:
        for n in ('privacy', 'imprint'):
            rel = f'{l}/{n}.html'
            write(f'{OUT}/{rel}', subpage(f'{OLD}/{rel}', rel, l, {x: f'/{x}/{n}.html' for x in LANGS}))
    for p in glob.glob(f'{OLD}/en/areas/*/index.html') + glob.glob(f'{OLD}/en/industries/*/index.html'):
        rel = os.path.relpath(p, OLD)
        write(f'{OUT}/{rel}', subpage(p, rel, 'en', {x: f'/{x}/' for x in LANGS}))
    for f in ('robots.txt', 'googlef6cfc331de1d4525.html'):
        shutil.copy(f'{OLD}/{f}', OUT)
    write(f'{OUT}/sitemap.xml', re.sub(r'<lastmod>[^<]+</lastmod>', '<lastmod>2026-10-31</lastmod>', read(f'{OLD}/sitemap.xml')))
    write(f'{OUT}/index.html', read(f'{OLD}/index.html').replace('favicon.svg?v=v4h-wa-ct', f'favicon.svg?v={VER}'))
    print('built', OUT, sum(len(fs) for _, _, fs in os.walk(OUT)), 'files')

def check():
    """Fail on Polish left on a foreign page or on PL text not covered by the table."""
    tagless = lambda h: re.sub(r'<[^>]+>', '\n', re.sub(r'<script.*?</script>|<style.*?</style>', '', h, flags=re.S))
    bad = 0
    for l in ('en', 'de', 'fr'):
        t = read(f'{OUT}/{l}/index.html')
        t = html.unescape(tagless(t[t.index('<body>'):]))
        for line in {x.strip() for x in t.split('\n') if x.strip()}:
            if re.search(r'[ąćęłńśźżĄĆĘŁŃŚŹŻ]', line) or line in {r[0] for r in T if r[LANGS.index(l)] != r[0]}:
                print('LEFTOVER', l, repr(line[:90]))
                bad += 1
    print('leftover lines:', bad)
    return bad

main()
if check():
    sys.exit(1)
