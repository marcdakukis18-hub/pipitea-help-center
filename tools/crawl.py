#!/usr/bin/env python3
"""Refresh tools/data.json from the live PiPi Tea help center.

    pip install beautifulsoup4
    python tools/crawl.py        # writes tools/data.json
    python tools/build.py        # rebuilds the pages from it

Only reads public pages at https://pipitea.com/apps/help.
"""
import json, sys, time, urllib.request
from pathlib import Path
from bs4 import BeautifulSoup

BASE = "https://pipitea.com"
OUT = Path(__file__).with_name("data.json")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (pipitea-help-center-sync)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def main():
    home = BeautifulSoup(get(BASE + "/apps/help"), "html.parser")
    portal = home.select_one(".commslayer-customer-portal:has(.hero-section)") or home
    data = {
        "hero": portal.select_one(".hero-section .portal-heading").get_text(" ", strip=True),
        "categories": [],
        "popular": [],
    }
    for a in portal.select(".categories-grid a.category-grid-item"):
        img = a.select_one("img.category-cover")
        data["categories"].append({
            "slug": a["href"].rsplit("/", 1)[-1],
            "name": a.select_one(".category-item-name").get_text(strip=True),
            "count": a.select_one(".category-item-count").get_text(strip=True),
            "img": img["src"] if img else None,
            "articles": [],
        })
    for a in portal.select(".popular-articles-list a.article-row"):
        badge = a.select_one(".article-badge")
        data["popular"].append({
            "href": a["href"],
            "title": a.select_one(".article-row-title").get_text(strip=True),
            "badge": badge.get_text(" ", strip=True) if badge else "",
        })

    arts = {}
    for c in data["categories"]:
        s = BeautifulSoup(get(f"{BASE}/apps/help/categories/{c['slug']}"), "html.parser")
        for a in s.select(".category-articles-list a"):
            href = a["href"]
            slug = href.rsplit("/", 1)[-1]
            c["articles"].append(slug)
            arts.setdefault(slug, {
                "slug": slug, "href": href,
                "title": a.select_one(".article-row-title").get_text(strip=True),
                "category": c["slug"],
            })
        print(c["slug"], len(c["articles"]), file=sys.stderr)

    for slug, a in arts.items():
        s = BeautifulSoup(get(BASE + a["href"]), "html.parser")
        body = s.select_one(".c-article-body")
        meta = s.select_one(".cp-article-meta")
        t = s.select_one(".article-detail .portal-heading")
        a["h1"] = t.get_text(" ", strip=True) if t else a["title"]
        tm = meta.select_one("time") if meta else None
        a["updated_iso"] = tm.get("datetime") if tm else ""
        a["meta"] = meta.get_text(" ", strip=True) if meta else ""
        a["body_html"] = body.decode_contents() if body else ""
        print("ok", slug, len(a["body_html"]), file=sys.stderr)
        time.sleep(0.3)

    data["articles"] = arts
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print("categories", len(data["categories"]), "articles", len(arts), "popular", len(data["popular"]))


if __name__ == "__main__":
    main()
