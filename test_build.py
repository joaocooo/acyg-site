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
SIMPLIFIED_LEAK_CHECK = ["充值", "账号", "下单", "续费", "质保", "礼品卡", "频道", "官网", "免费", "自动", "面包屑", "浏", "衔", "发", "后"]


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
        "indexnow-urls.json",
        "agents/index.html",
        "zh-tw/agents/index.html",
        "tools/index.html",
        "zh-tw/tools/index.html",
        "errors/index.html",
        "zh-tw/errors/index.html",
        "en/errors/index.html",
        "status/index.html",
        "zh-tw/status/index.html",
        "bookmarklet/index.html",
        "zh-tw/bookmarklet/index.html",
        "alert/virtual-card-outage-2026/index.html",
        "zh-tw/alert/virtual-card-outage-2026/index.html",
        "embed/index.html",
        "zh-tw/embed/index.html",
        "links/index.html",
        "zh-tw/links/index.html",
        "assets/favicon.svg",
        "assets/og-card.png",
    ):
        if not (DIST / req_file).exists():
            errors.append(f"dist/ missing {req_file}")
    for af in ("agents/index.html", "zh-tw/agents/index.html"):
        if (DIST / af).exists():
            a_txt = (DIST / af).read_text(encoding="utf-8")
            for marker in ("data-agent-card", "data-agent-filter", "agent-companion", '"@type":"FAQPage"'):
                if marker not in a_txt:
                    errors.append(f"{af}: missing {marker}")
            if "Manus" in a_txt:
                errors.append(f"{af}: mentions Manus which is not in the agent list")
    for hf_name in ("index.html", "zh-tw/index.html"):
        if (DIST / hf_name).exists():
            h_txt = (DIST / hf_name).read_text(encoding="utf-8")
            if re.search(r'id="reco-title">\s*</h3>', h_txt) or re.search(r'id="reco-reason">\s*</p>', h_txt):
                errors.append(f"{hf_name}: recommender default content is empty for non-JS crawlers")
            if '"@type":"SearchAction"' not in h_txt:
                errors.append(f"{hf_name}: missing WebSite SearchAction JSON-LD")
    if (DIST / "404.html").exists():
        p404_txt = (DIST / "404.html").read_text(encoding="utf-8")
        if "quick-nav-grid" not in p404_txt or "/agents/" not in p404_txt:
            errors.append("404.html: missing quick-nav recovery links")
    for tf in ("tools/index.html", "zh-tw/tools/index.html"):
        if (DIST / tf).exists():
            t_txt = (DIST / tf).read_text(encoding="utf-8")
            if "window.__ACYG_CALC__" not in t_txt or "window.__ACYG_DIAG__" not in t_txt:
                errors.append(f"{tf}: missing interactive calculator or diagnostic payload")
            if re.search(r'id="diag-cause">\s*</span>', t_txt) or re.search(r'id="diag-steps">\s*</ul>', t_txt):
                errors.append(f"{tf}: diagnostic default content is empty for non-JS crawlers")
            if 'id="redact-canvas"' not in t_txt or 'id="calc-export-png"' not in t_txt:
                errors.append(f"{tf}: missing screenshot redactor or PNG compare exporter")
    for ef in ("errors/index.html", "zh-tw/errors/index.html", "en/errors/index.html"):
        if (DIST / ef).exists():
            e_txt = (DIST / ef).read_text(encoding="utf-8")
            if e_txt.count("data-error-card") < 30:
                errors.append(f"{ef}: expected >= 30 error cards")
            if 'class="filter-tab active"' not in e_txt:
                errors.append(f"{ef}: missing Liquid Glass filter-tab class")
    if (DIST / "index.html").exists():
        home_txt = (DIST / "index.html").read_text(encoding="utf-8")
        if ">商品目录<" not in home_txt:
            errors.append("index.html: nav label should be 商品目录")
    for sf in ("status/index.html", "zh-tw/status/index.html"):
        if (DIST / sf).exists():
            s_txt = (DIST / sf).read_text(encoding="utf-8")
            if 'data-status-provider="openai"' not in s_txt or 'data-status-provider="claude"' not in s_txt or 'data-status-provider="gemini"' not in s_txt:
                errors.append(f"{sf}: missing official status provider cards")
    for lf in ("links/index.html", "zh-tw/links/index.html"):
        if (DIST / lf).exists():
            l_txt = (DIST / lf).read_text(encoding="utf-8")
            if "data-copy-text" not in l_txt or 'id="site-kit"' not in l_txt:
                errors.append(f"{lf}: missing data-copy-text or site-kit section")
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
        if len(re.findall(r"<h1\b", text)) != 1:
            errors.append(f"{rel}: expected exactly 1 <h1>")
        desc_m = re.search(r'<meta name="description" content="([^"]*)"', text)
        if not desc_m or len(desc_m.group(1).strip()) < 20:
            errors.append(f"{rel}: missing or too-short meta description")
        if "AggregateRating" in text:
            errors.append(f"{rel}: forbidden fabricated AggregateRating schema detected")
        if 'rel="canonical"' not in text:
            errors.append(f"{rel}: missing canonical")
        if 'hreflang="zh-Hant"' not in text or 'hreflang="zh-Hans"' not in text:
            errors.append(f"{rel}: missing hreflang alternates")
        if 'property="og:image"' not in text or '/assets/favicon.svg' not in text:
            errors.append(f"{rel}: missing og:image or favicon")
        if 'property="og:locale"' not in text or 'name="twitter:title"' not in text:
            errors.append(f"{rel}: missing og:locale or twitter:title")
        if 'name="theme-color"' not in text:
            errors.append(f"{rel}: missing theme-color meta tag")
        if 'class="skip-link"' not in text or 'id="main-content"' not in text:
            errors.append(f"{rel}: missing skip-link or main-content anchor")
        if "Pro 25x" in text:
            errors.append(f"{rel}: contains upstream typo 'Pro 25x'")
        if "Chatgpt " in text:
            errors.append(f"{rel}: contains unnormalized 'Chatgpt ' casing")
        if 'static.cloudflareinsights.com/beacon.min.js' not in text:
            errors.append(f"{rel}: missing Cloudflare Web Analytics beacon")
        if 'www.clarity.ms/tag/' not in text:
            errors.append(f"{rel}: missing Microsoft Clarity tag")
        if (rel.startswith("p/") or rel.startswith("zh-tw/p/")) and 'property="og:type" content="product"' not in text:
            errors.append(f"{rel}: product page missing og:type=product")
        if rel.startswith("p/") or rel.startswith("zh-tw/p/"):
            main_m = re.search(r"<main\b.*?</main>", text, re.S)
            main_part = main_m.group(0) if main_m else ""
            if "/guide/" not in main_part:
                errors.append(f"{rel}: product page main missing related guide links")
            if '"@type":"FAQPage"' not in text:
                errors.append(f"{rel}: product page missing FAQPage JSON-LD")
            if "<h4>" in main_part and "<h3>" not in main_part:
                errors.append(f"{rel}: product page has h4 without h3")
        if (rel.startswith("guide/") or rel.startswith("zh-tw/guide/")) and 'property="og:type" content="article"' not in text:
            errors.append(f"{rel}: guide page missing og:type=article")
        if rel.startswith("guide/") or rel.startswith("zh-tw/guide/"):
            if 'class="article-meta"' not in text:
                errors.append(f"{rel}: guide page missing article-meta update/read-time strip")
            main_m = re.search(r"<main\b.*?</main>", text, re.S)
            if not main_m or "/tools/" not in main_m.group(0):
                errors.append(f"{rel}: guide page main missing /tools/ link")

        if 'role="tablist"' in text and 'role="tab"' not in text:
            errors.append(f"{rel}: role=tablist without role=tab children")
        for tbl in re.finditer(r"<table\b[^>]*>", text):
            if "cmp-table" not in tbl.group(0):
                errors.append(f"{rel}: unstyled <table> missing cmp-table class")

        # Validate JSON-LD blocks parse cleanly
        has_org_ld = False
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                ld_obj = json.loads(m.group(1))
                if ld_obj.get("@type") == "Organization" and ld_obj.get("sameAs"):
                    has_org_ld = True
                if (rel.startswith("guide/") or rel.startswith("zh-tw/guide/")) and ld_obj.get("@type") == "BreadcrumbList":
                    if len(ld_obj.get("itemListElement") or []) < 3:
                        errors.append(f"{rel}: guide BreadcrumbList should have 3 levels")
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON-LD ({exc})")
        if rel != "404.html" and not has_org_ld:
            errors.append(f"{rel}: missing Organization JSON-LD with sameAs")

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
