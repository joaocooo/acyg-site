#!/usr/bin/env python3
"""Minimal verification suite for the generated static SEO storefront."""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DIST = Path(__file__).resolve().parent / "dist"

FORBIDDEN_TOKENS = ["/Users/", "/srv/"]
IPV4_RE = re.compile(r"(?<![.\d])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![.\d])")
SIMPLIFIED_LEAK_CHECK = ["充值", "账号", "下单", "续费", "质保", "礼品卡", "频道", "官网", "免费", "自动"]


def main() -> int:
    errors: list[str] = []
    if not DIST.exists():
        print("FAIL: dist/ does not exist")
        return 1

    html_files = sorted(DIST.rglob("*.html"))
    if len(html_files) < 20:
        errors.append(f"Expected >= 20 HTML pages, got {len(html_files)}")

    # 1. Validate GitHub Pages markers, SEO files, robots.txt, feed.xml & sitemap.xml
    for req_file in (
        ".nojekyll",
        "llms.txt",
        "llms-full.txt",
        "feed.xml",
        "tools/index.html",
        "zh-tw/tools/index.html",
        "assets/favicon.svg",
        "assets/og-card.png",
    ):
        if not (DIST / req_file).exists():
            errors.append(f"dist/ missing {req_file}")
    for tf in ("tools/index.html", "zh-tw/tools/index.html"):
        if (DIST / tf).exists():
            t_txt = (DIST / tf).read_text(encoding="utf-8")
            if "window.__ACYG_CALC__" not in t_txt or "window.__ACYG_DIAG__" not in t_txt:
                errors.append(f"{tf}: missing interactive calculator or diagnostic payload")
    if (DIST / "feed.xml").exists():
        try:
            feed_root = ET.fromstring((DIST / "feed.xml").read_text(encoding="utf-8"))
            atom_ns = {"a": "http://www.w3.org/2005/Atom"}
            entries = feed_root.findall("a:entry", atom_ns)
            if len(entries) < 10:
                errors.append(f"feed.xml too few entries: {len(entries)}")
        except ET.ParseError as exc:
            errors.append(f"feed.xml invalid XML: {exc}")
    readme_path = Path(__file__).resolve().parent / "README.md"
    if readme_path.exists():
        readme_text = readme_path.read_text(encoding="utf-8")
        for forbidden in FORBIDDEN_TOKENS:
            if forbidden in readme_text:
                errors.append(f"README.md leaked forbidden token {forbidden!r}")
        if IPV4_RE.search(readme_text):
            errors.append("README.md leaked IPv4 literal")
    key_src = Path(__file__).resolve().parent / "data" / "indexnow.key"
    if key_src.exists():
        key_val = key_src.read_text(encoding="utf-8").strip()
        if key_val and not (DIST / f"{key_val}.txt").exists():
            errors.append(f"dist/ missing IndexNow key file {key_val}.txt")
    cname_path = DIST / "CNAME"
    if not cname_path.exists() or not cname_path.read_text(encoding="utf-8").strip():
        errors.append("dist/ missing CNAME")
    else:
        cname_host = cname_path.read_text(encoding="utf-8").strip()
        robots = (DIST / "robots.txt").read_text(encoding="utf-8")
        expected_sitemap = f"Sitemap: https://{cname_host}/sitemap.xml"
        if expected_sitemap not in robots:
            errors.append(f"robots.txt missing {expected_sitemap!r}")

    sitemap_root = ET.fromstring((DIST / "sitemap.xml").read_text(encoding="utf-8"))
    ns = {
        "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "img": "http://www.google.com/schemas/sitemap-image/1.1",
    }
    locs = [el.text for el in sitemap_root.findall("sm:url/sm:loc", ns) if el.text]
    if len(locs) < 20:
        errors.append(f"sitemap.xml too few URLs: {len(locs)}")
    img_locs = [el.text for el in sitemap_root.findall("sm:url/img:image/img:loc", ns) if el.text]
    if len(img_locs) < 10:
        errors.append(f"sitemap.xml missing image entries: {len(img_locs)}")

    # 2. Validate every HTML page: JSON-LD, internal links, canonical, hreflang, leak checks, TC check
    for hf in html_files:
        text = hf.read_text(encoding="utf-8")
        rel = hf.relative_to(DIST).as_posix()

        for forbidden in FORBIDDEN_TOKENS:
            if forbidden in text:
                errors.append(f"{rel}: leaked forbidden token {forbidden!r}")
        no_svg = re.sub(r"<svg\b.*?</svg>", "", text, flags=re.S)
        if IPV4_RE.search(no_svg):
            errors.append(f"{rel}: leaked IPv4 literal")

        if "<title>" not in text or "<title></title>" in text:
            errors.append(f"{rel}: empty or missing <title>")
        if 'rel="canonical"' not in text:
            errors.append(f"{rel}: missing canonical")
        if 'hreflang="zh-Hant"' not in text or 'hreflang="zh-Hans"' not in text:
            errors.append(f"{rel}: missing hreflang alternates")
        if 'property="og:image"' not in text or '/assets/favicon.svg' not in text:
            errors.append(f"{rel}: missing og:image or favicon")
        if 'static.cloudflareinsights.com/beacon.min.js' not in text:
            errors.append(f"{rel}: missing Cloudflare Web Analytics beacon")
        if 'www.clarity.ms/tag/' not in text:
            errors.append(f"{rel}: missing Microsoft Clarity tag")
        if (rel.startswith("p/") or rel.startswith("zh-tw/p/")) and 'property="og:type" content="product"' not in text:
            errors.append(f"{rel}: product page missing og:type=product")
        if (rel.startswith("guide/") or rel.startswith("zh-tw/guide/")) and 'property="og:type" content="article"' not in text:
            errors.append(f"{rel}: guide page missing og:type=article")

        # Validate JSON-LD blocks parse cleanly
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                json.loads(m.group(1))
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON-LD ({exc})")

        # Validate internal links resolve to real files in dist/
        for href in re.findall(r'href="(/[^"#?]*)"', text):
            target = DIST / href.lstrip("/")
            if href.endswith("/"):
                target = target / "index.html"
            if not target.exists():
                errors.append(f"{rel}: broken internal link {href}")

        # Check zh-tw pages don't leak major simplified terms in visible text
        if rel.startswith("zh-tw/"):
            visible = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.S)
            visible = re.sub(r"<[^>]+>", " ", visible)
            visible = visible.replace("简体中文", "")
            for bad in SIMPLIFIED_LEAK_CHECK:
                if bad in visible:
                    errors.append(f"{rel}: simplified phrase {bad!r} leaked into zh-tw page")

    if errors:
        print("FAIL:")
        for e in errors[:25]:
            print(" -", e)
        return 1

    print(f"OK: verified {len(html_files)} HTML pages, {len(locs)} sitemap URLs, 0 broken links, 0 leaks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
