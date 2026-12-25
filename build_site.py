#!/usr/bin/env python3
"""
acyg.cc 纯静态 SEO 发卡导购站生成器
- 自动同步 https://www.vipai.pro/api/v1/public/{categories,products} 真实在售商品
- 同步生成 简体中文 (/) 与 繁体中文 (/zh-tw/) 双语静态 HTML + hreflang
- 内置 3 秒套餐选型器、官方美元订阅对比表、4 大品类对比专区、5 篇痛点报错长尾页、全套 JSON-LD、robots.txt、sitemap.xml 与 Bing IndexNow 推送支持
- 原子构建：API 拉取异常或返回空数据时绝不覆盖现有 dist/
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from sc2tc import to_tc

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
IMAGE_CACHE_DIR = DATA_DIR / "images"
INDEXNOW_KEY_PATH = DATA_DIR / "indexnow.key"
SNAPSHOT_PATH = DATA_DIR / "snapshot.json"
GUIDES_PATH = ROOT / "content" / "guides.json"
ASSETS_DIR = ROOT / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
DEFAULT_DIST = ROOT / "dist"

VIPAI_ORIGIN = "https://www.vipai.pro"
VIPAI_PRODUCTS_API = f"{VIPAI_ORIGIN}/api/v1/public/products"
VIPAI_CATEGORIES_API = f"{VIPAI_ORIGIN}/api/v1/public/categories"
TG_CHANNEL_URL = "https://t.me/vipaipro"
TG_SUPPORT_URL = "https://t.me/Bear458_TT"
GUEST_ORDERS_URL = f"{VIPAI_ORIGIN}/guest/orders"
AFTER_SALES_URL = f"{VIPAI_ORIGIN}/after-sales"
NOTICE_URL = f"{VIPAI_ORIGIN}/notice"
TERMS_URL = f"{VIPAI_ORIGIN}/terms"
PRIVACY_URL = f"{VIPAI_ORIGIN}/privacy"
CF_BEACON_TOKEN = "77922894334b483baf2cc1bbc5699c92"
CLARITY_PROJECT_ID = "zyahrv1ih5"

# 屏蔽非对客/无需 SEO 收录的内部分类 slug
EXCLUDED_CATEGORY_SLUGS = {"bcj", "opc", "补差价链接"}

# 已知商品的干净 SEO slug 映射（洗掉原分销站带空格或大小写混杂的 slug）
CLEAN_SLUG_OVERRIDES = {
    1: "chatgpt-plus-ph",
    10: "chatgpt-plus-us-ios",
    15: "chatgpt-pro-5x-chile",
    11: "chatgpt-pro-5x-us-ios",
    12: "chatgpt-pro-20x-ph-new",
    4: "chatgpt-pro-20x-ph-renew",
    24: "chatgpt-pro-20x-us-ios",
    18: "chatgpt-pro-50x-chile",
    26: "gemini-ultra-5x-ios",
    27: "gemini-ultra-20x-ios",
    16: "claude-api-100-relay",
    14: "codex-us-sms-verify",
    13: "codex-invite-points",
}

OFFICIAL_USD_HINTS = {
    1: "$20 / 月",
    10: "$20 / 月",
    15: "$100 / 月",
    11: "$100 / 月",
    12: "$200 / 月",
    4: "$200 / 月",
    24: "$200 / 月",
    18: "$500 / 月",
    26: "$99.99 / 月",
    27: "$199.99 / 月",
    16: "$100 API 额度",
    14: "按次自助接码",
    13: "250–1000 活动点数",
}

# 主力高转化 SKU 推荐角标（#5）
FEATURED_BADGES = {
    1: "入门首选",
    12: "开发主力",
    16: "防封推荐",
}

ALLOWED_HTML_TAGS = {"h2", "h3", "h4", "p", "ul", "ol", "li", "strong", "b", "em", "br", "hr"}


def with_utm(url: str, campaign: str = "catalog") -> str:
    """Append acyg referral UTM parameters to vipai.pro outbound URLs."""
    if not url.startswith(VIPAI_ORIGIN):
        return url
    parsed = urllib.parse.urlsplit(url)
    params = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    keys = {k for k, _ in params}
    if "utm_source" not in keys:
        params.append(("utm_source", "acyg"))
    if "utm_medium" not in keys:
        params.append(("utm_medium", "referral"))
    if "utm_campaign" not in keys and campaign:
        params.append(("utm_campaign", campaign))
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(params), parsed.fragment))


def fetch_json(url: str, timeout: int = 12) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; acyg-static-sync/1.0)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_catalog(offline: bool) -> dict[str, Any]:
    if offline:
        if not SNAPSHOT_PATH.exists():
            raise RuntimeError(f"离线模式缺少本地缓存快照：{SNAPSHOT_PATH}")
        return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))

    prod_res = fetch_json(VIPAI_PRODUCTS_API)
    cat_res = fetch_json(VIPAI_CATEGORIES_API)
    products = prod_res.get("data") or []
    categories = cat_res.get("data") or []
    if not products:
        raise RuntimeError("vipai.pro 返回的商品列表为空，已中止构建并保留原 dist/")

    snapshot = {
        "fetched_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds"),
        "categories": categories,
        "products": products,
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = SNAPSHOT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(SNAPSHOT_PATH)
    return snapshot


def classify_group(cat_slug: str, title: str) -> str:
    s = f"{cat_slug} {title}".lower()
    if "gemini" in s:
        return "gemini"
    if "claude" in s:
        return "claude"
    if "codex" in s or "接码" in s or "number" in s:
        return "codex"
    if "chatgpt" in s or "gpt" in s:
        return "chatgpt"
    return "other"


def clean_slug(product_id: int, raw_slug: str) -> str:
    if product_id in CLEAN_SLUG_OVERRIDES:
        return CLEAN_SLUG_OVERRIDES[product_id]
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (raw_slug or f"item-{product_id}").strip().lower()).strip("-")
    return s or f"item-{product_id}"


def sanitize_product_html(raw_html: str) -> str:
    """Keep clean safe editorial markup from vipai.pro content without inline styles/scripts."""
    if not raw_html:
        return ""
    text = re.sub(r"(?is)<(script|style|iframe|object|embed)[^>]*>.*?</\1>", "", raw_html)
    # Strip attributes from tags and drop disallowed tags
    def _clean_tag(match: re.Match[str]) -> str:
        slash, tag = match.group(1), match.group(2).lower()
        if tag in ALLOWED_HTML_TAGS:
            if tag == "br" or tag == "hr":
                return f"<{tag}>"
            return f"<{slash}{tag}>"
        return ""

    text = re.sub(r"<(/?)([a-zA-Z0-9]+)(?:\s[^>]*)?>", _clean_tag, text)
    # Remove empty paragraphs
    text = re.sub(r"<p>\s*(?:&nbsp;|\s|<br>)*</p>", "", text)
    return text.strip()


def mirror_product_image(remote_url: str, clean_product_slug: str, offline: bool) -> str:
    """Use local custom cover in data/images/ first; otherwise mirror vipai.pro cover same-origin."""
    IMAGE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for cand_ext in (".webp", ".jpg", ".jpeg", ".png", ".avif"):
        local_file = IMAGE_CACHE_DIR / f"{clean_product_slug}{cand_ext}"
        if local_file.exists():
            return f"/assets/products/{local_file.name}"
    if not remote_url:
        return ""
    ext = Path(urllib.parse.urlparse(remote_url).path).suffix.lower()
    if ext not in {".webp", ".jpg", ".jpeg", ".png", ".avif"}:
        ext = ".webp"
    local_name = f"{clean_product_slug}{ext}"
    cached_file = IMAGE_CACHE_DIR / local_name
    if not offline:
        try:
            req = urllib.request.Request(
                remote_url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; acyg-static-sync/1.0)"},
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = resp.read()
            if data:
                tmp = cached_file.with_suffix(".tmp")
                tmp.write_bytes(data)
                tmp.replace(cached_file)
        except Exception:
            pass
    if cached_file.exists():
        return f"/assets/products/{local_name}"
    return ""


def product_image_src(img_url: str) -> str:
    """Append short content hash to local /assets/products/ URLs to bust browser caches on updates."""
    if not img_url.startswith("/assets/products/"):
        return img_url
    local_file = IMAGE_CACHE_DIR / Path(img_url).name
    if not local_file.exists():
        return img_url
    digest = hashlib.sha256(local_file.read_bytes()).hexdigest()[:8]
    return f"{img_url}?v={digest}"


def normalize_products(snapshot: dict[str, Any], offline: bool = False) -> list[dict[str, Any]]:
    cat_by_id = {c["id"]: c for c in snapshot.get("categories", [])}
    normalized: list[dict[str, Any]] = []

    for raw in snapshot.get("products", []):
        cat = cat_by_id.get(raw.get("category_id"), {})
        cat_slug = str(cat.get("slug") or "")
        cat_name = ""
        if isinstance(cat.get("name"), dict):
            cat_name = cat["name"].get("zh-CN") or cat["name"].get("en-US") or ""
        if cat_slug.lower() in EXCLUDED_CATEGORY_SLUGS or "补差价" in cat_name:
            continue

        pid = int(raw["id"])
        raw_slug = str(raw.get("slug") or "")
        title_zh = (raw.get("title") or {}).get("zh-CN") or (raw.get("title") or {}).get("en-US") or f"商品 #{pid}"
        title_zh = re.sub(r"\s+", " ", title_zh).strip()
        title_zh = re.sub(r"(?i)\bCodex(?=[\u4e00-\u9fff])", "Codex ", title_zh)
        desc_zh = ((raw.get("description") or {}).get("zh-CN") or "").strip()
        desc_lines = [line.strip() for line in desc_zh.splitlines() if line.strip()]
        summary = " · ".join(desc_lines[:3]) if desc_lines else title_zh
        content_zh = sanitize_product_html((raw.get("content") or {}).get("zh-CN") or "")

        price_str = str(raw.get("price_amount") or "0")
        try:
            price_val = float(price_str)
            price_display = f"{int(price_val)}" if price_val.is_integer() else f"{price_val:.2f}"
        except ValueError:
            price_val = 0.0
            price_display = price_str

        stock_code = str(raw.get("stock_display") or "in_stock")
        fulfill = str(raw.get("fulfillment_type") or "auto")
        imgs = raw.get("images") or []
        remote_img_url = f"{VIPAI_ORIGIN}{imgs[0]}" if imgs and str(imgs[0]).startswith("/") else (imgs[0] if imgs else "")

        group = classify_group(cat_slug, title_zh)
        cslug = clean_slug(pid, raw_slug)
        img_url = mirror_product_image(remote_img_url, cslug, offline=offline)
        encoded_vipai_slug = urllib.parse.quote(raw_slug, safe="")
        vipai_url = f"{VIPAI_ORIGIN}/products/{encoded_vipai_slug}"

        # Extract short highlight tags
        chips: list[str] = []
        if fulfill == "auto":
            chips.append("自动发货")
        else:
            chips.append("人工交付")
        if "菲区" in title_zh:
            chips.append("菲区直充")
        elif "智利" in title_zh:
            chips.append("智利订阅")
        elif "礼品卡" in title_zh:
            chips.append("美区 iOS 礼品卡")
        elif "中转" in title_zh:
            chips.append("API 中转额度")
        elif "接码" in title_zh:
            chips.append("自助激活卡密")
        elif "邀请" in title_zh:
            chips.append("自助邀请点数")

        if "仅限菲区" in title_zh or "仅限菲区" in summary:
            chips.append("仅限菲区20x续费")
        elif "续费" in title_zh or "续费" in summary:
            chips.append("支持续费")
        if "Free" in summary or "Free" in title_zh:
            chips.append("需 Free 无订阅号")

        normalized.append(
            {
                "id": pid,
                "raw_slug": raw_slug,
                "clean_slug": cslug,
                "group": group,
                "cat_name": re.sub(r"[\uf8ff\s]+", " ", cat_name).strip() or group.upper(),
                "title": title_zh,
                "summary": summary,
                "desc_lines": desc_lines,
                "content_html": content_zh,
                "price_val": price_val,
                "price_display": price_display,
                "official_hint": OFFICIAL_USD_HINTS.get(pid, "以商品页说明为准"),
                "stock_code": stock_code,
                "fulfill": fulfill,
                "img_url": img_url,
                "vipai_url": vipai_url,
                "vipai_buy_url": with_utm(vipai_url, f"sku_{cslug}"),
                "chips": chips[:3],
            }
        )

    # Sort: in_stock first, low_stock second, out_of_stock last; then curated group priority & price
    stock_rank = {"in_stock": 0, "low_stock": 1, "out_of_stock": 2}
    group_rank = {"chatgpt": 0, "gemini": 1, "claude": 2, "codex": 3, "other": 4}
    normalized.sort(key=lambda x: (stock_rank.get(x["stock_code"], 1), group_rank.get(x["group"], 9), x["price_val"]))
    return normalized


def t(text: str, lang: str) -> str:
    return to_tc(text) if lang == "zh-TW" else text


def esc(text: str, lang: str = "zh-CN") -> str:
    return html.escape(t(text, lang), quote=True)


def url_for(path: str, lang: str) -> str:
    """Return site-root path for zh-CN or zh-TW."""
    clean = "/" + path.lstrip("/")
    if not clean.endswith("/") and "." not in Path(clean).name:
        clean += "/"
    if lang == "zh-TW":
        return "/zh-tw" + (clean if clean != "/" else "/")
    return clean


def stock_badge(stock_code: str, lang: str) -> tuple[str, str, str]:
    """Return (css_class, label, schema_availability)."""
    if stock_code == "in_stock":
        return "pill-in", t("现货充足", lang), "https://schema.org/InStock"
    if stock_code == "low_stock":
        return "pill-low", t("库存紧张", lang), "https://schema.org/LimitedAvailability"
    return "pill-out", t("暂时缺货", lang), "https://schema.org/OutOfStock"


def group_label(group: str, lang: str) -> str:
    mapping = {
        "chatgpt": "ChatGPT 订阅",
        "gemini": "Gemini Ultra",
        "claude": "Claude API",
        "codex": "Codex 接码",
        "other": "其他服务",
    }
    return t(mapping.get(group, "AI 服务"), lang)


def json_ld_script(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>'


def render_product_card(p: dict[str, Any], lang: str) -> str:
    pill_cls, pill_text, _ = stock_badge(p["stock_code"], lang)
    detail_href = url_for(f"/p/{p['clean_slug']}/", lang)
    title_str = esc(p["title"], lang)
    summary_str = esc(p["summary"], lang)
    cat_str = esc(group_label(p["group"], lang), lang)
    search_blob = esc(f"{p['title']} {p['summary']} {p['cat_name']} {' '.join(p['chips'])}", lang)

    chip_parts = []
    for c in p["chips"]:
        if "需 Free" in c or "仅限" in c:
            c_cls = "meta-chip chip-warn"
        elif "自动发货" in c or "支持续费" in c:
            c_cls = "meta-chip chip-ok"
        else:
            c_cls = "meta-chip"
        chip_parts.append(f'<span class="{c_cls}">{esc(c, lang)}</span>')
    chips_html = "".join(chip_parts)

    featured_label = FEATURED_BADGES.get(p["id"], "") if p["stock_code"] != "out_of_stock" else ""
    card_cls = "product-card card-featured" if featured_label else "product-card"
    left_pill = (
        f'<span class="pill pill-hot">★ {esc(featured_label, lang)}</span>'
        if featured_label
        else f'<span class="pill pill-cat">{cat_str}</span>'
    )

    if p["img_url"]:
        thumb = (
            f'<img src="{html.escape(product_image_src(p["img_url"]), quote=True)}" alt="{title_str}" loading="lazy" referrerpolicy="no-referrer" '
            f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\'">'
            f'<div class="thumb-fallback" style="display:none">{title_str}</div>'
        )
    else:
        thumb = f'<div class="thumb-fallback">{title_str}</div>'

    buy_label = esc("去查看补货" if p["stock_code"] == "out_of_stock" else "去下单", lang)
    detail_label = esc("详情", lang)
    btn_cls = "btn btn-outline btn-sm" if p["stock_code"] == "out_of_stock" else "btn btn-primary btn-sm"

    return f"""
    <article class="{card_cls}" data-product-card data-cat="{p['group']}" data-search="{search_blob}">
      <div class="card-glare" aria-hidden="true"></div>
      <a class="product-thumb" href="{detail_href}" aria-label="{title_str}">
        {thumb}
      </a>
      <div class="product-body">
        <div class="badge-row">
          {left_pill}
          <span class="pill {pill_cls}">{esc(pill_text, lang)}</span>
        </div>
        <h3 class="product-title notranslate" translate="no"><a href="{detail_href}">{title_str}</a></h3>
        <p class="product-summary">{summary_str}</p>
        <div class="product-meta">{chips_html}</div>
        <div class="product-foot">
          <div class="price-wrap" title="{esc('同步自 vipai.pro，实时价格以结算页为准', lang)}">
            <span class="price-currency">¥</span>
            <span class="price-num">{p['price_display']}</span>
          </div>
          <div class="card-actions">
            <a class="btn btn-soft btn-sm" href="{detail_href}">{detail_label}</a>
            <a class="{btn_cls}" href="{html.escape(p['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">{buy_label}</a>
          </div>
        </div>
      </div>
    </article>"""


def load_icon_svg(name: str) -> str:
    """Load clean inline SVG from assets/icons/<name>.svg (strips XML header & title)."""
    p = ICONS_DIR / f"{name}.svg"
    if not p.exists():
        return ""
    raw = p.read_text(encoding="utf-8")
    raw = re.sub(r"<title>.*?</title>", "", raw, flags=re.S)
    raw = re.sub(r"<svg\b", '<svg aria-hidden="true"', raw, count=1)
    return raw.strip()


def asset_version() -> str:
    h = hashlib.sha256()
    for name in ("styles.css", "app.js"):
        p = ASSETS_DIR / name
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()[:10]


def render_shell(
    *,
    lang: str,
    rel_path: str,
    title: str,
    meta_desc: str,
    base_url: str,
    active_nav: str,
    body_html: str,
    json_lds: list[Any],
    updated_date: str,
    extra_script: str = "",
    robots_meta: str = "index,follow,max-image-preview:large",
    other_href_override: str = "",
    body_class: str = "",
    extra_bottom_html: str = "",
    og_type: str = "website",
    og_image: str = "",
    og_image_w: int = 1200,
    og_image_h: int = 630,
) -> str:
    html_lang = "zh-Hant" if lang == "zh-TW" else "zh-Hans"
    sc_url = base_url.rstrip("/") + url_for(rel_path, "zh-CN")
    tc_url = base_url.rstrip("/") + url_for(rel_path, "zh-TW")
    canon_url = tc_url if lang == "zh-TW" else sc_url
    other_lang = "zh-CN" if lang == "zh-TW" else "zh-TW"
    other_href = other_href_override or url_for(rel_path, other_lang)
    other_label = "简体中文" if lang == "zh-TW" else "繁體中文"

    nav_items = [
        ("home", url_for("/", lang), t("发卡首页", lang)),
        ("chatgpt", url_for("/chatgpt/", lang), t("ChatGPT", lang)),
        ("gemini", url_for("/gemini/", lang), t("Gemini", lang)),
        ("claude", url_for("/claude/", lang), t("Claude API", lang)),
        ("codex", url_for("/codex/", lang), t("Codex 接码", lang)),
        ("agents", url_for("/agents/", lang), t("Agent 官网", lang)),
        ("tools", url_for("/tools/", lang), t("免费工具", lang)),
        ("guides", url_for("/guides/", lang), t("避坑指南", lang)),
    ]
    brand_nav_keys = {"chatgpt", "gemini", "claude", "codex"}
    nav_parts = []
    for key, href, label in nav_items:
        cls_list = []
        if key == active_nav:
            cls_list.append("active")
        if key in brand_nav_keys:
            cls_list.append("notranslate")
        cls_attr = f' class="{" ".join(cls_list)}"' if cls_list else ""
        tr_attr = ' translate="no"' if key in brand_nav_keys else ""
        nav_parts.append(f'<a href="{href}"{cls_attr}{tr_attr}>{html.escape(label)}</a>')
    nav_html = "".join(nav_parts)

    ld_html = "\n  ".join(json_ld_script(item) for item in json_lds)
    resolved_og = og_image or (base_url.rstrip("/") + "/assets/og-card.png")
    clarity_html = (
        f'<script type="text/javascript">(function(c,l,a,r,i,t,y){{c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};'
        f't=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;'
        f'y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);}})'
        f'(window,document,"clarity","script","{CLARITY_PROJECT_ID}");</script>'
        if CLARITY_PROJECT_ID and base_url.startswith("https://")
        else ""
    )
    cf_beacon_html = (
        f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
        f"data-cf-beacon='{{\"token\": \"{CF_BEACON_TOKEN}\"}}'></script>"
        if CF_BEACON_TOKEN and base_url.startswith("https://")
        else ""
    )

    return f"""<!doctype html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="google" content="notranslate">
  <title>{esc(title, lang)}</title>
  <meta name="description" content="{esc(meta_desc, lang)}">
  <meta name="robots" content="{robots_meta}">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="alternate" type="application/atom+xml" title="{esc('AI 极速补给站 · 避坑指南与目录更新', lang)}" href="/feed.xml">
  <link rel="canonical" href="{html.escape(canon_url, quote=True)}">
  <link rel="alternate" hreflang="zh-Hans" href="{html.escape(sc_url, quote=True)}">
  <link rel="alternate" hreflang="zh-Hant" href="{html.escape(tc_url, quote=True)}">
  <link rel="alternate" hreflang="x-default" href="{html.escape(sc_url, quote=True)}">
  <meta property="og:type" content="{html.escape(og_type, quote=True)}">
  <meta property="og:site_name" content="{esc('AI 极速补给站 · acyg.cc 导购目录', lang)}">
  <meta property="og:title" content="{esc(title, lang)}">
  <meta property="og:description" content="{esc(meta_desc, lang)}">
  <meta property="og:url" content="{html.escape(canon_url, quote=True)}">
  <meta property="og:image" content="{html.escape(resolved_og, quote=True)}">
  <meta property="og:image:width" content="{og_image_w}">
  <meta property="og:image:height" content="{og_image_h}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{html.escape(resolved_og, quote=True)}">
  <link rel="stylesheet" href="/assets/styles.css?v={asset_version()}">
  {ld_html}
  {clarity_html}
</head>
<body{' class="' + body_class + '"' if body_class else ''}>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="{url_for('/', lang)}">
        <span class="brand-orb">AI</span>
        <span>
          {esc('AI 极速补给站', lang)}
          <span class="brand-sub">{esc('acyg.cc 直充导购目录', lang)}</span>
        </span>
      </a>
      <nav class="main-nav" aria-label="{esc('主导航', lang)}">{nav_html}</nav>
      <div class="header-actions">
        <a class="lang-switch" href="{other_href}" hreflang="{'zh-Hans' if other_lang == 'zh-CN' else 'zh-Hant'}">{other_label}</a>
        <a class="btn btn-tg btn-sm" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('Telegram 频道', lang)}</a>
        <a class="btn btn-primary btn-sm" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'header_nav'), quote=True)}" target="_blank" rel="noopener">{esc('直达下单站', lang)}</a>
      </div>
    </div>
  </header>

  <main>
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col">
          <h4>{esc('AI 极速补给站 · 导购说明', lang)}</h4>
          <p>{esc('acyg.cc 为 AI 极速补给站（vipai.pro）的独立静态商品目录与选购指南站，方便用户对比规格、避开区服坑并一键前往下单。本站不直接收款，也不代表 OpenAI、Google 或 Anthropic 官方。', lang)}</p>
        </div>
        <div class="footer-col">
          <h4>{esc('直充专区', lang)}</h4>
          <ul>
            <li><a href="{url_for('/chatgpt/', lang)}">{esc('ChatGPT Plus / Pro 订阅', lang)}</a></li>
            <li><a href="{url_for('/gemini/', lang)}">{esc('Gemini Ultra 5x / 20x', lang)}</a></li>
            <li><a href="{url_for('/claude/', lang)}">{esc('Claude API 满血中转', lang)}</a></li>
            <li><a href="{url_for('/codex/', lang)}">{esc('Codex 接码与点数', lang)}</a></li>
            <li><a href="{url_for('/agents/', lang)}">{esc('主流 Agent 官网导航', lang)}</a></li>
            <li><a href="{url_for('/tools/', lang)}">{esc('AI 省钱算账与报错诊断', lang)}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc('高频避坑指南', lang)}</h4>
          <ul>
            <li><a href="{url_for('/guides/', lang)}">{esc('全部购前与排障指南', lang)}</a></li>
            <li><a href="{url_for('/guide/card-declined/', lang)}">{esc('ChatGPT 银行卡被拒解决', lang)}</a></li>
            <li><a href="{url_for('/guide/chatgpt-plus-renew/', lang)}">{esc('Plus / Pro 原号续费方法', lang)}</a></li>
            <li><a href="{url_for('/guide/guest-order-check/', lang)}">{esc('游客查单与验收步骤', lang)}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc('下单、售后与频道', lang)}</h4>
          <ul>
            <li><a href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'footer_nav'), quote=True)}" target="_blank" rel="noopener">{esc('vipai.pro 全部在售商品', lang)}</a></li>
            <li><a href="{html.escape(with_utm(GUEST_ORDERS_URL, 'footer_nav'), quote=True)}" target="_blank" rel="noopener">{esc('游客订单查询入口', lang)}</a></li>
            <li><a href="{html.escape(with_utm(AFTER_SALES_URL, 'footer_nav'), quote=True)}" target="_blank" rel="noopener">{esc('售后说明与保障', lang)}</a></li>
            <li><a href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('Telegram 每日上新频道 @vipaipro', lang)}</a></li>
            <li><a href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">{esc('Telegram 在线客服', lang)}</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>{esc(f'商品目录同步日期：{updated_date} · 实时售价与库存以 vipai.pro 结算页为准', lang)}</span>
        <span>
          <a href="/feed.xml">RSS</a> ·
          <a href="/llms.txt">llms.txt</a> ·
          <a href="{TERMS_URL}" target="_blank" rel="noopener">{esc('服务条款', lang)}</a> ·
          <a href="{PRIVACY_URL}" target="_blank" rel="noopener">{esc('隐私政策', lang)}</a> ·
          <a href="{NOTICE_URL}" target="_blank" rel="noopener">{esc('购前公告', lang)}</a>
        </span>
      </div>
    </div>
  </footer>
  {extra_bottom_html}
  <div class="float-dock" id="float-dock">
    <div class="float-menu" role="menu" aria-label="{esc('快捷查单与客服', lang)}">
      <a href="{GUEST_ORDERS_URL}" target="_blank" rel="noopener">
        <span>🔎</span>
        <span>{esc('游客订单查询', lang)}<small>{esc('输入订单号/邮箱秒查卡密进度', lang)}</small></span>
      </a>
      <a href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">
        <span>💬</span>
        <span>{esc('Telegram 在线客服', lang)}<small>{esc('续费核对与售后问题直连处理', lang)}</small></span>
      </a>
      <a href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">
        <span>📢</span>
        <span>{esc('@vipaipro 补货频道', lang)}<small>{esc('每日同步现货、缺货补货与上新', lang)}</small></span>
      </a>
      <a href="{AFTER_SALES_URL}" target="_blank" rel="noopener">
        <span>🛡️</span>
        <span>{esc('售后保障说明', lang)}<small>{esc('查看质保范围与异常验收指引', lang)}</small></span>
      </a>
    </div>
    <button type="button" class="float-trigger" id="float-trigger" aria-expanded="false" aria-haspopup="menu">
      <span>💬</span>
      <span>{esc('查单 / 客服', lang)}</span>
    </button>
  </div>
  {extra_script}
  <script src="/assets/app.js?v={asset_version()}" defer></script>
  {cf_beacon_html}
</body>
</html>
"""


def build_reco_data(products: list[dict[str, Any]], lang: str) -> dict[str, Any]:
    by_id = {p["id"]: p for p in products}

    def pack(pid: int, fallback_idx: int, reason: str) -> dict[str, str]:
        p = by_id.get(pid) or products[min(fallback_idx, len(products) - 1)]
        _, st_text, _ = stock_badge(p["stock_code"], lang)
        return {
            "title": t(p["title"], lang),
            "reason": t(reason, lang),
            "priceText": t(f"同步参考价：¥{p['price_display']}（{st_text}，结算以 vipai.pro 为准）", lang),
            "buyUrl": p["vipai_buy_url"],
            "detailUrl": url_for(f"/p/{p['clean_slug']}/", lang),
        }

    return {
        "daily:free": pack(1, 0, "日常写作、查资料、轻度编程性价比最高，全程质保且支持次月续费。"),
        "daily:renew": pack(1, 0, "已有菲区 Plus 老号可直接选同区续费；若偏好美区 Apple 账单也可看美区礼品卡版。"),
        "daily:apple": pack(10, 0, "走美区 iOS 礼品卡通道，适合偏好苹果官方内购账单体系的用户。"),
        "coding:free": pack(15, 0, "官方 $100 档 Pro 5x 智利订阅，适合高频写代码与 Codex 开发，下单前确认账号为 Free 状态。"),
        "coding:renew": pack(12, 0, "菲区 Plus / 5x 老号想直接拉满开发算力，可直接拍菲区 Pro 20x 新开/升级档位。"),
        "coding:apple": pack(11, 0, "美区 iOS 礼品卡 Pro 5x，兼顾高配 Codex 编程额度与苹果内购稳定性。"),
        "heavy:free": pack(12, 0, "官方 $200 档 Pro 20x 菲区直开，全栈开发、深度研究与 AI 智能体主力选择；更高预算可看智利 Pro 50x。"),
        "heavy:renew": pack(4, 0, "已有菲区 Pro 20x 到期前 3 天内拍此专用续费规格，无缝衔接不丢记录。"),
        "heavy:apple": pack(24, 0, "美区 iOS 礼品卡 Pro 20x 旗舰档，直充高算力配额。"),
        "gemini:any": pack(26, 0, "Gemini Ultra 5x iOS 礼品卡质保订阅，畅享 Gemini 4 系列模型与 Nano Banana Pro 专业影像创作。"),
        "api:any": pack(16, 0, "不想再折腾官方账号封号和外币卡？直接拍 Claude API 满血中转 $100 额度接入开发工具即用。"),
        "codex:any": pack(14, 0, "美国短信接码自助激活卡密，付款后自动发货，专用于 Codex / ChatGPT 短信验证。"),
    }


def render_channel_banner(lang: str) -> str:
    return f"""
    <section class="section">
      <div class="container">
        <div class="channel-banner">
          <div>
            <h2>{esc('马上需要直充，还是先蹲补货与每日精选？', lang)}</h2>
            <p>{esc('选中规格可直接前往 vipai.pro 自动发货下单；暂时观望或等热销档位补货，欢迎加入官方 Telegram 频道 @vipaipro，每天同步在售商品、补货通知与避坑提醒。', lang)}</p>
          </div>
          <div class="channel-actions">
            <a class="btn btn-white btn-lg" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'channel_banner'), quote=True)}" target="_blank" rel="noopener">{esc('立即去 vipai.pro 下单', lang)}</a>
            <a class="btn btn-ghost-white btn-lg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('加入 @vipaipro 频道', lang)}</a>
            <a class="btn btn-ghost-white btn-lg" href="{GUEST_ORDERS_URL}" target="_blank" rel="noopener">{esc('游客查单入口', lang)}</a>
          </div>
        </div>
      </div>
    </section>"""


def render_agent_cards(agents: list[dict[str, Any]], lang: str) -> str:
    icon_by_abbr = {
        "OA": ("openai", "#1d1d1f"),
        "CL": ("claude", "#d97757"),
        "AG": ("antigravity", "#1d5cff"),
        "GM": ("gemini", "#2563eb"),
        "CU": ("cursor", "#1d1d1f"),
        "WS": ("windsurf", "#0d9488"),
        "GH": ("copilot", "#1d1d1f"),
        "TR": ("trae", "#e11d48"),
        "ZD": ("zed", "#4f46e5"),
        "WP": ("warp", "#0284c7"),
        "PX": ("perplexity", "#0e7490"),
        "GK": ("xai", "#111827"),
    }
    parts = []
    for ag in agents:
        host = urllib.parse.urlparse(ag["url"]).netloc.replace("www.", "")
        dl_url = ag.get("download_url") or ag["url"]
        icon_name, icon_color = icon_by_abbr.get(ag["abbr"], ("openai", ag["color"]))
        svg = load_icon_svg(icon_name) or html.escape(ag["abbr"])
        parts.append(
            f"""<article class="agent-card">
              <div class="agent-head">
                <span class="agent-icon" style="color:{icon_color}">{svg}</span>
                <div style="min-width:0">
                  <h3 class="agent-title notranslate" translate="no">{esc(ag['name'], lang)}</h3>
                  <span class="agent-tag">{esc(ag['tag'], lang)}</span>
                </div>
              </div>
              <p class="agent-desc">{esc(ag['desc'], lang)}</p>
              <div class="agent-actions">
                <span class="agent-domain notranslate" translate="no">{html.escape(host)}</span>
                <div style="display:flex;gap:6px;flex-shrink:0">
                  <a class="btn btn-soft btn-sm" href="{html.escape(ag['url'], quote=True)}" target="_blank" rel="noopener noreferrer">{esc('官网', lang)}</a>
                  <a class="btn btn-primary btn-sm" href="{html.escape(dl_url, quote=True)}" target="_blank" rel="noopener noreferrer">{esc('官网下载', lang)}</a>
                </div>
              </div>
            </article>"""
        )
    return "".join(parts)


def render_agents_page(
    agents: list[dict[str, Any]],
    products: list[dict[str, Any]],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/agents/"
    cards_html = render_agent_cards(agents, lang)
    featured_html = "".join(render_product_card(p, lang) for p in products[:3])
    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <span>{esc('主流 Agent 官网', lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc(f'收录 {len(agents)} 个全球主流 AI Agent 官网直达入口', lang)}</span></div>
            <h1>{esc('主流 AI Agent 官网导航与配套订阅入口', lang)}</h1>
            <p class="hero-desc">{esc('整理 OpenAI Codex、Claude Code、Google Gemini、Cursor、Windsurf、GitHub Copilot、Manus、Grok、Perplexity 等官方正版网址，避开山寨仿冒站，并一键衔接对应直充或 API 额度。', lang)}</p>
            <div class="hero-cta">
              <a class="btn btn-primary" href="#agents-list">{esc('浏览全部官方入口', lang)}</a>
              <a class="btn btn-outline" href="{url_for('/', lang)}">{esc('返回直充目录', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="agents-list">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('主流 Agent 官网直达列表', lang)}</h2>
            <p>{esc('全部链接直指官方正版主域与官方软件下载页，避开仿冒安装包与山寨下载站。', lang)}</p>
          </div>
        </div>
        <div class="agent-row">{cards_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('Agent 开发者热门直充配套', lang)}</h2>
            <p>{esc('免自备海外信用卡，一键直达 vipai.pro 自动发货下单。', lang)}</p>
          </div>
        </div>
        <div class="product-grid">{featured_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": t("主流 AI Agent 官网导航列表", lang),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": ag["name"], "url": ag["url"]}
            for i, ag in enumerate(agents)
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("主流 Agent 官网", lang), "item": base_url.rstrip("/") + url_for(rel_path, lang)},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="主流 AI Agent 官网入口导航｜Codex·Claude Code·Cursor·Windsurf·Gemini·Manus",
        meta_desc="汇总 OpenAI Codex、Claude Code、Gemini、Cursor、Windsurf、GitHub Copilot、Manus、Grok、Perplexity 等主流 AI Agent 官方正版入口，附对应会员直充与 API 中转入口。",
        base_url=base_url,
        active_nav="agents",
        body_html=body,
        json_lds=[crumb_ld, item_list],
        updated_date=updated_date,
    )


def render_live_bar(products: list[dict[str, Any]], lang: str, updated_date: str) -> str:
    in_stock = sum(1 for p in products if p["stock_code"] != "out_of_stock")
    out_count = len(products) - in_stock
    if out_count > 0:
        restock_note = f"其余 {out_count} 款待补货 · 到货提醒请关注 @vipaipro"
    else:
        restock_note = "全线现货可拍 · 每日上新与优惠同步 @vipaipro"
    return f"""
    <div class="live-bar-wrap">
      <div class="container">
        <div class="live-bar">
          <div class="live-bar-left">
            <span class="dot-live" aria-hidden="true"></span>
            <span><strong>{esc(f'同步于 {updated_date}', lang)}</strong> · {esc(f'{in_stock}/{len(products)} 款现货可拍', lang)} · {esc(restock_note, lang)}</span>
          </div>
          <a class="live-bar-link" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('订阅补货频道 →', lang)}</a>
        </div>
      </div>
    </div>"""


def render_guides_index_page(
    guides_cfg: dict[str, Any],
    products: list[dict[str, Any]],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/guides/"
    guides = guides_cfg["guides"]
    cards_html = "".join(
        f"""<article class="guide-card" data-guide-card data-guide-group="{g['related_group']}">
          <span class="guide-tag">{esc(g['tag'], lang)}</span>
          <h3><a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc(g['title'], lang)}</a></h3>
          <p>{esc(g['summary'], lang)}</p>
          <div class="notice-box" style="margin:6px 0 8px;padding:10px 12px;font-size:12.5px">
            <strong>{esc('核心结论：', lang)}</strong>{esc(g['quick_answer'][:82] + '…', lang)}
          </div>
          <a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc('阅读完整排障指南 →', lang)}</a>
        </article>"""
        for g in guides
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <span>{esc('避坑指南', lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc(f'共整理 {len(guides)} 篇实操避坑与排障指南', lang)}</span></div>
            <h1>{esc('AI 会员直充避坑指南与常见问题中心', lang)}</h1>
            <p class="hero-desc">{esc('覆盖银行卡被拒排查、ChatGPT Plus/Pro 原号续费、会员与 API 额度区分、Gemini 地区限制与游客查单验收，先看懂再下单少踩坑。', lang)}</p>
            <div class="hero-cta">
              <a class="btn btn-primary" href="{url_for('/', lang)}#catalog">{esc('查看在售商品目录', lang)}</a>
              <a class="btn btn-outline" href="{GUEST_ORDERS_URL}" target="_blank" rel="noopener">{esc('游客查单入口', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="catalog-toolbar" style="justify-content:flex-start">
          <div class="filter-tabs" role="tablist" aria-label="{esc('指南主题筛选', lang)}">
            <button type="button" class="quiz-btn selected" data-guide-filter="all" aria-pressed="true">{esc(f'全部指南 ({len(guides)})', lang)}</button>
            <button type="button" class="quiz-btn" data-guide-filter="chatgpt" aria-pressed="false">{esc('ChatGPT 续费/拒付', lang)}</button>
            <button type="button" class="quiz-btn" data-guide-filter="gemini" aria-pressed="false">{esc('Gemini 订阅', lang)}</button>
            <button type="button" class="quiz-btn" data-guide-filter="claude" aria-pressed="false">{esc('API 与防封', lang)}</button>
            <button type="button" class="quiz-btn" data-guide-filter="codex" aria-pressed="false">{esc('Codex 接码', lang)}</button>
          </div>
        </div>
        <div class="guide-grid">{cards_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    col_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": t("AI 会员直充避坑指南与常见问题中心", lang),
        "url": base_url.rstrip("/") + url_for(rel_path, lang),
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "name": t(g["title"], lang),
                    "url": base_url.rstrip("/") + url_for(f"/guide/{g['slug']}/", lang),
                }
                for idx, g in enumerate(guides)
            ],
        },
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("避坑指南", lang), "item": base_url.rstrip("/") + url_for(rel_path, lang)},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="AI 会员直充避坑指南｜银行卡被拒·原号续费·API选型·游客查单教程",
        meta_desc="汇总 ChatGPT Plus/Pro 银行卡被拒排查、原号续费、Codex 与 Claude API 区别、Gemini 地区开通与游客查单验收全套实操教程。",
        base_url=base_url,
        active_nav="guides",
        body_html=body,
        json_lds=[col_ld, crumb_ld],
        updated_date=updated_date,
    )


def render_home_page(
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    in_stock_count = sum(1 for p in products if p["stock_code"] != "out_of_stock")
    plus_prices = [p["price_val"] for p in products if p["group"] == "chatgpt" and "plus" in p["title"].lower() and p["price_val"] > 0]
    plus_min = f"{int(min(plus_prices))}" if plus_prices and min(plus_prices).is_integer() else (f"{min(plus_prices):.0f}" if plus_prices else "136")
    cards_html = "".join(render_product_card(p, lang) for p in products)

    # Build official USD vs channel comparison rows (curated key SKUs)
    key_ids = [1, 10, 15, 11, 12, 24, 18, 26, 27, 16]
    by_id = {p["id"]: p for p in products}
    cmp_rows = []
    for pid in key_ids:
        p = by_id.get(pid)
        if not p:
            continue
        pill_cls, pill_text, _ = stock_badge(p["stock_code"], lang)
        cmp_rows.append(
            f"""<tr>
              <td><a href="{url_for(f'/p/{p["clean_slug"]}/', lang)}"><strong>{esc(p['title'], lang)}</strong></a></td>
              <td>{esc(p['official_hint'], lang)}</td>
              <td><strong>¥{p['price_display']}</strong></td>
              <td><span class="pill {pill_cls}">{esc(pill_text, lang)}</span></td>
              <td>{esc(p['summary'][:46], lang)}</td>
              <td><a class="btn btn-soft btn-sm" href="{html.escape(p['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">{esc('去下单', lang)}</a></td>
            </tr>"""
        )

    guides_html = "".join(
        f"""<article class="guide-card">
          <span class="guide-tag">{esc(g['tag'], lang)}</span>
          <h3><a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc(g['title'], lang)}</a></h3>
          <p>{esc(g['summary'], lang)}</p>
          <a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc('阅读避坑攻略 →', lang)}</a>
        </article>"""
        for g in guides_cfg["guides"]
    )

    home_faqs = [
        {
            "q": "acyg.cc 和 vipai.pro 是什么关系？下单安全吗？",
            "a": "acyg.cc 是面向 Google/Bing 的纯静态商品目录与选购指南站，用来帮你快速比对区服、规格与避坑要点；实际支付、自动发货、游客查单和售后全部在合作直充站 vipai.pro 完成。",
        },
        {
            "q": "没有海外信用卡（国内双币卡被拒），可以直接在这里选哪个？",
            "a": "本站列出的菲区直充、智利订阅与美区 iOS 礼品卡全部免自备海外信用卡，在 vipai.pro 支持常用方式结账并自动发货。",
        },
        {
            "q": "商品价格和库存是实时的吗？",
            "a": f"本站目录通过公开接口同步自 vipai.pro（最近同步：{updated_date}），若遇到临时调价或补货，最终请以点击跳转后的 vipai.pro 商品结算页为准。",
        },
        {
            "q": "下单后在哪里看卡密或充值进度？",
            "a": "付款后请保存订单号，随时访问 vipai.pro 游客订单查询页即可查看自动发货卡密和交付进度，有疑问直接联系页面公布的在线客服。",
        },
    ]

    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in home_faqs
    )

    reco_data = build_reco_data(products, lang)
    reco_script = f"<script>window.__ACYG_RECO__ = {json.dumps(reco_data, ensure_ascii=False)};</script>"

    # Build translucent Liquid Glass live hot-list showcase (crisp squircle app icons + prices + mini Mac dock)
    showcase_picks = [
        (by_id.get(1) or products[0], "入门首选 · 支持次月续费", "openai", "#1d1d1f", ""),
        (by_id.get(12) or products[min(1, len(products) - 1)], "开发主力 · 20x 旗舰算力", "openai", "#ffffff", "dark-squircle"),
        (by_id.get(16) or products[min(2, len(products) - 1)], "防封推荐 · $100 中转额度", "claude", "#d97757", ""),
        (by_id.get(14) or products[min(3, len(products) - 1)], "自助卡密 · 秒收验证码", "codex", "#4f46e5", ""),
    ]
    showcase_rows = []
    for sp, subtitle, icon_name, icon_color, extra_cls in showcase_picks:
        svg = load_icon_svg(icon_name)
        thumb_cls = f"showcase-thumb {extra_cls}".strip()
        showcase_rows.append(
            f"""<a class="showcase-row" href="{html.escape(sp['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">
              <span class="{thumb_cls}" style="color:{icon_color}">{svg}</span>
              <span class="showcase-info">
                <b class="notranslate" translate="no">{esc(sp['title'], lang)}</b>
                <small>{esc(subtitle, lang)}</small>
              </span>
              <span class="showcase-price">
                <strong>¥{sp['price_display']}</strong>
                <span>{esc('去下单 ↗', lang)}</span>
              </span>
            </a>"""
        )
    showcase_html = "".join(showcase_rows)

    body = f"""
    {render_live_bar(products, lang, updated_date)}

    <section class="hero">
      <div class="container">
        <div class="hero-card">
          <div class="hero-main">
            <div class="hero-copy">
              <div class="hero-badge">
                <span class="dot-live"></span>
                <span>{esc(f'ChatGPT Plus ¥{plus_min} 起 · 现货自动发货', lang)}</span>
              </div>
              <h1>{esc('AI 会员直充与发卡导购', lang)}<span class="hero-subline notranslate" translate="no">{esc('ChatGPT · Gemini · Claude · Codex', lang)}</span></h1>
              <p class="hero-desc">{esc('免海外信用卡，清晰对比菲区直充、智利订阅、美区 iOS 礼品卡与 Claude API 条件，选好直达 vipai.pro 自动发货。', lang)}</p>
              <div class="hero-cta">
                <a class="btn btn-primary btn-lg" href="#catalog">{esc('立即挑选商品', lang)}</a>
                <a class="btn btn-outline btn-lg" href="#recommender">{esc('3 秒智能选型', lang)}</a>
                <a class="btn btn-soft btn-lg" href="{url_for('/tools/', lang)}">{esc('省钱算账 / 报错诊断', lang)}</a>
              </div>
            </div>
            <div class="hero-trust-grid" aria-label="{esc('服务保障与查单入口', lang)}">
              <div class="hero-trust-item">
                <strong>{esc('免外币卡直发', lang)}</strong>
                <span>{esc('付款后自动发卡', lang)}</span>
              </div>
              <a class="hero-trust-item hero-trust-link" href="{GUEST_ORDERS_URL}" target="_blank" rel="noopener">
                <strong>{esc('游客订单查询 ↗', lang)}</strong>
                <span>{esc('凭单号随时查进度', lang)}</span>
              </a>
              <a class="hero-trust-item hero-trust-link" href="{AFTER_SALES_URL}" target="_blank" rel="noopener">
                <strong>{esc('售后质保说明 ↗', lang)}</strong>
                <span>{esc('区服规则与售后边界', lang)}</span>
              </a>
            </div>
          </div>
          <aside class="hero-showcase" aria-label="{esc('今日热门直充精选', lang)}">
            <div class="glass-board">
              <div class="glass-board-head">
                <strong><span class="board-dot" aria-hidden="true"></span>{esc('今日热门直充', lang)}</strong>
                <span class="sync-chip">{esc(f'{in_stock_count}/{len(products)} 现货', lang)}</span>
              </div>
              <div class="showcase-list">
                {showcase_html}
              </div>
            </div>
          </aside>
        </div>
      </div>
    </section>

    <section class="section" id="flow">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('简单 3 步完成直充与验收', lang)}</h2>
            <p>{esc('免折腾海外信用卡与复杂注册，全程自助可控、支持游客查单。', lang)}</p>
          </div>
        </div>
        <div class="steps-grid">
          <div class="step-card">
            <span class="step-num">01</span>
            <h3>{esc('核对账号状态选对规格', lang)}</h3>
            <p>{esc('确认你的账号是 Free 无订阅新号还是菲区老号续费，按需挑选 Plus / Pro、Gemini Ultra、Claude API 或 Codex 接码。', lang)}</p>
          </div>
          <div class="step-card">
            <span class="step-num">02</span>
            <h3>{esc('跳转 vipai.pro 结算自动发货', lang)}</h3>
            <p>{esc('点击「去下单」直达合作站对应商品页，核对实时售价并填写接收邮箱完成支付，系统按商品说明自动发放卡密或指引。', lang)}</p>
          </div>
          <div class="step-card">
            <span class="step-num">03</span>
            <h3>{esc('游客查单与官网生效验收', lang)}</h3>
            <p>{esc('保存订单号随时在游客查单页查看进度，完成后登录对应官网核对套餐与到期时间；遇异常直接联系站内客服处理。', lang)}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="catalog">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('实时在售直充商品目录', lang)}</h2>
            <p>{esc('按分类滑动切换或输入关键词筛选，点击「去下单」直接进入 vipai.pro 对应商品页结账。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'home_catalog'), quote=True)}" target="_blank" rel="noopener">{esc('查看 vipai.pro 全店 →', lang)}</a>
        </div>

        <div class="catalog-toolbar">
          <div class="seg-control" role="tablist" aria-label="{esc('商品分类筛选', lang)}">
            <span class="seg-blob" aria-hidden="true"></span>
            <button type="button" class="filter-tab active" data-filter-cat="all" aria-pressed="true">{esc(f'全部 ({len(products)})', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" data-filter-cat="chatgpt" aria-pressed="false">{esc('ChatGPT', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" data-filter-cat="gemini" aria-pressed="false">{esc('Gemini Ultra', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" data-filter-cat="claude" aria-pressed="false">{esc('Claude API', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" data-filter-cat="codex" aria-pressed="false">{esc('Codex 接码', lang)}</button>
          </div>
          <div class="search-box">
            <input id="catalog-search" type="search" placeholder="{esc('搜索：Plus、Pro 20x、礼品卡、Gemini、接码...', lang)}" aria-label="{esc('搜索商品', lang)}">
          </div>
        </div>

        <div class="product-grid">
          {cards_html}
          <div id="catalog-empty" class="empty-state" style="display:none">{esc('没有匹配到对应规格，试试清空关键词或直接访问 vipai.pro 全店查看。', lang)}</div>
        </div>
      </div>
    </section>

    <section class="section" id="trust">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('为什么选择通过本站比对后再下单', lang)}</h2>
            <p>{esc('公开透明写清区服与边界，不夸大承诺、不隐藏限制。', lang)}</p>
          </div>
        </div>
        <div class="trust-grid">
          <div class="trust-card">
            <div class="trust-ico" aria-hidden="true">🛡️</div>
            <h3>{esc('正规渠道 · 远离低价黑卡', lang)}</h3>
            <p>{esc('明确区分菲区直充、智利订阅与美区 iOS 礼品卡渠道，不以超低价黑卡博眼球，降低账号风控概率。', lang)}</p>
          </div>
          <div class="trust-card">
            <div class="trust-ico" aria-hidden="true">⚡</div>
            <h3>{esc('实时同步 · 付款自动发货', lang)}</h3>
            <p>{esc('直接读取 vipai.pro 公开在售目录，库存状态与参考价一目了然，下单后系统自动发卡或按流程交付。', lang)}</p>
          </div>
          <div class="trust-card">
            <div class="trust-ico" aria-hidden="true">🔎</div>
            <h3>{esc('游客查单 · 流程清晰可验', lang)}</h3>
            <p>{esc('无需强绑复杂账户体系，保留订单号与下单邮箱即可随时在 vipai.pro 游客查单页追踪状态。', lang)}</p>
          </div>
          <div class="trust-card">
            <div class="trust-ico" aria-hidden="true">💬</div>
            <h3>{esc('活人售后 · 频道同步补货', lang)}</h3>
            <p>{esc('异常情况直连 Telegram 客服协助核查；热销档位偶有缺货，订阅 @vipaipro 频道第一时间获知补货。', lang)}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="agents">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('主流 Agent 官网直达', lang)}</h2>
            <p>{esc('常用 AI 编程与桌面 Agent 官方正版入口与客户端直达下载，找对官网、安全下载。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/agents/', lang)}">{esc(f'查看全部 {len(guides_cfg.get("agents", []))} 个官网 →', lang)}</a>
        </div>
        <div class="agent-row">
          {render_agent_cards(guides_cfg.get("agents", [])[:8], lang)}
        </div>
      </div>
    </section>

    <section class="section" id="recommender">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('3 秒选型器：我到底该买哪一款？', lang)}</h2>
            <p>{esc('别在 8 个 ChatGPT 档位和各种渠道里纠结，点选你的主力场景与账号状态，直接给出最优规格。', lang)}</p>
          </div>
        </div>
        <div class="tool-card" id="plan-recommender">
          <div class="tool-grid">
            <div>
              <div class="quiz-group">
                <span class="quiz-label">{esc('1. 你主要拿 AI 做什么？', lang)}</span>
                <div class="quiz-options">
                  <button type="button" class="quiz-btn selected" data-quiz-need="daily">{esc('日常写作 / 办公 / 轻度编程', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="coding">{esc('高频写代码 / Codex 主力开发', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="heavy">{esc('重度全栈 / 深度研究旗舰算力', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="gemini">{esc('Gemini 4 推理 / 专业生图影像', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="api">{esc('Claude API 稳定调用防封号', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="codex">{esc('Codex 短信接码 / 邀请点数', lang)}</button>
                </div>
              </div>
              <div class="quiz-group">
                <span class="quiz-label">{esc('2. 你的账号与偏好状态？', lang)}</span>
                <div class="quiz-options">
                  <button type="button" class="quiz-btn selected" data-quiz-account="free">{esc('Free 无订阅号 / 追求性价比', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-account="renew">{esc('菲区老号续费或升级', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-account="apple">{esc('偏好美区 iOS 礼品卡渠道', lang)}</button>
                </div>
              </div>
            </div>
            <div class="quiz-result" aria-live="polite">
              <div class="quiz-result-kicker">{esc('为你匹配的推荐规格', lang)}</div>
              <h3 id="reco-title"></h3>
              <p id="reco-reason"></p>
              <div class="quiz-price-line" id="reco-price"></div>
              <div class="quiz-result-actions">
                <a id="reco-buy" class="btn btn-primary" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'reco_default'), quote=True)}" target="_blank" rel="noopener">{esc('一键去 vipai.pro 下单', lang)}</a>
                <a id="reco-detail" class="btn btn-outline" href="{url_for('/chatgpt/', lang)}">{esc('先看规格详情', lang)}</a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="compare">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('官方美元订阅 vs 直充渠道一览表', lang)}</h2>
            <p>{esc('透明核对官方美元档位、本站同步参考价、库存状态与适用条件，避免拍错区服。', lang)}</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="cmp-table">
            <thead>
              <tr>
                <th>{esc('商品规格', lang)}</th>
                <th>{esc('对应官方档位', lang)}</th>
                <th>{esc('同步参考价', lang)}</th>
                <th>{esc('当前库存', lang)}</th>
                <th>{esc('核心说明 / 条件', lang)}</th>
                <th>{esc('操作', lang)}</th>
              </tr>
            </thead>
            <tbody>
              {''.join(cmp_rows)}
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section" id="guides">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('高频报错排查与购前避坑指南', lang)}</h2>
            <p>{esc('遇到银行卡被拒、不知道怎么原号续费、分不清会员与 API 额度？先花 1 分钟看清再下单。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/guides/', lang)}">{esc('进入指南中心 →', lang)}</a>
        </div>
        <div class="guide-grid">{guides_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}

    <section class="section" id="faq">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('常见问题 FAQ', lang)}</h2>
          </div>
        </div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>
    """

    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": t("AI 极速补给站实时在售直充商品目录", lang),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": t(p["title"], lang),
                "url": base_url.rstrip("/") + url_for(f"/p/{p['clean_slug']}/", lang),
            }
            for idx, p in enumerate(products)
        ],
    }
    website_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": t("AI 极速补给站 · acyg.cc 直充导购目录", lang),
        "url": base_url.rstrip("/") + url_for("/", lang),
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": t(f["q"], lang),
                "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)},
            }
            for f in home_faqs
        ],
    }

    return render_shell(
        lang=lang,
        rel_path="/",
        title=f"AI 极速补给站｜ChatGPT Plus ¥{plus_min}起·Pro·Gemini Ultra·Claude API 直充发卡",
        meta_desc=f"免海外信用卡，ChatGPT Plus 月卡 ¥{plus_min} 起。实时同步 vipai.pro 在售 ChatGPT Plus/Pro（5x·20x·50x）、Gemini Ultra、Claude API 满血中转与 Codex 接码，自动发货支持游客查单。",
        base_url=base_url,
        active_nav="home",
        body_html=body,
        json_lds=[website_ld, item_list, faq_ld],
        updated_date=updated_date,
        extra_script=reco_script,
    )


def render_hub_page(
    hub: dict[str, Any],
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    group_products = [p for p in products if p["group"] == hub["group"]]
    cards_html = "".join(render_product_card(p, lang) for p in group_products)
    tips_html = "".join(f"<li>{esc(tip, lang)}</li>" for tip in hub["tips"])
    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in hub["faqs"]
    )

    rel_guides = [g for g in guides_cfg["guides"] if g["related_group"] == hub["group"]] or guides_cfg["guides"][:3]
    rel_guides_html = "".join(
        f"""<article class="guide-card">
          <span class="guide-tag">{esc(g['tag'], lang)}</span>
          <h3><a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc(g['title'], lang)}</a></h3>
          <p>{esc(g['summary'], lang)}</p>
        </article>"""
        for g in rel_guides[:3]
    )

    rel_path = f"/{hub['slug']}/"
    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <span>{esc(hub['nav_label'], lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc(hub['badge'], lang)}</span></div>
            <h1>{esc(hub['h1'], lang)}</h1>
            <p class="hero-desc">{esc(hub['lead'], lang)}</p>
            <div class="hero-cta">
              <a class="btn btn-primary" href="#hub-products">{esc(f'查看当前 {len(group_products)} 款在售规格', lang)}</a>
              <a class="btn btn-tg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('订阅 @vipaipro 补货通知', lang)}</a>
              <a class="btn btn-outline" href="{url_for('/', lang)}">{esc('返回全部目录', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="hub-products">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc(f"{hub['nav_label']} · 实时同步规格", lang)}</h2>
            <p>{esc('点击「详情」核对完整适用条件，或点击「去下单」直接前往 vipai.pro 结算。', lang)}</p>
          </div>
        </div>
        <div class="product-grid">{cards_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <article class="detail-article">
          <h2>{esc('选购要点与避坑核对', lang)}</h2>
          <p>{esc(hub['comparison_intro'], lang)}</p>
          <ul>{tips_html}</ul>
          <div class="notice-box">{esc('提醒：本站仅提供公开商品导购与选购说明，实时库存与实际支付交付均以 vipai.pro 结算页为准。下单后请妥善保存订单号用于游客查单或售后核验。', lang)}</div>
        </article>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('专区常见问题', lang)}</h2></div></div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('相关实操与避坑指南', lang)}</h2></div></div>
        <div class="guide-grid">{rel_guides_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t(hub["nav_label"], lang), "item": base_url.rstrip("/") + url_for(rel_path, lang)},
        ],
    }
    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": t(hub["h1"], lang),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": t(p["title"], lang),
                "url": base_url.rstrip("/") + url_for(f"/p/{p['clean_slug']}/", lang),
            }
            for idx, p in enumerate(group_products)
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": t(f["q"], lang),
                "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)},
            }
            for f in hub["faqs"]
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title=f"{hub['title']}｜AI 极速补给站 acyg.cc",
        meta_desc=hub["meta_description"],
        base_url=base_url,
        active_nav=hub["slug"],
        body_html=body,
        json_lds=[crumb_ld, item_list, faq_ld],
        updated_date=updated_date,
    )


def render_product_page(
    p: dict[str, Any],
    all_products: list[dict[str, Any]],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    pill_cls, pill_text, schema_avail = stock_badge(p["stock_code"], lang)
    rel_path = f"/p/{p['clean_slug']}/"
    hub_slug = p["group"] if p["group"] in {"chatgpt", "gemini", "claude", "codex"} else ""
    hub_href = url_for(f"/{hub_slug}/", lang) if hub_slug else url_for("/", lang)

    desc_list = "".join(f"<li>{esc(line, lang)}</li>" for line in p["desc_lines"])
    content_html = t(p["content_html"], lang) if p["content_html"] else f"<p>{esc(p['summary'], lang)}</p>"

    related = [x for x in all_products if x["id"] != p["id"] and x["group"] == p["group"]][:3]
    if len(related) < 3:
        related += [x for x in all_products if x["id"] != p["id"] and x not in related][: 3 - len(related)]
    related_html = "".join(render_product_card(x, lang) for x in related)

    img_block = (
        f'<img src="{html.escape(product_image_src(p["img_url"]), quote=True)}" alt="{esc(p["title"], lang)}">'
        if p["img_url"]
        else f'<div class="thumb-fallback" style="position:static;height:100%">{esc(p["title"], lang)}</div>'
    )

    cta_text = "去 vipai.pro 查看补货状态" if p["stock_code"] == "out_of_stock" else "立即前往 vipai.pro 自动发货下单"

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <a href="{hub_href}">{esc(group_label(p['group'], lang), lang)}</a> /
        <span>{esc(p['title'], lang)}</span>
      </nav>

      <section class="product-hero">
        <div class="product-hero-img">{img_block}</div>
        <div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
            <span class="pill pill-cat">{esc(group_label(p['group'], lang), lang)}</span>
            <span class="pill {pill_cls}">{esc(pill_text, lang)}</span>
            <span class="meta-chip">{esc(p['official_hint'], lang)}</span>
          </div>
          <h1>{esc(p['title'], lang)}</h1>
          <ul style="margin:0 0 12px;padding-left:18px;color:var(--ink-secondary)">{desc_list}</ul>
          <div class="price-banner">
            <div>
              <div style="font-size:12px;color:var(--ink-muted)">{esc('同步参考价（实时以 vipai.pro 为准）', lang)}</div>
              <div class="big-price">¥{p['price_display']}</div>
            </div>
            <div style="font-size:12.5px;color:var(--ink-secondary)">
              {esc('交付方式：', lang)}<strong>{esc('付款后自动发货' if p['fulfill'] == 'auto' else '按指引交付', lang)}</strong>
            </div>
          </div>
          <div class="hero-cta">
            <a class="btn btn-primary btn-lg" href="{html.escape(p['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">{esc(cta_text, lang)}</a>
            <a class="btn btn-tg btn-lg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('进频道看补货/优惠', lang)}</a>
          </div>
          <div class="trust-strip">
            <a href="{GUEST_ORDERS_URL}" target="_blank" rel="noopener">🔎 {esc('游客订单查询', lang)}</a>
            <a href="{AFTER_SALES_URL}" target="_blank" rel="noopener">🛡️ {esc('售后保障说明', lang)}</a>
            <a href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">💬 {esc('Telegram 客服', lang)}</a>
          </div>
        </div>
      </section>
    </div>

    <section class="section">
      <div class="container">
        <article class="detail-article">
          <h2>{esc('商品详细介绍与适用说明', lang)}</h2>
          {content_html}
          <div class="warn-box">{esc('购前核对提醒：请先确认你的账号状态与商品要求（如 Free 无订阅或同区续费）完全匹配，再跳转至 vipai.pro 下单；付款后务必保存订单号以便游客查单和售后核验。', lang)}</div>
        </article>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('同系列热门替代规格', lang)}</h2></div></div>
        <div class="product-grid">{related_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    canon_page = base_url.rstrip("/") + url_for(rel_path, lang)
    try:
        valid_until = (dt.date.fromisoformat(updated_date) + dt.timedelta(days=30)).isoformat()
    except ValueError:
        valid_until = (dt.date.today() + dt.timedelta(days=30)).isoformat()
    product_ld: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": t(p["title"], lang),
        "description": t(p["summary"], lang),
        "sku": f"vipai-{p['id']}",
        "category": t(group_label(p["group"], lang), lang),
        "brand": {"@type": "Brand", "name": t("AI 极速补给站", lang)},
        "offers": {
            "@type": "Offer",
            "url": p["vipai_url"],
            "priceCurrency": "CNY",
            "price": f"{p['price_val']:.2f}",
            "validFrom": updated_date,
            "priceValidUntil": valid_until,
            "availability": schema_avail,
            "seller": {"@type": "Organization", "name": t("AI 极速补给站（vipai.pro）", lang)},
            # 数字商品：无实物配送，运费 0，付款后自动发货/按指引交付
            "shippingDetails": {
                "@type": "OfferShippingDetails",
                "shippingRate": {"@type": "MonetaryAmount", "value": 0, "currency": "CNY"},
                "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "CN"},
                "deliveryTime": {
                    "@type": "ShippingDeliveryTime",
                    "handlingTime": {
                        "@type": "QuantitativeValue",
                        "minValue": 0,
                        "maxValue": 1 if p["fulfill"] == "auto" else 3,
                        "unitCode": "DAY",
                    },
                    "transitTime": {
                        "@type": "QuantitativeValue",
                        "minValue": 0,
                        "maxValue": 0,
                        "unitCode": "DAY",
                    },
                },
            },
            # 真实售后：质保期内掉订阅优先补订，无法补订按剩余天数处理；
            # 具体以商品详情与售后说明页为准，不承诺无条件退款
            "hasMerchantReturnPolicy": {
                "@type": "MerchantReturnPolicy",
                "applicableCountry": "CN",
                "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
                "merchantReturnDays": 30,
                "returnFees": "https://schema.org/FreeReturn",
                "refundType": "https://schema.org/ExchangeRefund",
                "url": AFTER_SALES_URL,
                "description": t(
                    "数字订阅商品，质保期内掉订阅优先补订，无法补订时按剩余天数处理；"
                    "具体质保范围与处理方式以商品详情和售后说明为准。",
                    lang,
                ),
            },
        },
    }
    full_img = ""
    if p["img_url"]:
        full_img = base_url.rstrip("/") + p["img_url"] if p["img_url"].startswith("/") else p["img_url"]
        product_ld["image"] = [full_img]

    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t(group_label(p["group"], lang), lang), "item": base_url.rstrip("/") + hub_href},
            {"@type": "ListItem", "position": 3, "name": t(p["title"], lang), "item": canon_page},
        ],
    }

    mobile_bar = f"""
    <div class="mobile-buy-bar" aria-label="{esc('移动端快捷下单栏', lang)}">
      <div class="mobile-buy-price">
        <strong>¥{p['price_display']}</strong>
        <small>{esc(pill_text, lang)} · {esc('以 vipai.pro 为准', lang)}</small>
      </div>
      <a class="btn btn-primary" href="{html.escape(p['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">{esc('查看补货' if p['stock_code'] == 'out_of_stock' else '立即去下单 →', lang)}</a>
    </div>"""

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title=f"{p['title']}（¥{p['price_display']}）｜直充说明与购买入口",
        meta_desc=f"{p['title']} 实时参考价 ¥{p['price_display']}，{p['summary']}。查看完整适用条件、续费说明并直达 AI 极速补给站（vipai.pro）自动发货下单。",
        base_url=base_url,
        active_nav=hub_slug or "home",
        body_html=body,
        json_lds=[product_ld, crumb_ld],
        updated_date=updated_date,
        body_class="has-mobile-buy",
        extra_bottom_html=mobile_bar,
        og_type="product",
        og_image=full_img,
        og_image_w=1000 if full_img else 1200,
        og_image_h=1000 if full_img else 630,
    )


def render_guide_page(
    guide: dict[str, Any],
    products: list[dict[str, Any]],
    all_guides: list[dict[str, Any]],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = f"/guide/{guide['slug']}/"
    sections_html = []
    for sec in guide["sections"]:
        blocks = [f"<h2>{esc(sec['h2'], lang)}</h2>"]
        for para in sec.get("paragraphs", []):
            blocks.append(f"<p>{esc(para, lang)}</p>")
        if sec.get("list"):
            items = "".join(f"<li>{esc(li, lang)}</li>" for li in sec["list"])
            blocks.append(f"<ul>{items}</ul>")
        sections_html.append("\n".join(blocks))

    rel_prods = [p for p in products if p["group"] == guide["related_group"]][:3]
    if len(rel_prods) < 3:
        rel_prods += [p for p in products if p not in rel_prods][: 3 - len(rel_prods)]
    rel_cards_html = "".join(render_product_card(p, lang) for p in rel_prods)

    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in guide["faqs"]
    )

    other_guides = [g for g in all_guides if g["slug"] != guide["slug"]][:3]
    other_html = "".join(
        f"""<article class="guide-card">
          <span class="guide-tag">{esc(g['tag'], lang)}</span>
          <h3><a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc(g['title'], lang)}</a></h3>
          <p>{esc(g['summary'], lang)}</p>
        </article>"""
        for g in other_guides
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <a href="{url_for('/guides/', lang)}">{esc('避坑指南', lang)}</a> /
        <span>{esc(guide['tag'], lang)}</span>
      </nav>
    </div>

    <section class="section" style="padding-top:10px">
      <div class="container">
        <article class="detail-article">
          <span class="guide-tag">{esc(guide['tag'], lang)}</span>
          <h1 style="margin:10px 0 12px;font-size:clamp(22px,3vw,30px);color:var(--accent-dark);line-height:1.3">{esc(guide['title'], lang)}</h1>
          <div class="notice-box">
            <strong>{esc('一句话结论：', lang)}</strong>{esc(guide['quick_answer'], lang)}
          </div>
          {''.join(sections_html)}
          <div class="hero-cta" style="margin-top:20px">
            <a class="btn btn-primary" href="#guide-products">{esc('直接看对应在售直充商品', lang)}</a>
            <a class="btn btn-tg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('关注 @vipaipro 每日更新', lang)}</a>
            <button type="button" class="btn btn-outline" data-copy-link data-copy-done="{esc('已复制链接，可直接发群', lang)}">📋 {esc('复制攻略链接发朋友', lang)}</button>
          </div>
        </article>
      </div>
    </section>

    <section class="section" id="guide-products">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('对应现成直充解决方案', lang)}</h2>
            <p>{esc('核对适用账号状态后，点击直接前往 vipai.pro 下单。', lang)}</p>
          </div>
        </div>
        <div class="product-grid">{rel_cards_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('相关常见疑问', lang)}</h2></div></div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('更多购前与排障指南', lang)}</h2></div></div>
        <div class="guide-grid">{other_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    canon_page = base_url.rstrip("/") + url_for(rel_path, lang)
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": t(guide["title"], lang),
        "description": t(guide["meta_description"], lang),
        "image": base_url.rstrip("/") + "/assets/og-card.png",
        "datePublished": updated_date,
        "dateModified": updated_date,
        "mainEntityOfPage": canon_page,
        "publisher": {"@type": "Organization", "name": t("AI 极速补给站 · acyg.cc", lang)},
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": t(f["q"], lang),
                "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)},
            }
            for f in guide["faqs"]
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t(guide["title"], lang), "item": canon_page},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title=f"{guide['title']}｜AI 极速补给站 acyg.cc",
        meta_desc=guide["meta_description"],
        base_url=base_url,
        active_nav="guides",
        body_html=body,
        json_lds=[article_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        og_type="article",
    )


def build_tools_data(products: list[dict[str, Any]], lang: str) -> tuple[dict[str, Any], dict[str, Any]]:
    by_id = {p["id"]: p for p in products}
    usd_rate = 7.25

    def pack_calc(pid: int, official_usd: float, reason: str, fallback_idx: int = 0) -> dict[str, Any]:
        p = by_id.get(pid) or products[min(fallback_idx, len(products) - 1)]
        off_cny = int(round(official_usd * usd_rate))
        act_cny = p["price_val"]
        diff = off_cny - act_cny
        if diff >= 10:
            save_text = t(f"约省 ¥{int(round(diff))}/月", lang)
        elif diff >= 0:
            save_text = t("免办外币卡损耗", lang)
        else:
            save_text = t("苹果官方原生账单", lang)
        return {
            "title": t(p["title"], lang),
            "officialCny": f"≈ ¥{off_cny} (${official_usd:g})",
            "actualCny": f"¥{p['price_display']}",
            "saveText": save_text,
            "reason": t(reason, lang),
            "buyUrl": with_utm(p["vipai_url"], f"tools_calc_{p['clean_slug']}"),
            "detailUrl": url_for(f"/p/{p['clean_slug']}/", lang),
        }

    calc_data = {
        "daily:cheap": pack_calc(1, 20, "入门最稳组合：对比自办虚拟卡开卡费+手续费，菲区月卡直充更省心且支持次月原号续费。"),
        "daily:apple": pack_calc(10, 20, "走 Apple App Store 美区礼品卡内购通道，完全绕开网页 Stripe 拒付风控，账单清晰。"),
        "daily:api": pack_calc(16, 100, "轻度写代码/写长文可直接按量调用 Claude API 满血中转 $100 额度，不用不扣固定月租。"),
        "dev:cheap": pack_calc(15, 100, "独立开发与高频 Codex 甜点档：智利 Pro 5x 相比官方 $100 档门槛更低，注意需 Free 无订阅号。"),
        "dev:apple": pack_calc(11, 100, "需要 5x 开发算力又偏爱苹果官方内购账单，直接选美区 iOS 礼品卡 Pro 5x 档位。"),
        "dev:api": pack_calc(16, 100, "Claude Code / Cursor / Windsurf 主力开发最省钱组合：$100 满血 API 中转按量扣费，彻底免官方封号。"),
        "heavy:cheap": pack_calc(12, 200, "全职多项目并发跑 Codex 与长上下文重构主力：菲区 Pro 20x 相比 $200 官方直购立省一大截，后续还可原号续费。"),
        "heavy:apple": pack_calc(24, 200, "高并发 20x 旗舰算力 + 苹果官方内购账单，适合长期重度开发且不想碰网页绑卡的用户。"),
        "heavy:api": pack_calc(16, 100, "不想被官方网页风控限流？用 Claude API $100 满血中转叠加 Pro 包月，复杂重构与高频任务分流最稳。"),
        "multi:cheap": pack_calc(26, 99.99, "超长上下文、论文科研与多模态影音首选 Gemini Ultra 5x 美区礼品卡质保订阅（如暂缺货可进频道看补货）。"),
        "multi:apple": pack_calc(27, 199.99, "重度长文档与视频生成工作流选 Gemini Ultra 20x 美区礼品卡质保订阅，免自备外币卡。"),
        "multi:api": pack_calc(16, 100, "如果只需要超强长文逻辑分析且要接入本地客户端，Claude API 满血中转 $100 额度即可随时按量调用。"),
    }

    def buy_of(pid: int, tag: str) -> str:
        p = by_id.get(pid)
        return with_utm(p["vipai_url"], f"tools_diag_{tag}") if p else with_utm(f"{VIPAI_ORIGIN}/products", f"tools_diag_{tag}")

    diag_data = {
        "card_declined": {
            "title": t("诊断结果：Stripe 拦截了国内发卡行 BIN 或风控虚拟卡", lang),
            "cause": t("OpenAI 网页端会交叉校验发卡地、账单邮编与当前出口 IP，国内双币卡和公共虚拟卡段几乎必拒。", lang),
            "steps": [
                t("立刻停止短时间反复重试（连续失败 3 次以上会触发 24 小时冷却）。", lang),
                t("不要再花冤枉钱办高手续费虚拟卡，改走菲区直充月卡（¥136 起）或美区 iOS 礼品卡内购。", lang),
                t("确认账号当前处于 Free 无订阅状态，再前往下单站自动发货激活。", lang),
            ],
            "guideUrl": url_for("/guide/card-declined/", lang),
            "buyUrl": buy_of(1, "card_declined"),
            "buyLabel": t("看免卡直充方案（¥136 起）→", lang),
        },
        "phone_verify": {
            "title": t("诊断结果：命中 VoIP 虚拟号拦截或高风险共享节点 IP", lang),
            "cause": t("Google Voice、TextNow 及公开免费接码站号码已被 OpenAI 拉黑，高风险共享 IP 也会直接抛出 verify failed。", lang),
            "steps": [
                t("切换到低共享、干净的美国/海外节点，打开全新浏览器无痕窗口登录。", lang),
                t("若刚刚频繁点击发送验证码，先静置 15–30 分钟解除冷却。", lang),
                t("使用专用一次性美国实体段接码（¥9.90），粘贴纯数字号码（勿重复加 +1）。", lang),
            ],
            "guideUrl": url_for("/guide/openai-phone-verify-failed/", lang),
            "buyUrl": buy_of(14, "phone_verify"),
            "buyLabel": t("去拿自助美国接码（¥9.90）→", lang),
        },
        "claude_ban": {
            "title": t("诊断结果：触发 Anthropic 账号风控封禁（Account Disabled）", lang),
            "cause": t("共享机场 IP 连坐、频繁跨地区切换节点、或虚拟卡 BIN 异常，导致 Anthropic 后台自动封号。", lang),
            "steps": [
                t("先检查注册邮箱里的封禁通知并按真实个人开发用途提交一次申诉（切忌刷单）。", lang),
                t("不要在同 IP、同设备上立刻重买官方网页号，极大概率几小时内再次连坐。", lang),
                t("开发与客户端使用直接切换「Claude API 满血中转 $100 额度（¥120）」，彻底告别封号。", lang),
            ],
            "guideUrl": url_for("/guide/claude-account-disabled-fix/", lang),
            "buyUrl": buy_of(16, "claude_ban"),
            "buyLabel": t("看零封号 Claude API 中转 →", lang),
        },
        "downgrade": {
            "title": t("诊断结果：代理出口 IP 风险分过高触发 ChatGPT 静默降智", lang),
            "cause": t("账号和订阅本身没坏，是多人共用低纯净度节点导致 OpenAI 后台静默切到低算力模型并屏蔽工具调用。", lang),
            "steps": [
                t("更换低共享、干净地区的代理节点（美/日/新/台优先），不要每小时频繁跳国家。", lang),
                t("打开无痕窗口重新登录 ChatGPT，排除旧 Cookie 与插件干扰。", lang),
                t("新开会话测试联网检索或执行 Python 计算；若属于重度写代码撞限，可升级 Pro 5x/20x。", lang),
            ],
            "guideUrl": url_for("/guide/chatgpt-downgrade-check-fix/", lang),
            "buyUrl": buy_of(12, "downgrade"),
            "buyLabel": t("看高配额 Pro 20x 规格 →", lang),
        },
        "gemini_region": {
            "title": t("诊断结果：网络出口与 Google 账号付款资料地区未对齐", lang),
            "cause": t("只切换节点但 Google 账号本身绑过非支持地区付款资料，依然会提示所在地区暂不支持。", lang),
            "steps": [
                t("切换至美国或官方支持地区节点，确保浏览器的定位与出口地区一致。", lang),
                t("检查 Google Payments 中心是否残留非支持地区付款资料，必要时改用干净美区账号。", lang),
                t("通过美区 iOS 礼品卡质保订阅开通 Gemini Ultra 5x / 20x，绕过外币卡拒付。", lang),
            ],
            "guideUrl": url_for("/guide/gemini-region-fix/", lang),
            "buyUrl": buy_of(26, "gemini_region"),
            "buyLabel": t("查看 Gemini Ultra 规格 →", lang),
        },
        "renew_old": {
            "title": t("诊断结果：原号续费必须核对原区服与到期窗口", lang),
            "cause": t("跨区直接叠加下单容易冲突，历史对话与自定义 GPTs 只要原号正确续费都不会丢失。", lang),
            "steps": [
                t("如果原本是菲区 Plus 或菲区 Pro 20x，优先沿用同区续费规格（Pro 20x 在到期前 3 天内可拍专链续费）。", lang),
                t("如果之前用的是虚拟卡或其他区服，先等当月会员自然到期变回 Free 状态，再拍新开规格即可无缝保留全部对话。", lang),
                t("下单后保存订单号，随时在游客查单页核对交付进度。", lang),
            ],
            "guideUrl": url_for("/guide/chatgpt-plus-renew/", lang),
            "buyUrl": buy_of(4, "renew_old"),
            "buyLabel": t("看原号续费规格 →", lang),
        },
    }
    return calc_data, diag_data


def render_tools_page(
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/tools/"
    calc_data, diag_data = build_tools_data(products, lang)
    by_id = {p["id"]: p for p in products}
    usd_rate = 7.25

    compare_specs = [
        (1, "ChatGPT Plus（菲区直充）", 20.0),
        (10, "ChatGPT Plus（美区 iOS 礼品卡）", 20.0),
        (15, "ChatGPT Pro 5x（智利订阅）", 100.0),
        (12, "ChatGPT Pro 20x（菲区主力）", 200.0),
        (18, "ChatGPT Pro 50x（智利旗舰）", 500.0),
        (26, "Gemini Ultra 5x（美区礼品卡）", 99.99),
        (16, "Claude API 满血中转 $100 额度", 100.0),
    ]
    rows_html = []
    for pid, label, off_usd in compare_specs:
        p = by_id.get(pid)
        if not p:
            continue
        off_cny = int(round(off_usd * usd_rate))
        diff = off_cny - p["price_val"]
        save_str = f"约省 ¥{int(round(diff))}" if diff >= 10 else "免外币卡损耗"
        _, st_lbl, _ = stock_badge(p["stock_code"], lang)
        rows_html.append(
            f"""<tr>
              <td><strong><a href="{url_for(f'/p/{p["clean_slug"]}/', lang)}">{esc(label, lang)}</a></strong></td>
              <td>${off_usd:g}（≈ ¥{off_cny}）</td>
              <td><strong>¥{p['price_display']}</strong></td>
              <td><span class="pill pill-in">{esc(save_str, lang)}</span></td>
              <td>{esc(st_lbl, lang)}</td>
              <td><a class="btn btn-soft btn-sm" href="{html.escape(with_utm(p['vipai_url'], f'tools_tbl_{p["clean_slug"]}'), quote=True)}" target="_blank" rel="noopener">{esc('去下单', lang)}</a></td>
            </tr>"""
        )

    tools_faqs = [
        {
            "q": "这个 AI 订阅省钱算账器的价格是实时的吗？",
            "a": f"所有渠道实付参考价均同步自 vipai.pro 公开商品目录（最近同步：{updated_date}），官方美元折算按 1 USD ≈ ¥7.25 估算，方便你直观对比差价；最终以结算页为准。",
        },
        {
            "q": "报错诊断器给出的排障步骤需要下载软件或登录账号吗？",
            "a": "不需要。本页全部工具纯浏览器本地运行，不收集任何账号、卡号或隐私数据，收藏本页即可随时查报错或分享给遇到同类问题的朋友。",
        },
    ]
    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in tools_faqs
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <span>{esc('免费工具箱', lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc('零登录 · 纯本地实时计算 · 同步于 ' + updated_date, lang)}</span></div>
            <h1>{esc('AI 订阅省钱算账器 & 报错降智交互诊断台', lang)}</h1>
            <p class="hero-desc">{esc('买会员前 10 秒算清 Plus / Pro / Gemini / Claude API 哪套最省钱；遇到银行卡被拒、接码失败、Claude 封号或 ChatGPT 降智时，点一下立刻拿到排障步骤。', lang)}</p>
            <div class="hero-cta">
              <a class="btn btn-primary" href="#cost-calc">{esc('打开省钱算账器', lang)}</a>
              <a class="btn btn-outline" href="#error-diag">{esc('打开报错诊断台', lang)}</a>
              <a class="btn btn-soft" href="#price-diff">{esc('看官方差价速查表', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="cost-calc">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('工具 1：AI 订阅与 API 成本省钱算账器', lang)}</h2>
            <p>{esc('按你的日常强度与支付偏好点选，实时比对官方美元折算价与渠道实付价。', lang)}</p>
          </div>
        </div>
        <div class="tool-grid">
          <div class="tool-panel">
            <div class="quiz-step">
              <strong>{esc('1. 你的主要使用强度？', lang)}</strong>
              <div class="quiz-options">
                <button type="button" class="quiz-btn selected" data-calc-level="daily">{esc('轻度日常 / 办公写作', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-level="dev">{esc('独立开发 / 高频写代码', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-level="heavy">{esc('极限并发 / 多项目 Agent', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-level="multi">{esc('超长文档 / 多模态视频', lang)}</button>
              </div>
            </div>
            <div class="quiz-step" style="margin-bottom:0">
              <strong>{esc('2. 你的付费与防封偏好？', lang)}</strong>
              <div class="quiz-options">
                <button type="button" class="quiz-btn selected" data-calc-pref="cheap">{esc('追求最低月成本（菲区/智利）', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-pref="apple">{esc('偏爱苹果官方内购账单（美区礼品卡）', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-pref="api">{esc('怕封号 / 优先按量 API 额度', lang)}</button>
              </div>
            </div>
          </div>
          <div class="quiz-result">
            <span class="pill pill-in">{esc('实时算账推荐', lang)}</span>
            <h3 id="calc-title">{esc('ChatGPT Plus 月卡 · 菲区', lang)}</h3>
            <div class="calc-metrics">
              <div class="calc-metric">
                <small>{esc('官方美金折算', lang)}</small>
                <strong id="calc-official">≈ ¥145 ($20)</strong>
              </div>
              <div class="calc-metric">
                <small>{esc('同步渠道实付', lang)}</small>
                <strong id="calc-actual">¥136</strong>
              </div>
              <div class="calc-metric is-save">
                <small>{esc('差价优势', lang)}</small>
                <strong id="calc-save">{esc('免办外币卡损耗', lang)}</strong>
              </div>
            </div>
            <p id="calc-reason">{esc('点击左侧场景立即重新计算最省钱组合。', lang)}</p>
            <div class="hero-cta">
              <a id="calc-buy" class="btn btn-primary" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'tools_calc'), quote=True)}" target="_blank" rel="noopener">{esc('直达下单站核验实时价 →', lang)}</a>
              <a id="calc-detail" class="btn btn-outline" href="{url_for('/p/chatgpt-plus-ph/', lang)}">{esc('看规格与适用条件', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="error-diag">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('工具 2：AI 报错与降智 3 秒交互诊断台', lang)}</h2>
            <p>{esc('点选你屏幕上出现的报错原话或症状，立刻获得对应排查清单与免折腾解法。', lang)}</p>
          </div>
        </div>
        <div class="tool-panel">
          <div class="diag-grid">
            <button type="button" class="diag-btn selected" data-diag-key="card_declined">{esc('💳 Your card was declined / 银行卡被拒', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="phone_verify">{esc("📱 We couldn't verify your phone number / 接码失败", lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="claude_ban">{esc('🚫 Your account has been disabled / Claude 封号', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="downgrade">{esc('🧠 ChatGPT 突然变笨 / 不联网不调工具（降智）', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="gemini_region">{esc('🌏 Gemini 提示所在地区暂不支持', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="renew_old">{esc('♻️ 老号到期想续费 / 怕丢历史对话和 GPTs', lang)}</button>
          </div>
          <div class="quiz-result" style="margin-top:0">
            <h3 id="diag-title">{esc('诊断结果', lang)}</h3>
            <div class="notice-box" style="margin:8px 0 12px">
              <strong>{esc('根因判定：', lang)}</strong><span id="diag-cause"></span>
            </div>
            <strong>{esc('建议排查步骤：', lang)}</strong>
            <ul class="diag-steps" id="diag-steps"></ul>
            <div class="hero-cta">
              <a id="diag-guide" class="btn btn-outline" href="{url_for('/guide/card-declined/', lang)}">{esc('阅读完整图文排障攻略', lang)}</a>
              <a id="diag-buy" class="btn btn-primary" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'tools_diag'), quote=True)}" target="_blank" rel="noopener">{esc('查看现成替代方案 →', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="price-diff">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('工具 3：官方美元原价 vs 渠道实付差价速查表', lang)}</h2>
            <p>{esc('按 1 USD ≈ ¥7.25 估算官方原价（未计入虚拟卡开卡与 3%–5% 手续费），数据同步自 ' + updated_date + '。', lang)}</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>{esc('热门规格', lang)}</th>
                <th>{esc('官方原价折算', lang)}</th>
                <th>{esc('渠道参考价', lang)}</th>
                <th>{esc('差价对比', lang)}</th>
                <th>{esc('状态', lang)}</th>
                <th>{esc('直达', lang)}</th>
              </tr>
            </thead>
            <tbody>{''.join(rows_html)}</tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('工具常见说明', lang)}</h2></div></div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    canon_page = base_url.rstrip("/") + url_for(rel_path, lang)
    app_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": t("AI 订阅省钱算账器 & 报错降智诊断台", lang),
        "url": canon_page,
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Web",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CNY"},
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": t(f["q"], lang),
                "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)},
            }
            for f in tools_faqs
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("免费工具箱", lang), "item": canon_page},
        ],
    }
    calc_json = json.dumps(calc_data, ensure_ascii=False).replace("</", "<\\/")
    diag_json = json.dumps(diag_data, ensure_ascii=False).replace("</", "<\\/")
    extra_js = f"<script>window.__ACYG_CALC__ = {calc_json};window.__ACYG_DIAG__ = {diag_json};</script>"

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="AI 订阅省钱算账器 & 报错降智诊断台｜ChatGPT·Claude·Gemini 免费工具",
        meta_desc="免费在线工具：10 秒对比 ChatGPT Plus/Pro、Gemini Ultra 与 Claude API 真实月成本，以及 Your card was declined、接码失败、Claude 封号与 ChatGPT 降智交互排查。",
        base_url=base_url,
        active_nav="tools",
        body_html=body,
        json_lds=[app_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        extra_script=extra_js,
    )


def render_404_page(base_url: str, updated_date: str) -> str:
    body = f"""
    <section class="section">
      <div class="container">
        <article class="detail-article" style="text-align:center;padding:48px 24px">
          <h1 style="margin:0 0 10px;color:var(--accent-dark)">404 · 页面不存在或已归档</h1>
          <p>你访问的旧地址或页面已下线，请回到首页查看实时在售的 AI 直充目录。</p>
          <div class="hero-cta" style="justify-content:center;margin-top:20px">
            <a class="btn btn-primary" href="/">返回 acyg.cc 首页</a>
            <a class="btn btn-outline" href="{VIPAI_ORIGIN}/products" target="_blank" rel="noopener">前往 vipai.pro 全店</a>
          </div>
        </article>
      </div>
    </section>"""
    return render_shell(
        lang="zh-CN",
        rel_path="/404.html",
        title="页面不存在（404）｜AI 极速补给站 acyg.cc",
        meta_desc="访问的页面不存在，返回 AI 极速补给站导购首页查看实时在售商品。",
        base_url=base_url,
        active_nav="",
        body_html=body,
        json_lds=[],
        updated_date=updated_date,
        robots_meta="noindex,follow",
        other_href_override="/zh-tw/",
    )


def write_page(dist_root: Path, url_path: str, content: str) -> None:
    rel = url_path.lstrip("/")
    if not rel or rel.endswith("/"):
        target = dist_root / rel / "index.html"
    else:
        target = dist_root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def build_sitemap(
    base_url: str,
    rel_paths: list[str],
    updated_date: str,
    page_images: dict[str, tuple[str, str]] | None = None,
) -> str:
    b = base_url.rstrip("/")
    page_images = page_images or {}
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]
    for rp in rel_paths:
        sc = b + url_for(rp, "zh-CN")
        tc = b + url_for(rp, "zh-TW")
        prio = "1.0" if rp == "/" else ("0.9" if rp.startswith("/p/") or rp.count("/") == 2 else "0.8")
        freq = "daily" if rp == "/" or rp.startswith("/p/") else "weekly"
        img_info = page_images.get(rp)
        for lang_code, loc in (("zh-CN", sc), ("zh-TW", tc)):
            lines.append("  <url>")
            lines.append(f"    <loc>{html.escape(loc)}</loc>")
            lines.append(f'    <xhtml:link rel="alternate" hreflang="zh-Hans" href="{html.escape(sc)}"/>')
            lines.append(f'    <xhtml:link rel="alternate" hreflang="zh-Hant" href="{html.escape(tc)}"/>')
            lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{html.escape(sc)}"/>')
            lines.append(f"    <lastmod>{updated_date}</lastmod>")
            lines.append(f"    <changefreq>{freq}</changefreq>")
            lines.append(f"    <priority>{prio}</priority>")
            if img_info:
                img_loc, img_title = img_info
                lines.append("    <image:image>")
                lines.append(f"      <image:loc>{html.escape(img_loc)}</image:loc>")
                lines.append(f"      <image:title>{html.escape(t(img_title, lang_code))}</image:title>")
                lines.append("    </image:image>")
            lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build_feed_xml(
    base_url: str,
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    updated_date: str,
) -> str:
    b = base_url.rstrip("/")
    updated_iso = f"{updated_date}T00:00:00Z"
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
        f"  <title>{html.escape('AI 极速补给站（www.acyg.cc）· 避坑指南与直充目录更新')}</title>",
        f'  <link href="{html.escape(b + "/feed.xml")}" rel="self" type="application/atom+xml"/>',
        f'  <link href="{html.escape(b + "/")}" rel="alternate" type="text/html"/>',
        f"  <id>{html.escape(b + '/feed.xml')}</id>",
        f"  <updated>{updated_iso}</updated>",
        "  <author><name>AI 极速补给站</name></author>",
    ]
    for g in guides_cfg["guides"]:
        link = f"{b}/guide/{g['slug']}/"
        lines.extend(
            [
                "  <entry>",
                f"    <title>{html.escape(g['title'])}</title>",
                f'    <link href="{html.escape(link)}" rel="alternate" type="text/html"/>',
                f"    <id>{html.escape(link)}</id>",
                f"    <updated>{updated_iso}</updated>",
                f'    <category term="{html.escape(g["tag"])}"/>',
                f"    <summary>{html.escape(g['quick_answer'])}</summary>",
                "  </entry>",
            ]
        )
    for p in products:
        if p["stock_code"] == "out_of_stock":
            continue
        link = f"{b}/p/{p['clean_slug']}/"
        _, stock_lbl, _ = stock_badge(p["stock_code"], "zh-CN")
        title = f"{p['title']}（¥{p['price_display']} · {stock_lbl}）"
        lines.extend(
            [
                "  <entry>",
                f"    <title>{html.escape(title)}</title>",
                f'    <link href="{html.escape(link)}" rel="alternate" type="text/html"/>',
                f"    <id>{html.escape(link)}</id>",
                f"    <updated>{updated_iso}</updated>",
                f'    <category term="{html.escape(group_label(p["group"], "zh-CN"))}"/>',
                f"    <summary>{html.escape(p['summary'])}</summary>",
                "  </entry>",
            ]
        )
    lines.append("</feed>")
    return "\n".join(lines) + "\n"


def build_readme_md(
    base_url: str,
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    updated_date: str,
) -> str:
    b = base_url.rstrip("/")
    in_stock_cnt = sum(1 for p in products if p["stock_code"] != "out_of_stock")
    lines = [
        "# AI 极速补给站｜ChatGPT Plus / Pro · Gemini Ultra · Claude API · Codex 导购目录",
        "",
        f"> 🌐 **在线目录与 3 秒选型器**：[{b}/]({b}/) ｜ **繁體中文版**：[{b}/zh-tw/]({b}/zh-tw/) ｜ **Telegram 补货频道**：[@vipaipro]({TG_CHANNEL_URL})",
        f"> 📅 最近目录同步：`{updated_date}`（当前 **{in_stock_cnt}/{len(products)}** 款现货可拍，实时售价与库存以 [vipai.pro]({with_utm(f'{VIPAI_ORIGIN}/products', 'github_readme')}) 结算页为准）",
        "",
        "免海外信用卡，集中对比 **ChatGPT Plus / Pro（5x·20x·50x）**、**Gemini Ultra（5x·20x）**、**Claude API 满血中转** 与 **Codex 美国接码** 的区服规则、续费条件与防封避坑方案。",
        "",
        "## 一、实时在售目录与参考价对比",
        "",
        "| 商品规格 | 官方档位 | 参考价 | 库存状态 | 适用要点 | 详情与下单 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for p in products:
        _, stock_lbl, _ = stock_badge(p["stock_code"], "zh-CN")
        detail_url = f"{b}/p/{p['clean_slug']}/"
        buy_url = with_utm(p["vipai_url"], f"gh_{p['clean_slug']}")
        chips_str = " / ".join(p["chips"])
        lines.append(
            f"| **{p['title']}** | {p['official_hint']} | **¥{p['price_display']}** | {stock_lbl} | {chips_str} | [详情]({detail_url}) · [下单]({buy_url}) |"
        )

    lines.extend(
        [
            "",
            "## 二、核心品类专区与实用工具",
            "",
            f"- [**ChatGPT Plus / Pro 专区**]({b}/chatgpt/)：菲区月卡、美区 iOS 礼品卡、智利订阅与 Pro 5x/20x/50x 对比",
            f"- [**Gemini Ultra 5x / 20x 专区**]({b}/gemini/)：美区礼品卡质保订阅与地区限制排查",
            f"- [**Claude API 满血中转专区**]({b}/claude/)：免官方封号，$100 额度适配 Claude Code / Cursor / Windsurf",
            f"- [**Codex 接码与点数专区**]({b}/codex/)：美国手机号自助短信验证与邀请活动点数",
            f"- [**12 个主流 AI Agent 官网导航**]({b}/agents/)：ChatGPT、Claude、Gemini、Cursor、Windsurf、Copilot、Cline 等正版官方入口",
            f"- [**AI 省钱算账器 & 报错诊断台**]({b}/tools/)：10 秒算清 Plus/Pro/API 真实差价，点选英文报错原话立即获取排障步骤",
            "",
            f"## 三、高频避坑与排障指南（共 {len(guides_cfg['guides'])} 篇）",
            "",
        ]
    )
    for g in guides_cfg["guides"]:
        lines.append(f"- **[{g['tag']}]** [{g['title']}]({b}/guide/{g['slug']}/) — {g['summary']}")

    lines.extend(
        [
            "",
            "## 四、快捷入口与 AI 搜索索引",
            "",
            f"- 游客订单查询：[{GUEST_ORDERS_URL}]({with_utm(GUEST_ORDERS_URL, 'github_readme')})",
            f"- 售后说明与质保边界：[{AFTER_SALES_URL}]({with_utm(AFTER_SALES_URL, 'github_readme')})",
            f"- RSS / Atom 订阅：[{b}/feed.xml]({b}/feed.xml)",
            f"- AI 搜索引擎索引：[`llms.txt`]({b}/llms.txt) ｜ [`llms-full.txt`]({b}/llms-full.txt)",
            "",
            "<details>",
            "<summary>开发者与构建部署说明（点击展开）</summary>",
            "",
            "零后端、零数据库、零第三方依赖（仅 Python 3 标准库），通过 GitHub Actions 每日定时自动同步公开商品目录并部署到 GitHub Pages：",
            "",
            "```bash",
            "# 1. 拉取公开目录并构建全站（可选 --update-readme 同步更新本页表格）",
            "python3 build_site.py --update-readme",
            "",
            "# 2. 离线构建（使用 data/snapshot.json）",
            "python3 build_site.py --offline",
            "",
            "# 3. 校验全部 HTML、JSON-LD、图片 sitemap、feed.xml 与繁体转换",
            "python3 test_build.py",
            "```",
            "",
            "</details>",
            "",
        ]
    )
    return "\n".join(lines)


def build_robots(base_url: str) -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {base_url.rstrip('/')}/sitemap.xml\n"
    )


def load_indexnow_key(cli_key: str) -> str:
    if cli_key.strip():
        return cli_key.strip()
    if INDEXNOW_KEY_PATH.exists():
        return INDEXNOW_KEY_PATH.read_text(encoding="utf-8").strip()
    return ""


def build_llms_txt(
    base_url: str,
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    updated_date: str,
) -> str:
    b = base_url.rstrip("/")
    lines = [
        "# AI 极速补给站（www.acyg.cc）",
        "",
        f"> 面向中文用户的 AI 会员直充与发卡导购目录（最近同步：{updated_date}）。覆盖 ChatGPT Plus / Pro（5x/20x/50x）、Gemini Ultra（5x/20x）、Claude API 满血中转额度与 Codex 接码验证，免海外信用卡，对照区服与适用条件后一键直达合作站 vipai.pro 自动发货。",
        "",
        "## 核心频道",
        f"- [导购首页]({b}/): 实时在售目录、3 秒智能选型器与官方美元订阅对比表",
        f"- [繁體中文首頁]({b}/zh-tw/): 面向港台海外用戶的繁體中文完整導購目錄",
        f"- [主流 AI Agent 官网导航]({b}/agents/): 收录 12 个主流编程与通用 AI Agent 正版官网与官方下载页",
        f"- [免费省钱算账与报错诊断台]({b}/tools/): 在线对比 ChatGPT/Claude/Gemini 官方价与渠道差价，交互排查拒付、接码、封号与降智问题",
        f"- [避坑指南中心]({b}/guides/): 银行卡被拒排查、原号续费、档位对比、防封与游客查单实操教程",
    ]
    for hub in guides_cfg["hubs"]:
        lines.append(f"- [{hub['nav_label']} 专区]({b}/{hub['slug']}/): {hub['meta_description']}")

    lines.append("")
    lines.append("## 实时在售与目录规格")
    for p in products:
        _, stock_lbl, _ = stock_badge(p["stock_code"], "zh-CN")
        lines.append(
            f"- [{p['title']}]({b}/p/{p['clean_slug']}/): 参考价 ¥{p['price_display']}（{p['official_hint']} · {stock_lbl}）— {p['summary']}"
        )

    lines.append("")
    lines.append("## 购前与排障指南")
    for g in guides_cfg["guides"]:
        lines.append(f"- [{g['title']}]({b}/guide/{g['slug']}/): {g['summary']}")

    lines.append("")
    lines.append("## 完整文本版")
    lines.append(f"- [llms-full.txt]({b}/llms-full.txt): 包含全部商品要点、常见问答与攻略结论的完整结构化文本")
    lines.append(f"- [feed.xml]({b}/feed.xml): Atom 订阅源（实时目录与避坑指南更新）")
    lines.append(f"- [sitemap.xml]({b}/sitemap.xml): 全站简繁双语与商品图片站点地图")
    return "\n".join(lines) + "\n"


def build_llms_full_txt(
    base_url: str,
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    updated_date: str,
) -> str:
    b = base_url.rstrip("/")
    lines = [
        f"# AI 极速补给站完整知识索引（www.acyg.cc）",
        f"更新日期：{updated_date}",
        f"合作下单与自动发货站：{VIPAI_ORIGIN}",
        f"游客订单查询：{GUEST_ORDERS_URL}",
        f"售后保障说明：{AFTER_SALES_URL}",
        "",
        "## 一、全站商品目录明细",
    ]
    for p in products:
        _, stock_lbl, _ = stock_badge(p["stock_code"], "zh-CN")
        lines.extend(
            [
                f"### {p['title']}",
                f"- 详情页：{b}/p/{p['clean_slug']}/",
                f"- 直达下单：{p['vipai_url']}",
                f"- 参考价：¥{p['price_display']}（官方档位：{p['official_hint']}）",
                f"- 库存状态：{stock_lbl} | 标签：{' / '.join(p['chips'])}",
                f"- 适用说明：{p['summary']}",
                "",
            ]
        )
    lines.append("## 二、高意向购前与排障指南摘要")
    for g in guides_cfg["guides"]:
        lines.extend(
            [
                f"### {g['title']}",
                f"- 链接：{b}/guide/{g['slug']}/",
                f"- 一句话结论：{g['quick_answer']}",
            ]
        )
        for faq in g.get("faqs", []):
            lines.append(f"- Q: {faq['q']} A: {faq['a']}")
        lines.append("")
    lines.append("## 三、主流 AI Agent 官方正版入口")
    for ag in guides_cfg.get("agents", []):
        lines.append(f"- {ag['name']}（{ag['tag']}）：官网 {ag['url']} | 官方下载 {ag.get('download_url') or ag['url']}")
    return "\n".join(lines) + "\n"


def ping_indexnow(base_url: str, key: str, rel_paths: list[str]) -> None:
    host = urllib.parse.urlparse(base_url).netloc
    urls = []
    for rp in rel_paths:
        urls.append(base_url.rstrip("/") + url_for(rp, "zh-CN"))
        urls.append(base_url.rstrip("/") + url_for(rp, "zh-TW"))
    payload = json.dumps(
        {
            "host": host,
            "key": key,
            "keyLocation": f"{base_url.rstrip('/')}/{key}.txt",
            "urlList": urls,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        print(f"[IndexNow] HTTP {resp.status} submitted {len(urls)} URLs")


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
    updated_date = str(snapshot.get("fetched_at") or "")[:10] or dt.date.today().isoformat()

    rel_paths: list[str] = ["/", "/agents/", "/tools/", "/guides/"]
    for hub in guides_cfg["hubs"]:
        rel_paths.append(f"/{hub['slug']}/")
    for p in products:
        rel_paths.append(f"/p/{p['clean_slug']}/")
    for g in guides_cfg["guides"]:
        rel_paths.append(f"/guide/{g['slug']}/")

    # Atomic stage build inside sibling temp directory
    dist_dir.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix=".acyg-build-", dir=str(dist_dir.parent)))
    try:
        shutil.copytree(ASSETS_DIR, tmp_dir / "assets")
        if IMAGE_CACHE_DIR.exists():
            shutil.copytree(IMAGE_CACHE_DIR, tmp_dir / "assets" / "products")

        for lang in ("zh-CN", "zh-TW"):
            write_page(tmp_dir, url_for("/", lang), render_home_page(products, guides_cfg, lang, base_url, updated_date))
            write_page(
                tmp_dir,
                url_for("/agents/", lang),
                render_agents_page(guides_cfg.get("agents", []), products, lang, base_url, updated_date),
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
                    render_product_page(p, products, lang, base_url, updated_date),
                )
            for g in guides_cfg["guides"]:
                write_page(
                    tmp_dir,
                    url_for(f"/guide/{g['slug']}/", lang),
                    render_guide_page(g, products, guides_cfg["guides"], lang, base_url, updated_date),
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
        (tmp_dir / "sitemap.xml").write_text(build_sitemap(base_url, rel_paths, updated_date, page_images), encoding="utf-8")
        (tmp_dir / "feed.xml").write_text(build_feed_xml(base_url, products, guides_cfg, updated_date), encoding="utf-8")
        (tmp_dir / "llms.txt").write_text(build_llms_txt(base_url, products, guides_cfg, updated_date), encoding="utf-8")
        (tmp_dir / "llms-full.txt").write_text(build_llms_full_txt(base_url, products, guides_cfg, updated_date), encoding="utf-8")
        (tmp_dir / ".nojekyll").write_text("", encoding="utf-8")
        host = urllib.parse.urlparse(base_url).hostname or ""
        if host and host not in {"localhost", "127.0.0.1"}:
            (tmp_dir / "CNAME").write_text(host + "\n", encoding="utf-8")

        effective_key = load_indexnow_key(indexnow_key)
        if effective_key:
            (tmp_dir / f"{effective_key}.txt").write_text(effective_key + "\n", encoding="utf-8")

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
        (ROOT / "README.md").write_text(build_readme_md(base_url, products, guides_cfg, updated_date), encoding="utf-8")

    if do_ping_indexnow:
        if not effective_key:
            raise RuntimeError("使用 --ping-indexnow 时必须提供 --indexnow-key、环境变量 INDEXNOW_KEY 或 data/indexnow.key")
        ping_indexnow(base_url, effective_key, rel_paths)

    return {
        "updated_date": updated_date,
        "products": len(products),
        "hubs": len(guides_cfg["hubs"]),
        "guides": len(guides_cfg["guides"]),
        "total_pages": len(rel_paths) * 2 + 1,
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
    parser.add_argument("--update-readme", action="store_true", help="Regenerate repository README.md with live catalog and guide links")
    args = parser.parse_args()

    if args.ping_only:
        snapshot = load_catalog(offline=True)
        products = normalize_products(snapshot, offline=True)
        guides_cfg = json.loads(GUIDES_PATH.read_text(encoding="utf-8"))
        rel_paths = ["/", "/agents/", "/tools/", "/guides/"]
        rel_paths.extend(f"/{h['slug']}/" for h in guides_cfg["hubs"])
        rel_paths.extend(f"/p/{p['clean_slug']}/" for p in products)
        rel_paths.extend(f"/guide/{g['slug']}/" for g in guides_cfg["guides"])
        key = load_indexnow_key(args.indexnow_key)
        if not key:
            raise RuntimeError("Missing IndexNow key")
        ping_indexnow(args.base_url, key, rel_paths)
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
