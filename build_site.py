#!/usr/bin/env python3
"""
acyg.cc 纯静态 SEO 发卡导购站生成器（CLI 入口与原子构建编排器）
- 自动同步 https://www.vipai.pro/api/v1/public/{categories,products} 真实在售商品
- 同步生成 简体中文 (/) 与 繁体中文 (/zh-tw/) 双语静态 HTML + hreflang
- 模块分布于 sitegen/{config,catalog,ui,pages,seo}.py，零第三方依赖
- 原子构建：API 拉取异常或返回空数据时绝不覆盖现有 dist/
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

from sitegen.catalog import load_catalog, normalize_products
from sitegen.config import ALERTS_PATH, ASSETS_DIR, DEFAULT_DIST, ERRORS_EN_PATH, ERRORS_PATH, GUIDES_PATH, IMAGE_CACHE_DIR, LINKS_PATH, ROOT
from sitegen.en_and_extras import (
    render_alert_page,
    render_bookmarklet_page,
    render_en_error_detail_page,
    render_en_errors_index_page,
)
from sitegen.growth_pages import (
    render_embed_page,
    render_error_detail_page,
    render_errors_index_page,
    render_status_page,
)
from sitegen.pages import (
    render_404_page,
    render_agents_page,
    render_guide_page,
    render_guides_index_page,
    render_home_page,
    render_hub_page,
    render_links_page,
    render_product_page,
    render_tools_page,
)
from sitegen.seo import (
    build_feed_xml,
    build_llms_full_txt,
    build_llms_txt,
    build_readme_md,
    build_robots,
    build_sitemap,
    load_indexnow_key,
    ping_indexnow,
    write_page,
)
from sitegen.ui import minify_css, minify_js, url_for

def build_site(
    *,
    base_url: str,
    dist_dir: Path,
    offline: bool,
    indexnow_key: str,
    do_ping_indexnow: bool,
    update_readme: bool = False,
) -> dict[str, Any]:
    snapshot = load_catalog(offline=offline)
    products = normalize_products(snapshot, offline=offline)
    if not products:
        raise RuntimeError("过滤后有效商品为 0，已中止覆盖 dist/")

    guides_cfg = json.loads(GUIDES_PATH.read_text(encoding="utf-8"))
    links_cfg = json.loads(LINKS_PATH.read_text(encoding="utf-8"))
    errors_cfg = json.loads(ERRORS_PATH.read_text(encoding="utf-8")) if ERRORS_PATH.exists() else {"platforms": [], "errors": []}
    errors_en_cfg = json.loads(ERRORS_EN_PATH.read_text(encoding="utf-8")) if ERRORS_EN_PATH.exists() else {"platforms": [], "errors": {}}
    alerts_cfg = json.loads(ALERTS_PATH.read_text(encoding="utf-8")) if ALERTS_PATH.exists() else {"alerts": []}
    updated_date = str(snapshot.get("fetched_at") or "")[:10] or dt.date.today().isoformat()

    rel_paths: list[str] = ["/", "/agents/", "/tools/", "/errors/", "/status/", "/bookmarklet/", "/guides/", "/links/"]
    for hub in guides_cfg["hubs"]:
        rel_paths.append(f"/{hub['slug']}/")
    for p in products:
        rel_paths.append(f"/p/{p['clean_slug']}/")
    for g in guides_cfg["guides"]:
        rel_paths.append(f"/guide/{g['slug']}/")
    for err in errors_cfg.get("errors", []):
        rel_paths.append(f"/errors/{err['slug']}/")
    for al in alerts_cfg.get("alerts", []):
        rel_paths.append(f"/alert/{al['slug']}/")

    en_error_rel_paths: list[str] = []
    if errors_en_cfg.get("errors"):
        en_error_rel_paths.append("/errors/")
        for err in errors_cfg.get("errors", []):
            if err["slug"] in errors_en_cfg["errors"]:
                en_error_rel_paths.append(f"/errors/{err['slug']}/")
    en_abs_paths = [f"/en{rp}" for rp in en_error_rel_paths]

    # Atomic stage build inside sibling temp directory
    dist_dir.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix=".acyg-build-", dir=str(dist_dir.parent)))
    try:
        shutil.copytree(ASSETS_DIR, tmp_dir / "assets")
        dist_css = tmp_dir / "assets" / "styles.css"
        if dist_css.exists():
            dist_css.write_text(minify_css(dist_css.read_text(encoding="utf-8")), encoding="utf-8")
        dist_js = tmp_dir / "assets" / "app.js"
        if dist_js.exists():
            dist_js.write_text(minify_js(dist_js.read_text(encoding="utf-8")), encoding="utf-8")
        if IMAGE_CACHE_DIR.exists():
            shutil.copytree(IMAGE_CACHE_DIR, tmp_dir / "assets" / "products")

        for lang in ("zh-CN", "zh-TW"):
            write_page(tmp_dir, url_for("/", lang), render_home_page(products, guides_cfg, lang, base_url, updated_date))
            write_page(
                tmp_dir,
                url_for("/agents/", lang),
                render_agents_page(guides_cfg.get("agents", []), products, guides_cfg, lang, base_url, updated_date),
            )
            write_page(
                tmp_dir,
                url_for("/tools/", lang),
                render_tools_page(products, guides_cfg, lang, base_url, updated_date),
            )
            write_page(
                tmp_dir,
                url_for("/guides/", lang),
                render_guides_index_page(guides_cfg, products, lang, base_url, updated_date),
            )
            write_page(
                tmp_dir,
                url_for("/links/", lang),
                render_links_page(links_cfg, products, lang, base_url, updated_date),
            )
            write_page(
                tmp_dir,
                url_for("/errors/", lang),
                render_errors_index_page(errors_cfg, products, guides_cfg, lang, base_url, updated_date),
            )
            write_page(
                tmp_dir,
                url_for("/status/", lang),
                render_status_page(products, errors_cfg, lang, base_url, updated_date),
            )
            write_page(
                tmp_dir,
                url_for("/embed/", lang),
                render_embed_page(products, errors_cfg, lang, base_url, updated_date),
            )
            write_page(
                tmp_dir,
                url_for("/bookmarklet/", lang),
                render_bookmarklet_page(lang, base_url, updated_date),
            )
            for err in errors_cfg.get("errors", []):
                write_page(
                    tmp_dir,
                    url_for(f"/errors/{err['slug']}/", lang),
                    render_error_detail_page(err, errors_cfg.get("errors", []), products, guides_cfg, lang, base_url, updated_date),
                )
            for al in alerts_cfg.get("alerts", []):
                write_page(
                    tmp_dir,
                    url_for(f"/alert/{al['slug']}/", lang),
                    render_alert_page(al, errors_cfg, products, lang, base_url, updated_date),
                )
            for hub in guides_cfg["hubs"]:
                write_page(
                    tmp_dir,
                    url_for(f"/{hub['slug']}/", lang),
                    render_hub_page(hub, products, guides_cfg, lang, base_url, updated_date),
                )
            for p in products:
                write_page(
                    tmp_dir,
                    url_for(f"/p/{p['clean_slug']}/", lang),
                    render_product_page(p, products, guides_cfg, lang, base_url, updated_date),
                )
            for g in guides_cfg["guides"]:
                write_page(
                    tmp_dir,
                    url_for(f"/guide/{g['slug']}/", lang),
                    render_guide_page(g, products, guides_cfg["guides"], lang, base_url, updated_date),
                )

        if errors_en_cfg.get("errors"):
            write_page(
                tmp_dir,
                "/en/errors/",
                render_en_errors_index_page(errors_cfg, errors_en_cfg, base_url, updated_date),
            )
            for err in errors_cfg.get("errors", []):
                err_en = errors_en_cfg["errors"].get(err["slug"])
                if err_en:
                    write_page(
                        tmp_dir,
                        f"/en/errors/{err['slug']}/",
                        render_en_error_detail_page(err, err_en, errors_cfg.get("errors", []), errors_en_cfg, base_url, updated_date),
                    )

        b_origin = base_url.rstrip("/")
        page_images: dict[str, tuple[str, str]] = {
            "/": (f"{b_origin}/assets/og-card.png", "AI 极速补给站｜ChatGPT Plus · Pro · Gemini Ultra · Claude API 直充导购"),
        }
        for p in products:
            if p["img_url"]:
                abs_img = b_origin + p["img_url"] if p["img_url"].startswith("/") else p["img_url"]
                page_images[f"/p/{p['clean_slug']}/"] = (abs_img, p["title"])

        write_page(tmp_dir, "/404.html", render_404_page(base_url, updated_date))
        (tmp_dir / "robots.txt").write_text(build_robots(base_url), encoding="utf-8")
        (tmp_dir / "sitemap.xml").write_text(build_sitemap(base_url, rel_paths, updated_date, page_images, en_error_rel_paths), encoding="utf-8")
        (tmp_dir / "feed.xml").write_text(build_feed_xml(base_url, products, guides_cfg, updated_date), encoding="utf-8")
        (tmp_dir / "llms.txt").write_text(build_llms_txt(base_url, products, guides_cfg, updated_date, errors_cfg), encoding="utf-8")
        (tmp_dir / "llms-full.txt").write_text(build_llms_full_txt(base_url, products, guides_cfg, updated_date, errors_cfg), encoding="utf-8")
        (tmp_dir / ".nojekyll").write_text("", encoding="utf-8")
        host = urllib.parse.urlparse(base_url).hostname or ""
        if host and host not in {"localhost", "127.0.0.1"}:
            (tmp_dir / "CNAME").write_text(host + "\n", encoding="utf-8")

        effective_key = load_indexnow_key(indexnow_key)
        if effective_key:
            (tmp_dir / f"{effective_key}.txt").write_text(effective_key + "\n", encoding="utf-8")
        (tmp_dir / "indexnow-urls.json").write_text(
            json.dumps({"rel_paths": rel_paths, "extra_paths": en_abs_paths, "updated_date": updated_date}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # Atomic swap
        old_backup = dist_dir.parent / f".{dist_dir.name}.old"
        if old_backup.exists():
            shutil.rmtree(old_backup)
        if dist_dir.exists():
            dist_dir.rename(old_backup)
        tmp_dir.rename(dist_dir)
        if old_backup.exists():
            shutil.rmtree(old_backup)
    except Exception:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir)
        raise

    if update_readme:
        (ROOT / "README.md").write_text(build_readme_md(base_url, products, guides_cfg, updated_date, errors_cfg), encoding="utf-8")

    if do_ping_indexnow:
        if not effective_key:
            raise RuntimeError("使用 --ping-indexnow 时必须提供 --indexnow-key、环境变量 INDEXNOW_KEY 或 data/indexnow.key")
        ping_indexnow(base_url, effective_key, rel_paths, en_abs_paths)

    return {
        "updated_date": updated_date,
        "products": len(products),
        "hubs": len(guides_cfg["hubs"]),
        "guides": len(guides_cfg["guides"]),
        "errors": len(errors_cfg.get("errors", [])),
        "errors_en": len(en_abs_paths),
        "alerts": len(alerts_cfg.get("alerts", [])),
        "total_pages": len(rel_paths) * 2 + len(en_abs_paths) + 3,
        "dist": str(dist_dir),
    }

def main() -> int:
    parser = argparse.ArgumentParser(description="Build acyg.cc static SEO storefront from vipai.pro catalog.")
    parser.add_argument("--base-url", default="https://www.acyg.cc", help="Canonical site origin (default: https://www.acyg.cc)")
    parser.add_argument("--dist", default=str(DEFAULT_DIST), help="Output directory")
    parser.add_argument("--offline", action="store_true", help="Build from cached data/snapshot.json without network")
    parser.add_argument("--indexnow-key", default=os.environ.get("INDEXNOW_KEY", ""), help="Optional Bing IndexNow key (defaults to data/indexnow.key)")
    parser.add_argument("--ping-indexnow", action="store_true", help="Submit generated URLs to Bing IndexNow after build")
    parser.add_argument("--ping-only", action="store_true", help="Only submit existing catalog URLs to IndexNow without rewriting dist/")
    parser.add_argument("--urls-file", default="", help="Optional path to indexnow-urls.json generated during build")
    parser.add_argument("--update-readme", action="store_true", help="Regenerate repository README.md with live catalog and guide links")
    args = parser.parse_args()

    if args.ping_only:
        urls_file = Path(args.urls_file) if args.urls_file else (Path(args.dist) / "indexnow-urls.json")
        extra_paths: list[str] = []
        if urls_file.exists():
            u_data = json.loads(urls_file.read_text(encoding="utf-8"))
            rel_paths = u_data.get("rel_paths") or []
            extra_paths = u_data.get("extra_paths") or []
        else:
            snapshot = load_catalog(offline=True)
            products = normalize_products(snapshot, offline=True)
            guides_cfg = json.loads(GUIDES_PATH.read_text(encoding="utf-8"))
            errors_cfg = json.loads(ERRORS_PATH.read_text(encoding="utf-8")) if ERRORS_PATH.exists() else {"errors": []}
            rel_paths = ["/", "/agents/", "/tools/", "/errors/", "/status/", "/bookmarklet/", "/guides/", "/links/"]
            rel_paths.extend(f"/{h['slug']}/" for h in guides_cfg["hubs"])
            rel_paths.extend(f"/p/{p['clean_slug']}/" for p in products)
            rel_paths.extend(f"/guide/{g['slug']}/" for g in guides_cfg["guides"])
            rel_paths.extend(f"/errors/{e['slug']}/" for e in errors_cfg.get("errors", []))
        key = load_indexnow_key(args.indexnow_key)
        if not key:
            raise RuntimeError("Missing IndexNow key")
        ping_indexnow(args.base_url, key, rel_paths, extra_paths)
        return 0

    summary = build_site(
        base_url=args.base_url,
        dist_dir=Path(args.dist),
        offline=args.offline,
        indexnow_key=args.indexnow_key.strip(),
        do_ping_indexnow=args.ping_indexnow,
        update_readme=args.update_readme,
    )
    print(json.dumps(summary, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
