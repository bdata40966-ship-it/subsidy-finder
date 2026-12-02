import glob
import os
import re
import subprocess

BASE_URL = "https://www.check10.kr"

# 최상위 페이지별 (경로, changefreq, priority)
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
    "method.html": ("/method", "monthly", "0.6"),
    "privacy.html": ("/privacy", "monthly", "0.5"),
    "terms.html": ("/terms", "monthly", "0.5"),
}

# 규칙으로 정해지는 페이지(새 페이지가 생기면 자동으로 이 값이 적용됩니다)
GUIDE_RULE = ("monthly", "0.85")  # guide-*.html
CERT_RULE = ("monthly", "0.75")   # cert/*.html


def load_existing(sitemap_path):
    """기존 sitemap.xml 에 적힌 changefreq/priority 를 읽어 그대로 보존합니다(수동 조정 유지)."""
    existing = {}
    if not os.path.exists(sitemap_path):
        return existing
    with open(sitemap_path, encoding="utf-8") as f:
        text = f.read()
    pattern = (r"<url><loc>([^<]+)</loc>(?:<lastmod>[^<]*</lastmod>)?"
               r"<changefreq>([^<]+)</changefreq><priority>([^<]+)</priority></url>")
    for loc, freq, prio in re.findall(pattern, text):
        existing[loc] = (freq, prio)
    return existing


def git_lastmod(repo_dir, relpath):
    """해당 파일을 마지막으로 바꾼 커밋 날짜(YYYY-MM-DD). git 정보가 없으면 빈 문자열."""
    try:
        out = subprocess.run(
            ["git", "-C", repo_dir, "log", "-1", "--format=%cd", "--date=short", "--", relpath],
            capture_output=True, text=True, timeout=30, check=True,
        ).stdout.strip()
    except Exception:
        return ""
    return out if re.fullmatch(r"\d{4}-\d{2}-\d{2}", out) else ""


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(here, "sitemap.xml")
    existing = load_existing(out_path)
    entries = []  # (url, lastmod, freq, prio)

    def add(url, relpath, default):
        freq, prio = existing.get(url, default)
        entries.append((url, git_lastmod(here, relpath), freq, prio))

    # 최상위 페이지 + 가이드(guide-*.html)
    for path in sorted(glob.glob(os.path.join(here, "*.html"))):
        name = os.path.basename(path)
        if name in PRIORITY_MAP:
            slug, freq, prio = PRIORITY_MAP[name]
            add(f"{BASE_URL}{slug}", name, (freq, prio))
        elif name.startswith("guide-"):
            add(f"{BASE_URL}/{name[:-5]}", name, GUIDE_RULE)

    # 자격증 상세 페이지(cert/*.html)
    for path in sorted(glob.glob(os.path.join(here, "cert", "*.html"))):
        name = os.path.basename(path)
        add(f"{BASE_URL}/cert/{name[:-5]}", f"cert/{name}", CERT_RULE)

    # 우선순위 높은 순, 같으면 URL 순
    entries.sort(key=lambda x: (-float(x[3]), x[0]))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, lastmod, freq, prio in entries:
        lm = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        lines.append(f"  <url><loc>{url}</loc>{lm}<changefreq>{freq}</changefreq><priority>{prio}</priority></url>")
    lines.append("</urlset>")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Generated {out_path} with {len(entries)} URLs.")


if __name__ == "__main__":
    main()
