import json, html, os, re, zipfile
import xml.etree.ElementTree as ET

# ---------------------------------------------------------------- Texts from the Excel sheet
# tools/teksten.xlsx: column A is the ID (home.guitar, case.ikea.brief, contact.email, …), column F "Jouw tekst".
# A filled-in F overrides the text written in this file. Read with the standard library, no extra packages.
def read_texts(path='teksten.xlsx'):
    if not os.path.exists(path): return {}
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as z:
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', ns):
                shared.append(''.join(t.text or '' for t in si.iter('{%s}t' % ns['m'])))
        wb = ET.fromstring(z.read('xl/workbook.xml'))
        rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        rid = next(s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
                   for s in wb.find('m:sheets', ns) if s.get('name') == 'Teksten')
        target = next(r.get('Target') for r in rels if r.get('Id') == rid).lstrip('/')
        sheet = ET.fromstring(z.read(target if target.startswith('xl/') else 'xl/' + target))
    def val(c):
        if c is None: return ''
        if c.get('t') == 's': return shared[int(c.find('m:v', ns).text)]
        if c.get('t') == 'inlineStr': return ''.join(t.text or '' for t in c.iter('{%s}t' % ns['m']))
        v = c.find('m:v', ns); return v.text if v is not None and v.text else ''
    out = {}
    for row in sheet.iter('{%s}row' % ns['m']):
        cells = {re.match(r'[A-Z]+', c.get('r')).group(0): c for c in row.findall('m:c', ns)}
        key, text = val(cells.get('A')).strip(), val(cells.get('F')).strip()
        if '.' in key and text: out[key] = text
    return out
TEXT = read_texts()
USED = {}   # every text ID this build uses, with the text written in this file (for the Excel sync at the end)
def tx(key, default):
    """The Excel text for key (HTML-escaped), or the default written in this file."""
    USED.setdefault(key, default)
    return html.escape(TEXT[key], quote=False) if key in TEXT else default
EMAIL = TEXT.get('contact.email', 'hello@example.com'); USED['contact.email'] = 'hello@example.com'
USED['contact.linkedin'] = 'https://www.linkedin.com/in/nickycorrelje/'
# LinkedIn profile. The Excel row contact.linkedin overrides it.
LINKEDIN = TEXT.get('contact.linkedin', 'https://www.linkedin.com/in/nickycorrelje/')
# The LinkedIn "in" mark in one colour (LinkedIn allows the logo in black / one colour when it links to a profile).
ICON_LINKEDIN = ('<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="currentColor">'
                 '<path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg>')

H1 ="I'm Nicky. I combine <span class=\"tip\" tabindex=\"0\" data-tip=\"Currently at IKEA\">design and behavioural science</span> to make sustainable decisions easier."

# Phones go to the mobile version (mobile.html), on the same page: case-adidas.html → mobile.html?p=case-adidas.html.
# Only small touch screens; desktop stays as it is. Add ?desktop to any address to stay on the desktop version
# (remembered on that device), ?mobile to go back to being sent to the mobile version.
TO_MOBILE = ('<script>(function(){var q=location.search,s=window.localStorage;'
             'try{if(/[?&]desktop\\b/.test(q))s.setItem("da-desktop","1");if(/[?&]mobile\\b/.test(q))s.removeItem("da-desktop");'
             'if(s.getItem("da-desktop"))return}catch(e){}'
             'if(!matchMedia("(max-width:600px) and (pointer:coarse)").matches)return;'
             'var f=location.pathname.split("/").pop()||"index.html";'
             'location.replace("mobile.html?p="+encodeURIComponent(f+q.replace(/[?&](desktop|mobile)\\b/g,"").replace(/^&/,"?")+location.hash))})()</script>')

# The favicon: my pixel head (made by tools/make-favicon.py from assets/head.png).
FAVICON = '<link rel="icon" href="favicon.ico" sizes="any"><link rel="icon" type="image/png" href="assets/favicon-32.png"><link rel="apple-touch-icon" href="apple-touch-icon.png">'

def page(title, body, world=None):
    wd = f'<script type="application/json" id="world-data">{json.dumps(world)}</script>\n' if world else ''
    scripts = wd + '<script src="js/game.js"></script>\n<script src="js/config.js"></script>\n<script src="js/home.js"></script>\n<script src="js/tip.js"></script>\n<script src="js/router.js"></script>'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{TO_MOBILE}
<title>{html.escape(title)} – Nicky's Desktop Adventures</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Silkscreen:wght@400;700&family=Catamaran:wght@400;600;700;800&display=swap" rel="stylesheet">
{FAVICON}
<link rel="stylesheet" href="css/site.css">
</head>
<body>
<div class="page"><div class="wrap">
<header class="site-header">
<a class="logo" href="index.html"><img src="assets/head.png" alt="">Nicky Correljé</a>
<a class="btn" href="project.html">About this project</a>
</header>
<h1 class="headline">{H1}</h1>
{body}
<footer class="site-footer">
<span class="talk">Let's talk.</span>
<span class="links"><a class="btn" href="mailto:{html.escape(EMAIL)}">Email me</a><a class="btn icon" href="{html.escape(LINKEDIN)}" target="_blank" rel="noopener" aria-label="LinkedIn" title="LinkedIn">{ICON_LINKEDIN}</a></span>
<small>© 2026 Nicky Correljé</small>
</footer>
</div></div>
{scripts}
</body>
</html>
'''

ICON_WORLD = ('<svg aria-hidden="true" width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linejoin="miter">'
              '<path d="M2 5 L8 3 L14 5 L20 3 V17 L14 19 L8 17 L2 19 Z"></path><path d="M8 3 V17 M14 5 V19"></path></svg>')
ICON_LIST = ('<svg aria-hidden="true" width="22" height="22" viewBox="0 0 22 22" fill="currentColor"><rect x="2" y="4" width="4" height="4"></rect>'
             '<rect x="9" y="5" width="11" height="2.5"></rect><rect x="2" y="9" width="4" height="4"></rect><rect x="9" y="10" width="11" height="2.5"></rect>'
             '<rect x="2" y="14" width="4" height="4"></rect><rect x="9" y="15" width="11" height="2.5"></rect></svg>')
WORLD_PAGE = {'About': 'index.html', 'Work': 'work.html'}           # About = my personal world (Utrecht)
LIST_PAGE = {'About': 'about-list.html', 'Work': 'work-list.html'}

def nav(active, view='world'):
    """Menu (About / Work) plus the map / list switch on the right. In the list view the menu stays in the list view."""
    # active=None: a page outside the two worlds (About this project). Nothing in the menu is lit up and the
    # switch leads to the start of each view: Utrecht for the world, the work list for the list.
    pages = LIST_PAGE if view == 'list' else WORLD_PAGE
    # In the list view the cases come first: Work before About, and the list switch always lands on the work list.
    order = ('Work', 'About') if view == 'list' else ('About', 'Work')
    items = ''.join(f'<a href="{pages[l]}"{" class=on aria-current=page" if l == active else ""}>{l}</a>' for l in order)
    list_href = LIST_PAGE[active] if view == 'list' and active else LIST_PAGE['Work']
    switch = (f'<span class="views" role="group" aria-label="View">'
              f'<a href="{WORLD_PAGE.get(active, "index.html")}" aria-label="World view" title="World view"{" class=on aria-current=page" if view == "world" and active else ""}>{ICON_WORLD}</a>'
              f'<a href="{list_href}" aria-label="List view" title="List view"{" class=on aria-current=page" if view == "list" and active else ""}>{ICON_LIST}</a></span>')
    return f'<nav class="menu" aria-label="Main">{items}{switch}</nav>'

def window(title, active, stage, aside, fit=False, view='world'):
    body_cls = 'window-body list-body' if view == 'list' else 'window-body' + (' fit' if fit else '')
    return f'''<div class="window">
<div class="titlebar"><span class="dots" aria-hidden="true"><i></i><i></i></span><span class="title">{html.escape(title)}</span></div>
{nav(active, view)}
<div class="{body_cls}">
{stage}
{aside}
</div>
</div>'''

def pill(text, href, left, top, cls=''):
    return f'<a class="pill {cls}" href="{href}" style="left:{left}%;top:{top}%">{text}</a>'
def soon(left, top):
    """A building that is not open yet: a dashed label instead of a door."""
    return f'<span class="pill soon" style="left:{left}%;top:{top}%">Opening soon</span>'
# Rooms that are closed for now: no door on the map, and their case pages do not link into the game.
CLOSED = {'room-case.html', 'room-adidas.html', 'room-swifty.html', 'room-pledge.html'}
def sign(text, left, top, color='#fff'):
    return f'<span class="sign" style="left:{left}%;top:{top}%;color:{color}">{text}</span>'

def stage(img, alt, inner, w=320, h=224):
    return f'''<div class="stage" id="stage" role="application" aria-label="Walk with the arrow keys" style="aspect-ratio:{w}/{h}">
<img class="world" src="assets/{img}" alt="{html.escape(alt)}">
{inner}
<div class="hero" id="hero" role="img" aria-label="Nicky, walking"></div>
</div>'''

def pcard(title, badge, desc, href=None, feature=False):
    cls = 'card' + (' feature' if feature else '')
    b = f'<span class="badge">{badge}</span>' if badge else ''
    inner = f'<div class="card-head"><strong>{title}</strong>{b}</div><span class="desc">{desc}</span>'
    return f'<a class="{cls}" href="{href}">{inner}</a>' if href else f'<div class="{cls}">{inner}</div>'

# ---------------------------------------------------------------- Utrecht (start)
START = dict(
    w=320, h=224, bubble='above',
    spawns={'default': [148, 150, 'down'], 'klimhal': [65, 112, 'down'], 'home': [209, 114, 'down'], 'work': [148, 168, 'up']},
    solid=[[24, 72, 76, 50], [196, 60, 50, 64], [268, 38, 24, 98], [0, 184, 146, 24], [176, 184, 144, 24]]
          + [[tx + 2, ty + 6, 9, 10] for tx, ty in [(4,20),(34,30),(8,52),(110,40),(118,92),(150,20),(186,22),(252,14),(300,100),(6,156),(56,160),(110,156),(208,158),(262,160),(298,150),(14,208),(60,210),(240,212),(290,210)]],
    doors=[[67, 122, 20, 10, 'room-klimhal.html'], [211, 124, 20, 10, 'room-home.html'], [146, 212, 30, 12, 'work.html?from=utrecht']],
)
start_stage = stage('world-start.png',
  'Pixel-art Utrecht: a climbing hall on the left, my canal house on the right and the Dom tower. A canal with a bridge at the bottom leads to my work.',
  sign('CLIMBING GYM', 19.4, 34.2) + pill('Enter →', 'room-klimhal.html', 24, 55.8) + pill('Enter →', 'room-home.html', 69.1, 58)
  + '<span class="pill soon" style="left:87.2%;top:61%;background:var(--cream);color:var(--ink);border:2px solid var(--ink);border-style:solid">Utrecht based</span>'
  + pill('Go to work ↓', 'work.html?from=utrecht', 50, 88)
  # The red dog peeks out of a window of my house now and then, first bottom left, then top right (.peek in site.css).
  + '<div class="peek p1" aria-hidden="true"><i></i></div><div class="peek p2" aria-hidden="true"><i></i></div>'
  + '<div class="bubble" id="bubble">' + tx('bubble.utrecht', 'Hi, I\'m Nicky! Walk into my home or the climbing hall to get to know me. Or cross the bridge to see my work.') + '</div>')
start_aside = '''<aside class="aside" aria-label="Places">
<div class="aside-head"><h2>Places</h2></div>
''' + pcard('Home', 'Enter', tx('place.home', 'Check out my cosy home and get to know me better.'), 'room-home.html', True) \
    + pcard('Climbing gym', 'Enter', tx('place.klimhal', 'The place I go to most in my free time. Go in and meet a few of my climbing buddies.'), 'room-klimhal.html') \
    + pcard('Utrecht based', '', tx('place.utrecht', 'The city I have called home for over 10 years already.')) \
    + pcard('Go to work', '', 'The bridge at the bottom leads across the canal to my work.', 'work.html?from=utrecht') \
    + '<span class="hint">Walk with the arrow keys or W A S D. Doors lead inside.</span></aside>'
open('../index.html', 'w').write(page('Utrecht', window('Get to know me', 'About', start_stage, start_aside), START))

# ---------------------------------------------------------------- Work
WORK = dict(
    w=320, h=288, bubble='right',
    spawns={'default': [148, 70, 'down'], 'utrecht': [148, 70, 'down'], 'mclaren': [44, 206, 'down'], 'adidas': [99, 206, 'down'],
            'swifty': [194, 206, 'down'], 'ikea': [252, 124, 'down'], 'pledge': [43, 102, 'down']},
    solid=[[10, 66, 90, 46], [218, 66, 92, 68], [30, 172, 52, 42], [88, 174, 46, 40], [184, 174, 44, 40], [0, 34, 146, 22], [176, 34, 144, 22]]
          + [[tx + 2, ty + 6, 9, 10] for tx, ty in [(110,76),(122,118),(190,80),(196,122),(4,126),(8,176),(250,178),(290,182),(236,194),(300,126),(8,252),(60,256),(110,258),(206,256),(262,256),(298,252),(4,6),(60,8),(100,10),(200,8),(240,6),(290,12),(30,16)]],
    # McLaren, adidas, Swifty and the Climate Pledge are closed for now (CLOSED below): no door, "Opening soon" on the map.
    doors=[[254, 134, 20, 10, 'room-ikea.html'], [146, 30, 30, 14, 'index.html?from=work']],
)
work_inner = (sign('MCLAREN', 17.5, 61.5, '#2b2433') + sign('ADIDAS', 34.7, 62.2) + sign('SWIFTY', 64.4, 62.2) + sign('IKEA', 82.5, 29.5, '#0058a3') + sign('CLIMATE PLEDGE ARENA', 17.2, 32.3)
  + soon(17.5, 75) + soon(34.7, 75) + soon(64.4, 75)
  + pill('Enter →', 'room-ikea.html', 82.5, 48.1) + soon(17.2, 40.6)
  + '<a class="sign-link" href="index.html?from=work" aria-label="To Utrecht" style="left:59%;top:19.5%"><span class="plate">Utrecht <span>↑</span></span><span class="post"></span></a>'
  + '<span class="flag" style="left:70.3%;top:18.1%"></span><span class="flag" style="left:95.3%;top:18.1%"></span>'
  + '<div class="bubble" id="bubble">' + tx('bubble.work', 'My work from the last couple of years. Walk into a building!') + '</div>')
work_stage = stage('world-work.png', 'Pixel-art work world: Utrecht across a canal, then below the bridge the Climate Pledge Arena, a McLaren showroom, an adidas store, the Swifty bar and a big blue IKEA box.', work_inner, 320, 288)
skills = [('plant', 'var(--green-tint)', 'Immersing in new topics', 'Desk research, interviews, experts.'),
          ('sneaker', 'var(--peach)', 'Mapping behaviours', 'Which behaviour to change, and why.'),
          ('headphones', 'var(--rose)', 'Capturing ideas', 'Workshops that turn heads into shared ideas.'),
          ('leaf', 'var(--sky)', 'Designing interventions', 'Products, services, small nudges.'),
          ('scissors', 'var(--peach)', 'Making the intangible tangible', 'Sketches, flows and prototypes.'),
          ('spool', 'var(--green-tint)', 'Making the complex simple', 'Untangling rules into clear structures.')]
work_aside = '<aside class="aside tight" aria-label="My skills"><div class="aside-head"><h2>In my backpack</h2></div>' + ''.join(
    f'<div class="skill"><span class="ico" style="background:{bg}"><img src="assets/icon-{ic}.png" alt=""></span><span><strong>{t}</strong><small>{d}</small></span></div>' for ic, bg, t, d in skills) + '</aside>'
open('../work.html', 'w').write(page('Work', window('My work', 'Work', work_stage, work_aside), WORK))


# ---------------------------------------------------------------- Rooms with collectables (Home, Klimhal)
def hot(key, label, left, top, on=False):
    # The label is dark; only the hotspot of the item you are looking at is green (class "on", kept in step by js/home.js).
    return (f'<button class="hot{" on" if on else ""}" type="button" data-item="{key}" aria-label="{label}" style="left:{left}%;top:{top}%">'
            f'<span class="ring"></span><span class="dot"></span><span class="lab">{label}</span></button>')

# Now spinning: a fixed record in the Records card (no live last.fm feed). Excel ID home.spinning.
SPIN = ('<div class="spin on" id="spin"><img src="assets/icon-vinyl.png" alt="">'
        '<span><small>Now spinning</small><strong>' + tx('home.spinning', 'Hayley Williams – Love Me Different') + '</strong></span></div>')

def room(items, title, kind, world, img, alt, stage_extra, bubble, aside_title, back, extras=None, hotspot_first_green=True):
    extras = extras or {}
    inner = stage_extra + ''.join(hot(k, l, hs[0], hs[1], hotspot_first_green and i == 0) for i, (k, l, ic, hs, t) in enumerate(items))
    inner += back + f'<div class="bubble" id="bubble">{bubble}</div>'
    st = stage(img, alt, inner)
    tiles = ''.join(f'<button class="tile{" on" if i==0 else ""}" type="button" data-item="{k}" aria-pressed="{"true" if i==0 else "false"}"><img src="assets/icon-{ic}.png" alt=""><span>{l}</span></button>' for i, (k, l, ic, hs, t) in enumerate(items))
    details = ''.join(f'<div class="detail" data-item="{k}"{"" if i==0 else " hidden"}><strong>{l}</strong><p>{t}</p>{extras.get(k, "")}</div>' for i, (k, l, ic, hs, t) in enumerate(items))
    aside = (f'<aside class="aside" aria-label="{aside_title}"><div class="aside-in"><div class="aside-head"><h2>{aside_title}</h2></div>'
             f'<div class="tiles" tabindex="0" aria-label="Collectables">{tiles}</div><div class="detail-card">{details}</div></div></aside>')
    return window(title, 'About', st, aside, True)

# Home
HOME = dict(
    w=320, h=224, bubble='right',
    spawns={'default': [152, 176, 'up'], 'start': [154, 104, 'down']},
    solid=[[0, 0, 320, 84], [124, 62, 62, 40], [98, 70, 18, 26], [233, 70, 72, 37], [6, 80, 25, 49], [12, 134, 83, 51], [256, 144, 50, 76], [176, 160, 20, 14]],
    doors=[[132, 214, 56, 10, 'index.html?from=home']],
)
home_items = [  # key, label, icon, hotspot (left, top), text
 ('records', 'Records', 'vinyl', (47.8, 29.0), 'I own a (very) small vinyl collection.'),
 ('guitar', 'Guitar', 'guitar', (33.1, 41.1), '[WRITE 1–2 SENTENCES: the guitar.]'),
 ('camera', 'Camera', 'camera', (60.9, 10.7), '[WRITE 1–2 SENTENCES: the film camera.]'),
 ('sewing', 'Sewing machine', 'spool', (82.5, 30.4), '[WRITE 1–2 SENTENCES: the sewing machine.]'),
 ('plants', 'Plants', 'plant', (87.5, 87.1), '[WRITE 1–2 SENTENCES: the plants.]'),
 ('cat', 'Mojo', 'cat', (21.2, 76.8), 'Mojo, aka Mojo Beggins, my pre-loved senior cat.'),
 ('dog', 'Red dog', 'dog', (59.1, 79.5), '[WRITE 1–2 SENTENCES: the dog.]'),
 ('utrecht', 'Utrecht', 'dom', (19.4, 28.6), '[WRITE 1–2 SENTENCES: why Utrecht.]'),
 ('mum', 'Mum &amp; dad', 'frame', (70.6, 22.8), '“As a little girl, Nicky got a Greenpeace t-shirt from Sinterklaas. It showed a school of fish, with one little fish swimming the other way. '
                                                  'The text above it said ‘Against the stream’. That fits Nicky quite literally.” – Mum &amp; dad'),
 ('boyfriend', 'Boyfriend', 'boyfriend', (15.6, 67.0), '[WRITE 1–2 SENTENCES: your boyfriend.]'),
]
home_anim = ('<div class="anim cat cat-w" aria-hidden="true"></div><div class="anim cat cat-j" aria-hidden="true"></div><div class="anim dog" aria-hidden="true"></div><div class="anim vinyl" id="vinyl" aria-hidden="true"></div>'
             '<span class="note n1" aria-hidden="true">♪</span><span class="note n2" aria-hidden="true">♫</span>')
home_items = [(k, l, ic, hs, tx('home.' + k, t)) for k, l, ic, hs, t in home_items]
home_body = room(home_items, 'Home sweet home · Utrecht', 'home', HOME, 'world-home.png',
  'Pixel-art living room: a window with the Dom tower, a guitar, a record player, a film camera, a big framed painting of my mum and dad, a sofa with my boyfriend and Mojo, my black cat, a sewing machine, lots of plants and the red dog on the rug.',
  home_anim, tx('bubble.home', 'Welcome to my home! Click on the dots to get to know me better.'),
  'About me', pill('↓ Out to the street', 'index.html?from=home', 50, 91.5), extras={'records': SPIN})
open('../room-home.html', 'w').write(page('Home', home_body, HOME))

# Klimhal
KLIM = dict(
    w=320, h=224, bubble='right',
    # The art (assets/world-klimhal.png) comes from the design system: wall down to y 128, blue mats below.
    # The climber and belayer are drawn on top of it; [104, 138, 20, 14] is the belayer.
    spawns={'default': [152, 176, 'up'], 'start': [148, 140, 'down']},
    solid=[[0, 0, 320, 129], [208, 118, 22, 15], [104, 138, 20, 14], [20, 160, 65, 30], [224, 184, 19, 17], [268, 176, 47, 48]],
    doors=[[134, 214, 52, 10, 'index.html?from=klimhal']],
)
klim_items = [
 ('routes', 'Routes', 'routes', (87.5, 48.2), '[WRITE 1–2 SENTENCES: what you like about climbing.]'),
 ('friend', 'Friend', 'friend', (68.4, 58.5), '[WRITE 1–2 SENTENCES: who you climb with.]'),
 ('climbers', 'Climbing buddies', 'climbers', (40.6, 37.1), '“Hiiiii Nicklesssss!”'),
 ('gear', 'Gear', 'sneaker', (16.2, 79.0), '[WRITE 1–2 SENTENCES: shoes, harness, the bag.]'),
 ('outdoors', 'Outdoors', 'outdoors', (8.4, 47.8), 'Whenever I can, I go to the mountains. I love sleeping in a tent (or a van), hiking, and I have gone climbing on real rock a few times now.'),
]
klim_items = [(k, l, ic, hs, tx('klimhal.' + k, t)) for k, l, ic, hs, t in klim_items]
klim_body = room(klim_items, 'Climbing gym', 'klimhal', KLIM, 'world-klimhal.png',
  'Pixel-art climbing hall: a wall with coloured holds and volumes, an outdoors poster, a climber in a pink shirt on the green route with her belayer below, my friend with a ponytail at the foot of the wall, a table with climbing shoes, a chalk bucket and a big plant on the blue mats.',
  '', tx('bubble.klimhal', 'Welcome to the climbing hall! This is where I switch off. Click the green dots to see what I get up to here.'),
  'Off the clock', pill('↓ Out to the street', 'index.html?from=klimhal', 50, 91.5))
open('../room-klimhal.html', 'w').write(page('Climbing gym', klim_body, KLIM))

# ---------------------------------------------------------------- Case rooms (work)
# Each case room: the art from the design system (Nicky removed), a quest log in the side panel and one green
# dot per quest-log field. All texts live in CASES below; [WRITE: …] and [YEAR] are placeholders.
# My role sits right under the title; The result closes the case.
FIELDS = [('role', 'My role'), ('brief', 'The brief'), ('goal', 'The goal'), ('process', 'The process'), ('challenge', 'The challenge'), ('result', 'The result')]
RESULT = '[WRITE: the result]'
# A colleague's quote under a case: their face (cut from the room art, assets/avatar-*.png), their name and what they say.
# Excel IDs case.<id>.quote and case.<id>.quote_name. A case with no quote text shows no quote card.
QUOTE = '[WRITE: what this colleague says about working with you]'
QUOTE_NAME = '[NAME]'
CASES = {
 'ikea': dict(
    window='IKEA', back='work.html?from=ikea', img='room-ikea.png', w=288, h=208,
    alt='Pixel-art IKEA showroom: a sofa on a rug, a side table, a colourful collection display with a shopper next to it, shoppers in the aisle, someone sitting in the membership corner and the entrance doors with yellow arrows on the floor.',
    bubble='This is where I work now. Click a green dot to open one of my projects here.',
    # Three cases at IKEA (where I work): tabs above the quest log. Excel IDs: case.ikea1.*, case.ikea2.*, case.ikea3.*
    # Names, one-liners and role tags for the list view come from the concepts canvas (WorkList).
    projects=[dict(kicker='[WRITE: kind of project]', name=name, role='Sr. Product UX Designer', company='IKEA', year='[YEAR]',
                   text=dict(brief='[WRITE: the brief]', goal='[WRITE: the goal]', process='[WRITE: the process]', challenge='[WRITE: what made it hard]'),
                   line=line, tags=tags, org='IKEA', draft=(i > 0),
                   avatar=avatar, quote=QUOTE, quote_name=QUOTE_NAME)
              for i, (name, line, tags, avatar) in enumerate([
                  ('Sofa (self)repair', 'Linked to my studies in climate psychology and behaviour. [WRITE 1 SENTENCE: the problem and what happened.]', ['Behaviour design'], 'avatar-ikea-sofa.png'),
                  ('Collections takeover', '[WRITE 1 SENTENCE, or remove this department.]', ['Product design'], 'avatar-ikea-collections.png'),
                  ('Membership space', '[WRITE 1 SENTENCE about the membership space.]', ['Product design'], 'avatar-ikea-membership.png')])],
    # The colleague by the plant stands on her own: she has her own dot, and her quote is about me, not about one case.
    # Excel IDs colleague.ikea.quote and colleague.ikea.name.
    lone=dict(avatar='avatar-ikea-plant.png', hot=(18.1, 87.0),
              quote='You have strong convictions and you stand by what you truly believe to be true. And you generally arrive at those convictions '
                    'by exploring all avenues. Therefore when you share them, you have context and evidence and have already considered potential flaws. '
                    'So not just arbitrary opinions. The thing that I admire the most here is that even with these beliefs, you still have the capacity '
                    'to let new insights in and allow them to influence you when it shows promise and other possibilities.',
              quote_name='Sr. Content Designer'),
    # Collections (the display in the middle) moved 12 art px to the right; the shopper by it stands where the
    # man in the orange shirt stood, he now sits in the membership corner. The shelf with lamps and the plant are gone.
    # One dot per case, in the order of projects: the sofa, Collections (the display), the membership corner.
    case_hot=[(14.6, 59.0), (52.4, 52.4), (83.3, 88.5)],
    world=dict(spawns={'default': [133, 150, 'up']},
               solid=[[0, 0, 288, 54], [4, 60, 64, 38], [70, 58, 21, 34], [78, 118, 18, 12], [120, 58, 62, 52], [186, 108, 18, 12],
                      [42, 170, 22, 12], [0, 165, 47, 43], [196, 134, 89, 67]],
               doors=[[116, 196, 58, 12, 'work.html?from=ikea']])),
 'adidas': dict(
    window='adidas store', back='work.html?from=adidas', img='room-adidas.png', w=320, h=224,
    alt='Pixel-art sneaker store: a wall of sneakers, clothes racks, a table with shoes, a shop assistant at the counter and a big plant.',
    bubble='Welcome to the sneaker store! Click the green dots to read about this project.',
    kicker='[WRITE: kind of project]', name='B2B selling platform',
    role='[WRITE: role]', company='[WRITE: company]', year='2018',
    text=dict(brief='[WRITE: the brief]', goal='[WRITE: the goal]', process='[WRITE: the process]', challenge='[WRITE: what made it hard]'),
    line='Redesigning adidas&#39; B2B platform, so market representatives can shop for their stores as if they shop for themselves', tags=['Product design'], org='adidas',
    avatar='avatar-adidas.png',
    hot=dict(brief=(34.4, 32.6), goal=(48.8, 55.8), role=(83.1, 55.4), process=(17.5, 67.9), challenge=(79.7, 34.4), result=(90.6, 88.0)),
    world=dict(spawns={'default': [148, 176, 'up']},
               solid=[[0, 0, 320, 88], [112, 120, 89, 22], [20, 140, 72, 22], [228, 110, 77, 42], [270, 190, 45, 34]],
               doors=[[134, 214, 54, 10, 'work.html?from=adidas']])),
 'swifty': dict(
    window='Swifty bar', back='work.html?from=swifty', img='room-swifty.png', w=320, h=224,
    alt='Pixel-art bar: a bartender behind a long bar with bottles, bar stools, people at small round tables and a phone on one of the tables.',
    bubble='Welcome to the bar! Click the green dots to read about this project.',
    kicker='New app', name='Swifty',
    role='UX Designer', company='Media.Monks', year='2020',
    line='A bar app to order food and drinks, with loyalty points to collect and spend. Built from scratch in six weeks.',
    tags=['Product design'], org='Heineken · Media.Monks', client='Heineken',
    text=dict(brief='An app that lets customers order food and drinks at the bar, with a loyalty system.', goal='[WRITE: the goal]',
              process='[WRITE: the process]', challenge='[WRITE: what made it hard]'),
    # The table by the door is gone (it was in the way out); its phone now lies by the table on the right.
    avatar='avatar-swifty.png',
    hot=dict(brief=(81.6, 88.0), goal=(31.2, 12.5), role=(46.9, 29.0), process=(37.5, 54.9), challenge=(71.2, 54.9), result=(93.4, 71.4)),
    world=dict(spawns={'default': [104, 174, 'up']},
               solid=[[0, 0, 320, 92], [76, 104, 13, 9], [148, 104, 13, 9], [184, 104, 13, 9], [110, 114, 20, 10], [218, 114, 20, 10],
                      [6, 140, 47, 14], [252, 140, 31, 19], [290, 150, 20, 10], [78, 194, 20, 10], [40, 195, 31, 14],
                      [236, 199, 31, 14]],
               doors=[[134, 214, 54, 10, 'work.html?from=swifty']])),
}

# A colleague's quote on the second IKEA case (Collections). Excel IDs case.ikea2.quote and case.ikea2.quote_name.
CASES['ikea']['projects'][1].update(
    quote='One of your real strengths is making the intangible tangible and the complex easier to understand. You immerse yourself in a problem, '
          'make sense of it, frame it clearly, and help us see possible solutions. Your persistence and willingness to challenge the status quo are also real strengths.',
    quote_name='Sr. Product UX Designer at IKEA')

def project_texts(key, c):
    """The quest logs of a room: one per project, with the Excel texts applied. IDs: case.<room>.* or case.<room><n>.*"""
    many = 'projects' in c
    out = []
    for n, pr in enumerate(c['projects'] if many else [c], 1):
        pid = f'{key}{n}' if many else key
        pr = dict(pr, text=dict(pr['text']))
        pr['text'].setdefault('result', RESULT)
        for f in ('kicker', 'name', 'role', 'company', 'year', 'line', 'client', 'quote', 'quote_name', 'images'): pr[f] = tx(f'case.{pid}.{f}', pr.get(f, ''))
        for f in pr['text']: pr['text'][f] = tx(f'case.{pid}.{f}', pr['text'][f])
        out.append(pr)
    return out

def quote_card(avatar, text, name, attrs=''):
    """A colleague's quote: a white card under the quest log, their face on a tinted tile, the quote and their name."""
    if not text: return ''
    who = f'<figcaption>{name}</figcaption>' if name else ''
    return (f'<figure class="quote"{attrs}><span class="quote-ava"><img src="assets/{avatar}" alt=""></span>'
            f'<span class="quote-body"><blockquote>“{text}”</blockquote>{who}</span></figure>')

def case_media(images):
    """Pictures and gifs in a case: Excel case.<id>.images, one per line, 'file.gif | what it shows'. Files go in assets/cases/."""
    out = ''
    for line in html.unescape(images).splitlines():
        if not line.strip(): continue
        f, _, alt = line.partition('|'); f = f.strip()
        if not os.path.exists(f'../assets/cases/{f}'):
            print(f'  ! assets/cases/{f} not found, left out'); continue
        out += f'<img src="assets/cases/{html.escape(f)}" alt="{html.escape(alt.strip())}" loading="lazy">'
    return f'<div class="qmedia">{out}</div>' if out else ''

def case_room(key, c):
    projects = project_texts(key, c)
    world = dict(w=c['w'], h=c['h'], bubble='right', **c['world'])
    if 'case_hot' in c:   # a room with several cases: a dot per case opens that case (data-case = its number)
        inner = ''.join(hot(f'case-{n+1}', pr['name'] if '[' not in pr['name'] else f'Case {n+1}', *c['case_hot'][n], n == 0)
                        .replace('<button class="hot', f'<button data-case="{n+1}" class="hot', 1) for n, pr in enumerate(projects))
    else:
        inner = ''.join(hot(k, l, c['hot'][k][0], c['hot'][k][1]) for i, (k, l) in enumerate(FIELDS))
    lone = c.get('lone')
    if lone:   # the colleague on her own: her dot shows her quote (data-quote)
        lone_name = tx(f'colleague.{key}.name', lone['quote_name'])
        inner += hot('colleague', lone_name if '[' not in lone_name else 'Colleague', *lone['hot']).replace('<button class="hot', '<button data-quote="lone" class="hot', 1)
    inner += pill('↓ Back outside', c['back'], 50, 93) + f'<div class="bubble" id="bubble">{tx("bubble." + key, c["bubble"])}</div>'
    st = stage(c['img'], c['alt'], inner, c['w'], c['h'])
    def value(pr, k):
        return f'<strong>{pr["role"]}</strong> at {pr["company"]} · {pr["year"]}' if k == 'role' else pr['text'][k]
    logs = ''
    for n, pr in enumerate(projects):
        fields = ''.join(f'<div class="qf" data-item="{k}"><b>{l}</b><p>{value(pr, k)}</p></div>' for k, l in FIELDS)
        client = f' data-client="{pr["client"]}"' if pr.get('client') else ''
        logs += (f'<div class="quest" id="quest-{key}-{n+1}"{client}{" hidden" if n else ""}><span class="k">{pr["kicker"]}</span>'
                 f'<strong class="t">{pr["name"]}</strong>{fields}{case_media(pr.get("images", ""))}</div>')
        if pr.get('avatar'):
            logs += quote_card(pr['avatar'], pr['quote'], pr['quote_name'], f' data-for="quest-{key}-{n+1}"{" hidden" if n else ""}')
    if lone:
        logs += quote_card(lone['avatar'], tx(f'colleague.{key}.quote', lone['quote']), tx(f'colleague.{key}.name', lone['quote_name']), ' data-lone hidden')
    tabs = ''
    if len(projects) > 1:   # one tab per case; the label is the project name once it is filled in
        tabs = '<div class="qtabs" role="tablist" aria-label="Cases">' + ''.join(
            f'<button type="button" role="tab" class="qtab" aria-controls="quest-{key}-{n+1}" aria-selected="{"true" if n == 0 else "false"}">'
            f'{pr["name"] if "[" not in pr["name"] else f"Case {n+1}"}</button>' for n, pr in enumerate(projects)) + '</div>'
    aside = (f'<aside class="aside" aria-label="Quest log"><div class="aside-in"><div class="aside-head"><h2>Quest log</h2></div>'
             f'{tabs}{logs}</div></aside>')
    return window(c['window'], 'Work', st, aside, True), world

for key, c in CASES.items():
    body, world = case_room(key, c)
    open(f'../room-{key}.html', 'w').write(page(c['window'], body, world))

# ---------------------------------------------------------------- List views (About / Work)
# The quick version of the game, for people who would rather read than walk: from the concepts canvas (AboutList, WorkList).
# In the list view the cases come first (the Work list), then the personal side (the About list).
# A case row opens a case page (case-<id>.html) to read, not a room. Texts come from the same lists as the rooms (and so from the Excel sheet).
TINTS = ['var(--green-tint)', 'var(--peach)', 'var(--rose)', 'var(--sky)']
TAG_BG = {'Behaviour design': 'var(--peach)'}   # every other role pill is green
def tag(t, bg=None):
    bg = bg or TAG_BG.get(t, 'var(--green-tint)')
    return f'<span class="tag" style="background:{bg}">{t}</span>'
def section(title, inner):
    return f'<section class="list-sec"><div class="list-head"><h2>{title}</h2></div>{inner}</section>'
def intro(title, text):
    """A short, plain intro at the top of a list page: a heading and a line, no speech bubble."""
    return f'<div class="list-intro"><h2>{title}</h2><p>{text}</p></div>'

about_rows = ''.join(
    f'<div class="row item"><span class="ico" style="background:{TINTS[i % 4]}"><img src="assets/icon-{ic}.png" alt=""></span>'
    f'<span class="txt"><strong>{l}</strong><span>{t}</span></span></div>' for i, (k, l, ic, hs, t) in enumerate(home_items))
klim_row = (f'<div class="row place"><span class="name"><strong>Climbing at the climbing gym</strong><span>Utrecht</span></span>'
            f'<span class="line">{tx("list.klimhal", "[WRITE 1–2 SENTENCES: what you like about climbing, and who you climb with.]")}</span>'
            f'<span class="tags">{"".join(tag(l, "var(--peach)") for k, l, ic, hs, t in klim_items)}</span></div>')
about_body = (intro(tx('list.about.title', 'Off the clock'),
                    tx('list.about.intro', 'By day I&#39;m a Sr. Product UX Designer at IKEA. Alongside that I study climate psychology and behaviour. This is who I am outside of work.'))
              + section('At home', f'<div class="items">{about_rows}</div>')
              + section('Out and about', f'<div class="rows">{klim_row}</div>'))
open('../about-list.html', 'w').write(page('About', window('About · list view', 'About', about_body, '', view='list')))

# Every case in the list, in order: (page id, the project with its texts, the room it lives in).
# McLaren and the Climate Pledge have no room yet, so their page only has the one-liner.
def stub_case(name, org, year, line_key, line, room):
    return dict(kicker='', name=name, org=org, company=org, role='', year=year, line=tx(line_key, line), tags=['UX design'],
                text={}, draft=False, quote='', images='', room=room)
LIST_CASES = ([(f'ikea-{n}', dict(pr, room=f'room-ikea.html#case-{n}'), 'At IKEA') for n, pr in enumerate(project_texts('ikea', CASES['ikea']), 1)]
              + [('pledge', stub_case('The Climate Pledge', 'Amazon · Media.Monks', '2021', 'list.pledge',
                                      'Getting as many brands as possible to reach their climate goals ten years ahead of the Paris goals.', 'room-pledge.html'), 'Before IKEA'),
                 ('swifty', dict(project_texts('swifty', CASES['swifty'])[0], room='room-swifty.html'), 'Before IKEA'),
                 ('mclaren', stub_case('Platform redesign', 'McLaren · Media.Monks', '2019', 'list.mclaren',
                                       'Redesigning cars.mclaren.com for both visitors and CMS authors.', 'room-case.html'), 'Before IKEA'),
                 ('adidas', dict(project_texts('adidas', CASES['adidas'])[0], room='room-adidas.html'), 'Before IKEA')])

def case_row(href, pr):
    return (f'<a class="row case{" draft" if pr.get("draft") else ""}" href="{href}"><span class="year">{pr["year"]}</span>'
            f'<span class="name"><strong>{pr["name"]}</strong><span>{pr["org"]}</span></span><span class="line">{pr["line"]}</span>'
            f'<span class="tags">{"".join(tag(t) for t in pr["tags"])}</span><span class="go">Read case →</span></a>')
COLS = '<div class="cols" aria-hidden="true"><span class="year">Year</span><span class="name">Case</span><span class="line">In one line</span><span class="tags">My role</span><span class="go"></span></div>'
def rows_for(group):
    return f'<div class="rows">{COLS}' + ''.join(case_row(f'case-{cid}.html', pr) for cid, pr, g in LIST_CASES if g == group) + '</div>'
skill_rows = ''.join(f'<div class="skill"><span class="ico" style="background:{bg}"><img src="assets/icon-{ic}.png" alt=""></span><span><strong>{t}</strong><small>{d}</small></span></div>'
                     for ic, bg, t, d in skills)
work_body = (intro(tx('list.work.title', 'My work'),
                   tx('list.work.intro', 'I&#39;m a Sr. Product UX Designer at IKEA, and I use behavioural science to make sustainable choices easier. Here are my cases, newest first. Pick one to read the whole story.'))
             + section('At IKEA', rows_for('At IKEA'))
             + section('Before IKEA', rows_for('Before IKEA'))
             + section('In my backpack', f'<div class="skills">{skill_rows}</div>'))
open('../work-list.html', 'w').write(page('Work', window('Work · list view', 'Work', work_body, '', view='list')))

# Case pages: one readable page per case, for the list view. Same texts as the quest log in the room.
CASE_FIELDS = [k for k, l in FIELDS if k != 'role']
for i, (cid, pr, group) in enumerate(LIST_CASES):
    meta = ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in
                   (('My role', pr.get('role')), ('Company', pr.get('company')), ('Client', pr.get('client')), ('Year', pr.get('year'))) if v)
    text = dict(pr.get('text', {}))
    if text: text.setdefault('result', RESULT)
    body = ''.join(f'<section class="case-sec"><h2>{l}</h2><p>{text[k]}</p></section>' for k, l in FIELDS if k in text)
    if not body:
        body = '<section class="case-sec"><p>The full story of this case is still being written. In the meantime, step into the game for a look around.</p></section>'
    body += case_media(pr.get('images', ''))
    if pr.get('avatar'): body += quote_card(pr['avatar'], pr.get('quote', ''), pr.get('quote_name', ''))
    prev_c = LIST_CASES[i - 1] if i else None
    next_c = LIST_CASES[i + 1] if i + 1 < len(LIST_CASES) else None
    pager = '<nav class="case-pager" aria-label="More cases">' + (
        f'<a class="row" href="case-{prev_c[0]}.html"><small>← Previous case</small><strong>{prev_c[1]["name"]}</strong></a>' if prev_c else '<span></span>') + (
        f'<a class="row next" href="case-{next_c[0]}.html"><small>Next case →</small><strong>{next_c[1]["name"]}</strong></a>' if next_c else '<span></span>') + '</nav>'
    kicker = f'<span class="case-kicker">{pr["kicker"]}</span>' if pr.get('kicker') else ''
    article = (f'<article class="case-page"><a class="case-back" href="work-list.html">← All cases</a>'
               f'<header class="case-head">{kicker}<h1>{pr["name"]}</h1><p class="case-lead">{pr["line"]}</p>'
               f'<div class="case-tags">{"".join(tag(t) for t in pr["tags"])}</div><dl class="case-meta">{meta}</dl></header>'
               f'<div class="case-body">{body}</div>'
               + ('<span class="case-room soon">This room opens soon</span>' if pr['room'] in CLOSED else
                  f'<a class="btn case-room" href="{pr["room"]}">Explore this room in the game →</a>') + f'{pager}</article>')
    name_plain = re.sub(r'<[^>]+>', '', html.unescape(pr['name']))
    open(f'../case-{cid}.html', 'w').write(page(name_plain, window(f'{name_plain} · list view', 'Work', article, '', view='list')))

# ---------------------------------------------------------------- About this project (project.html)
# The "About this project" button in the header. A page of its own, outside the game: no game window, no menu.
# Started from board "9 · About this project" in the Claude Design canvas.
# Texts: Excel IDs project.*. Styles: the .ap-* rules in css/site.css.
def ap_row(when, what, sub, first=False):
    return (f'<div class="ap-row{" first" if first else ""}"><span class="ap-when">{when}</span>'
            f'<span><strong>{what}</strong><small>{sub}</small></span></div>')
AP_JOBS = [('2022 – now', 'IKEA', 'Sr. Product UX Designer'), ('2018 – 2022', 'Media.Monks', 'Sr. UX Designer'),
           ('2017 – 2018', 'Code d&#39;Azur', 'UX Designer'), ('2013 – 2016', 'Kaliber', 'UX Designer')]
AP_STUDY = [('2025 – now', 'Climate Psychology &amp; Behaviour', 'Master&#39;s programme, Hogeschool van Amsterdam'),
            ('2021', 'Basics of Journalism', 'Post-bachelor course, Hogeschool Utrecht'),
            ('2017', 'Hyper Island', 'Experience design course'),
            ('2013', 'Communication &amp; Multimedia Design', 'BSc, graduated in Interactive Storytelling')]
AP_BRANDS = ['MCLAREN', 'ADIDAS', 'IKEA', 'HEINEKEN', 'CLIMATE PLEDGE', 'RIJKSOVERHEID', 'KLM', 'SEAT']
# Types of activities, under the brands. Excel IDs project.activities.title and project.activity.1 … 7.
AP_ACTIVITIES = ['Interviews, benchmarks, audits', 'Workshop facilitation', 'App/web design', 'Voice interactions', 'Journey mapping', 'Product design', 'Behavioural design']

# The title: "cheese valley" shows "Gouda area" on hover (the .tip from the site's headline, js/tip.js).
# An Excel text for project.title replaces the whole title, without the hover.
AP_TITLE = '90&#39;s kid, born in <span class="tip" tabindex="0" data-tip="Gouda area">cheese valley</span>, happiest in the mountains.'

AP_DRIVES = ("Over the last decade, I've seen digital and design change. I fell in love with the craft, creativity and solving problems. "
             "With AI looming around every corner and everyone becoming a maker, it also felt like a part of design diminished.\n\n"
             "It led me to rethink what design is for me, and how I'd like the coming 10 years of my career to shape up. "
             "Turns out, I like brains. 🧠 I like to unravel thoughts, behaviour, motivations and barriers, to understand and observe, "
             "and with that, to go back to the root of design: understanding people.\n\n"
             "And where better to apply it than on the biggest crisis humanity currently faces? In 2025 I started the applied master "
             "Climate Psychology and Behaviour, to learn and reposition myself as a designer and as a human.")
def ap_story():
    text = tx('project.behind', html.escape(AP_DRIVES, quote=False).replace("'", '&#39;'))
    return f'<section class="ap-sec ap-story"><h2>{tx("project.behind.title", "What drives me")}</h2><p>{text}</p></section>'

# How I can help: the six steps of a behavioural project, as a trail. Excel IDs project.help.intro and project.help.1 … 6.
AP_HELP = [('spool', 'Break down your challenges into focused behavioural projects'),
           ('plant', 'Desk and field research (conducting interviews)'),
           ('sneaker', 'Map the behavioural factors that keep people from the desired behaviour'),
           ('headphones', 'Facilitate brainstorms to come up with interventions'),
           ('scissors', 'Turn the intervention ideas into concepts and prototypes'),
           ('leaf', 'Test and validate the intervention')]
AP_TINTS = ['var(--green-tint)', 'var(--peach)', 'var(--rose)', 'var(--sky)', 'var(--peach)', 'var(--green-tint)']
def ap_help():
    steps = ''.join(
        f'<li class="ap-step"><span class="ico" style="background:{AP_TINTS[i]}"><img src="assets/icon-{ic}.png" alt=""></span>'
        f'<span class="ap-step-n">Step {i + 1}</span><span class="ap-step-t">{tx(f"project.help.{i + 1}", t)}</span></li>'
        for i, (ic, t) in enumerate(AP_HELP))
    return (f'<section class="ap-sec ap-help"><h2>{tx("project.help.title", "How I can help")}</h2>'
            f'<p class="ap-sub">{tx("project.help.intro", "As a behavioural designer, I can support you throughout the project.")}</p>'
            f'<ol class="ap-steps">{steps}</ol></section>')

# The next 10 years: what I believe in. Excel IDs project.beliefs.title and project.belief.1 … project.belief.6.
AP_BELIEFS = ['AI makes work faster and more efficient. The time we win with AI should be spent on the things that take time: learning and teaching new skills, research, strategy.',
              'Understanding the depth of people will be a differentiator for designers.',
              'The sustainable and ethical choices should be the easy ones.',
              'Curiosity should always be encouraged.',
              'Creative problem solving will be what attracts the next generation.',
              'Bring back being whimsical.']
def ap_beliefs():
    items = ''.join(f'<li><span class="ap-num">{i + 1:02d}</span><p>{tx(f"project.belief.{i + 1}", b)}</p></li>' for i, b in enumerate(AP_BELIEFS))
    return f'<section class="ap-sec"><h2>{tx("project.beliefs.title", "The next 10 years")}</h2><ol class="ap-beliefs">{items}</ol></section>'

def project_page():
    jobs = ''.join(ap_row(*r, first=(i == 0)) for i, r in enumerate(AP_JOBS))
    study = ''.join(ap_row(*r, first=(i == 0)) for i, r in enumerate(AP_STUDY))
    brands = ''.join(f'<span class="ap-brand">{b}</span>' for b in AP_BRANDS)
    acts = ''.join(f'<li>{tx(f"project.activity.{i + 1}", a)}</li>' for i, a in enumerate(AP_ACTIVITIES))
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>About this project – Nicky's Desktop Adventures</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Silkscreen:wght@400;700&family=Catamaran:wght@400;600;700;800&display=swap" rel="stylesheet">
{FAVICON}
<link rel="stylesheet" href="css/site.css">
</head>
<body>
<div class="page ap"><div class="wrap">
<header class="site-header">
<a class="logo" href="index.html"><img src="assets/head.png" alt="">Nicky Correljé</a>
<a class="btn ghost" href="index.html">{tx('project.button', 'Explore my world')}</a>
</header>
<article class="ap-article">
<div class="ap-head">
<h1>{tx('project.title', AP_TITLE)}</h1>
<p class="ap-lead">{tx('project.lead', 'A designer by chance, a behavioural researcher by choice. At my best with a creative and diverse group of people, a varied day-to-day and complex projects to deep dive into.')}</p>
</div>
<img class="ap-hero" src="assets/world-work.png" alt="The pixel-art work world: shops, a bar, an arena and the blue IKEA box with a canal and a bridge">
{ap_story()}
{ap_help()}
{ap_beliefs()}
<div class="ap-cv">
<section class="ap-sec"><h2>Experience</h2>{jobs}</section>
<section class="ap-sec"><h2>Study</h2>{study}</section>
</div>
<section class="ap-sec"><h2>Brands I&#39;ve worked with</h2><div class="ap-brands">{brands}</div></section>
<section class="ap-sec"><h2>{tx('project.activities.title', 'Types of activities')}</h2><ul class="ap-acts">{acts}</ul></section>
</article>
<footer class="site-footer">
<span class="talk">Let's talk.</span>
<span class="links"><a class="btn" href="mailto:{html.escape(EMAIL)}">Email me</a><a class="btn icon" href="{html.escape(LINKEDIN)}" target="_blank" rel="noopener" aria-label="LinkedIn" title="LinkedIn">{ICON_LINKEDIN}</a></span>
<small>© 2026 Nicky Correljé</small>
</footer>
</div></div>
<script src="js/tip.js"></script>
</body>
</html>
'''
open('../project.html', 'w').write(project_page())

# ---------------------------------------------------------------- Room placeholders (next step)
rooms = {'case': ('McLaren showroom', 'work.html?from=mclaren'), 'pledge': ('The Climate Pledge', 'work.html?from=pledge')}
for key, (name, back) in rooms.items():
    stub = f'<div class="stub"><h2>{name}</h2><p>This room is the next one to be built.</p><a class="btn" href="{back}">↓ Back outside</a></div>'
    open(f'../room-{key}.html', 'w').write(page(name, window(name, 'Work', stub, '')))
for f, t in (('about.html', 'room-home.html'),):
    open(f'../{f}', 'w').write(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={t}"><a href="{t}">Continue</a>')

# ---------------------------------------------------------------- Cache busting
# Every image, stylesheet and script gets ?v=<first 8 characters of its content hash>. A changed file gets a new
# address, so browsers (and visitors who came before) always load the new version; unchanged files stay cached.
import glob, hashlib, re
def stamp(path):
    with open('../' + path, 'rb') as fh: return path + '?v=' + hashlib.sha1(fh.read()).hexdigest()[:8]
# First the images inside the stylesheet, so the stylesheet's own stamp includes them.
css = open('../css/site.css').read()
css = re.sub(r'url\(\.\./(assets/[^)?]+)(\?v=\w+)?\)', lambda m: 'url(../' + stamp(m.group(1)) + ')', css)
open('../css/site.css', 'w').write(css)
for f in glob.glob('../*.html'):
    s = open(f).read()
    s = re.sub(r'(src|href)="((?:assets|css|js)/[^"?]+)(\?v=\w+)?"', lambda m: f'{m.group(1)}="{stamp(m.group(2))}"', s)
    open(f, 'w').write(s)
# ---------------------------------------------------------------- The Excel sheet (tools/teksten.xlsx)
# Keeps the sheet in step with the site: labels and "Huidige tekst" updated, new texts get a row, unused rows go
# (a row you filled in stays, marked as unused). Your column F is never touched. See tools/sheet.py.
from sheet import sync_sheet
CASE_GROUP = {'ikea1': 'IKEA · Sofa (self)repair', 'ikea2': 'IKEA · Collections takeover', 'ikea3': 'IKEA · Membership space',
              'adidas': 'adidas', 'swifty': 'Swifty'}
CASE_FIELD = {'kicker': ('Soort project', 'Kort label boven de titel, bv. "New app" of "Redesign".'),
              'name': ('Naam van de case', 'De titel van deze case (op de stip, de knop en boven het Quest log).'),
              'role': ('Mijn rol: functie', 'Je functie in dit project, bv. "UX Designer".'),
              'company': ('Mijn rol: bedrijf', 'Het bedrijf of bureau waarvoor je het deed.'),
              'year': ('Mijn rol: jaar', 'Jaar of periode, bv. "2024" of "2023–2024".'),
              'client': ('Klant', 'Voor wie het project was.'),
              'brief': ('The brief', 'De opdracht: wat werd er gevraagd?'), 'goal': ('The goal', 'Het doel: wat moest het opleveren?'),
              'process': ('The process', 'Het proces: hoe heb je het aangepakt?'), 'challenge': ('The challenge', 'De uitdaging: wat maakte het lastig?'),
              'result': ('The result', 'Het resultaat: wat heeft het opgeleverd? Staat als laatste in het Quest log.'),
              'line': ('In één zin (werklijst)', 'De korte omschrijving in de lijstweergave van Work.'),
              'quote': ('Quote collega', 'Wat een collega over samenwerken met jou zegt. Staat onder de case.'),
              'quote_name': ('Quote: naam', 'Naam en/of functie van die collega.'),
              'images': ('Afbeeldingen / gifs', 'Zet de bestanden in assets/cases/. Eén per regel: bestandsnaam | wat het laat zien.')}
META = {}
for k, l, *_ in home_items: META[f'home.{k}'] = dict(plek='Home', item=html.unescape(l))
for k, l, *_ in klim_items: META[f'klimhal.{k}'] = dict(plek='Climbing gym', item=l)
META['home.mum']['about'] = 'De quote van je ouders bij het schilderij.'
META['home.cat']['about'] = 'Mojo, je kat.'
META['home.spinning'] = dict(plek='Home', item='Now spinning', about='De plaat op de platenspeler (bij Records).')
for k, l in (('home', 'Home'), ('klimhal', 'Climbing gym'), ('utrecht', 'Utrecht based')):
    META[f'place.{k}'] = dict(plek='Utrecht (kaart)', item=l, about='De tekst op het kaartje onder Places, naast de kaart van Utrecht.')
for k in ('utrecht', 'home', 'klimhal', 'work', 'ikea', 'adidas', 'swifty'):
    META[f'bubble.{k}'] = dict(plek='Spraakwolkje')
META['bubble.klimhal']['item'] = 'Climbing gym'
META['list.klimhal'] = dict(plek='About (lijst)', item='Climbing gym')
for k, (l, a) in {'list.about.title': ('Titel', 'De kop boven de lijstweergave van About.'), 'list.about.intro': ('Intro', 'De regel onder die kop.'),
                  'list.work.title': ('Titel', 'De kop boven de lijstweergave van Work.'), 'list.work.intro': ('Intro', 'De regel onder die kop.'),
                  'list.pledge': ('Climate Pledge', 'De korte omschrijving in de lijstweergave van Work.'),
                  'list.mclaren': ('McLaren', 'De korte omschrijving in de lijstweergave van Work.')}.items():
    META[k] = dict(plek='About (lijst)' if k.startswith('list.about') else 'Work (lijst)', item=l, about=a)
for pid, g in CASE_GROUP.items():
    for f, (l, a) in CASE_FIELD.items():
        if f == 'client' and pid != 'swifty': continue          # only Swifty has a client
        META[f'case.{pid}.{f}'] = dict(plek=g, item=l, about=a)
META['colleague.ikea.quote'] = dict(plek='IKEA', item='Quote collega bij de plant', about='De collega bij de plant heeft een eigen stip; dit is haar quote.')
META['colleague.ikea.name'] = dict(plek='IKEA', item='Quote: naam', about='Haar naam en/of functie. Staat ook op haar stip.')
AP = 'About this project'
META.update({'project.button': dict(plek=AP, item='Knop bovenaan', about='De knop terug naar de game.'),
             'project.title': dict(plek=AP, item='Titel', about='De grote titel. Let op: een tekst hier haalt de "Gouda area"-hover weg.'),
             'project.lead': dict(plek=AP, item='Subline', about='De regel onder de titel.'),
             'project.behind.title': dict(plek=AP, item='What drives me: kop', about='De kop van je verhaal.'),
             'project.behind': dict(plek=AP, item='What drives me', about='Je verhaal. Een lege regel geeft een nieuwe alinea.'),
             'project.help.title': dict(plek=AP, item='How I can help: kop', about='De kop boven de zes stappen.'),
             'project.help.intro': dict(plek=AP, item='How I can help: intro', about='De regel boven de zes stappen.'),
             'project.beliefs.title': dict(plek=AP, item='The next 10 years: kop', about='De kop boven je punten.'),
             'project.activities.title': dict(plek=AP, item='Types of activities: kop', about='De kop boven de activiteiten.')})
for i in range(1, 8):
    META[f'project.help.{i}'] = dict(plek=AP, item=f'Stap {i}', about='Eén stap van How I can help.')
    META[f'project.belief.{i}'] = dict(plek=AP, item=f'Punt {i}', about='Eén punt van The next 10 years.')
    META[f'project.activity.{i}'] = dict(plek=AP, item=f'Activiteit {i}', about='Eén label bij Types of activities.')
print('teksten.xlsx:', sync_sheet('teksten.xlsx', USED, META))
print('built')
