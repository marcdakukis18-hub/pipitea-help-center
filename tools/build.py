#!/usr/bin/env python3
"""Build the PiPi Tea Help Center static site from tools/data.json.

    python tools/build.py                 # noindex (default, see README)
    python tools/build.py --index         # allow search engines to index the site
    python tools/build.py --base /repo/   # only if the site lives under /repo/ and you
                                          # want the 404 page to be exact (optional)

Writes into the repo root: index.html, 404.html, categories/*.html, articles/*.html,
search-index.json, robots.txt, .nojekyll. Needs: pip install beautifulsoup4

The support email address is NOT baked in here. It is a setting in assets/js/config.js.
"""
import argparse
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((Path(__file__).with_name("data.json")).read_text(encoding="utf-8"))

STORE = "https://pipitea.com"
PHONE_TEXT = "1 888 658 8048"
PHONE_TEL = "+18886588048"
CONTACT_PAGE = STORE + "/pages/contact"
TRACK_URL = STORE + "/apps/parcelpanel"
CHAT_URL = STORE + "/apps/help#chat"

FOOTER_LINKS = [
    ("Contact us", STORE + "/pages/contact"),
    ("Guarantee", STORE + "/pages/guarantee"),
    ("Shipping Guide", STORE + "/pages/shipping-policy"),
    ("Buyer Protection", STORE + "/pages/returns-refund-policy"),
    ("About Us", STORE + "/pages/about-us"),
    ("FAQ", STORE + "/pages/faq"),
    ("Terms of Service", STORE + "/pages/terms-of-use-pipi-tea"),
    ("Privacy Statement", STORE + "/pages/privacy-policy-pipi-tea"),
]

CATS = {c["slug"]: c for c in DATA["categories"]}
ARTS = DATA["articles"]
CAT_ORDER = [c["slug"] for c in DATA["categories"]]


def esc(s):
    return escape(str(s), quote=True)


# ------------------------------------------------------------------ icons
def icon(path, size=22):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{path}</svg>')


ICON_SEARCH = icon('<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>', 22)
ICON_CHAT = icon('<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>')
ICON_PHONE = icon('<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>')
ICON_MAIL = icon('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>')
ICON_BOX = icon('<path d="M3 7.5L12 3l9 4.5v9L12 21l-9-4.5z"/><path d="M3 7.5l9 4.5 9-4.5M12 12v9"/>')
ICON_CHEV = icon('<path d="M9 6l6 6-6 6"/>', 20)

CUP_SVG = (
    '<svg class="hero-cup" viewBox="0 0 460 460" fill="none" stroke="#F3E9D2" stroke-linecap="round" aria-hidden="true" focusable="false">'
    '<circle cx="230" cy="230" r="215" stroke-width="2" stroke-opacity=".5"/>'
    '<circle cx="230" cy="230" r="182" stroke-width="1.5" stroke-opacity=".3"/>'
    '<path d="M358 202h40a28 28 0 0 1 0 56h-40" stroke-width="2.5" stroke-opacity=".7"/>'
    '<circle cx="230" cy="230" r="130" stroke-width="2.5" stroke-opacity=".7"/>'
    '<circle cx="230" cy="230" r="114" stroke-width="1.5" stroke-opacity=".4"/>'
    '<circle cx="230" cy="230" r="100" fill="#F3E9D2" fill-opacity=".1" stroke-width="1.5" stroke-opacity=".35"/>'
    '<path d="M168 226a66 66 0 0 1 52-52M176 262a58 58 0 0 0 40 34" stroke-width="2" stroke-opacity=".4"/>'
    '</svg>'
)


# ------------------------------------------------------------------ helpers
def cat_name(slug):
    return CATS[slug]["name"]


def art_url(slug, root):
    return f"{root}articles/{slug}.html"


def cat_url(slug, root):
    return f"{root}categories/{slug}.html"


def count_label(n):
    return f"{n} article" + ("" if n == 1 else "s")


def slug_from_href(href):
    m = re.search(r"/articles/([^/?#]+)", href)
    return m.group(1) if m else None


UNMAPPED = []


def clean_body(slug, html):
    """Sanitise an article body and point internal links at local pages."""
    soup = BeautifulSoup(html, "html.parser")
    for t in soup.find_all(["script", "style", "iframe", "form", "object", "embed", "link", "meta"]):
        t.decompose()
    for tag in soup.find_all(True):
        keep = {}
        if tag.name == "a" and tag.get("href"):
            keep["href"] = tag["href"]
            if tag.get("title"):
                keep["title"] = tag["title"]
        if tag.name == "img" and tag.get("src"):
            keep = {"src": tag["src"], "alt": tag.get("alt", ""), "loading": "lazy"}
        tag.attrs = keep
    for a in soup.find_all("a"):
        href = a.get("href", "")
        if not href or href.startswith(("mailto:", "tel:", "#")):
            continue
        p = urlparse(href)
        host = (p.netloc or "").lower()
        internal = (not host) or host in {"help.pipitea.com", "pipitea.com", "www.pipitea.com"}
        if internal:
            s = slug_from_href(p.path)
            if s and s in ARTS:
                a["href"] = f"{s}.html"
                continue
            m = re.search(r"/categories/([^/?#]+)", p.path)
            if m and m.group(1) in CATS:
                a["href"] = f"../categories/{m.group(1)}.html"
                continue
            if re.fullmatch(r"/apps/help/?", p.path or ""):
                a["href"] = "../index.html"
                continue
            if s:
                UNMAPPED.append((slug, href))
            if not host:
                a["href"] = STORE + (href if href.startswith("/") else "/" + href)
        if a["href"].startswith("http"):
            a["rel"] = "noopener"
    for p_ in soup.find_all("p"):
        if not p_.get_text(strip=True) and not p_.find("img"):
            p_.decompose()
    return str(soup)


def plain(html):
    return re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text(" ", strip=True)).strip()


# ------------------------------------------------------------------ shared chrome
def header(root):
    return f'''<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="{root}index.html" aria-label="PiPi Tea Help Center home">
      <img src="{root}assets/img/pipitea-logo.png" alt="PiPi Tea" width="302" height="80">
      <span class="brand-sub">Help center</span>
    </a>
    <nav class="top-nav" aria-label="Main">
      <a href="{root}index.html#contact">Contact</a>
      <a href="{STORE}">Shop PiPi Tea</a>
    </nav>
  </div>
</header>'''


def footer(root):
    topics = "".join(f'<li><a href="{cat_url(s, root)}">{esc(cat_name(s))}</a></li>' for s in CAT_ORDER)
    links = "".join(f'<li><a href="{esc(u)}">{esc(t)}</a></li>' for t, u in FOOTER_LINKS)
    return f'''<footer class="site-footer">
  <div class="wrap">
    <div class="grid">
      <div>
        <a href="{root}index.html" aria-label="PiPi Tea Help Center home"><img src="{root}assets/img/pipitea-logo.png" alt="PiPi Tea" width="302" height="80" loading="lazy"></a>
        <p>Answers about orders, subscriptions, returns and more.</p>
      </div>
      <nav aria-label="Help topics">
        <h2>Help topics</h2>
        <ul>{topics}</ul>
      </nav>
      <nav aria-label="PiPi Tea">
        <h2>PiPi Tea</h2>
        <ul>{links}</ul>
      </nav>
    </div>
    <p class="legal">Copyright &copy; 2026 PiPi Tea - All Rights Reserved</p>
  </div>
</footer>'''


def search_form(sid="site-search"):
    return f'''<form class="search" id="{sid}" role="search" data-search action="#">
        <label class="sr-only" for="{sid}-q">Search the help center</label>
        <div class="search-field">
          {ICON_SEARCH}
          <input class="search-input" id="{sid}-q" type="search" name="q" placeholder="Search for answers" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" role="combobox" aria-expanded="false" aria-controls="{sid}-results" aria-autocomplete="list">
          <button class="search-submit" type="submit">Search</button>
        </div>
        <ul class="search-results" id="{sid}-results" role="listbox" aria-label="Search results" hidden></ul>
        <p class="sr-only search-status" role="status" aria-live="polite"></p>
      </form>'''


def contact_strip(root):
    return f'''<aside class="cta" aria-labelledby="cta-h">
      <h2 id="cta-h">Still need help?</h2>
      <p>Our team is happy to help with anything this page didn&rsquo;t answer.</p>
      <div class="cta-actions">
        <a class="btn btn--cream" href="{root}index.html#contact">Send a message</a>
        <a class="btn btn--ghost-cream" href="{CHAT_URL}">Live chat</a>
        <a class="btn btn--ghost-cream" href="tel:{PHONE_TEL}">Call {PHONE_TEXT}</a>
        <a class="btn btn--ghost-cream" data-support-email hidden>Email us</a>
      </div>
    </aside>'''


def page(*, title, desc, root, body, noindex, head_extra="", body_class=""):
    robots = '<meta name="robots" content="noindex">\n  ' if noindex else ""
    return f'''<!doctype html>
<html lang="en" data-root="{root}">
<head>
  <meta charset="utf-8">
  {head_extra}<meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  {robots}<meta name="theme-color" content="#3C2A4D">
  <link rel="icon" type="image/png" href="{root}assets/img/favicon.png">
  <link rel="apple-touch-icon" href="{root}assets/img/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Lora:ital,wght@0,400;0,500;1,400&display=swap">
  <link rel="stylesheet" href="{root}assets/css/styles.css">
</head>
<body{(' class="' + body_class + '"') if body_class else ""}>
<a class="skip-link" href="#main">Skip to content</a>
{header(root)}
<main id="main">
{body}
</main>
{footer(root)}
<script src="{root}assets/js/config.js" defer></script>
<script src="{root}assets/js/app.js" defer></script>
</body>
</html>
'''


def breadcrumb(items):
    """items: [(label, href|None)] - last has no href."""
    lis = []
    for label, href in items:
        if href:
            lis.append(f'<li><a href="{href}">{esc(label)}</a></li>')
        else:
            lis.append(f'<li><span aria-current="page">{esc(label)}</span></li>')
    return f'<nav class="breadcrumb" aria-label="Breadcrumb"><ol>{"".join(lis)}</ol></nav>'


# ------------------------------------------------------------------ pages
def build_home(noindex):
    root = ""
    topics = []
    for s in CAT_ORDER:
        c = CATS[s]
        n = len(c["articles"])
        topics.append(
            f'<li><a class="topic" href="{cat_url(s, root)}">'
            f'<span class="topic-art"><img src="assets/img/topics/{s}.webp" alt="" width="1200" height="675" loading="lazy"></span>'
            f'<span class="topic-body"><span class="topic-name">{esc(c["name"])}</span>'
            f'<span class="topic-count">{count_label(n)}</span></span></a></li>'
        )

    rows = []
    for p in DATA["popular"]:
        s = slug_from_href(p["href"])
        if s not in ARTS:
            continue
        rows.append(
            f'<li><a class="menu-row" href="{art_url(s, root)}">'
            f'<span class="menu-title">{esc(p["title"])}</span>'
            f'<span class="menu-leader" aria-hidden="true"></span>'
            f'<span class="menu-tag">{esc(p["badge"])}</span></a></li>'
        )

    where = "1777091944-where-s-my-order"
    cancel = "1767014787-subscription-policy-cancellation-refund-eligibility"
    ret = "1767014489-return-instructions"
    chips = [
        ("Track my order", "#track"),
        ("Contact us", "#contact"),
        ("Cancel or pause a subscription", art_url(cancel, root)),
        ("Return an item", art_url(ret, root)),
    ]
    chips_html = "".join(f'<li><a class="chip" href="{h}">{esc(t)}</a></li>' for t, h in chips)

    body = f'''<section class="hero" aria-labelledby="hero-h">
  <div class="hero-deco" aria-hidden="true">{CUP_SVG}</div>
  <div class="wrap">
    <h1 id="hero-h">Got questions? We&rsquo;ve got answers.</h1>
    <p class="hero-sub">Search the help center, or reach our team directly.</p>
    {search_form()}
    <ul class="quick" aria-label="Quick links">{chips_html}</ul>
  </div>
</section>

<section class="section" aria-labelledby="topics-h">
  <div class="wrap">
    <div class="section-head"><h2 id="topics-h">Browse by topic</h2></div>
    <ul class="topics">{"".join(topics)}</ul>
  </div>
</section>

<section class="section" aria-labelledby="popular-h">
  <div class="wrap">
    <div class="menu">
      <div class="section-head"><h2 id="popular-h">Popular questions</h2></div>
      <ul class="menu-list">{"".join(rows)}</ul>
    </div>
  </div>
</section>

<section class="section" id="track" aria-labelledby="track-h">
  <div class="wrap">
    <div class="track">
      <div>
        <h2 id="track-h">Track your order</h2>
        <p>See where your PiPi Tea order is and when it should arrive.</p>
      </div>
      <div class="track-actions">
        <a class="btn btn--block" href="{TRACK_URL}">{ICON_BOX} Track my order</a>
        <a class="track-link" href="{art_url(where, root)}">Where&rsquo;s my order?</a>
      </div>
    </div>
  </div>
</section>

<section class="section" id="contact" aria-labelledby="contact-h">
  <div class="wrap">
    <div class="section-head">
      <p class="label">Contact us</p>
      <h2 id="contact-h">Still need help? Reach out.</h2>
      <p>Pick whichever is easiest. We&rsquo;ll take it from there.</p>
    </div>
    <div class="reach reach--simple">
      <div class="card" data-contact-fallback>
        <div class="card-head"><span class="tile">{ICON_MAIL}</span><h3>Send a message</h3></div>
        <p class="card-text">Tell us what&rsquo;s going on and we&rsquo;ll get back to you by email.</p>
        <p class="hours">Opens the contact page on pipitea.com</p>
        <a class="btn btn--block" href="{CONTACT_PAGE}">Open the contact form</a>
      </div>
      <form class="card card-form" data-mailto-form hidden>
        <div class="card-head"><span class="tile">{ICON_MAIL}</span><h3>Send a message</h3></div>
        <p class="card-text">Tell us what&rsquo;s going on and we&rsquo;ll get back to you by email.</p>
        <div class="field-row">
          <div class="field"><label for="f-name">Name</label><input id="f-name" name="name" type="text" autocomplete="name" required></div>
          <div class="field"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" inputmode="email" required></div>
        </div>
        <div class="field-row">
          <div class="field"><label for="f-order">Order number (optional)</label><input id="f-order" name="order" type="text" autocomplete="off"></div>
          <div class="field"><label for="f-topic">Topic</label>
            <select id="f-topic" name="topic" required>
              <option>Order or shipping</option>
              <option>Subscription</option>
              <option>Return or exchange</option>
              <option>Charge or dispute</option>
              <option>Something else</option>
            </select></div>
        </div>
        <div class="field"><label for="f-message">How can we help?</label><textarea id="f-message" name="message" rows="5" required></textarea></div>
        <button class="btn btn--block" type="submit">Send message</button>
        <p class="form-status" role="status" hidden></p>
        <p class="form-note">This opens your email app with your message ready to send. Prefer a web form? Use our <a href="{CONTACT_PAGE}">contact page</a>.</p>
      </form>
      <div class="reach-aside">
        <div class="card">
          <div class="card-head"><span class="tile">{ICON_CHAT}</span><h3>Live chat</h3></div>
          <p class="card-text">Chat with our team online.</p>
          <p class="hours">Mon&ndash;Fri, 8:00 AM&ndash;5:00 PM ET</p>
          <a class="btn btn--block" href="{CHAT_URL}">Start live chat</a>
        </div>
        <div class="card aside-call">
          <div class="card-head"><span class="tile">{ICON_PHONE}</span><h3>Call us</h3></div>
          <p class="card-text">Talk to a person on the phone.</p>
          <p class="hours">Mon&ndash;Sat, 8:00 AM&ndash;8:00 PM ET</p>
          <a class="btn btn--block btn--cream" href="tel:{PHONE_TEL}">{PHONE_TEXT}</a>
          <a class="alt" data-support-email hidden>Email <span data-email-text></span> any time</a>
        </div>
      </div>
    </div>
  </div>
</section>'''
    return page(
        title="PiPi Tea Help Center",
        desc="Find answers about PiPi Tea orders, subscriptions, returns and disputes, or contact our team.",
        root=root, body=body, noindex=noindex,
    )


def build_category(slug, noindex):
    root = "../"
    c = CATS[slug]
    items = []
    for a_slug in c["articles"]:
        a = ARTS[a_slug]
        items.append(
            f'<li><a href="{art_url(a_slug, root)}"><span class="list-title">{esc(a["title"])}</span>'
            f'<span class="chev">{ICON_CHEV}</span></a></li>'
        )
    body = f'''<section class="page-hero">
  <div class="wrap">
    {breadcrumb([("Help center", root + "index.html"), (c["name"], None)])}
    <h1>{esc(c["name"])}</h1>
    <p class="page-meta"><span>{count_label(len(c["articles"]))}</span></p>
    {search_form()}
  </div>
</section>
<section class="section">
  <div class="wrap">
    <ul class="list related">{"".join(items)}</ul>
    {contact_strip(root)}
  </div>
</section>'''
    return page(
        title=f"{c['name']} | PiPi Tea Help Center",
        desc=f"PiPi Tea help articles about {c['name']}.",
        root=root, body=body, noindex=noindex,
    )


def build_article(slug, noindex):
    root = "../"
    a = ARTS[slug]
    c = CATS[a["category"]]
    meta_parts = [p.strip() for p in a["meta"].split("·") if p.strip()]
    meta = "".join(f"<span>{esc(p)}</span>" for p in meta_parts)
    body_html = clean_body(slug, a["body_html"])
    related = [s for s in c["articles"] if s != slug][:4]
    rel_html = ""
    if related:
        lis = "".join(
            f'<li><a href="{s}.html"><span class="list-title">{esc(ARTS[s]["title"])}</span>'
            f'<span class="chev">{ICON_CHEV}</span></a></li>' for s in related
        )
        rel_html = (f'<section class="related" aria-labelledby="rel-h"><h2 id="rel-h">More in {esc(c["name"])}</h2>'
                    f'<ul class="list">{lis}</ul></section>')
    body = f'''<section class="page-hero">
  <div class="wrap">
    {breadcrumb([("Help center", root + "index.html"), (c["name"], cat_url(c["slug"], root)), (a["h1"], None)])}
    <h1>{esc(a["h1"])}</h1>
    {f'<p class="page-meta">{meta}</p>' if meta else ""}
  </div>
</section>
<section class="section">
  <div class="wrap">
    <article class="doc"><div class="doc-body">
{body_html}
    </div></article>
    {rel_html}
    {contact_strip(root)}
  </div>
</section>'''
    text = plain(a["body_html"])
    desc = (text[:150].rsplit(" ", 1)[0] + "…") if len(text) > 150 else text
    return page(title=f"{a['h1']} | PiPi Tea Help Center", desc=desc or a["h1"], root=root, body=body, noindex=noindex)


def build_404(base):
    root = ""
    if base:
        base_tag = f'<base href="{esc(base)}">\n  '
    else:
        # GitHub Pages serves 404.html for any depth, so work out the site root in the browser:
        # project sites live under /<repo>/, user sites and custom domains at /.
        base_tag = ('<script>(function(){var p=location.pathname.split("/"),b="/";'
                    'if(/\\.github\\.io$/.test(location.hostname)&&p[1]&&p[1].indexOf(".")<0)b="/"+p[1]+"/";'
                    'document.write(\'<base href="\'+b+\'">\');})();</script>\n  ')
    body = '''<section class="page-hero">
  <div class="wrap">
    <h1>We couldn&rsquo;t find that page</h1>
    <p class="page-meta"><span>It may have moved. Try a search, or head back to the help center.</span></p>
    ''' + search_form() + '''
    <p class="back-link"><a class="btn btn--cream" href="index.html">Back to the help center</a></p>
  </div>
</section>'''
    return page(title="Page not found | PiPi Tea Help Center", desc="Page not found.", root=root,
                body=body, noindex=True, head_extra=base_tag)


def build_search_index():
    out = []
    for slug, a in ARTS.items():
        out.append({
            "t": a["title"],
            "u": f"articles/{slug}.html",
            "c": cat_name(a["category"]),
            "x": plain(a["body_html"])[:4000],
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", action="store_true", help="allow search engines to index the site")
    ap.add_argument("--base", default="", help="site path prefix for the 404 page, e.g. /pipitea-help-center/")
    args = ap.parse_args()
    noindex = not args.index

    for d in ("categories", "articles"):
        (ROOT / d).mkdir(exist_ok=True)
        for f in (ROOT / d).glob("*.html"):
            f.unlink()

    (ROOT / "index.html").write_text(build_home(noindex), encoding="utf-8")
    for s in CAT_ORDER:
        (ROOT / "categories" / f"{s}.html").write_text(build_category(s, noindex), encoding="utf-8")
    for s in ARTS:
        (ROOT / "articles" / f"{s}.html").write_text(build_article(s, noindex), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(args.base), encoding="utf-8")
    (ROOT / "search-index.json").write_text(json.dumps(build_search_index(), ensure_ascii=False), encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nDisallow: /\n" if noindex else "User-agent: *\nAllow: /\n", encoding="utf-8")

    print(f"built: 1 home, {len(CAT_ORDER)} topics, {len(ARTS)} articles, 404, search index "
          f"({'noindex' if noindex else 'indexable'})")
    if UNMAPPED:
        print("unmapped internal links (left pointing at pipitea.com):")
        for s, h in UNMAPPED:
            print("  ", s, "->", h)


if __name__ == "__main__":
    main()
