#!/usr/bin/env python3
"""
Φτιάχνει από το news.json:
  - μία σελίδα για κάθε είδηση:  dx/<slug>/index.html
  - dx/index.html (αρχείο με όλες τις ειδήσεις)
  - feed.xml (RSS), sitemap.xml, robots.txt
  - το στατικό κείμενο της αρχικής, μέσα στο index.html (νεότερες ειδήσεις, σταθμός, Security)
Οι σελίδες είναι στα αγγλικά και το assets/site.js τις γυρίζει στα ελληνικά (από τα data-el).
Τρέξε:  python3 build.py
"""
import json, math, os, re, shutil, html, unicodedata, datetime as dt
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
.card .grid{margin:14px 0 16px}
.card p+p{margin-top:10px}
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


# ---------- Κουτί «From SV7FSG»: απόσταση, κατεύθυνση και ώρες από τον σταθμό ----------
HOME = (41.146, 24.875)      # το κέντρο του locator KN21KD (πλάτος, μήκος)
EARTH_KM = 6371.0            # μέση ακτίνα της Γης
NEAR_KM = 2500               # ως εδώ (περίπου η Ευρώπη) ισχύουν άλλες μπάντες απ' ό,τι στο DX


def path_to(lat, lon):
    """Απόσταση (km) και αζιμούθιο (μοίρες από τον βορρά) του μέγιστου κύκλου από τον σταθμό."""
    la1, lo1, la2, lo2 = map(math.radians, (*HOME, lat, lon))
    dlo = lo2 - lo1
    a = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2   # haversine
    km = 2 * EARTH_KM * math.asin(math.sqrt(a))
    az = math.degrees(math.atan2(math.sin(dlo) * math.cos(la2),
                                 math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlo)))
    return km, az % 360


def sun_up(lat, lon, day, minute):
    """True αν ο ήλιος είναι πάνω από τον ορίζοντα στο σημείο, minute λεπτά μετά τις 00:00 UTC.
    Απλός τύπος (απόκλιση του ήλιου + εξίσωση του χρόνου), με ακρίβεια λίγων λεπτών."""
    g = 2 * math.pi * (day.timetuple().tm_yday - 1 + minute / 1440) / 365
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    hour_angle = math.radians((minute + eqt + 4 * lon) / 4 - 180)
    la = math.radians(lat)
    height = math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(hour_angle)
    return height > math.sin(math.radians(-0.83))      # -0.83°: ανατολή/δύση με τη διάθλαση


def windows(flags, step):
    """Από μια λίστα True/False για όλο το 24ωρο, τα διαστήματα True ως κείμενο: ["15:00–18:45"].
    Το 24ωρο είναι κύκλος, άρα ένα διάστημα μπορεί να περνά τα μεσάνυχτα. Κάτω από 30΄ δεν μετρά."""
    n, out = len(flags), []
    hm = lambda i: f"{i % n * step // 60:02d}:{i % n * step % 60:02d}"
    for i in range(n):
        if flags[i] and not flags[i - 1]:              # εδώ ξεκινά ένα διάστημα
            k = 0
            while k < n and flags[(i + k) % n]:
                k += 1
            if k * step >= 30:
                out.append(f"{hm(i)}–{hm(i + k)}")
    return out


def path_day(n):
    """Η μέρα για τις ώρες του ήλιου: το μέσο της δραστηριότητας (ή η μέρα που μπήκε η είδηση)."""
    s, en = pdate(n.get("start")), pdate(n.get("end"))
    if s and en:
        return s + (en - s) / 2
    return s or en or pdate(n.get("added")) or dt.date.today()


def band_hints(km, lat, lon, day):
    """Δύο προτάσεις (αγγλικά, ελληνικά) για μπάντες και ώρες. Γενικός κανόνας, ΟΧΙ πρόβλεψη:
    οι ψηλές μπάντες θέλουν φως και στις δύο άκρες, οι χαμηλές θέλουν νύχτα και στις δύο."""
    step = 15
    ups = [(sun_up(*HOME, day, m), sun_up(lat, lon, day, m)) for m in range(0, 1440, step)]
    light = windows([a and b for a, b in ups], step)
    dark = windows([not a and not b for a, b in ups], step)
    en_d, el_d = f"{day.day} {MONTHS[day.month-1]}", f"{day.day} {MONTHS_EL[day.month-1]}"
    en_t, el_t = " and ".join, " και ".join
    if km < 500:
        hi, lo = "80 and 40 m", "160 and 80 m"
    elif km < 1200:
        hi, lo = "40 and 30 m", "160, 80 and 40 m"
    elif km < NEAR_KM:
        hi, lo = "20, 17 and 15 m", "80 and 40 m"
    else:
        hi, lo = "17, 15, 12 and 10 m", "160, 80 and 40 m"
    el = lambda b: b.replace(" and ", " και ")
    if light:
        a = (f"Around {en_d} it is daylight at both ends at about {en_t(light)} UTC, typically the better time for {hi}.",
             f"Γύρω στις {el_d} έχει φως και στις δύο άκρες περίπου {el_t(light)} UTC, συνήθως η καλύτερη ώρα για {el(hi)}.")
    else:
        a = (f"Around {en_d} the two ends share almost no daylight, so 20 and 17 m near sunrise or sunset at either end are typically the better try.",
             f"Γύρω στις {el_d} οι δύο άκρες σχεδόν δεν έχουν κοινό φως, οπότε συνήθως αξίζουν περισσότερο τα 20 και 17 m κοντά σε ανατολή ή δύση σε μία από τις δύο άκρες.")
    if dark:
        b = (f"It is dark at both ends at about {en_t(dark)} UTC, typically the time for {lo}.",
             f"Έχει νύχτα και στις δύο άκρες περίπου {el_t(dark)} UTC, συνήθως η ώρα για {el(lo)}.")
    else:
        b = ("The two ends are hardly ever dark at the same time then, so 160 and 80 m are typically very difficult.",
             "Οι δύο άκρες σχεδόν ποτέ δεν έχουν νύχτα μαζί τότε, οπότε τα 160 και 80 m είναι συνήθως πολύ δύσκολα.")
    if km >= NEAR_KM:
        b = (b[0] + " 30 and 20 m typically do best around sunrise and sunset at either end.",
             b[1] + " Τα 30 και 20 m πάνε συνήθως καλύτερα γύρω από την ανατολή και τη δύση σε κάθε άκρη.")
    return a, b


def station_box(n):
    """Το κουτί με όσα ξέρει μόνο ο σταθμός. Χωρίς lat/lon στην είδηση δεν εμφανίζεται."""
    lat, lon = n.get("lat"), n.get("lon")
    if lat is None or lon is None:                     # όχι «if not lat»: το 0 είναι ο ισημερινός
        return ""
    km, az = path_to(lat, lon)
    km = round(km, -1) if km >= 1000 else round(km)
    long_km = round(2 * math.pi * EARTH_KM - km, -1)
    num = lambda v: f"{v:,.0f}"
    deg = lambda v: f"{round(v) % 360}°"
    cells = [("Distance", "Απόσταση", f"{num(km)} km", f"{num(km).replace(',', '.')} km"),
             ("Short path", "Short path", deg(az), deg(az)),
             ("Long path", "Long path", f"{deg(az + 180)}, {num(long_km)} km", f"{deg(az + 180)}, {num(long_km).replace(',', '.')} km")]
    out = [f'<section class="card">{tr(f"From {CALL} (KN21KD)", f"Από τον {CALL} (KN21KD)", "h2")}<div class="grid">',
           *(f"<div>{tr(k, kel, 'small')}{tr(v, vel, 'b')}</div>" for k, kel, v, vel in cells), "</div>"]
    out += [tr(en, el, "p") for en, el in band_hints(km, lat, lon, path_day(n))]
    if n.get("sv7fsg_note"):                           # η εμπειρία του σταθμού, αν τη γράψει ο Θανάσης
        out.append(tr(n["sv7fsg_note"], n.get("sv7fsg_note_el"), "p"))
    pos = f"{abs(lat):.1f}°{'N' if lat >= 0 else 'S'} {abs(lon):.1f}°{'E' if lon >= 0 else 'W'}"
    out.append(tr(f"Great-circle figures from Xanthi, Greece to about {pos}. Bands and hours are a general rule from distance and daylight, not a propagation forecast.",
                  f"Υπολογισμός μέγιστου κύκλου από την Ξάνθη ως περίπου {pos}. Μπάντες και ώρες είναι γενικός κανόνας από την απόσταση και το φως της μέρας, όχι πρόβλεψη διάδοσης.",
                  "p", ' class="note"') + "</section>")
    return "".join(out)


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
    out.append(station_box(n))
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


# ---------- Στατική αρχική ----------
# Το index.html γράφεται με το χέρι. Εδώ γεμίζουμε μόνο τα κείμενα που αλλιώς θα έβαζε η
# JavaScript, στα αγγλικά, ώστε η σελίδα να διαβάζεται ολόκληρη και χωρίς αυτήν (π.χ. από τη Google).
# Τα στοιχεία του σταθμού διαβάζονται από το CONFIG και το I18N του ίδιου του index.html:
# αλλάζεις κάτι μόνο εκεί και το build.py το περνά και στο στατικό κείμενο.
HOME_NEWS = 6


def first_sentence(t):
    """Η πρώτη πρόταση. Δεν κόβει μετά από συντομογραφίες όπως «St. Kitts» ή «J.C. Bose»."""
    for m in re.finditer(r"[.!?][\"')]*\s+(?=[A-Z0-9\"'(])", t or ""):
        last = t[:m.start()].split()[-1:] or [""]
        if t[m.start()] == "." and re.search(r"(^|\W)(St|Mt|No|Nr|Dr|Mr|Mrs|Ms|vs|approx|ca|Is|[A-Z])$", last[0]):
            continue
        return t[:m.end()].strip()
    return (t or "").strip()


def js_value(src, key):
    """Η αγγλική τιμή ενός πεδίου του CONFIG/I18N: key: "κείμενο" ή key: { el: ..., en: ... }."""
    text = r'"((?:[^"\\]|\\.)*)"|`([^`]*)`'
    m = re.search(rf"(?<![\w.]){key}\s*:\s*(?:{text})", src)
    if not m:
        m = re.search(rf"(?<![\w.]){key}\s*:\s*\{{\s*el\s*:\s*(?:\"(?:[^\"\\]|\\.)*\"|`[^`]*`)\s*,\s*en\s*:\s*(?:{text})", src)
    if not m:
        raise SystemExit(f"index.html: δεν βρέθηκε το «{key}» (CONFIG ή I18N)")
    return m[1] if m[1] is not None else m[2]


def js_list(src, start):
    """Μια λίστα JavaScript που είναι και έγκυρο JSON, π.χ. modes: ["SSB","FM"]."""
    m = re.search(start + r"\s*(\[.*?\])\s*[,;]\s*(?://.*)?$", src, re.M)
    if not m:
        raise SystemExit(f"index.html: δεν βρέθηκε η λίστα «{start}»")
    return json.loads(m[1])


def home_card(n):
    """Μία κάρτα είδησης, με τις ίδιες κλάσεις που βάζει η JavaScript, και μία πρόταση."""
    link, ent, dates = f"/dx/{n['slug']}/", n.get("entity_en") or n.get("entity"), dates_text(n)
    return (f'<article class="ncard"><div class="ntop"><span class="ntype">{e(TYPES.get(n.get("type"), n.get("type")))}</span></div>'
            f'<div><h3 class="ncall"><a href="{link}">{e(n.get("call") or n.get("title"))}</a></h3>'
            + (f'<div class="nent">{e(ent)}</div>' if ent else "") + "</div>"
            + (f'<div class="ndates">{e(dates)}</div>' if dates else "")
            + f'<p class="nsum">{e(first_sentence(n.get("summary_en") or n.get("summary")))}</p>'
            f'<div class="nsrc"><a href="{link}">Details</a></div></article>')


def build_home(items):
    p = os.path.join(ROOT, "index.html")
    src = open(p, encoding="utf-8").read()
    cfg = src[src.index("const CONFIG = {"):src.index("const I18N = {")]
    i18n = src[src.index("\n  en: {", src.index("const I18N = {")):]      # μόνο το αγγλικό κομμάτι
    c, t = (lambda k: js_value(cfg, k)), (lambda k: js_value(i18n, k))
    body = src.index("<body>")
    script = src.index("<script>", body)
    out = src[body:script]                      # αλλάζουμε μόνο το HTML, ποτέ το <head> ή τον κώδικα

    def block(name, content):
        """Βάζει το content ανάμεσα στα σημάδια <!-- static:name --> και <!-- /static:name -->."""
        nonlocal out
        out, k = re.subn(rf"(<!-- static:{name} -->).*?(<!-- /static:{name} -->)",
                         lambda m: m[1] + content + m[2], out, flags=re.S)
        if k != 1:
            raise SystemExit(f"index.html: λείπουν τα σημάδια static:{name}")

    def text(el_id, content):
        """Γράφει κείμενο στο στοιχείο με αυτό το id (που δεν έχει άλλα στοιχεία μέσα του)."""
        nonlocal out
        out, k = re.subn(rf'(<(\w+)\b[^>]*\bid="{el_id}"[^>]*>)[^<]*(</\2>)', lambda m: m[1] + e(content) + m[3], out)
        if k != 1:
            raise SystemExit(f"index.html: δεν βρέθηκε το id «{el_id}»")

    # Κάθε data-i18n παίρνει το αγγλικό του κείμενο και κάθε data-cfg την τιμή του CONFIG.
    # Το data-i18n-label είναι ετικέτα (aria-label) και όχι κείμενο, γι' αυτό δεν το πιάνουμε εδώ.
    out = re.sub(r'(<(\w+)\b[^>]*\bdata-i18n="(\w+)"[^>]*>)[^<]*(</\2>)', lambda m: m[1] + e(t(m[3])) + m[4], out)
    out = re.sub(r'(<(\w+)\b[^>]*\bdata-cfg="(\w+)"[^>]*>)[^<]*(</\2>)', lambda m: m[1] + e(c(m[3])) + m[4], out)

    # Ο σταθμός
    text("intro", c("intro"))
    for k in ("rigNote", "rig2Note", "antennaNote", "powerNote"):
        text(k, c(k))
    text("yr", str(dt.date.today().year))
    block("call", "".join(f"<button>{e(ch)}</button>" for ch in c("call")))
    block("about", c("about"))                  # είναι ήδη HTML (<p>, <b>)
    block("facts", "".join(f"<div><dt>{e(t(k))}</dt><dd>{e(c(v))}</dd></div>" for k, v in
                           (("f_call", "call"), ("f_op", "name"), ("f_qth", "qth"), ("f_loc", "locator"),
                            ("f_zone", "zones"), ("f_lic", "licensed"))))
    active = js_list(cfg, "activeBands:")
    block("bands", "".join(f'<div class="band {"on" if m in active else "off"}"><div class="m">{e(m)}</div><div class="f">{e(f)} MHz</div></div>'
                           for m, f in js_list(src, "const LIMITS =")))
    block("modes", " ".join(f'<span class="mode-chip">{e(m)}</span>' for m in js_list(cfg, "modes:")))
    names = {"lotw": "LoTW", "eqsl": "eQSL", "bureau": "Bureau", "direct": "Direct", "clublog": "Club Log"}
    ways = dict(re.findall(r"(\w+)\s*:\s*(true|false|null)", re.search(r"\n\s*qsl:\s*\{(.*?)\}", cfg)[1]))
    shown = [k for k in names if ways.get(k) in ("true", "false")]
    block("qsl", "".join(f'<li class="{"yes" if ways[k] == "true" else "no"}"><b>{names[k]}</b><small>{e(t("q_" + k))}</small></li>' for k in shown)
          or f'<li><b>{e(t("q_ask"))}</b><small>{e(c("email"))}</small></li>')
    block("contact", f'<a class="btn btn-primary" href="mailto:{e(c("email"))}">{e(c("email"))}</a>'
          + "".join(f'<a class="btn btn-ghost" href="{e(c(k))}" target="_blank" rel="noopener">{name}</a>'
                    for k, name in (("qrz", "QRZ.com"), ("youtube", "YouTube"), ("instagram", "Instagram")) if c(k)))

    # Οι νεότερες ειδήσεις, με τη σειρά που τις βάζει και η JavaScript: πρώτα όσες ισχύουν, μετά κατά "added"
    news = sorted(items, key=lambda n: n.get("added") or "", reverse=True)
    news.sort(key=lambda n: state(n) == "done" and bool(n.get("start") or n.get("end")))
    block("news", "\n".join(home_card(n) for n in news[:HOME_NEWS]))

    # Η νεότερη έκδοση Spectrum & Wireless Security
    sp = os.path.join(ROOT, "security.json")
    ds = json.load(open(sp, encoding="utf-8")).get("digests", []) if os.path.exists(sp) else []
    if ds:
        d = max(ds, key=lambda x: x.get("date") or "")
        text("secDate", fdate(pdate(d.get("date"))))
        text("secTitle", d.get("title_en"))
        text("secIntro", d.get("intro_en"))
        block("security", "".join(f"<li>{e(i.get('title_en'))}</li>" for i in (d.get("items") or [])[:5]))
        out = re.sub(r'(<a id="secLink"[^>]*\bhref=")[^"]*', lambda m: m[1] + f"/security/{d['id']}/", out)

    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(src[:body] + out + src[script:])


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
    build_home(items)
    print(f"OK: {len(items)} σελίδες, feed.xml, sitemap.xml, index.html")


if __name__ == "__main__":
    main()
