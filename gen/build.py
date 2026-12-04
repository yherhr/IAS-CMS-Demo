#!/usr/bin/env python3
"""Static site generator for the IAS CMS demo.

Reads content/ (YAML + Markdown with front matter, the files Sveltia CMS edits),
writes the finished site to dist/. Run:  python gen/build.py

Every internal link and asset path is depth-relative, so the same build works at
a domain root, under a GitHub Pages sub-path, and opened locally.
Set SITE_URL (e.g. https://example.com.au) to emit canonical URLs and an absolute sitemap.
"""
import hashlib
import html
import os
import re
import shutil
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
DIST = ROOT / "dist"
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")

# ---------------------------------------------------------------- content


def read_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def read_md(path):
    text = Path(path).read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = m.group(2)
    meta["body"] = body.strip()
    return meta


def collection(folder):
    items = []
    for p in sorted((CONTENT / folder).glob("*.md")):
        d = read_md(p)
        d["slug"] = p.stem
        d.setdefault("order", 999)
        items.append(d)
    return sorted(items, key=lambda d: (int(d.get("order") or 999), d.get("title", "")))


S = read_yaml(CONTENT / "settings.yml")
HOME = read_yaml(CONTENT / "pages" / "home.yml")
ABOUT = read_md(CONTENT / "pages" / "about.md")
CONTACT = read_yaml(CONTENT / "pages" / "contact.yml")
SERVICES = collection("services")
INDUSTRIES = collection("industries")
DRAFT = bool(S.get("draft", True))

e = lambda s: html.escape(str(s or ""), quote=True)  # noqa: E731
md = lambda s: markdown.markdown(s or "", extensions=["extra", "sane_lists"])  # noqa: E731

# ---------------------------------------------------------------- icons (inline SVG, no emoji)

ICON_PATHS = {
    "roof": '<path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-5h4v5"/>',
    "solar": '<path d="M4 14h16l-2.5-7h-11z"/><path d="M9.3 7 8 14M14.7 7 16 14M5.3 10.5h13.4"/><path d="M12 14v4M8.5 20h7"/>',
    "tower": '<path d="M12 3v18"/><path d="M8 21l4-13 4 13"/><path d="M9.4 16h5.2M10.4 12h3.2"/><path d="M7 6.5a7 7 0 0 1 10 0M8.8 8.3a4.5 4.5 0 0 1 6.4 0"/>',
    "survey": '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/>',
    "thermal": '<path d="M10 14.5V5a2 2 0 1 1 4 0v9.5a4 4 0 1 1-4 0z"/><path d="M12 9v7"/>',
    "home": '<path d="M4 10.5 12 4l8 6.5V20H4z"/><path d="M9.5 20v-6h5v6"/>',
    "crane": '<path d="M5 21V4h2v17"/><path d="M7 5h13M7 5l5 4"/><path d="M17 5v5"/><path d="M15.5 10h3v3h-3z"/><path d="M3 21h8"/>',
    "field": '<path d="M3 19c3-4 6-6 9-6s6 2 9 6"/><path d="M12 13V6M12 9c-1.5-2-3-2.5-4-2.5M12 8c1.5-2 3-2.5 4-2.5"/>',
    "shield": '<path d="M12 3 5 6v5c0 4.5 3 8 7 10 4-2 7-5.5 7-10V6z"/><path d="m9 12 2 2 4-4"/>',
    "drone": '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M8 8l2.5 2.5M16 8l-2.5 2.5M8 16l2.5-2.5M16 16l-2.5-2.5"/><rect x="10" y="10" width="4" height="4" rx="1"/>',
    "phone": '<path d="M6.5 3h3l1.5 4.5-2 1.5a11 11 0 0 0 6 6l1.5-2L21 14.5v3a2 2 0 0 1-2 2A16 16 0 0 1 4.5 5a2 2 0 0 1 2-2z"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="m3.5 6 8.5 7 8.5-7"/>',
    "pin": '<path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
}
ICON_OPTIONS = ["roof", "solar", "tower", "survey", "thermal", "home", "crane", "field", "shield", "drone"]


def icon(name, size=24, cls="ico"):
    p = ICON_PATHS.get(name) or ICON_PATHS["drone"]
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true" focusable="false">{p}</svg>')


# ---------------------------------------------------------------- paths


def prefix(depth):
    return "../" * depth if depth else ""


def rel_paths(markup, depth):
    """Turn root-relative src/href ("/uploads/x.jpg", "/services/") into depth-relative ones."""
    pre = prefix(depth) or "./"

    def fix(m):
        attr, q, path = m.group(1), m.group(2), m.group(3)
        return f"{attr}={q}{pre}{path}"

    return re.sub(r'\b(src|href)=(["\'])/(?!/)([^"\']*)', fix, markup)


def media(path, depth):
    """Image field values from the CMS look like /uploads/x.jpg."""
    if not path:
        return ""
    if re.match(r"^https?://", path):
        return path
    return prefix(depth) + path.lstrip("/")


def asset_hash(name):
    data = (STATIC / name).read_bytes()
    return hashlib.sha1(data).hexdigest()[:10]


# ---------------------------------------------------------------- layout

NAV = [("services/", "Services", "services"), ("industries.html", "Industries", "industries"),
       ("about.html", "About", "about"), ("contact.html", "Contact", "contact")]


def page(*, title, desc, body, depth, active="", path=""):
    p = prefix(depth)
    css_v, js_v = asset_hash("css/site.css"), asset_hash("js/site.js")
    robots = '<meta name="robots" content="noindex, nofollow">' if DRAFT else ""
    canonical = f'<link rel="canonical" href="{SITE_URL}/{path}">' if SITE_URL else ""
    full_title = f"{title} | {S['business_name']}" if title != S["business_name"] else title
    nav = "".join(
        f'<li><a href="{p}{href}"{" aria-current=\"page\"" if key == active else ""}>{label}</a></li>'
        for href, label, key in NAV)
    quote = e(S.get("quote_button_label") or "Request a quote")
    tel = re.sub(r"[^\d+]", "", S.get("phone", ""))
    draft_bar = ('<div class="draftbar">Demo build. Content is edited from <a href="' + p +
                 'admin/">/admin</a>.</div>') if DRAFT else ""
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
{robots}{canonical}
<meta name="theme-color" content="#12171c">
<link rel="icon" href="{p}favicon.ico" sizes="any">
<link rel="icon" href="{p}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{p}apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..125,400..800&family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="{p}css/site.css?v={css_v}">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
{draft_bar}
<header class="hdr">
  <div class="wrap hdr__in">
    <a class="brand" href="{p or './'}" aria-label="{e(S['business_name'])} home">{icon('drone', 28, 'brand__mark')}<span>{e(S['business_name'])}</span></a>
    <nav class="nav" aria-label="Main"><ul>{nav}</ul></nav>
    <a class="btn btn--cta hdr__cta" href="{p}contact.html#quote">{quote}</a>
    <details class="mnav"><summary aria-label="Menu">{icon('menu', 22)}</summary>
      <ul>{nav}<li><a class="btn btn--cta" href="{p}contact.html#quote">{quote}</a></li></ul>
    </details>
  </div>
</header>
<main id="main">
{rel_paths(body, depth)}
</main>
<footer class="ftr">
  <div class="wrap ftr__in">
    <div>
      <p class="ftr__name">{icon('drone', 22)} {e(S['business_name'])}</p>
      <p>{e(S.get('tagline'))}</p>
      <p class="mono">ABN {e(S.get('abn'))}</p>
    </div>
    <ul class="ftr__list">
      <li><a href="tel:{tel}">{icon('phone', 16)} {e(S.get('phone'))}</a></li>
      <li><a href="mailto:{e(S.get('email'))}">{icon('mail', 16)} {e(S.get('email'))}</a></li>
      <li>{icon('pin', 16)} {e(S.get('location'))}</li>
    </ul>
    <ul class="ftr__list">{nav}</ul>
  </div>
  <div class="wrap ftr__base mono">&copy; <span data-year>2026</span> {e(S['business_name'])}</div>
</footer>
<a class="fab btn btn--cta" href="{p}contact.html#quote">{quote}</a>
<script src="{p}js/site.js?v={js_v}" defer></script>
</body>
</html>"""


def cta_band(depth):
    return f"""<section class="band">
  <div class="wrap band__in">
    <div><h2>{e(HOME.get('cta_heading'))}</h2><p>{e(HOME.get('cta_text'))}</p></div>
    <a class="btn btn--cta btn--lg" href="/contact.html#quote">{e(S.get('quote_button_label'))} {icon('arrow', 18)}</a>
  </div>
</section>"""


def service_rows():
    rows = []
    for i, s in enumerate(SERVICES, 1):
        rows.append(f"""<li><a class="row" href="/services/{s['slug']}.html">
  <span class="row__n mono">{i:02d}</span>
  <span class="row__ico">{icon(s.get('icon'), 30)}</span>
  <span class="row__t"><strong>{e(s.get('title'))}</strong><span>{e(s.get('summary'))}</span></span>
  <span class="row__go">{icon('arrow', 20)}</span>
</a></li>""")
    return f'<ol class="rows">{"".join(rows)}</ol>'


def industry_list():
    items = "".join(f"""<li id="{i['slug']}">{icon(i.get('icon'), 26)}<div><h3>{e(i.get('title'))}</h3>{md(i.get('body'))}</div></li>"""
                    for i in INDUSTRIES)
    return f'<ul class="ind">{items}</ul>'


FLIGHT = """<svg class="hero__art" viewBox="0 0 600 400" aria-hidden="true" focusable="false">
  <g fill="none" stroke="currentColor" stroke-width="1" opacity=".22">
    <path d="M-20 330c90-40 160-30 240-70s150-110 260-90 150 60 160 70"/>
    <path d="M-20 360c90-40 170-20 250-60s150-110 260-90 140 60 150 70"/>
    <path d="M-20 300c90-40 150-40 230-80s150-110 260-90 160 60 170 70"/>
    <path d="M-20 270c90-40 140-50 220-90s150-110 260-90 170 60 180 70"/>
  </g>
  <path class="hero__route" d="M60 320 L170 230 L300 250 L420 120 L540 90" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="6 8"/>
  <g fill="currentColor"><circle cx="60" cy="320" r="5"/><circle cx="170" cy="230" r="5"/><circle cx="300" cy="250" r="5"/><circle cx="420" cy="120" r="5"/></g>
  <g class="hero__wp" font-family="IBM Plex Mono, monospace" font-size="12" fill="currentColor">
    <text x="72" y="336">WP01</text><text x="182" y="224">WP02</text><text x="312" y="266">WP03</text><text x="432" y="114">WP04</text>
  </g>
  <g transform="translate(540 90)" class="hero__uav" stroke="currentColor" stroke-width="2" fill="none">
    <circle r="22" opacity=".35"/><path d="M-9-9 9 9M9-9-9 9"/><circle cx="-11" cy="-11" r="5"/><circle cx="11" cy="-11" r="5"/><circle cx="-11" cy="11" r="5"/><circle cx="11" cy="11" r="5"/>
  </g>
</svg>"""


# ---------------------------------------------------------------- pages


def build_home():
    steps = "".join(f'<li><span class="mono">STEP {i:02d}</span><h3>{e(s.get("title"))}</h3><p>{e(s.get("text"))}</p></li>'
                    for i, s in enumerate(HOME.get("process") or [], 1))
    img = media(HOME.get("hero_image"), 0)
    art = f'<img class="hero__img" src="{img}" alt="" width="1600" height="1000">' if img else FLIGHT
    tel = re.sub(r"[^\d+]", "", S.get("phone", ""))
    body = f"""<section class="hero{' hero--img' if img else ''}">
  {art}
  <div class="wrap hero__in">
    <p class="kicker mono">{e(HOME.get('hero_kicker'))}</p>
    <h1>{e(HOME.get('hero_heading'))}</h1>
    <p class="lede">{e(HOME.get('hero_text'))}</p>
    <div class="actions">
      <a class="btn btn--cta btn--lg" href="/contact.html#quote">{e(S.get('quote_button_label'))} {icon('arrow', 18)}</a>
      <a class="btn btn--ghost btn--lg" href="tel:{tel}">{icon('phone', 18)} {e(S.get('phone'))}</a>
    </div>
    <p class="hero__area mono">{icon('pin', 14)} {e(S.get('service_area'))}</p>
  </div>
</section>
<section class="sec">
  <div class="wrap">
    <div class="sec__head"><p class="mono">01 / SERVICES</p><h2>{e(HOME.get('services_heading'))}</h2></div>
    {service_rows()}
  </div>
</section>
<section class="sec sec--alt">
  <div class="wrap">
    <div class="sec__head"><p class="mono">02 / INDUSTRIES</p><h2>{e(HOME.get('industries_heading'))}</h2></div>
    {industry_list()}
  </div>
</section>
<section class="sec">
  <div class="wrap">
    <div class="sec__head"><p class="mono">03 / PROCESS</p><h2>{e(HOME.get('process_heading'))}</h2></div>
    <ol class="steps">{steps}</ol>
  </div>
</section>
{cta_band(0)}"""
    return page(title=S["business_name"], desc=HOME.get("hero_text", ""), body=body, depth=0, path="")


def build_services_index():
    body = f"""<section class="phead"><div class="wrap">
  <p class="kicker mono">SERVICES</p><h1>{e(HOME.get('services_heading'))}</h1>
  <p class="lede">Every inspection comes with photos, video and a written report.</p>
</div></section>
<section class="sec"><div class="wrap">{service_rows()}</div></section>
{cta_band(1)}"""
    return page(title="Services", desc="Drone inspection services: " + ", ".join(s["title"] for s in SERVICES),
                body=body, depth=1, active="services", path="services/")


def build_service(s):
    img = media(s.get("hero_image"), 1)
    pic = f'<figure class="shot"><img src="{img}" alt="{e(s.get("title"))}" loading="lazy" width="1600" height="1000"></figure>' if img else ""
    others = "".join(f'<li><a href="/services/{o["slug"]}.html">{icon(o.get("icon"), 18)} {e(o["title"])}</a></li>'
                     for o in SERVICES if o["slug"] != s["slug"])
    body = f"""<section class="phead"><div class="wrap phead__in">
  <span class="phead__ico">{icon(s.get('icon'), 44)}</span>
  <div><p class="kicker mono"><a href="/services/">SERVICES</a> / {e(s.get('title')).upper()}</p>
  <h1>{e(s.get('title'))}</h1><p class="lede">{e(s.get('summary'))}</p>
  <a class="btn btn--cta" href="/contact.html?service={e(s['slug'])}#quote">{e(S.get('quote_button_label'))} {icon('arrow', 18)}</a></div>
</div></section>
<section class="sec"><div class="wrap split">
  <article class="prose">{pic}{md(s.get('body'))}</article>
  <aside class="side"><p class="mono">OTHER SERVICES</p><ul>{others}</ul></aside>
</div></section>
{cta_band(1)}"""
    return page(title=s["title"], desc=s.get("summary", ""), body=body, depth=1, active="services",
                path=f"services/{s['slug']}.html")


def build_industries():
    body = f"""<section class="phead"><div class="wrap">
  <p class="kicker mono">INDUSTRIES</p><h1>{e(HOME.get('industries_heading'))}</h1>
</div></section>
<section class="sec"><div class="wrap">{industry_list()}</div></section>
{cta_band(0)}"""
    return page(title="Industries", desc="Industries we inspect for: " + ", ".join(i["title"] for i in INDUSTRIES),
                body=body, depth=0, active="industries", path="industries.html")


def build_about():
    img = media(ABOUT.get("image"), 0)
    pic = f'<figure class="shot"><img src="{img}" alt="" loading="lazy" width="1600" height="1000"></figure>' if img else ""
    body = f"""<section class="phead"><div class="wrap">
  <p class="kicker mono">ABOUT</p><h1>{e(ABOUT.get('heading'))}</h1><p class="lede">{e(ABOUT.get('intro'))}</p>
</div></section>
<section class="sec"><div class="wrap"><article class="prose">{pic}{md(ABOUT.get('body'))}</article></div></section>
{cta_band(0)}"""
    return page(title=ABOUT.get("title", "About"), desc=ABOUT.get("intro", ""), body=body, depth=0,
                active="about", path="about.html")


def build_contact():
    key = (S.get("web3forms_key") or "").strip()
    opts = "".join(f'<option value="{e(s["title"])}" data-slug="{e(s["slug"])}">{e(s["title"])}</option>' for s in SERVICES)
    tel = re.sub(r"[^\d+]", "", S.get("phone", ""))
    notice = "" if key else '<p class="note">Demo: this form isn\'t connected yet. Add a Web3Forms key in Site settings to make it send.</p>'
    body = f"""<section class="phead"><div class="wrap">
  <p class="kicker mono">CONTACT</p><h1>{e(CONTACT.get('heading'))}</h1><p class="lede">{e(CONTACT.get('intro'))}</p>
</div></section>
<section class="sec"><div class="wrap split split--contact">
  <form id="quote" class="form" action="https://api.web3forms.com/submit" method="POST" data-key="{e(key)}"
        data-ok="{e(CONTACT.get('success_message'))}" data-mail="{e(S.get('email'))}">
    {notice}
    <input type="hidden" name="access_key" value="{e(key)}">
    <input type="hidden" name="subject" value="New inspection quote request">
    <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
    <div class="f2">
      <label>Name<input name="name" autocomplete="name" required></label>
      <label>Phone<input name="phone" type="tel" autocomplete="tel" required></label>
    </div>
    <label>Email<input name="email" type="email" autocomplete="email" required></label>
    <div class="f2">
      <label>Site address<input name="site_address" autocomplete="street-address"></label>
      <label>Town<input name="town" autocomplete="address-level2"></label>
    </div>
    <label>Service<select name="service"><option value="">Choose a service</option>{opts}<option value="Other">Something else</option></select></label>
    <label>What do you need checked?<textarea name="message" rows="5" required></textarea></label>
    <button class="btn btn--cta btn--lg" type="submit">{e(S.get('quote_button_label'))} {icon('arrow', 18)}</button>
    <p class="form__msg" role="status" aria-live="polite"></p>
  </form>
  <aside class="side side--contact">
    <p class="mono">DIRECT</p>
    <ul>
      <li><a href="tel:{tel}">{icon('phone', 18)} {e(S.get('phone'))}</a></li>
      <li><a href="mailto:{e(S.get('email'))}">{icon('mail', 18)} {e(S.get('email'))}</a></li>
      <li>{icon('pin', 18)} {e(S.get('location'))}</li>
      <li>{icon('clock', 18)} {e(CONTACT.get('hours'))}</li>
    </ul>
    <p class="mono">SERVICE AREA</p><p>{e(S.get('service_area'))}</p>
  </aside>
</div></section>"""
    return page(title="Request a quote", desc=CONTACT.get("intro", ""), body=body, depth=0, active="contact",
                path="contact.html")


def build_404():
    # Served from any depth and under a repo sub-path, so it is self-contained and works out its own base.
    return f"""<!doctype html><html lang="en-AU"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Page not found | {e(S['business_name'])}</title>
<style>body{{margin:0;min-height:100svh;display:grid;place-items:center;background:#12171c;color:#f3f1ec;font:16px/1.5 system-ui,sans-serif;text-align:center;padding:24px}}
a{{color:#ff7a2f}}h1{{font-size:clamp(28px,6vw,48px);margin:.4em 0}}svg{{opacity:.8}}</style></head>
<body><div>{icon('drone', 56)}<h1>Off the flight path.</h1><p>That page doesn't exist.</p>
<p><a id="home" href="/">Back to the home page</a></p></div>
<script>var h=location.hostname,s=location.pathname.split('/')[1];
document.getElementById('home').href=(h.endsWith('github.io')&&s)?'/'+s+'/':'/';</script></body></html>"""


# ---------------------------------------------------------------- write


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(STATIC, DIST)
    out = {
        "index.html": build_home(),
        "services/index.html": build_services_index(),
        "industries.html": build_industries(),
        "about.html": build_about(),
        "contact.html": build_contact(),
        "404.html": build_404(),
    }
    for s in SERVICES:
        out[f"services/{s['slug']}.html"] = build_service(s)
    for path, markup in out.items():
        f = DIST / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(markup, encoding="utf-8")

    urls = [p for p in out if p != "404.html"]
    base = SITE_URL or ""
    sm = "".join(f"<url><loc>{base}/{p.replace('index.html', '')}</loc></url>" for p in urls)
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    robots = "User-agent: *\nDisallow: /\n" if DRAFT else f"User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {base}/sitemap.xml\n"
    (DIST / "robots.txt").write_text(robots)
    (DIST / ".nojekyll").write_text("")
    print(f"Built {len(out)} pages ({len(SERVICES)} services, {len(INDUSTRIES)} industries) -> {DIST.relative_to(ROOT)}"
          f"{'  [DRAFT: noindex]' if DRAFT else ''}")


if __name__ == "__main__":
    main()
