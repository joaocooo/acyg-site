"""Shared i18n helpers, CSS minifier, page shell, and reusable UI components."""

from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
from pathlib import Path
from typing import Any

from sc2tc import to_tc

from .catalog import product_image_src, with_utm
from .config import (
    AFTER_SALES_URL,
    ASSETS_DIR,
    CF_BEACON_TOKEN,
    CLARITY_PROJECT_ID,
    FEATURED_BADGES,
    GUEST_ORDERS_URL,
    ICONS_DIR,
    NOTICE_URL,
    ORG_SAME_AS,
    PRIVACY_URL,
    TERMS_URL,
    TG_CHANNEL_URL,
    TG_SUPPORT_URL,
    VIPAI_ORIGIN,
)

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


def build_org_ld(base_url: str, lang: str) -> dict[str, Any]:
    b = base_url.rstrip("/")
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": f"{b}/#organization",
        "name": t("AI 极速补给站", lang),
        "alternateName": "acyg.cc",
        "url": f"{b}/",
        "logo": {
            "@type": "ImageObject",
            "url": f"{b}/assets/og-card.png",
            "width": 1200,
            "height": 630,
        },
        "sameAs": list(ORG_SAME_AS),
        "contactPoint": [
            {
                "@type": "ContactPoint",
                "contactType": "customer support",
                "url": TG_SUPPORT_URL,
                "availableLanguage": ["zh-Hans", "zh-Hant"],
            }
        ],
    }

UI_SVGS = {
    "search": '<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="5.75"/><path d="M13.5 13.5L17 17"/></svg>',
    "chat": '<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h7A2.5 2.5 0 0 1 16 5.5v6A2.5 2.5 0 0 1 13.5 14H8l-4 3v-3.5A2.5 2.5 0 0 1 4 11.5v-6Z"/></svg>',
    "bell": '<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3a4.5 4.5 0 0 0-4.5 4.5v2.7L4 12.5h12l-1.5-2.3V7.5A4.5 4.5 0 0 0 10 3Z"/><path d="M8.2 15.2a2 2 0 0 0 3.6 0"/></svg>',
    "shield": '<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2.5 16 5v4.6c0 3.7-2.6 6.6-6 7.9-3.4-1.3-6-4.2-6-7.9V5l6-2.5Z"/><path d="m7.4 10 1.8 1.8 3.4-3.6"/></svg>',
    "bolt": '<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 2.5 4.8 11h4.7L9 17.5 15.2 9h-4.7L11 2.5Z"/></svg>',
    "menu": '<svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M3.5 5.5h13M3.5 10h13M3.5 14.5h13"/></svg>',
    "close": '<svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M5 5l10 10M15 5 5 15"/></svg>',
    "alert": '<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.2 14 13H2L8 2.2Z"/><path d="M8 6.4v2.8M8 11.2h.01"/></svg>',
}


def product_brand_visual(p: dict[str, Any]) -> tuple[str, str, str]:
    """Return (icon_name, tone_class, icon_color) for compact Liquid Glass product cards."""
    grp = p.get("group", "other")
    title_l = str(p.get("title") or "").lower()
    if grp == "chatgpt":
        if "20x" in title_l or "50x" in title_l:
            return "openai", "tone-pro", "#ffffff"
        return "openai", "tone-openai", "#1d1d1f"
    if grp == "gemini":
        return "gemini", "tone-gemini", "#1d4ed8"
    if grp == "claude":
        return "claude", "tone-claude", "#c25734"
    if grp == "codex":
        return "codex", "tone-codex", "#4338ca"
    return "openai", "tone-openai", "#1d1d1f"


def render_product_card(p: dict[str, Any], lang: str, eager: bool = False) -> str:
    pill_cls, pill_text, _ = stock_badge(p["stock_code"], lang)
    detail_href = url_for(f"/p/{p['clean_slug']}/", lang)
    title_str = esc(p["title"], lang)
    summary_str = esc(p["summary"], lang)
    cat_str = esc(group_label(p["group"], lang), lang)
    official_str = esc(p["official_hint"], lang)
    search_blob = esc(f"{p['title']} {p['summary']} {p['cat_name']} {' '.join(p['chips'])}", lang)

    # Show at most 2 high-signal chips: prioritize prerequisite warnings first
    warn_chips = [c for c in p["chips"] if "需 Free" in c or "仅限" in c]
    other_chips = [c for c in p["chips"] if c not in warn_chips and c != "自动发货"]
    if not other_chips and "自动发货" in p["chips"]:
        other_chips = ["自动发货"]
    display_chips = (warn_chips[:1] + other_chips[:1])[:2]

    chip_parts = []
    for c in display_chips:
        if "需 Free" in c or "仅限" in c:
            chip_parts.append(f'<span class="meta-chip chip-warn">{UI_SVGS["alert"]}<span>{esc(c, lang)}</span></span>')
        elif "自动发货" in c or "支持续费" in c:
            chip_parts.append(f'<span class="meta-chip chip-ok">{esc(c, lang)}</span>')
        else:
            chip_parts.append(f'<span class="meta-chip">{esc(c, lang)}</span>')
    chips_html = "".join(chip_parts)

    featured_label = FEATURED_BADGES.get(p["id"], "") if p["stock_code"] != "out_of_stock" else ""
    card_cls = "product-card card-featured" if featured_label else "product-card"
    if p["stock_code"] == "out_of_stock":
        card_cls += " card-oos"

    icon_name, tone_cls, icon_color = product_brand_visual(p)
    icon_svg = load_icon_svg(icon_name) or esc(p["group"][:2].upper(), lang)

    featured_pill = (
        f'<span class="pill pill-hot">★ {esc(featured_label, lang)}</span>'
        if featured_label
        else ""
    )

    buy_label = esc("查补货 ↗" if p["stock_code"] == "out_of_stock" else "去下单 ↗", lang)
    detail_label = esc("详情", lang)
    btn_cls = "btn btn-outline btn-sm" if p["stock_code"] == "out_of_stock" else "btn btn-primary btn-sm"

    return f"""
    <article class="{card_cls}" data-product-card data-cat="{p['group']}" data-stock="{p['stock_code']}" data-search="{search_blob}">
      <div class="product-card-top">
        <a class="product-brand-icon {tone_cls}" href="{detail_href}" style="color:{icon_color}" aria-hidden="true" tabindex="-1">{icon_svg}</a>
        <div class="product-head-meta">
          <div class="badge-row">
            {featured_pill}
            <span class="pill {pill_cls}">{esc(pill_text, lang)}</span>
          </div>
          <span class="product-tier-line">{cat_str} · {official_str}</span>
        </div>
      </div>
      <div class="product-body">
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

def minify_css(css_text: str) -> str:
    """Safe zero-dependency CSS minifier preserving calc() and string literals."""
    out = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    out = re.sub(r"\s+", " ", out)
    out = re.sub(r"\s*([{}:;,>~])\s*", r"\1", out)
    out = out.replace(";}", "}")
    # Restore spacing around + and - inside calc() if any
    out = re.sub(r"calc\(([^)]+)\)", lambda m: "calc(" + re.sub(r"(?<=\S)([+-])(?=\S)", r" \1 ", m.group(1)) + ")", out)
    return out.strip() + "\n"


def minify_js(js_text: str) -> str:
    """Conservative zero-dependency JS trimmer: strips full-line // comments and blank lines only."""
    lines = []
    for raw in js_text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("//"):
            continue
        lines.append(stripped)
    return "\n".join(lines) + "\n"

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
    en_href: str = "",
) -> str:
    html_lang = "zh-Hant" if lang == "zh-TW" else "zh-Hans"
    sc_url = base_url.rstrip("/") + url_for(rel_path, "zh-CN")
    tc_url = base_url.rstrip("/") + url_for(rel_path, "zh-TW")
    canon_url = tc_url if lang == "zh-TW" else sc_url
    other_lang = "zh-CN" if lang == "zh-TW" else "zh-TW"
    other_href = other_href_override or url_for(rel_path, other_lang)
    other_label = "简体中文" if lang == "zh-TW" else "繁體中文"

    nav_items = [
        ("home", url_for("/", lang), t("商品目录", lang)),
        ("agents", url_for("/agents/", lang), t("Agent 官网", lang)),
        ("tools", url_for("/tools/", lang), t("免费工具", lang)),
        ("errors", url_for("/errors/", lang), t("报错库", lang)),
        ("guides", url_for("/guides/", lang), t("避坑指南", lang)),
    ]
    hub_nav_keys = {"chatgpt", "gemini", "claude", "codex"}
    effective_nav = "home" if active_nav in hub_nav_keys else ("errors" if active_nav == "status" else active_nav)
    nav_parts = []
    for key, href, label in nav_items:
        cls_attr = ' class="active"' if key == effective_nav else ""
        nav_parts.append(f'<a href="{href}"{cls_attr}>{html.escape(label)}</a>')
    nav_html = "".join(nav_parts)

    drawer_hubs = [
        ("chatgpt", url_for("/chatgpt/", lang), t("ChatGPT 专区", lang)),
        ("gemini", url_for("/gemini/", lang), t("Gemini Ultra", lang)),
        ("claude", url_for("/claude/", lang), t("Claude API", lang)),
        ("codex", url_for("/codex/", lang), t("Codex 接码", lang)),
    ]
    drawer_hubs_html = "".join(
        f'<a class="drawer-hub-chip{" active" if k == active_nav else ""}" href="{href}">{html.escape(lbl)}</a>'
        for k, href, lbl in drawer_hubs
    )

    all_lds = list(json_lds)
    if "noindex" not in robots_meta and not any(item.get("@type") == "Organization" for item in all_lds):
        all_lds.insert(0, build_org_ld(base_url, lang))
    ld_html = "\n  ".join(json_ld_script(item) for item in all_lds)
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

    og_locale = "zh_TW" if lang == "zh-TW" else "zh_CN"
    og_locale_alt = "zh_CN" if lang == "zh-TW" else "zh_TW"
    en_alt_link = (
        f'\n  <link rel="alternate" hreflang="en" href="{html.escape(en_href, quote=True)}">'
        if en_href
        else ""
    )

    return f"""<!doctype html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#eef0f5">
  <meta name="google" content="notranslate">
  <title>{esc(title, lang)}</title>
  <meta name="description" content="{esc(meta_desc, lang)}">
  <meta name="robots" content="{robots_meta}">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="alternate" type="application/atom+xml" title="{esc('AI 极速补给站 · 避坑指南与目录更新', lang)}" href="/feed.xml">
  <link rel="canonical" href="{html.escape(canon_url, quote=True)}">
  <link rel="alternate" hreflang="zh-Hans" href="{html.escape(sc_url, quote=True)}">
  <link rel="alternate" hreflang="zh-Hant" href="{html.escape(tc_url, quote=True)}">{en_alt_link}
  <link rel="alternate" hreflang="x-default" href="{html.escape(sc_url, quote=True)}">
  <meta property="og:type" content="{html.escape(og_type, quote=True)}">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:locale:alternate" content="{og_locale_alt}">
  <meta property="og:site_name" content="{esc('AI 极速补给站 · acyg.cc 导购目录', lang)}">
  <meta property="og:title" content="{esc(title, lang)}">
  <meta property="og:description" content="{esc(meta_desc, lang)}">
  <meta property="og:url" content="{html.escape(canon_url, quote=True)}">
  <meta property="og:image" content="{html.escape(resolved_og, quote=True)}">
  <meta property="og:image:width" content="{og_image_w}">
  <meta property="og:image:height" content="{og_image_h}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title, lang)}">
  <meta name="twitter:description" content="{esc(meta_desc, lang)}">
  <meta name="twitter:image" content="{html.escape(resolved_og, quote=True)}">
  <link rel="stylesheet" href="/assets/styles.css?v={asset_version()}">
  {ld_html}
  {clarity_html}
</head>
<body{' class="' + body_class + '"' if body_class else ''}>
  <a class="skip-link" href="#main-content">{esc('跳至主要内容', lang)}</a>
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
        <a class="btn btn-primary btn-sm" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'header_nav'), quote=True)}" target="_blank" rel="noopener">{esc('去下单 ↗', lang)}</a>
        <button type="button" class="mobile-menu-btn" id="mobile-menu-btn" aria-label="{esc('展开导航菜单', lang)}" aria-expanded="false" aria-controls="mobile-nav-drawer">
          <span class="ico-open">{UI_SVGS['menu']}</span>
          <span class="ico-close" aria-hidden="true">{UI_SVGS['close']}</span>
        </button>
      </div>
    </div>
    <div class="mobile-nav-drawer" id="mobile-nav-drawer" hidden>
      <div class="drawer-section">
        <div class="drawer-links">{nav_html}</div>
      </div>
      <div class="drawer-section">
        <div class="drawer-label">{esc('按品牌直达专区', lang)}</div>
        <div class="drawer-hubs">{drawer_hubs_html}</div>
      </div>
      <div class="drawer-foot">
        <a class="btn btn-outline btn-sm" href="{other_href}" hreflang="{'zh-Hans' if other_lang == 'zh-CN' else 'zh-Hant'}">{other_label}</a>
        <a class="btn btn-tg btn-sm" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('Telegram 补货频道 ↗', lang)}</a>
      </div>
    </div>
  </header>

  <main id="main-content">
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col">
          <p class="footer-heading">{esc('AI 极速补给站 · 导购说明', lang)}</p>
          <p>{esc('acyg.cc 为 AI 极速补给站（vipai.pro）的独立静态商品目录与选购指南站，方便用户对比规格、避开区服坑并一键前往下单。本站不直接收款，也不代表 OpenAI、Google 或 Anthropic 官方。', lang)}</p>
        </div>
        <div class="footer-col">
          <p class="footer-heading">{esc('直充专区', lang)}</p>
          <ul>
            <li><a href="{url_for('/chatgpt/', lang)}">{esc('ChatGPT Plus / Pro 订阅', lang)}</a></li>
            <li><a href="{url_for('/gemini/', lang)}">{esc('Gemini Ultra 5x / 20x', lang)}</a></li>
            <li><a href="{url_for('/claude/', lang)}">{esc('Claude API 满血中转', lang)}</a></li>
            <li><a href="{url_for('/codex/', lang)}">{esc('Codex 接码与点数', lang)}</a></li>
            <li><a href="{url_for('/agents/', lang)}">{esc('主流 Agent 官网导航', lang)}</a></li>
            <li><a href="{url_for('/tools/', lang)}">{esc('AI 省钱算账与报错诊断', lang)}</a></li>
            <li><a href="{url_for('/status/', lang)}">{esc('AI 官方服务实时状态', lang)}</a></li>
            <li><a href="{url_for('/bookmarklet/', lang)}">{esc('书签小工具 & iOS 快捷指令', lang)}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <p class="footer-heading">{esc('高频避坑指南', lang)}</p>
          <ul>
            <li><a href="{url_for('/errors/', lang)}">{esc('30 条英文报错急救库', lang)}</a></li>
            <li><a href="/en/errors/">English Error Hub (30 Fixes)</a></li>
            <li><a href="{url_for('/alert/virtual-card-outage-2026/', lang)}">{esc('虚拟卡停服应急替代速查', lang)}</a></li>
            <li><a href="{url_for('/guides/', lang)}">{esc('全部购前与排障指南', lang)}</a></li>
            <li><a href="{url_for('/guide/card-declined/', lang)}">{esc('ChatGPT 银行卡被拒解决', lang)}</a></li>
            <li><a href="{url_for('/guide/chatgpt-plus-renew/', lang)}">{esc('Plus / Pro 原号续费方法', lang)}</a></li>
            <li><a href="{url_for('/guide/guest-order-check/', lang)}">{esc('游客查单与验收步骤', lang)}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <p class="footer-heading">{esc('下单、售后与频道', lang)}</p>
          <ul>
            <li><a href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'footer_nav'), quote=True)}" target="_blank" rel="noopener">{esc('vipai.pro 全部在售商品 ↗', lang)}</a></li>
            <li><a href="{html.escape(with_utm(GUEST_ORDERS_URL, 'footer_nav'), quote=True)}" target="_blank" rel="noopener">{esc('游客订单查询入口 ↗', lang)}</a></li>
            <li><a href="{html.escape(with_utm(AFTER_SALES_URL, 'footer_nav'), quote=True)}" target="_blank" rel="noopener">{esc('售后说明与保障 ↗', lang)}</a></li>
            <li><a href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('Telegram 每日上新频道 @vipaipro ↗', lang)}</a></li>
            <li><a href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">{esc('Telegram 在线客服 ↗', lang)}</a></li>
            <li><a href="{url_for('/links/', lang)}">{esc('友链与收录合作', lang)}</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>{esc(f'商品目录同步日期：{updated_date} · 实时售价与库存以 vipai.pro 结算页为准', lang)}</span>
        <span>
          <a href="{url_for('/links/', lang)}">{esc('友链合作', lang)}</a> ·
          <a href="/feed.xml">RSS</a> ·
          <a href="/llms.txt">llms.txt</a> ·
          <a href="{html.escape(with_utm(TERMS_URL, 'footer_legal'), quote=True)}" target="_blank" rel="noopener">{esc('服务条款', lang)}</a> ·
          <a href="{html.escape(with_utm(PRIVACY_URL, 'footer_legal'), quote=True)}" target="_blank" rel="noopener">{esc('隐私政策', lang)}</a> ·
          <a href="{html.escape(with_utm(NOTICE_URL, 'footer_legal'), quote=True)}" target="_blank" rel="noopener">{esc('购前公告', lang)}</a>
        </span>
      </div>
    </div>
  </footer>
  {extra_bottom_html}
  <div class="float-dock" id="float-dock">
    <div class="float-menu" role="menu" aria-label="{esc('快捷查单与客服', lang)}">
      <a href="{html.escape(with_utm(GUEST_ORDERS_URL, 'float_dock'), quote=True)}" target="_blank" rel="noopener">
        <span class="float-ico">{UI_SVGS['search']}</span>
        <span>{esc('游客订单查询 ↗', lang)}<small>{esc('输入订单号/邮箱秒查卡密进度', lang)}</small></span>
      </a>
      <a href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">
        <span class="float-ico">{UI_SVGS['chat']}</span>
        <span>{esc('Telegram 在线客服 ↗', lang)}<small>{esc('续费核对与售后问题直连处理', lang)}</small></span>
      </a>
      <a href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">
        <span class="float-ico">{UI_SVGS['bell']}</span>
        <span>{esc('@vipaipro 补货频道 ↗', lang)}<small>{esc('每日同步现货、缺货补货与上新', lang)}</small></span>
      </a>
      <a href="{html.escape(with_utm(AFTER_SALES_URL, 'float_dock'), quote=True)}" target="_blank" rel="noopener">
        <span class="float-ico">{UI_SVGS['shield']}</span>
        <span>{esc('售后保障说明 ↗', lang)}<small>{esc('查看质保范围与异常验收指引', lang)}</small></span>
      </a>
    </div>
    <button type="button" class="float-trigger" id="float-trigger" aria-expanded="false" aria-haspopup="menu">
      <span class="float-trigger-ico">{UI_SVGS['chat']}</span>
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
            <p>{esc('选中规格可直接前往 vipai.pro 自动发货下单；暂时观望或等热销档位补货，欢迎加入 Telegram 频道 @vipaipro，每日同步现货、补货与避坑提醒。', lang)}</p>
          </div>
          <div class="channel-actions">
            <a class="btn btn-white btn-lg" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'channel_banner'), quote=True)}" target="_blank" rel="noopener">{esc('立即去 vipai.pro 下单 ↗', lang)}</a>
            <a class="btn btn-ghost-white btn-lg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('加入 @vipaipro 频道 ↗', lang)}</a>
            <a class="btn btn-ghost-white btn-lg" href="{html.escape(with_utm(GUEST_ORDERS_URL, 'channel_banner'), quote=True)}" target="_blank" rel="noopener">{esc('游客查单入口 ↗', lang)}</a>
          </div>
        </div>
      </div>
    </section>"""

def render_agent_cards(agents: list[dict[str, Any]], lang: str, show_companion: bool = True) -> str:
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
        dl_label = ag.get("download_label") or "官网下载"
        cat = ag.get("category") or "ide"
        platforms = ag.get("platforms") or []
        comp = ag.get("companion") or {}
        search_terms = " ".join(
            [
                ag["name"],
                ag["tag"],
                ag["desc"],
                host,
                " ".join(platforms),
                comp.get("label", ""),
                comp.get("badge", ""),
            ]
        )
        icon_name, icon_color = icon_by_abbr.get(ag["abbr"], ("openai", ag["color"]))
        svg = load_icon_svg(icon_name) or html.escape(ag["abbr"])
        plat_html = (
            '<div class="agent-platforms">'
            + "".join(f'<span class="agent-platform-chip notranslate" translate="no">{html.escape(pl)}</span>' for pl in platforms[:4])
            + "</div>"
            if platforms
            else ""
        )
        comp_html = ""
        if show_companion and comp.get("href") and comp.get("label"):
            comp_href = url_for(comp["href"], lang)
            comp_badge = f'<span class="agent-companion-badge">{esc(comp["badge"], lang)}</span>' if comp.get("badge") else ""
            comp_html = (
                f'<a class="agent-companion" href="{comp_href}">'
                f'<span class="agent-companion-text"><strong>{esc("配套：", lang)}</strong>{esc(comp["label"], lang)}</span>'
                f"{comp_badge}"
                f"</a>"
            )
        parts.append(
            f"""<article class="agent-card" data-agent-card data-agent-cat="{html.escape(cat, quote=True)}" data-agent-search="{esc(search_terms, lang)}">
              <div class="agent-head">
                <span class="agent-icon" style="color:{icon_color}">{svg}</span>
                <div style="min-width:0">
                  <h3 class="agent-title notranslate" translate="no">{esc(ag['name'], lang)}</h3>
                  <span class="agent-tag">{esc(ag['tag'], lang)}</span>
                </div>
              </div>
              <p class="agent-desc">{esc(ag['desc'], lang)}</p>
              {plat_html}
              <div class="agent-actions">
                <span class="agent-domain notranslate" translate="no">{html.escape(host)}</span>
                <div style="display:flex;gap:6px;flex-shrink:0">
                  <a class="btn btn-soft btn-sm" href="{html.escape(ag['url'], quote=True)}" target="_blank" rel="noopener noreferrer">{esc('官网', lang)}</a>
                  <a class="btn btn-primary btn-sm" href="{html.escape(dl_url, quote=True)}" target="_blank" rel="noopener noreferrer">{esc(dl_label, lang)}</a>
                </div>
              </div>
              {comp_html}
            </article>"""
        )
    return "".join(parts)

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
