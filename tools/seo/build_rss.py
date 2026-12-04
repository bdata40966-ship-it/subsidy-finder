"""네이버 서치어드바이저 제출용 RSS(rss.xml)를 만듭니다.

대상: 가이드(guide-*.html), 계산기(unemployment·severance·rent-tax), 자격증 상세(cert/*.html).
제목·설명은 각 페이지의 <title>과 meta description을 그대로 쓰고,
날짜는 Article JSON-LD의 dateModified → 없으면 sitemap.xml의 lastmod 순으로 씁니다.
noindex 페이지는 넣지 않습니다.

사용: python tools/seo/build_rss.py   (저장소 루트에서 실행, 루트에 rss.xml 생성)
"""
import glob
import html
import os
import re
from datetime import datetime, timezone, timedelta

BASE = "https://www.check10.kr"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KST = timezone(timedelta(hours=9))
CALCULATORS = ["unemployment.html", "severance.html", "rent-tax.html"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def sitemap_lastmod():
    text = read(os.path.join(ROOT, "sitemap.xml"))
    return dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", text))


def page_info(rel, lastmods):
    s = read(os.path.join(ROOT, rel))
    if re.search(r'<meta name="robots" content="[^"]*noindex', s):
        return None
    title = re.search(r"<title>([^<]+)</title>", s).group(1).strip()
    desc_m = re.search(r'<meta name="description" content="([^"]*)"', s)
    desc = desc_m.group(1).strip() if desc_m else ""
    path = "/" + rel[:-5].replace("\\", "/")
    url = BASE + path
    date_m = re.search(r'"dateModified": "(\d{4}-\d{2}-\d{2})', s)
    date = date_m.group(1) if date_m else lastmods.get(url)
    if not date:
        return None
    return {"title": html.unescape(title), "desc": html.unescape(desc), "url": url, "date": date}


def rfc822(date):
    d = datetime.strptime(date, "%Y-%m-%d").replace(hour=9, tzinfo=KST)
    return d.strftime("%a, %d %b %Y %H:%M:%S +0900")


def esc(t):
    return html.escape(t, quote=False)


def main():
    lastmods = sitemap_lastmod()
    rels = (sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "guide-*.html")))
            + CALCULATORS
            + sorted("cert/" + os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "cert", "*.html"))))
    items = [i for i in (page_info(r, lastmods) for r in rels) if i]
    items.sort(key=lambda i: i["date"], reverse=True)
    newest = items[0]["date"] if items else datetime.now(KST).strftime("%Y-%m-%d")

    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
           "<channel>",
           "<title>10초컷</title>",
           f"<link>{BASE}/</link>",
           "<description>로그인 없이 10초 만에 확인하는 지원금·계산기·직무별 자격증·핵심 가이드</description>",
           "<language>ko</language>",
           f"<lastBuildDate>{rfc822(newest)}</lastBuildDate>",
           f'<atom:link href="{BASE}/rss.xml" rel="self" type="application/rss+xml" />']
    for i in items:
        out += ["<item>",
                f"<title>{esc(i['title'])}</title>",
                f"<link>{i['url']}</link>",
                f'<guid isPermaLink="true">{i["url"]}</guid>',
                f"<description>{esc(i['desc'])}</description>",
                f"<pubDate>{rfc822(i['date'])}</pubDate>",
                "</item>"]
    out += ["</channel>", "</rss>", ""]
    with open(os.path.join(ROOT, "rss.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    print(f"rss.xml: {len(items)} items, newest {newest}")


if __name__ == "__main__":
    main()
