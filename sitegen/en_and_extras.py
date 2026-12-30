"""English error troubleshooting hub (/en/errors/), zero-install /bookmarklet/, and /alert/ emergency pages."""

from __future__ import annotations

import html
import urllib.parse
from typing import Any

from .catalog import with_utm
from .config import CF_BEACON_TOKEN, CLARITY_PROJECT_ID, ORG_SAME_AS, TG_CHANNEL_URL, TG_SUPPORT_URL, VIPAI_ORIGIN
from .ui import (
    UI_SVGS,
    asset_version,
    build_org_ld,
    esc,
    json_ld_script,
    render_channel_banner,
    render_shell,
    stock_badge,
    t,
    url_for,
)

EN_SEVERITY_META = {
    "high": ("pill-out", "Critical Blocker"),
    "medium": ("pill-low", "Frequent Issue"),
    "low": ("pill-in", "Quota / Limit"),
}

EN_PLATFORM_LABELS = {
    "chatgpt": "ChatGPT / OpenAI",
    "claude": "Claude / Anthropic",
    "gemini": "Gemini / Google",
    "codex": "Codex / IDE",
    "apple": "US Apple ID",
}


def render_en_shell(
    *,
    en_path: str,
    zh_rel_path: str,
    title: str,
    meta_desc: str,
    base_url: str,
    body_html: str,
    json_lds: list[Any],
    updated_date: str,
    og_type: str = "website",
) -> str:
    b = base_url.rstrip("/")
    en_url = b + en_path
    sc_url = b + url_for(zh_rel_path, "zh-CN")
    tc_url = b + url_for(zh_rel_path, "zh-TW")

    all_lds = list(json_lds)
    if not any(item.get("@type") == "Organization" for item in all_lds):
        org_ld = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "@id": f"{b}/#organization",
            "name": "AI Supply Hub (acyg.cc)",
            "alternateName": "acyg.cc",
            "url": f"{b}/",
            "logo": {"@type": "ImageObject", "url": f"{b}/assets/og-card.png", "width": 1200, "height": 630},
            "sameAs": list(ORG_SAME_AS),
        }
        all_lds.insert(0, org_ld)
    ld_html = "\n  ".join(json_ld_script(item) for item in all_lds)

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
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#eef0f5">
  <title>{html.escape(title, quote=True)}</title>
  <meta name="description" content="{html.escape(meta_desc, quote=True)}">
  <meta name="robots" content="index,follow,max-image-preview:large">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="canonical" href="{html.escape(en_url, quote=True)}">
  <link rel="alternate" hreflang="en" href="{html.escape(en_url, quote=True)}">
  <link rel="alternate" hreflang="zh-Hans" href="{html.escape(sc_url, quote=True)}">
  <link rel="alternate" hreflang="zh-Hant" href="{html.escape(tc_url, quote=True)}">
  <link rel="alternate" hreflang="x-default" href="{html.escape(sc_url, quote=True)}">
  <meta property="og:type" content="{html.escape(og_type, quote=True)}">
  <meta property="og:locale" content="en_US">
  <meta property="og:locale:alternate" content="zh_CN">
  <meta property="og:site_name" content="acyg.cc AI Troubleshooting Hub">
  <meta property="og:title" content="{html.escape(title, quote=True)}">
  <meta property="og:description" content="{html.escape(meta_desc, quote=True)}">
  <meta property="og:url" content="{html.escape(en_url, quote=True)}">
  <meta property="og:image" content="{html.escape(b + '/assets/og-card.png', quote=True)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title, quote=True)}">
  <meta name="twitter:description" content="{html.escape(meta_desc, quote=True)}">
  <meta name="twitter:image" content="{html.escape(b + '/assets/og-card.png', quote=True)}">
  <link rel="stylesheet" href="/assets/styles.css?v={asset_version()}">
  {ld_html}
  {clarity_html}
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to main content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="/en/errors/">
        <span class="brand-orb">AI</span>
        <span>
          AI Error Hub
          <span class="brand-sub">acyg.cc Troubleshooter</span>
        </span>
      </a>
      <nav class="main-nav" aria-label="Primary Navigation">
        <a href="/en/errors/" class="active">30 Error Fixes</a>
        <a href="/status/">Live Status</a>
        <a href="/tools/">Cost &amp; Redact Tools</a>
        <a href="/bookmarklet/">Bookmarklet</a>
      </nav>
      <div class="header-actions">
        <a class="lang-switch" href="{html.escape(url_for(zh_rel_path, 'zh-CN'), quote=True)}" hreflang="zh-Hans">中文版</a>
        <a class="btn btn-primary btn-sm" href="/tools/">Free Tools →</a>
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
          <p class="footer-heading">acyg.cc · AI Error Troubleshooter</p>
          <p>Independent, zero-login troubleshooting reference for ChatGPT, Claude, Gemini, Codex, and US Apple ID billing, region, and rate-limit errors. Not affiliated with OpenAI, Anthropic, Google, or Apple.</p>
        </div>
        <div class="footer-col">
          <p class="footer-heading">Quick Utilities</p>
          <ul>
            <li><a href="/en/errors/">All 30 Error Guides (EN)</a></li>
            <li><a href="/status/">OpenAI / Claude / Gemini Live Status</a></li>
            <li><a href="/tools/">Subscription Cost Calculator &amp; Redactor</a></li>
            <li><a href="/bookmarklet/">Zero-Install Bookmarklet &amp; iOS Shortcut</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <p class="footer-heading">Chinese Editions</p>
          <ul>
            <li><a href="/errors/">简体中文报错急救库</a></li>
            <li><a href="/zh-tw/errors/">繁體中文報錯急救庫</a></li>
            <li><a href="/">商品目录与比价首页</a></li>
            <li><a href="/agents/">12 AI Agent Official Links</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <p class="footer-heading">Updates &amp; Feeds</p>
          <ul>
            <li><a href="/feed.xml">Atom / RSS Feed</a></li>
            <li><a href="/llms.txt">llms.txt AI Index</a></li>
            <li><a href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">Telegram Updates @vipaipro ↗</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>Last verified: {updated_date} · Pure static troubleshooting reference</span>
        <span><a href="/errors/">中文版</a> · <a href="/zh-tw/errors/">繁體版</a> · <a href="/sitemap.xml">Sitemap</a></span>
      </div>
    </div>
  </footer>
  <script src="/assets/app.js?v={asset_version()}" defer></script>
  {cf_beacon_html}
</body>
</html>
"""


def render_en_errors_index_page(
    errors_cfg: dict[str, Any],
    errors_en_cfg: dict[str, Any],
    base_url: str,
    updated_date: str,
) -> str:
    errors_list = errors_cfg.get("errors") or []
    en_map = errors_en_cfg.get("errors") or {}
    platforms = errors_en_cfg.get("platforms") or []

    plat_counts: dict[str, int] = {"all": len(errors_list)}
    for err in errors_list:
        pk = err.get("platform", "chatgpt")
        plat_counts[pk] = plat_counts.get(pk, 0) + 1

    tabs_html = "".join(
        f'<button type="button" class="filter-tab{" active" if idx == 0 else ""}" '
        f'role="tab" aria-selected="{"true" if idx == 0 else "false"}" '
        f'data-error-filter="{html.escape(pl["key"], quote=True)}">{html.escape(pl["label"])} ({plat_counts.get(pl["key"], 0)})</button>'
        for idx, pl in enumerate(platforms)
    )

    cards_parts: list[str] = []
    for err in errors_list:
        slug = err["slug"]
        en_item = en_map.get(slug)
        if not en_item:
            continue
        sev_cls, sev_lbl = EN_SEVERITY_META.get(err.get("severity", "medium"), ("pill-low", "Frequent Issue"))
        plat_key = err.get("platform", "chatgpt")
        plat_lbl = EN_PLATFORM_LABELS.get(plat_key, "AI")
        href = f"/en/errors/{slug}/"
        search_blob = " ".join([err["error_code"], en_item["title"], en_item["summary"], en_item["category_label"], plat_lbl, slug.replace("-", " ")])
        cards_parts.append(
            f"""<article class="error-card" data-error-card data-error-platform="{html.escape(plat_key, quote=True)}" data-error-search="{html.escape(search_blob, quote=True)}">
              <div class="error-card-head">
                <span class="guide-tag">{html.escape(plat_lbl)} · {html.escape(en_item['category_label'])}</span>
                <span class="pill {sev_cls}">{html.escape(sev_lbl)}</span>
              </div>
              <div class="error-code-chip">{html.escape(err['error_code'])}</div>
              <h3><a href="{href}">{html.escape(en_item['title'])}</a></h3>
              <p>{html.escape(en_item['summary'])}</p>
              <div class="error-card-foot">
                <a class="guide-more" href="{href}">4-Step Fix Checklist →</a>
              </div>
            </article>"""
        )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Home</a> /
        <span>AI Error Hub (EN)</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{len(cards_parts)} Verified Error Checklists · Updated {updated_date}</span></div>
            <h1>AI Error Code &amp; Billing Troubleshooter (ChatGPT, Claude, Gemini &amp; Codex)</h1>
            <p class="hero-desc">Paste the exact error from your screen—Stripe card declines, Claude account bans, 429/529 API errors, ChatGPT silent downgrades, or region blocks—to jump straight to root causes and a 4-step recovery checklist.</p>
            <div class="hero-cta">
              <a class="btn btn-primary" href="#error-directory">Search 30 Error Fixes</a>
              <a class="btn btn-outline" href="/status/">Check Live Official Status →</a>
              <a class="btn btn-soft" href="/errors/">切换到中文报错库</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="error-directory">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>Filter by Platform or Search Exact Error Text</h2>
            <p id="error-count" data-tmpl="Showing {{n}} troubleshooting guides">Showing {len(cards_parts)} troubleshooting guides</p>
          </div>
        </div>

        <div class="catalog-toolbar" style="margin-bottom:20px">
          <div class="seg-control" role="tablist" aria-label="Filter errors by platform">
            <span class="seg-blob" aria-hidden="true"></span>
            {tabs_html}
          </div>
          <div class="search-box">
            <input id="error-search" type="search" placeholder="Search declined, 429, 529, disabled, 1020..." aria-label="Search error messages" autocomplete="off">
          </div>
        </div>

        <div class="error-grid" id="error-grid">{''.join(cards_parts)}</div>
        <div class="empty-state" id="error-empty" style="display:none">
          <p>No exact match found. Try shorter keywords like <code>429</code>, <code>declined</code>, <code>phone</code>, or <code>country</code>.</p>
        </div>
      </div>
    </section>
    """

    page_url = base_url.rstrip("/") + "/en/errors/"
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "AI Error Code & Billing Troubleshooter (30 Verified Fixes)",
        "url": page_url,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(cards_parts),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": en_map[e["slug"]]["title"],
                    "url": f"{base_url.rstrip('/')}/en/errors/{e['slug']}/",
                }
                for idx, e in enumerate(errors_list, 1)
                if e["slug"] in en_map
            ],
        },
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": base_url.rstrip("/") + "/"},
            {"@type": "ListItem", "position": 2, "name": "AI Error Hub (EN)", "item": page_url},
        ],
    }

    return render_en_shell(
        en_path="/en/errors/",
        zh_rel_path="/errors/",
        title="AI Error Troubleshooter (30 Fixes for ChatGPT, Claude, Gemini & Codex) | acyg.cc",
        meta_desc="Zero-login troubleshooting directory for 30 real AI errors: Your card was declined, Claude account disabled, 429/529 rate limits, ChatGPT PoW downgrade, and region blocks.",
        base_url=base_url,
        body_html=body,
        json_lds=[collection_ld, crumb_ld],
        updated_date=updated_date,
    )


def render_en_error_detail_page(
    err: dict[str, Any],
    err_en: dict[str, Any],
    all_errors: list[dict[str, Any]],
    errors_en_cfg: dict[str, Any],
    base_url: str,
    updated_date: str,
) -> str:
    slug = err["slug"]
    en_path = f"/en/errors/{slug}/"
    zh_rel = f"/errors/{slug}/"
    en_map = errors_en_cfg.get("errors") or {}
    sev_cls, sev_lbl = EN_SEVERITY_META.get(err.get("severity", "medium"), ("pill-low", "Frequent Issue"))
    plat_key = err.get("platform", "chatgpt")
    plat_lbl = EN_PLATFORM_LABELS.get(plat_key, "AI")

    causes_html = "".join(f"<li>{html.escape(c)}</li>" for c in err_en.get("causes", []))
    steps_html = "".join(f"<li>{html.escape(s)}</li>" for s in err_en.get("steps", []))
    avoid_html = "".join(f"<li>{html.escape(a)}</li>" for a in err_en.get("avoid", []))
    faqs_html = "".join(
        f"""<details class="faq-item">
          <summary>{html.escape(f['q'])}</summary>
          <div class="faq-answer">{html.escape(f['a'])}</div>
        </details>"""
        for f in err_en.get("faqs", [])
    )

    same_plat = [e for e in all_errors if e["slug"] != slug and e.get("platform") == plat_key and e["slug"] in en_map]
    other_plat = [e for e in all_errors if e["slug"] != slug and e.get("platform") != plat_key and e["slug"] in en_map]
    related = (same_plat + other_plat)[:4]
    rel_cards = "".join(
        f"""<article class="error-card">
          <div class="error-card-head"><span class="guide-tag">{html.escape(EN_PLATFORM_LABELS.get(item.get('platform', 'chatgpt'), 'AI'))}</span></div>
          <div class="error-code-chip">{html.escape(item['error_code'])}</div>
          <h3><a href="/en/errors/{item['slug']}/">{html.escape(en_map[item['slug']]['title'])}</a></h3>
          <a class="guide-more" href="/en/errors/{item['slug']}/">View 4-Step Fix →</a>
        </article>"""
        for item in related
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Home</a> /
        <a href="/en/errors/">AI Error Hub (EN)</a> /
        <span>{html.escape(err['error_code'])}</span>
      </nav>
    </div>

    <section class="section" style="padding-top:10px">
      <div class="container">
        <article class="detail-article">
          <div class="error-detail-meta">
            <span class="guide-tag">{html.escape(plat_lbl)} · {html.escape(err_en['category_label'])}</span>
            <span class="pill {sev_cls}">{html.escape(sev_lbl)}</span>
            <span class="article-meta-sep">Verified: {updated_date}</span>
          </div>
          <h1>{html.escape(err_en['title'])}</h1>

          <div class="error-code-box">
            <div>
              <span class="error-code-label">Exact Error Message / Status Code</span>
              <code>{html.escape(err['error_code'])}</code>
            </div>
            <div class="error-code-actions">
              <button type="button" class="btn btn-soft btn-sm" data-copy-text="{html.escape(err['error_code'], quote=True)}" data-copy-done="Copied!">Copy Error Text</button>
              <a class="btn btn-outline btn-sm" href="/status/">Check Live Status</a>
              <a class="btn btn-soft btn-sm" href="{zh_rel}">中文排障页</a>
            </div>
          </div>

          <div class="notice-box" style="margin:18px 0 22px">
            <strong>TL;DR Diagnosis: </strong>
            <span>{html.escape(err_en['quick_answer'])}</span>
          </div>

          <h2>1. Why This Error Happens</h2>
          <ul class="error-list">{causes_html}</ul>

          <h2>2. Step-by-Step Fix Checklist</h2>
          <ol class="error-steps-ol">{steps_html}</ol>

          <div class="avoid-box">
            <h3>3. What NOT to Do (Avoid Making It Worse)</h3>
            <ul>{avoid_html}</ul>
          </div>

          <div class="hero-cta" style="margin-top:20px;padding-top:16px;border-top:1px solid var(--line)">
            <button type="button" class="btn btn-soft btn-sm" data-copy-link data-copy-done="Link copied!">Copy Checklist Link</button>
            <a class="btn btn-outline btn-sm" href="/tools/#screenshot-redact">Blur Sensitive Info Before Posting Screenshots →</a>
            <a class="btn btn-primary btn-sm" href="/tools/">Compare Card-Free Subscription Options →</a>
            <a class="btn btn-soft btn-sm" href="/en/errors/">Back to All 30 Errors</a>
          </div>

          <h2 style="margin-top:28px">Frequently Asked Questions</h2>
          <div class="faq-list">{faqs_html}</div>
        </article>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>Related Troubleshooting Guides</h2>
            <p>Check adjacent billing, region, or rate-limit fixes on the same platform.</p>
          </div>
          <a class="btn btn-soft btn-sm" href="/en/errors/">Browse All 30 →</a>
        </div>
        <div class="error-grid">{rel_cards}</div>
      </div>
    </section>
    """

    page_url = base_url.rstrip("/") + en_path
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": err_en["title"],
        "description": err_en["summary"],
        "dateModified": updated_date,
        "mainEntityOfPage": page_url,
        "author": {"@type": "Organization", "name": "acyg.cc AI Error Hub", "url": base_url.rstrip("/") + "/"},
    }
    howto_ld = {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": err_en["title"],
        "description": err_en["quick_answer"],
        "step": [{"@type": "HowToStep", "position": idx, "text": step} for idx, step in enumerate(err_en.get("steps", []), 1)],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in err_en.get("faqs", [])
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": base_url.rstrip("/") + "/"},
            {"@type": "ListItem", "position": 2, "name": "AI Error Hub (EN)", "item": base_url.rstrip("/") + "/en/errors/"},
            {"@type": "ListItem", "position": 3, "name": err["error_code"], "item": page_url},
        ],
    }

    return render_en_shell(
        en_path=en_path,
        zh_rel_path=zh_rel,
        title=f"{err_en['title']} | acyg.cc",
        meta_desc=err_en["summary"],
        base_url=base_url,
        body_html=body,
        json_lds=[article_ld, howto_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        og_type="article",
    )


def render_bookmarklet_page(lang: str, base_url: str, updated_date: str) -> str:
    rel_path = "/bookmarklet/"
    b = base_url.rstrip("/")
    bm_js = (
        "(function(){var id='acyg-bm-panel';var ex=document.getElementById(id);if(ex){ex.remove();return;}"
        "var t=((document.body&&document.body.innerText)||'').slice(0,6000);"
        "var rules=["
        "[/your card was declined/i,'Your card was declined','your-card-was-declined'],"
        "[/does not support this type of purchase/i,'Card recurring blocked','card-does-not-support-this-type-of-purchase'],"
        "[/verify your phone number/i,'Phone verification failed','openai-unable-to-verify-phone'],"
        "[/account has been disabled/i,'Account Disabled','claude-account-disabled'],"
        "[/unusual activity/i,'Unusual Activity','chatgpt-unusual-activity-detected'],"
        "[/not available in your country|supported in your country|unavailable in your region/i,'Region Unsupported','gemini-not-available-in-country'],"
        "[/overloaded_error|529/i,'529 Overloaded','claude-529-overloaded-error'],"
        "[/something went wrong/i,'Something went wrong','chatgpt-something-went-wrong-generate']"
        "];var hit=null;for(var i=0;i<rules.length;i++){if(rules[i][0].test(t)){hit=rules[i];break;}}"
        "var u='?utm_source=bookmarklet&utm_medium=tool';"
        "var d=document.createElement('div');d.id=id;"
        "d.style.cssText='position:fixed;right:18px;top:18px;z-index:2147483647;background:#fff;color:#1d1d1f;border:1px solid rgba(15,23,42,.16);border-radius:16px;padding:14px 16px;width:296px;box-shadow:0 12px 32px rgba(15,23,42,.18);font:13px/1.5 -apple-system,BlinkMacSystemFont,PingFang SC,sans-serif';"
        "d.innerHTML='<div style=\"display:flex;justify-content:space-between;align-items:center;font-weight:700;margin-bottom:8px\"><span>AI 排障书签助手</span><button id=\"acyg-bm-x\" style=\"border:0;background:none;font-size:16px;cursor:pointer\">×</button></div>'"
        "+(hit?'<div style=\"padding:8px 10px;border-radius:10px;background:#fff1f2;color:#9f1239;margin-bottom:8px\"><b>命中报错：</b>'+hit[1]+'<br><a target=\"_blank\" rel=\"noopener\" style=\"color:#005bb5;font-weight:600\" href=\"https://www.acyg.cc/errors/'+hit[2]+'/'+u+'\">打开 4 步修复清单 ↗</a></div>':'<div style=\"color:#475569;margin-bottom:8px\">当前页未扫到常见红字报错（纯本地检测）。</div>')"
        "+'<div style=\"display:flex;flex-wrap:wrap;gap:8px\"><a target=\"_blank\" rel=\"noopener\" style=\"color:#005bb5;font-weight:600;text-decoration:none\" href=\"https://www.acyg.cc/status/'+u+'\">查官方状态 ↗</a><a target=\"_blank\" rel=\"noopener\" style=\"color:#005bb5;font-weight:600;text-decoration:none\" href=\"https://www.acyg.cc/errors/'+u+'\">30 条报错库 ↗</a><a target=\"_blank\" rel=\"noopener\" style=\"color:#005bb5;font-weight:600;text-decoration:none\" href=\"https://www.acyg.cc/tools/'+u+'\">算账与打码 ↗</a></div>';"
        "document.body.appendChild(d);document.getElementById('acyg-bm-x').onclick=function(){d.remove();};})();"
    )
    bm_href = "javascript:" + urllib.parse.quote(bm_js, safe="():;={}[]',./?-+*_!<>\"")
    ios_status_url = f"{b}{url_for('/status/', lang)}?utm_source=ios_shortcut&utm_medium=tool"
    ios_errors_url = f"{b}{url_for('/errors/', lang)}?utm_source=ios_shortcut&utm_medium=tool"

    faqs = [
        {
            "q": "书签小工具和浏览器插件有什么区别？安全吗？",
            "a": "书签小工具无需安装任何扩展、不占后台内存，也不申请任何浏览器权限；只有当你手动点书签栏那一下，才会在当前页面本地扫描一次英文报错并弹出快捷卡片，绝不上传聊天内容。",
        },
        {
            "q": "iPhone 上怎么快速使用？",
            "a": "在 iPhone 打开苹果自带「快捷指令」App，新建一条指令添加「打开 URL」，填入下方状态页或报错库地址，再点「添加到主屏幕」即可像原生小工具一样一键呼出。",
        },
    ]
    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in faqs
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <a href="{url_for('/tools/', lang)}">{esc('免费工具箱', lang)}</a> /
        <span>{esc('零安装书签工具与 iOS 快捷指令', lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc('零插件 · 零权限 · 跨 Chrome / Safari / Edge / iPhone', lang)}</span></div>
            <h1>{esc('免装插件：浏览器一键排障书签 & iOS 快捷指令指南', lang)}</h1>
            <p class="hero-desc">{esc('不想装油猴或浏览器扩展？把下面按钮直接拖进书签栏，在 ChatGPT / Claude / Gemini 遇到报错时点一下，3 秒本地识别并直达修复清单；iPhone 用户 15 秒即可配好桌面快捷指令。', lang)}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="kit-grid">
          <div class="kit-card">
            <h2>{esc('方法 1：桌面浏览器一键书签（Bookmarklet）', lang)}</h2>
            <p class="kit-sub">{esc('按住下方蓝色按钮，直接拖拽到浏览器顶部的书签栏松手即可（Safari / Chrome / Edge / Arc 通用）。', lang)}</p>
            <div class="notice-box" style="margin:14px 0;text-align:center;padding:20px">
              <a class="btn btn-primary" href="{html.escape(bm_href, quote=True)}">{esc('⚡ AI 排障与状态自检（拖我到书签栏）', lang)}</a>
              <p style="margin:10px 0 0;font-size:12.5px;color:var(--ink-muted)">{esc('提示：别直接左键点它，按住拖到书签栏后，在 ChatGPT / Claude / Gemini 页面点击生效。', lang)}</p>
            </div>
            <ol class="rules-list">
              <li>{esc('按 Ctrl/Cmd + Shift + B 显示浏览器书签栏。', lang)}</li>
              <li>{esc('鼠标按住上方蓝色按钮拖进书签栏（或复制下方代码手动新建书签）。', lang)}</li>
              <li>{esc('以后在 ChatGPT / Claude / Gemini 看到红字报错时，点一下书签立刻弹出对应排障卡片。', lang)}</li>
            </ol>
            <div class="kit-row" style="margin-top:12px">
              <div class="kit-label">{esc('手动代码', lang)}</div>
              <div class="kit-content">
                <div class="kit-value kit-code notranslate" translate="no">{html.escape(bm_href[:120])}…</div>
                <button type="button" class="btn btn-soft btn-sm copy-inline-btn" data-copy-text="{html.escape(bm_href, quote=True)}" data-copy-done="{esc('已复制书签代码', lang)}">{esc('复制完整代码', lang)}</button>
              </div>
            </div>
          </div>

          <div class="kit-card">
            <h2>{esc('方法 2：iPhone / iPad 苹果快捷指令（15 秒配好）', lang)}</h2>
            <p class="kit-sub">{esc('适合用美区 Apple ID 下载 ChatGPT / Claude App、随时在手机查官方状态与报错的用户。', lang)}</p>
            <ol class="rules-list">
              <li>{esc('打开 iPhone 自带「快捷指令（Shortcuts）」App，点右上角「+」新建。', lang)}</li>
              <li>{esc('添加操作 → 搜索「打开 URL（Open URLs）」，粘贴下方任意快捷地址。', lang)}</li>
              <li>{esc('命名为「AI 排障速查」→ 点底部分享 →「添加到主屏幕」，即可一键秒开。', lang)}</li>
            </ol>
            <div class="kit-row" style="margin-top:12px">
              <div class="kit-label">{esc('查官方状态', lang)}</div>
              <div class="kit-content">
                <div class="kit-value kit-code notranslate" translate="no">{html.escape(ios_status_url)}</div>
                <button type="button" class="btn btn-soft btn-sm copy-inline-btn" data-copy-text="{html.escape(ios_status_url, quote=True)}" data-copy-done="{esc('已复制地址', lang)}">{esc('复制', lang)}</button>
              </div>
            </div>
            <div class="kit-row">
              <div class="kit-label">{esc('30 条报错库', lang)}</div>
              <div class="kit-content">
                <div class="kit-value kit-code notranslate" translate="no">{html.escape(ios_errors_url)}</div>
                <button type="button" class="btn btn-soft btn-sm copy-inline-btn" data-copy-text="{html.escape(ios_errors_url, quote=True)}" data-copy-done="{esc('已复制地址', lang)}">{esc('复制', lang)}</button>
              </div>
            </div>
            <div class="hero-cta" style="margin-top:16px">
              <a class="btn btn-outline btn-sm" href="{url_for('/status/', lang)}">{esc('立即测试官方状态页', lang)}</a>
              <a class="btn btn-soft btn-sm" href="{url_for('/errors/apple-id-locked-or-store-unavailable/', lang)}">{esc('看美区 Apple ID 安全红线', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('常见问题', lang)}</h2></div></div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    page_url = b + url_for(rel_path, lang)
    web_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": t("浏览器一键排障书签与 iOS 快捷指令指南", lang),
        "url": page_url,
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": t(f["q"], lang), "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)}}
            for f in faqs
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": b + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("免费工具箱", lang), "item": b + url_for("/tools/", lang)},
            {"@type": "ListItem", "position": 3, "name": t("书签工具与快捷指令", lang), "item": page_url},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="免装插件：AI 报错一键书签工具 & iOS 快捷指令｜acyg.cc",
        meta_desc="零安装、零权限：拖到浏览器书签栏或添加到 iPhone 快捷指令，一键检测 ChatGPT/Claude/Gemini 英文报错并直达实时官方状态页。",
        base_url=base_url,
        active_nav="tools",
        body_html=body,
        json_lds=[web_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
    )


def render_alert_page(
    alert: dict[str, Any],
    errors_cfg: dict[str, Any],
    products: list[dict[str, Any]],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = f"/alert/{alert['slug']}/"
    b = base_url.rstrip("/")
    by_id = {p["id"]: p for p in products}
    err_by_slug = {e["slug"]: e for e in errors_cfg.get("errors", [])}

    timeline_html = "".join(
        f"<li><strong>{esc(step['label'], lang)}：</strong>{esc(step['detail'], lang)}</li>"
        for step in alert.get("timeline", [])
    )

    route_rows = []
    for r in alert.get("routes", []):
        p = by_id.get(r.get("sku_id"))
        price_str = f"¥{p['price_display']}" if p else "见详情"
        detail_url = url_for(f"/p/{p['clean_slug']}/", lang) if p else url_for("/", lang)
        buy_url = with_utm(p["vipai_url"], f"alert_{alert['slug']}") if p else with_utm(f"{VIPAI_ORIGIN}/products", f"alert_{alert['slug']}")
        route_rows.append(
            f"""<tr>
              <td><strong>{esc(r['name'], lang)}</strong></td>
              <td><a href="{detail_url}">{esc(r['option'], lang)}</a></td>
              <td><strong>{esc(price_str, lang)}</strong></td>
              <td>{esc(r['note'], lang)}</td>
              <td><a class="btn btn-soft btn-sm" href="{html.escape(buy_url, quote=True)}" target="_blank" rel="noopener">{esc('核验 →', lang)}</a></td>
            </tr>"""
        )

    rel_err_cards = "".join(
        f"""<article class="error-card">
          <div class="error-code-chip notranslate" translate="no">{html.escape(err_by_slug[s]['error_code'])}</div>
          <h3><a href="{url_for(f'/errors/{s}/', lang)}">{esc(err_by_slug[s]['title'], lang)}</a></h3>
          <a class="guide-more" href="{url_for(f'/errors/{s}/', lang)}">{esc('看 4 步排障 →', lang)}</a>
        </article>"""
        for s in alert.get("related_errors", [])
        if s in err_by_slug
    )

    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in alert.get("faqs", [])
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <a href="{url_for('/errors/', lang)}">{esc('英文报错急救库', lang)}</a> /
        <span>{esc('应急替代专题', lang)}</span>
      </nav>
    </div>

    <section class="section" style="padding-top:10px">
      <div class="container">
        <article class="detail-article">
          <div class="error-detail-meta">
            <span class="pill pill-out">{esc(alert.get('status_label', '应急专题'), lang)}</span>
            <span class="article-meta-sep">{esc('核验日期：' + (alert.get('updated') or updated_date), lang)}</span>
          </div>
          <h1>{esc(alert['title'], lang)}</h1>

          <div class="notice-box" style="margin:16px 0 22px">
            <strong>{esc('应急结论：', lang)}</strong>
            <span>{esc(alert['quick_answer'], lang)}</span>
          </div>

          <h2>{esc('一、3 步止损与切换节奏', lang)}</h2>
          <ol class="error-steps-ol">{timeline_html}</ol>

          <h2>{esc('二、免绑卡稳定替代路线速查表', lang)}</h2>
          <div class="table-wrap" style="margin:14px 0 24px">
            <table class="cmp-table">
              <thead>
                <tr>
                  <th>{esc('你的需求场景', lang)}</th>
                  <th>{esc('稳定平替方案', lang)}</th>
                  <th>{esc('同步参考价', lang)}</th>
                  <th>{esc('注意事项', lang)}</th>
                  <th>{esc('直达', lang)}</th>
                </tr>
              </thead>
              <tbody>{''.join(route_rows)}</tbody>
            </table>
          </div>

          <h2>{esc('三、常见问题', lang)}</h2>
          <div class="faq-list">{faq_html}</div>
        </article>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div><h2>{esc('关联报错急救页', lang)}</h2></div>
          <a class="btn btn-soft btn-sm" href="{url_for('/errors/', lang)}">{esc('全部 30 条报错 →', lang)}</a>
        </div>
        <div class="error-grid">{rel_err_cards}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    page_url = b + url_for(rel_path, lang)
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": t(alert["title"], lang),
        "description": t(alert["summary"], lang),
        "dateModified": alert.get("updated") or updated_date,
        "mainEntityOfPage": page_url,
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": t(f["q"], lang), "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)}}
            for f in alert.get("faqs", [])
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": b + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("英文报错急救库", lang), "item": b + url_for("/errors/", lang)},
            {"@type": "ListItem", "position": 3, "name": t(alert["title"], lang), "item": page_url},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title=f"{alert['title']}｜acyg.cc",
        meta_desc=alert["summary"],
        base_url=base_url,
        active_nav="errors",
        body_html=body,
        json_lds=[article_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        og_type="article",
    )
