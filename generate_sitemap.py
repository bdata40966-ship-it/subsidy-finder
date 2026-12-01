import glob
import os

BASE_URL = "https://www.check10.kr"

PRIORITY_MAP = {
    "index.html": ("/", "weekly", "1.0"),
    "unemployment.html": ("/unemployment", "weekly", "0.9"),
    "severance.html": ("/severance", "weekly", "0.9"),
    "cert.html": ("/cert", "weekly", "0.9"),
    "guide.html": ("/guide", "weekly", "0.9"),
    "rent-tax.html": ("/rent-tax", "weekly", "0.8"),
    "subsidy.html": ("/subsidy", "weekly", "0.7"),
    "about.html": ("/about", "monthly", "0.6"),
    "contact.html": ("/contact", "monthly", "0.6"),
    "privacy.html": ("/privacy", "monthly", "0.5"),
    "terms.html": ("/terms", "monthly", "0.5"),
}

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    html_files = sorted(glob.glob(os.path.join(here, "*.html")))
    entries = []

    for path in html_files:
        name = os.path.basename(path)
        if name in PRIORITY_MAP:
            slug, freq, prio = PRIORITY_MAP[name]
        elif name.startswith("guide-"):
            slug = "/" + name[:-5]
            freq, prio = "monthly", "0.85"
        else:
            continue
        entries.append((f"{BASE_URL}{slug}", freq, prio))

    # Sort by priority desc then url
    entries.sort(key=lambda x: (-float(x[2]), x[0]))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, freq, prio in entries:
        lines.append(f"  <url><loc>{url}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>")
    lines.append("</urlset>")

    out_path = os.path.join(here, "sitemap.xml")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Generated {out_path} with {len(entries)} URLs.")

if __name__ == "__main__":
    main()
