#!/usr/bin/env python3
"""
Φτιάχνει από το news.json:
  - μία σελίδα για κάθε είδηση:  dx/<slug>/index.html
  - dx/index.html (αρχείο με όλες τις ειδήσεις)
  - feed.xml (RSS), sitemap.xml, robots.txt
Οι σελίδες είναι στα αγγλικά και το assets/site.js τις γυρίζει στα ελληνικά (από τα data-el).
Τρέξε:  python3 build.py
"""
import json, os, re, shutil, html, unicodedata, datetime as dt
from email.utils import format_datetime

SITE = "https://sv7fsg-radio.pages.dev"     # ✏️ άλλαξέ το αν πάρεις δικό σου domain
CALL = "SV7FSG"
ROOT = os.path.dirname(os.path.abspath(__file__))
TYPES = {"dxpedition": "DXpedition", "special": "Special event station", "dx": "DX activity",
         "contest": "Contest", "satellite": "Satellites / ISS", "news": "News"}
TYPES_EL = {"dxpedition": "DXpedition", "special": "Special call", "dx": "DX",
            "contest": "Contest", "satellite": "Δορυφόροι / ISS", "news": "Νέα"}
MONTHS_EL = ["Ιαν","Φεβ","Μαρ","Απρ","Μαΐ","Ιουν","Ιουλ","Αυγ","Σεπ","Οκτ","Νοε","Δεκ"]
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
e = lambda s: html.escape(str(s or ""), quote=True)


def tr(en, el, tag="span", attrs=""):
    """Στοιχείο με αγγλικό κείμενο και το ελληνικό του στο data-el."""
    return f'<{tag}{attrs} data-el="{e(el or en)}">{e(en)}</{tag}>'


def slugify(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    t = t.lower().replace("/", "-")
    t = re.sub(r"[^a-z0-9]+", "-", t)
    return re.sub(r"-+", "-", t).strip("-")[:80]


def make_slug(n):
    year = (n.get("start") or n.get("added") or "")[:4]
    place = re.sub(r"\(.*?\)", "", n.get("entity_en") or n.get("entity") or "")
    if n.get("type") == "contest":
        place = ""
    return slugify(f"{n.get('call') or n.get('title')} {place} {year}")


def pdate(s):
    return dt.date.fromisoformat(s) if s else None


def fdate(d, months=MONTHS):
    return f"{d.day} {months[d.month-1]} {d.year}" if d else ""


def dates_text(n, el=False):
    m = MONTHS_EL if el else MONTHS
    s, en = pdate(n.get("start")), pdate(n.get("end"))
    if not s and not en:
        return ""
    if not s:
        t = ("έως " if el else "until ") + fdate(en, m)
    else:
        t = fdate(s, m) + (f" – {fdate(en, m)}" if en and en != s else "")
    return (("περίπου " if el else "approx. ") if n.get("approx") else "") + t


def title_of(n):
    call = n.get("call") or n.get("title")
    ent = re.sub(r"\s*\(.*?\)", "", n.get("entity_en") or n.get("entity") or "").strip()
    year = (n.get("start") or n.get("added") or "")[:4]
    if n.get("type") == "contest":
        return f"{call} {year}: dates, bands & DXpeditions to work"
    head = f"{call} {ent} {year}" if ent else f"{call} {year}"
    return f"{head}: dates, bands, QSL info"


CSS = """
:root{color-scheme:dark;--bg:#070b14;--bg2:#0c1322;--panel:#101a2d;--line:#1d2a44;--edge:#33456a;--text:#e6edf7;--soft:#c3cde0;--muted:#8b9ab3;--amber:#ffb547;--green:#38e8c6;--red:#ff5d6c;
--mono:ui-monospace,"SFMono-Regular",Menlo,Consolas,monospace;--sans:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
*{box-sizing:border-box;margin:0;padding:0}
[hidden]{display:none!important}
body{background:var(--bg);color:var(--text);font-family:var(--sans);line-height:1.65;
background-image:radial-gradient(ellipse 900px 700px at 85% 0,#12305a66 0%,transparent 100%);background-repeat:no-repeat}
a{color:var(--green)}
button{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--green);outline-offset:3px;border-radius:6px}
html[lang=el] .en-only{display:none}
.wrap{max-width:860px;margin:0 auto;padding:0 22px}
nav{border-bottom:1px solid var(--line);background:#070b14f5}
nav .wrap{display:flex;justify-content:space-between;align-items:center;height:62px;gap:14px}
.top{position:sticky;top:0;z-index:50}
.top .wrap{max-width:1140px}
.logo{display:flex;align-items:center;gap:10px;margin-right:auto;font-family:var(--mono);font-size:1.15rem;font-weight:700;letter-spacing:.08em;color:var(--text);text-decoration:none}
.logo .dot{width:9px;height:9px;border-radius:50%;background:var(--red);box-shadow:0 0 10px var(--red)}
.navlinks{display:flex;gap:22px;font-size:.95rem}
.navlinks a{color:var(--muted);text-decoration:none;white-space:nowrap}
.navlinks a:hover{color:var(--text)}
.lang{display:flex;border:1px solid var(--line);border-radius:8px;overflow:hidden}
.lang button{background:transparent;border:0;color:var(--muted);font-size:.85rem;padding:0 11px;min-height:36px;cursor:pointer}
.lang button.act{background:var(--amber);color:#1a1205;font-weight:700}
.menubtn{display:none;align-items:center;gap:9px;min-height:44px;padding:0 12px;margin-right:-12px;background:none;border:0;cursor:pointer;font-weight:600;font-size:.95rem}
.menubtn i,.menubtn i::before{display:block;width:18px;height:2px;background:currentColor;border-radius:2px}
.menubtn i{transform:translateY(-3px)}
.menubtn i::before{content:"";transform:translateY(7px)}
.menubtn[aria-expanded=true] i{transform:rotate(45deg)}
.menubtn[aria-expanded=true] i::before{transform:rotate(-90deg)}
@media (max-width:960px){.menubtn{display:flex}.lang button{min-height:42px}
.navlinks{display:none;position:absolute;left:0;right:0;top:100%;flex-direction:column;gap:0;background:var(--bg);border-bottom:1px solid var(--edge);padding:6px 22px 14px;box-shadow:0 24px 40px #000a;max-height:calc(100vh - 62px);overflow:auto}
.navlinks.open{display:flex}
.navlinks a{padding:13px 0;font-size:1.1rem;color:var(--text);border-bottom:1px solid var(--line)}
.navlinks a:last-child{border-bottom:0}}
/* .links: the menu of pages built before December 2026 */
nav .links{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:4px 0}
nav .links a{color:var(--muted);text-decoration:none;margin-left:18px;font-size:.92rem}
@media (max-width:600px){nav .links a{margin-left:12px;font-size:.85rem}nav .links a:nth-child(n+4){display:none}}
.crumbs{font-size:.92rem;color:var(--muted);margin:34px 0 18px}
.crumbs a{color:var(--muted)}
.type{display:inline-block;font-size:.88rem;padding:3px 10px;border-radius:6px;background:#ffb5471a;color:var(--amber);border:1px solid #ffb54740}
.status{display:inline-block;margin-left:8px;font-size:.88rem;padding:3px 10px;border-radius:6px}
.status.live{background:var(--green);color:#04211b;font-weight:700}.status.soon{color:var(--green);border:1px solid #38e8c655}
.status.done{color:var(--muted);border:1px solid var(--line)}
h1{font-family:var(--mono);font-size:clamp(2.2rem,7vw,3.6rem);line-height:1.08;margin:14px 0 6px;text-shadow:0 0 24px #38e8c644;text-wrap:balance;hyphens:manual}
main>h1:first-child{margin-top:44px}
h1.long{font-family:var(--sans);font-size:clamp(1.8rem,5vw,2.7rem);line-height:1.15;letter-spacing:-.015em;text-shadow:none;margin-bottom:12px}
h2{text-wrap:balance;hyphens:manual}
.sub{color:var(--muted);font-size:1.1rem;margin-bottom:26px}
.grid{display:flex;flex-wrap:wrap;gap:1px;background:var(--line);border:1px solid var(--line);border-radius:14px;overflow:hidden;margin-bottom:28px}
.grid div{flex:1 1 170px;background:var(--bg2);padding:16px 18px}
.grid small{display:block;font-size:.88rem;color:var(--muted)}
.grid b{font-weight:600}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:24px;margin-bottom:18px}
.card h2{font-size:1.1rem;margin-bottom:8px}
.card p{color:var(--soft)}
.src li{margin:6px 0 6px 18px}
.more{list-style:none}
.more li{border-bottom:1px solid var(--line)}
.more a{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 16px;padding:13px 0;text-decoration:none;color:var(--text)}
.more b{font-family:var(--mono);font-size:1.15rem;margin-right:auto}
.more b.t{font-family:var(--sans)}
.more a:hover b{color:var(--green)}
.more span{color:var(--muted);font-size:.92rem}
.more .d{order:2}
.more .w{order:3;flex-basis:100%}
.card .more li:last-child{border-bottom:0}
#tabs{display:flex;gap:1px;background:var(--line);border:1px solid var(--edge);border-radius:10px;overflow:hidden}
#tabs button{flex:1;min-height:52px;padding:6px 4px;background:var(--bg2);border:0;cursor:pointer;font-weight:600;line-height:1.25;color:var(--soft)}
#tabs button[aria-pressed=true]{background:var(--green);color:#04211b}
#tabs button:focus-visible{outline-offset:-4px}
#tabs .n{font-weight:400}
.find{display:flex;flex-wrap:wrap;gap:12px;margin:16px 0 8px}
.find label{flex:1 1 150px;min-width:0;font-size:.92rem;color:var(--muted)}
.find input,.find select{display:block;width:100%;height:48px;margin-top:4px;padding:0 14px;font:inherit;font-size:1rem;color:var(--text);background:#02050b;border:1px solid var(--edge);border-radius:10px}
.group h2{font-size:1.25rem;margin-top:28px;padding-bottom:10px;border-bottom:1px solid var(--edge)}
#none{color:var(--muted);padding:26px 0}
.note{font-size:.9rem;color:var(--muted)}
footer{margin:60px 0 30px;padding-top:24px;border-top:1px solid var(--line);color:var(--muted);font-size:.92rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px}
footer .fl a{margin-right:16px}
footer .s{font-family:var(--mono);color:var(--amber)}
"""

def head(title, desc, url, extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<link rel="alternate" type="application/rss+xml" title="{CALL} DX News" href="{SITE}/feed.xml">
<meta property="og:type" content="article"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">
<meta property="og:site_name" content="{CALL}">
<meta property="og:image" content="{SITE}/assets/og-dx.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{CALL} DX News">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}/assets/og-dx.jpg">
<link rel="icon" href="/favicon.svg">
<link rel="stylesheet" href="/assets/dx.css">
{extra}
</head>
<body>
<nav class="top"><div class="wrap"><a class="logo" href="/"><span class="dot"></span>{CALL}</a>
<div class="navlinks" id="navlinks"><a href="/dx/" data-el="DX Νέα">DX News</a><a href="/security/">Security</a><a href="/#about" data-el="Ο σταθμός">Station</a><a href="/#gear" data-el="Εξοπλισμός">Equipment</a><a href="/#bands" data-el="Μπάντες">Bands</a><a href="/#morse">Morse</a><a href="/#qsl">QSL</a><a href="/#contact" data-el="Επικοινωνία">Contact</a></div>
<div class="lang"><button data-lang="el" aria-label="Ελληνικά">EL</button><button data-lang="en" aria-label="English">EN</button></div>
<button class="menubtn" id="menubtn" aria-expanded="false" aria-controls="navlinks"><i></i><span data-el="Μενού">Menu</span></button></div></nav>
<main class="wrap">"""


FOOT = f"""</main>
<div class="wrap"><footer><span>© {dt.date.today().year} {CALL}, <span data-el="Ραδιοερασιτεχνικός σταθμός, Ξάνθη">Amateur radio station, Xanthi, Greece</span></span>
<span class="fl"><a href="https://www.youtube.com/@SV7FSG" target="_blank" rel="noopener">YouTube</a><a href="https://www.instagram.com/sv7fsg/" target="_blank" rel="noopener">Instagram</a><span class="s">73 DE {CALL}</span></span></footer></div>
<script src="/assets/site.js"></script>
</body></html>
"""


def row(n, attrs=""):
    """Μία γραμμή λίστας: call, τόπος, ημερομηνίες."""
    ent = n.get("entity_en") or n.get("entity") or ""
    return (f'<li{attrs}><a href="/dx/{n["slug"]}/"><b>{e(n.get("call") or n.get("title"))}</b>'
            + (tr(ent, n.get("entity"), attrs=' class="w"') if ent else "")
            + tr(dates_text(n), dates_text(n, el=True), attrs=' class="d"') + "</a></li>")


def page(n, others):
    url = f"{SITE}/dx/{n['slug']}/"
    title = title_of(n)
    summary = n.get("summary_en") or n.get("summary") or ""
    ent = n.get("entity_en") or n.get("entity") or ""
    dtxt = dates_text(n)
    desc = (f"{n.get('call')} {ent}" + (f", {dtxt}" if dtxt else "") + ". " + summary)[:300]
    ld = {"@context": "https://schema.org", "@type": "Event", "name": f"{n.get('call')} – {ent}".strip(" –"),
          "description": summary, "url": url, "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
          "location": {"@type": "VirtualLocation", "url": url},
          "organizer": {"@type": "Organization", "name": n.get("call") or ""}}
    if n.get("start"): ld["startDate"] = n["start"]
    if n.get("end"): ld["endDate"] = n["end"]
    extra = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
    same = lambda v: (v, v)
    rows = [("Dates (UTC)", "Ημερομηνίες (UTC)", dtxt or "TBA", dates_text(n, el=True) or "Θα ανακοινωθούν"),
            ("Bands", "Μπάντες", *same(" · ".join(n.get("bands") or []) or "—")),
            ("Modes", "Modes", *same(" · ".join(n.get("modes") or []) or "—")),
            ("QSL", "QSL", n.get("qsl") or "See sources", n.get("qsl") or "Δες τις πηγές")]
    out = [head(f"{title} | {CALL}", desc, url, extra)]
    out.append(f'<div class="crumbs"><a href="/dx/" data-el="DX Νέα">DX News</a> / {e(n.get("call"))}</div>')
    out.append(tr(TYPES.get(n.get("type"), n.get("type")), TYPES_EL.get(n.get("type")), attrs=' class="type"') +
               f'<span id="st" class="status" data-s="{e(n.get("start"))}" data-e="{e(n.get("end"))}" hidden></span>')
    out.append(f'<h1>{e(n.get("call") or n.get("title"))}</h1>' + tr(ent, n.get("entity"), "p", ' class="sub"'))
    out.append('<div class="grid">' + "".join(f"<div>{tr(k, kel, 'small')}{tr(v, vel, 'b')}</div>" for k, kel, v, vel in rows) + "</div>")
    out.append(f'<section class="card">{tr("Summary", "Περίληψη", "h2")}{tr(summary, n.get("summary"), "p")}</section>')
    if n.get("summary") and n.get("summary_en"):
        out.append(f'<section class="card en-only" lang="el"><h2>Στα ελληνικά</h2><p>{e(n["summary"])}</p></section>')
    srcs = "".join(f'<li><a href="{e(s.get("url"))}" target="_blank" rel="noopener">{e(s.get("name"))}</a></li>'
                   for s in n.get("sources") or [])
    out.append(f'<section class="card">{tr("Sources", "Πηγές", "h2")}<ul class="src">{srcs}</ul>'
               + tr(f"Summary written by {CALL}. Always check the official source for the latest schedule and QSL details.",
                    f"Περίληψη από τον {CALL}. Για το τελευταίο πρόγραμμα και το QSL δες πάντα την επίσημη πηγή.", "p", ' class="note"') + "</section>")
    if others:
        li = "".join(row(o) for o in others[:6])
        out.append(f'<section class="card">{tr("More DX on the air", "Κι άλλα DX", "h2")}<ul class="more">{li}</ul></section>')
    out.append(FOOT)
    return "".join(out)


def state(n):
    s, en = pdate(n.get("start")), pdate(n.get("end")) or pdate(n.get("start"))
    if not en:
        return "soon"
    if en < dt.date.today():
        return "done"
    return "live" if not s or s <= dt.date.today() else "soon"


def index_page(items):
    """Το αρχείο: όλες οι ειδήσεις σε τρεις ομάδες. Χωρίς JavaScript φαίνονται όλες μαζί."""
    url = f"{SITE}/dx/"
    end = lambda n: n.get("end") or n.get("start") or ""
    groups = [("live", "On the air", "Στον αέρα", sorted((n for n in items if state(n) == "live"), key=end)),
              ("soon", "Coming up", "Έρχονται", sorted((n for n in items if state(n) == "soon"), key=lambda n: n.get("start") or "9")),
              ("done", "Ended", "Έληξαν", sorted((n for n in items if state(n) == "done"), key=end, reverse=True))]
    tabs = "".join(f'<button data-g="{g}" aria-pressed="false">{tr(en, el)} <span class="n">{len(ns)}</span></button>' for g, en, el, ns in groups)
    used = [k for k in TYPES if any(n.get("type") == k for n in items)]
    opts = tr("All types", "Όλα τα είδη", "option", ' value=""') + "".join(tr(TYPES[k], TYPES_EL[k], "option", f' value="{k}"') for k in used)
    def attrs(n):
        find = f'{n.get("entity") or ""} {n.get("entity_en") or ""} {" ".join(n.get("bands") or [])} {" ".join(n.get("modes") or [])}'
        return f' data-s="{e(n.get("start"))}" data-e="{e(n.get("end"))}" data-type="{e(n.get("type"))}" data-find="{e(find)}"'
    body = "".join(f'<section class="group" id="{g}">{tr(en, el, "h2")}<ul class="more">'
                   + "".join(row(n, attrs(n)) for n in ns) + "</ul></section>\n" for g, en, el, ns in groups)
    return (head(f"DX News: DXpeditions, special calls & contests | {CALL}",
                 "Current and upcoming DXpeditions, special event stations and contests, with dates, bands and QSL info. Curated by SV7FSG.", url)
            + tr("DX News", "DX Νέα", "h1", ' class="long"')
            + '<p class="sub">' + tr("DXpeditions, special event stations and contests, with dates, bands and QSL info.",
                                     "DXpeditions, special calls και contests, με ημερομηνίες, μπάντες και QSL.") + ' <a href="/feed.xml">RSS</a></p>'
            + f'<div id="tools" hidden><div id="tabs">{tabs}</div><div class="find"><label>{tr("Search", "Αναζήτηση")}'
              f'<input id="q" type="search" autocomplete="off"></label><label>{tr("Type", "Είδος")}<select id="type">{opts}</select></label></div></div>'
            + body + tr("Nothing matches. Try another word or type.", "Δεν βρέθηκε κάτι. Δοκίμασε άλλη λέξη ή άλλο είδος.", "p", ' id="none" hidden') + FOOT)


def rss(items):
    now = format_datetime(dt.datetime.now(dt.timezone.utc))
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
           f"<title>{CALL} DX News</title><link>{SITE}/dx/</link>",
           "<description>DXpeditions, special event stations and contests, with dates, bands and QSL info.</description>",
           f'<language>en</language><lastBuildDate>{now}</lastBuildDate><atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>']
    for n in sorted(items, key=lambda x: x.get("added") or "", reverse=True)[:50]:
        u = f"{SITE}/dx/{n['slug']}/"
        added = dt.datetime.fromisoformat((n.get("added") or "2026-01-01") + "T06:00:00+00:00")
        d = dates_text(n)
        desc = (f"[{d}] " if d else "") + (n.get("summary_en") or n.get("summary") or "")
        out.append(f"<item><title>{e(title_of(n))}</title><link>{u}</link><guid isPermaLink=\"true\">{u}</guid>"
                   f"<pubDate>{format_datetime(added)}</pubDate><description>{e(desc)}</description></item>")
    out.append("</channel></rss>\n")
    return "".join(out)


SEC_TOPICS = {"gnss": "GNSS", "sdr": "SDR", "drones": "Drones & C-UAS", "satellite": "Satellites",
              "cellular": "Cellular / 5G", "wireless": "Wi-Fi, Bluetooth & IoT", "radio": "Radio & EW", "policy": "Policy & regulation"}
SEC_CSS = """
.sec-item{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px 24px;margin-bottom:16px}
.sec-item h2{font-size:1.15rem;margin:8px 0 8px;line-height:1.35}
.sec-item p{color:#c3cde0}
.sec-item details{margin-top:10px;color:var(--muted)}
.sec-item details p{color:#aab6cc;margin-top:6px}
.sec-item .src{margin-top:10px;font-size:.88rem;color:var(--muted)}
.tip{border-left:3px solid var(--amber);padding:6px 0 6px 18px;margin:26px 0}
.tip h2{font-size:1.1rem;margin-bottom:6px}
"""


def sec_page(d, newer, older):
    url = f"{SITE}/security/{d['id']}/"
    items = []
    for it in d.get("items", []):
        srcs = ", ".join(f'<a href="{e(s_.get("url"))}" target="_blank" rel="noopener">{e(s_.get("name"))}</a>' for s_ in it.get("sources") or [])
        el = (f'<details class="en-only" lang="el"><summary>Στα ελληνικά</summary><p><b>{e(it.get("title_el"))}</b></p><p>{e(it.get("summary_el"))}</p></details>'
              if it.get("summary_el") else "")
        items.append(f'<article class="sec-item"><span class="type">{e(SEC_TOPICS.get(it.get("topic"), it.get("topic")))}</span>'
                     f'{tr(it.get("title_en"), it.get("title_el"), "h2")}{tr(it.get("summary_en"), it.get("summary_el"), "p")}{el}<p class="src">{tr("Source", "Πηγή")}: {srcs}</p></article>')
    tip = d.get("tip") or {}
    tip_html = ""
    if tip.get("text_en") or tip.get("text_el"):
        tsrc = ", ".join(f'<a href="{e(s_.get("url"))}" target="_blank" rel="noopener">{e(s_.get("name"))}</a>' for s_ in tip.get("sources") or [])
        tip_html = (f'<section class="tip">{tr(tip.get("title_en") or "Practical tip", tip.get("title_el") or "Πρακτική συμβουλή", "h2")}{tr(tip.get("text_en"), tip.get("text_el"), "p")}'
                    + (f'<details class="en-only" lang="el"><summary>Στα ελληνικά</summary><p><b>{e(tip.get("title_el"))}</b></p><p>{e(tip.get("text_el"))}</p></details>' if tip.get("text_el") else "")
                    + (f'<p class="src">{tr("Source", "Πηγή")}: {tsrc}</p>' if tsrc else "") + "</section>")
    nav = []
    if older: nav.append(f'<a href="/security/{older["id"]}/">← {e(older["date"])}</a>')
    if newer: nav.append(f'<a href="/security/{newer["id"]}/">{e(newer["date"])} →</a>')
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": d.get("title_en"), "datePublished": d.get("date"),
          "description": d.get("intro_en"), "inLanguage": "en", "author": {"@type": "Person", "name": "Athanasios Akasidis (SV7FSG)"},
          "mainEntityOfPage": url, "image": f"{SITE}/assets/og-dx.jpg"}
    return (head(f"{d.get('title_en')} | {CALL}", (d.get("intro_en") or "")[:300], url,
                 '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script><style>" + SEC_CSS + "</style>")
            + f'<div class="crumbs"><a href="/security/">Spectrum &amp; Wireless Security</a> / {e(d.get("date"))}</div>'
            + tr(d.get("title_en"), d.get("title_el"), "h1", ' class="long"') + tr(d.get("intro_en"), d.get("intro_el"), "p", ' class="sub"')
            + (f'<details class="en-only" lang="el" style="margin:-10px 0 24px;color:var(--muted)"><summary>Στα ελληνικά</summary><p>{e(d.get("intro_el"))}</p></details>' if d.get("intro_el") else "")
            + "".join(items) + tip_html
            + (f'<p class="note" style="display:flex;justify-content:space-between">{"".join(nav)}</p>' if nav else "")
            + tr("Curated weekly by SV7FSG from public sources. Always check the original advisory for details.",
                 "Εβδομαδιαία επιλογή του SV7FSG από δημόσιες πηγές. Για λεπτομέρειες δες πάντα την αρχική ανακοίνωση.", "p", ' class="note"')
            + FOOT)


def sec_index(digests):
    url = f"{SITE}/security/"
    if digests:
        li = "".join(f'<li><a href="/security/{d["id"]}/">{tr(d.get("title_en"), d.get("title_el"), "b", ' class="t"')}<span class="d">{e(d.get("date"))}</span></a></li>' for d in digests)
        body = f'<ul class="more">{li}</ul>'
    else:
        body = '<p>' + tr("The first weekly edition is coming soon.", "Η πρώτη εβδομαδιαία έκδοση έρχεται σύντομα.") + '</p>'
    return (head(f"Spectrum & Wireless Security: weekly briefing | {CALL}",
                 "A weekly briefing on GNSS jamming and spoofing, SDR, drones and counter-UAS, satellites, cellular and wireless security. Curated by SV7FSG.", url)
            + '<h1 class="long">Spectrum &amp; Wireless Security</h1>'
            + tr("A weekly briefing on GNSS jamming and spoofing, SDR, drones and counter-UAS, satellites, cellular and wireless security, written by a radio amateur with a background in electronic warfare.",
                 "Εβδομαδιαία σύνοψη για παρεμβολές GNSS, SDR, drones, δορυφόρους, κινητά δίκτυα και ασύρματα, από έναν ραδιοερασιτέχνη με εμπειρία στον ηλεκτρονικό πόλεμο.", "p", ' class="sub"')
            + body + FOOT)


def build_security():
    p = os.path.join(ROOT, "security.json")
    if not os.path.exists(p):
        return []
    data = json.load(open(p, encoding="utf-8"))
    ds = sorted(data.get("digests", []), key=lambda d: d.get("date") or "", reverse=True)
    sdir = os.path.join(ROOT, "security")
    if os.path.isdir(sdir):
        shutil.rmtree(sdir)
    os.makedirs(sdir)
    for i, d in enumerate(ds):
        dd = os.path.join(sdir, d["id"]); os.makedirs(dd, exist_ok=True)
        open(os.path.join(dd, "index.html"), "w", encoding="utf-8").write(sec_page(d, ds[i-1] if i > 0 else None, ds[i+1] if i + 1 < len(ds) else None))
    open(os.path.join(sdir, "index.html"), "w", encoding="utf-8").write(sec_index(ds))
    return [(f"{SITE}/security/", data.get("updated") or None)] + [(f"{SITE}/security/{d['id']}/", d.get("date")) for d in ds]


def main():
    p = os.path.join(ROOT, "news.json")
    data = json.load(open(p, encoding="utf-8"))
    items = data.get("items", [])
    used = set()
    for n in items:
        if not n.get("slug"):
            n["slug"] = make_slug(n)
        base, i = n["slug"], 2
        while n["slug"] in used:
            n["slug"] = f"{base}-{i}"; i += 1
        used.add(n["slug"])
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    open(p, "a", encoding="utf-8").write("\n")

    today = dt.date.today()
    def active(n):
        end = pdate(n.get("end")) or pdate(n.get("start"))
        return not end or end >= today
    order = sorted(items, key=lambda n: (not active(n), n.get("start") or n.get("added") or ""))

    dxdir = os.path.join(ROOT, "dx")
    if os.path.isdir(dxdir):
        shutil.rmtree(dxdir)
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    open(os.path.join(ROOT, "assets", "dx.css"), "w", encoding="utf-8").write(CSS.strip() + "\n")
    for n in items:
        d = os.path.join(dxdir, n["slug"]); os.makedirs(d, exist_ok=True)
        others = [o for o in order if o is not n and active(o)]
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(n, others))
    open(os.path.join(dxdir, "index.html"), "w", encoding="utf-8").write(index_page(order))
    open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8").write(rss(items))

    urls = [(f"{SITE}/", data.get("updated")), (f"{SITE}/dx/", data.get("updated"))]
    urls += [(f"{SITE}/dx/{n['slug']}/", n.get("added")) for n in items]
    urls += build_security()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{u}</loc>" + (f"<lastmod>{m}</lastmod>" if m else "") + "</url>" for u, m in urls]
    sm.append("</urlset>\n")
    open(os.path.join(ROOT, "sitemap.xml"), "w").write("\n".join(sm))
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"OK: {len(items)} σελίδες, feed.xml, sitemap.xml")


if __name__ == "__main__":
    main()
