"""Growth SEO page renderers: /errors/ programmatic matrix, /status/ live monitor, and /embed/ widget."""

from __future__ import annotations

import html
import json
from typing import Any

from .catalog import sku_price_str, with_utm
from .config import VIPAI_ORIGIN
from .pages import build_tools_data
from .ui import (
    UI_SVGS,
    esc,
    render_channel_banner,
    render_shell,
    stock_badge,
    t,
    url_for,
)

SEVERITY_META = {
    "high": ("pill-out", "高危阻断"),
    "medium": ("pill-low", "高频排障"),
    "low": ("pill-in", "限流优化"),
}

PLATFORM_LABELS = {
    "chatgpt": "ChatGPT / OpenAI",
    "claude": "Claude / Anthropic",
    "gemini": "Gemini / Google",
    "codex": "Codex / IDE",
    "apple": "美区 Apple ID",
}


def render_errors_index_page(
    errors_cfg: dict[str, Any],
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/errors/"
    platforms = errors_cfg.get("platforms") or []
    errors_list = errors_cfg.get("errors") or []

    plat_counts: dict[str, int] = {"all": len(errors_list)}
    for err in errors_list:
        pk = err.get("platform", "chatgpt")
        plat_counts[pk] = plat_counts.get(pk, 0) + 1

    tabs_html = "".join(
        f'<button type="button" class="filter-tab{" active" if idx == 0 else ""}" '
        f'role="tab" aria-selected="{"true" if idx == 0 else "false"}" '
        f'data-error-filter="{html.escape(pl["key"], quote=True)}">{esc(pl["label"], lang)} ({plat_counts.get(pl["key"], 0)})</button>'
        for idx, pl in enumerate(platforms)
    )

    cards_parts: list[str] = []
    for err in errors_list:
        sev_cls, sev_lbl = SEVERITY_META.get(err.get("severity", "medium"), ("pill-low", "高频排障"))
        plat_key = err.get("platform", "chatgpt")
        plat_lbl = PLATFORM_LABELS.get(plat_key, "AI 服务")
        href = url_for(f"/errors/{err['slug']}/", lang)
        search_blob = " ".join(
            [
                err["error_code"],
                err["title"],
                err["summary"],
                err.get("category_label", ""),
                plat_lbl,
                err["slug"].replace("-", " "),
            ]
        )
        cards_parts.append(
            f"""<article class="error-card" data-error-card data-error-platform="{html.escape(plat_key, quote=True)}" data-error-search="{esc(search_blob, lang)}">
              <div class="error-card-head">
                <span class="guide-tag">{esc(plat_lbl, lang)} · {esc(err['category_label'], lang)}</span>
                <span class="pill {sev_cls}">{esc(sev_lbl, lang)}</span>
              </div>
              <div class="error-code-chip notranslate" translate="no">{html.escape(err['error_code'])}</div>
              <h3><a href="{href}">{esc(err['title'], lang)}</a></h3>
              <p>{esc(err['summary'], lang)}</p>
              <div class="error-card-foot">
                <a class="guide-more" href="{href}">{esc('看 4 步排障清单 →', lang)}</a>
              </div>
            </article>"""
        )
    cards_html = "".join(cards_parts)

    faqs = [
        {
            "q": "这个报错库和免费工具页里的诊断台有什么区别？",
            "a": "免费工具页适合 3 秒点选 6 类最常见报错；本报错急救库按每条真实英文报错原话与状态码（429 / 529 / 1020 / Card Declined / Account Disabled 等）拆成独立排障页，给出专属根因、4 步实操和避雷清单。",
        },
        {
            "q": "遇到报错第一步应该先排查账号还是先排查官方宕机？",
            "a": "如果报错是 Something went wrong、529 overloaded 或全局连不上，先打开本站官方实时状态页（/status/）确认 OpenAI / Claude / Gemini 是否正在宕机，再按对应报错页排查本地节点与账号。",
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
        <span>{esc('英文报错急救库', lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc(f'收录 {len(errors_list)} 条真实高频英文报错 · 同步于 {updated_date}', lang)}</span></div>
            <h1>{esc('AI 英文报错与错误码急救库（ChatGPT / Claude / Gemini / Codex）', lang)}</h1>
            <p class="hero-desc">{esc('付款被拒、接码失败、账号封禁、静默降智、429/529 限流或地区受限？直接把屏幕上的英文报错粘贴进下方搜索框，一错一页直达根因、4 步修复与避雷清单。', lang)}</p>
            <div class="hero-cta">
              <a class="btn btn-primary" href="#error-directory">{esc('搜索报错原话', lang)}</a>
              <a class="btn btn-outline" href="{url_for('/status/', lang)}">{esc('先查官方是否宕机 →', lang)}</a>
              <a class="btn btn-soft" href="{url_for('/bookmarklet/', lang)}">{esc('零安装书签 / iOS 快捷指令', lang)}</a>
              <a class="btn btn-soft" href="/en/errors/">English Hub ↗</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="error-directory">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('按平台筛选或直接搜英文报错原话', lang)}</h2>
            <p id="error-count" data-tmpl="{esc('当前显示 {n} 条报错排障页', lang)}">{esc(f'当前显示 {len(errors_list)} 条报错排障页', lang)}</p>
          </div>
        </div>

        <div class="catalog-toolbar" style="margin-bottom:20px">
          <div class="seg-control" role="tablist" aria-label="{esc('按平台筛选报错', lang)}">
            <span class="seg-blob" aria-hidden="true"></span>
            {tabs_html}
          </div>
          <div class="search-box">
            <input id="error-search" type="search" placeholder="{esc('搜报错原话：declined / 429 / disabled…', lang)}" aria-label="{esc('搜索英文报错或错误码', lang)}" autocomplete="off">
          </div>
        </div>

        <div class="error-grid" id="error-grid">
          {cards_html}
        </div>
        <div class="empty-state" id="error-empty" style="display:none">
          <p>{esc('没有找到完全匹配的报错词条。试试缩减关键词（如只搜 429、declined、phone 或 country），或前往免费诊断台排查。', lang)}</p>
          <a class="btn btn-outline btn-sm" href="{url_for('/tools/', lang)}#error-diag">{esc('打开 3 秒交互诊断台', lang)}</a>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('排障常见问答', lang)}</h2></div></div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    page_url = base_url.rstrip("/") + url_for(rel_path, lang)
    item_list_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": t("AI 英文报错与错误码急救库", lang),
        "description": t("覆盖 ChatGPT、Claude、Gemini、Codex 与美区 Apple ID 30 条高频英文报错的一错一页排障急救目录。", lang),
        "url": page_url,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(errors_list),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": t(e["title"], lang),
                    "url": base_url.rstrip("/") + url_for(f"/errors/{e['slug']}/", lang),
                }
                for idx, e in enumerate(errors_list, 1)
            ],
        },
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
            for f in faqs
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("英文报错急救库", lang), "item": page_url},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="AI 英文报错急救库｜ChatGPT 拒付 · Claude 封号 · 429/529 排障｜acyg.cc",
        meta_desc="30 条高频 AI 英文报错一错一页速查：覆盖 Your card was declined、We couldn't verify your phone number、Claude Account Disabled、ChatGPT 降智、Gemini 地区受限与 429/529 排障步骤。",
        base_url=base_url,
        active_nav="errors",
        body_html=body,
        json_lds=[item_list_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        en_href=base_url.rstrip("/") + "/en/errors/",
    )


def render_error_detail_page(
    err: dict[str, Any],
    all_errors: list[dict[str, Any]],
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = f"/errors/{err['slug']}/"
    by_id = {p["id"]: p for p in products}
    guides_by_slug = {g["slug"]: g for g in guides_cfg.get("guides", [])}

    sev_cls, sev_lbl = SEVERITY_META.get(err.get("severity", "medium"), ("pill-low", "高频排障"))
    plat_key = err.get("platform", "chatgpt")
    plat_lbl = PLATFORM_LABELS.get(plat_key, "AI 服务")

    rec_prod = by_id.get(err.get("recommended_sku_id")) or products[0]
    st_cls, st_lbl, _ = stock_badge(rec_prod["stock_code"], lang)
    rec_detail_href = url_for(f"/p/{rec_prod['clean_slug']}/", lang)
    rec_buy_href = with_utm(rec_prod["vipai_url"], f"err_{err['slug']}")

    rel_guide = guides_by_slug.get(err.get("related_guide", ""))
    rel_guide_html = ""
    if rel_guide:
        rel_guide_href = url_for(f"/guide/{rel_guide['slug']}/", lang)
        rel_guide_html = f"""
        <div class="error-side-card">
          <span class="guide-tag">{esc('配套深度攻略', lang)}</span>
          <h3><a href="{rel_guide_href}">{esc(rel_guide['title'], lang)}</a></h3>
          <p>{esc(rel_guide['summary'], lang)}</p>
          <a class="btn btn-outline btn-sm" href="{rel_guide_href}">{esc('阅读完整图文教程 →', lang)}</a>
        </div>"""

    causes_html = "".join(f"<li>{esc(c, lang)}</li>" for c in err.get("causes", []))
    steps_html = "".join(f"<li>{esc(s, lang)}</li>" for s in err.get("steps", []))
    avoid_html = "".join(f"<li>{esc(a, lang)}</li>" for a in err.get("avoid", []))
    faqs_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in err.get("faqs", [])
    )

    same_plat = [e for e in all_errors if e["slug"] != err["slug"] and e.get("platform") == plat_key]
    other_plat = [e for e in all_errors if e["slug"] != err["slug"] and e.get("platform") != plat_key]
    related_errors = (same_plat + other_plat)[:4]
    related_cards_html = "".join(
        f"""<article class="error-card">
          <div class="error-card-head">
            <span class="guide-tag">{esc(PLATFORM_LABELS.get(re_item.get('platform', 'chatgpt'), 'AI 服务'), lang)}</span>
          </div>
          <div class="error-code-chip notranslate" translate="no">{html.escape(re_item['error_code'])}</div>
          <h3><a href="{url_for(f'/errors/{re_item["slug"]}/', lang)}">{esc(re_item['title'], lang)}</a></h3>
          <a class="guide-more" href="{url_for(f'/errors/{re_item["slug"]}/', lang)}">{esc('查看排障步骤 →', lang)}</a>
        </article>"""
        for re_item in related_errors
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <a href="{url_for('/errors/', lang)}">{esc('英文报错急救库', lang)}</a> /
        <span class="notranslate" translate="no">{html.escape(err['error_code'])}</span>
      </nav>
    </div>

    <section class="section" style="padding-top:10px">
      <div class="container">
        <article class="detail-article">
          <div class="error-detail-meta">
            <span class="guide-tag">{esc(plat_lbl, lang)} · {esc(err['category_label'], lang)}</span>
            <span class="pill {sev_cls}">{esc(sev_lbl, lang)}</span>
            <span class="article-meta-sep">{esc('核验更新：' + updated_date, lang)}</span>
          </div>
          <h1>{esc(err['title'], lang)}</h1>

          <div class="error-code-box">
            <div>
              <span class="error-code-label">{esc('对应报错原话 / 状态码', lang)}</span>
              <code class="notranslate" translate="no">{html.escape(err['error_code'])}</code>
            </div>
            <div class="error-code-actions">
              <button type="button" class="btn btn-soft btn-sm" data-copy-text="{html.escape(err['error_code'], quote=True)}" data-copy-done="{esc('已复制原话', lang)}">{esc('复制报错原话', lang)}</button>
              <a class="btn btn-outline btn-sm" href="{url_for('/status/', lang)}">{esc('先查官方是否宕机', lang)}</a>
              <a class="btn btn-soft btn-sm" href="/en/errors/{err['slug']}/">English</a>
            </div>
          </div>

          <div class="notice-box" style="margin:18px 0 22px">
            <strong>{esc('一句话诊断结论：', lang)}</strong>
            <span>{esc(err['quick_answer'], lang)}</span>
          </div>

          <h2>{esc('一、为什么会出现这个报错？（真实根因）', lang)}</h2>
          <ul class="error-list">{causes_html}</ul>

          <h2>{esc('二、按顺序执行的 4 步排障修复清单', lang)}</h2>
          <ol class="error-steps-ol">{steps_html}</ol>

          <div class="avoid-box">
            <h3>{esc('三、千万别踩的坑（越试越糟）', lang)}</h3>
            <ul>{avoid_html}</ul>
          </div>

          <h2>{esc('四、免折腾平替方案与关联工具', lang)}</h2>
          <div class="kit-grid" style="margin-top:12px">
            <div class="error-side-card is-highlight">
              <div class="badge-row" style="margin-bottom:8px">
                <span class="pill pill-hot">{esc('推荐省心方案', lang)}</span>
                <span class="pill {st_cls}">{esc(st_lbl, lang)}</span>
              </div>
              <h3 class="notranslate" translate="no"><a href="{rec_detail_href}">{esc(rec_prod['title'], lang)}</a></h3>
              <p>{esc(rec_prod['summary'], lang)}</p>
              <div class="error-sku-price">
                <span>{esc('同步参考价', lang)}</span>
                <strong>¥{rec_prod['price_display']}</strong>
              </div>
              <div class="hero-cta" style="margin-top:12px">
                <a class="btn btn-primary btn-sm" href="{html.escape(rec_buy_href, quote=True)}" target="_blank" rel="noopener">{esc('去下单站核验 →', lang)}</a>
                <a class="btn btn-soft btn-sm" href="{rec_detail_href}">{esc('看规格详情', lang)}</a>
              </div>
            </div>
            {rel_guide_html}
          </div>

          <div class="hero-cta" style="margin-top:20px;padding-top:16px;border-top:1px solid var(--line)">
            <button type="button" class="btn btn-soft btn-sm" data-copy-link data-copy-done="{esc('已复制排障页链接', lang)}">{esc('复制本页排障链接分享给朋友', lang)}</button>
            <a class="btn btn-outline btn-sm" href="{url_for('/tools/', lang)}#screenshot-redact">{esc('发群求助前给报错截图打码 →', lang)}</a>
            <a class="btn btn-soft btn-sm" href="{url_for('/errors/', lang)}">{esc('返回全部 30 条报错库', lang)}</a>
          </div>

          <h2 style="margin-top:28px">{esc('常见追问（FAQ）', lang)}</h2>
          <div class="faq-list">{faqs_html}</div>
        </article>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('同平台关联报错急救', lang)}</h2>
            <p>{esc('遇到连环报错时可按场景对照排查。', lang)}</p>
          </div>
          <a class="btn btn-soft btn-sm" href="{url_for('/errors/', lang)}">{esc('查看全部报错 →', lang)}</a>
        </div>
        <div class="error-grid">{related_cards_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    page_url = base_url.rstrip("/") + url_for(rel_path, lang)
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": t(err["title"], lang),
        "description": t(err["summary"], lang),
        "dateModified": updated_date,
        "mainEntityOfPage": page_url,
        "author": {"@type": "Organization", "name": t("AI 极速补给站", lang), "url": base_url.rstrip("/") + "/"},
    }
    howto_ld = {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": t(err["title"], lang),
        "description": t(err["quick_answer"], lang),
        "step": [
            {"@type": "HowToStep", "position": idx, "text": t(step, lang)}
            for idx, step in enumerate(err.get("steps", []), 1)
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
            for f in err.get("faqs", [])
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("英文报错急救库", lang), "item": base_url.rstrip("/") + url_for("/errors/", lang)},
            {"@type": "ListItem", "position": 3, "name": err["error_code"], "item": page_url},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title=f"{err['title']}｜acyg.cc",
        meta_desc=err["summary"],
        base_url=base_url,
        active_nav="errors",
        body_html=body,
        json_lds=[article_ld, howto_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        og_type="article",
        en_href=base_url.rstrip("/") + f"/en/errors/{err['slug']}/",
    )


def render_status_page(
    products: list[dict[str, Any]],
    errors_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/status/"
    hot_slugs = [
        "chatgpt-something-went-wrong-generate",
        "claude-529-overloaded-error",
        "chatgpt-silent-downgrade-pow",
        "your-card-was-declined",
        "claude-account-disabled",
        "gemini-not-available-in-country",
    ]
    err_by_slug = {e["slug"]: e for e in errors_cfg.get("errors", [])}
    hot_cards = []
    for slug in hot_slugs:
        e = err_by_slug.get(slug)
        if not e:
            continue
        href = url_for(f"/errors/{slug}/", lang)
        hot_cards.append(
            f"""<article class="error-card">
              <div class="error-code-chip notranslate" translate="no">{html.escape(e['error_code'])}</div>
              <h3><a href="{href}">{esc(e['title'], lang)}</a></h3>
              <p>{esc(e['summary'], lang)}</p>
              <a class="guide-more" href="{href}">{esc('打开排障清单 →', lang)}</a>
            </article>"""
        )

    status_faqs = [
        {
            "q": "这个状态页的数据从哪里来？实时吗？",
            "a": "页面直接从你的浏览器向 OpenAI（status.openai.com）、Anthropic Claude（status.claude.com）和 Google 官方状态公开 JSON 接口发起只读实时请求，无任何中间缓存，点「立即刷新」即可重测。",
        },
        {
            "q": "为什么某一家显示「待核验 / 探测受限」？",
            "a": "如果你当前本地网络未开启海外代理，或代理规则未覆盖对应官方状态域名，浏览器请求会超时；点击卡片上的官方状态页直达链接或在开启代理后点击刷新即可查看。",
        },
        {
            "q": "三家官方全显示正常，但我还是报错或回答变傻怎么办？",
            "a": "这说明 90% 不是官方宕机，而是当前代理出口 IP 风险分过高（触发降智、1020 或 429），或账号本身遇到拒付/封号风控；直接按下方分流表点进对应报错急救页处理即可。",
        },
    ]
    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in status_faqs
    )

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <span>{esc('AI 官方实时状态监测', lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc('直连官方公开 Status API · 零后端 · 实时只读探测', lang)}</span></div>
            <h1>{esc('ChatGPT / Claude / Gemini 官方服务实时状态聚合页', lang)}</h1>
            <p class="hero-desc">{esc('突然发不出消息、报 529 或回复变笨？别急着折腾重装或重买号，先花 5 秒看一眼 OpenAI、Anthropic 与 Google 官方有没有大面积宕机，再决定怎么排障。', lang)}</p>
            <div class="hero-cta">
              <button type="button" class="btn btn-primary" id="status-refresh-btn">{esc('立即刷新实时探测', lang)}</button>
              <a class="btn btn-outline" href="{url_for('/errors/', lang)}">{esc('浏览 30 条报错急救库', lang)}</a>
              <a class="btn btn-soft" href="{url_for('/tools/', lang)}#error-diag">{esc('3 秒交互诊断台', lang)}</a>
            </div>
            <p class="status-meta-line" id="status-last-check">{esc('正在初始化官方接口探测，如未开启代理可直接点击各卡片官方入口核验。', lang)}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="status-board">
      <div class="container">
        <div class="status-grid">
          <article class="status-card" data-status-provider="openai">
            <div class="status-card-head">
              <div>
                <h2 class="notranslate" translate="no">OpenAI / ChatGPT</h2>
                <span class="status-sub">{esc('ChatGPT 网页版 · API · Codex · Sora', lang)}</span>
              </div>
              <span class="status-pill is-loading" data-status-badge>{esc('待探测', lang)}</span>
            </div>
            <p class="status-detail" data-status-detail>{esc('直连 status.openai.com/api/v2/status.json 实时获取官方系统运行状态。', lang)}</p>
            <div class="status-card-foot">
              <span class="status-time" data-status-updated>{esc('官方源：status.openai.com', lang)}</span>
              <a class="btn btn-soft btn-sm" href="https://status.openai.com/" target="_blank" rel="noopener noreferrer">{esc('官方状态页 ↗', lang)}</a>
            </div>
          </article>

          <article class="status-card" data-status-provider="claude">
            <div class="status-card-head">
              <div>
                <h2 class="notranslate" translate="no">Anthropic / Claude</h2>
                <span class="status-sub">{esc('claude.ai · Claude Code · API · Console', lang)}</span>
              </div>
              <span class="status-pill is-loading" data-status-badge>{esc('待探测', lang)}</span>
            </div>
            <p class="status-detail" data-status-detail>{esc('直连 status.claude.com/api/v2/status.json 实时获取官方系统与 529 拥堵状态。', lang)}</p>
            <div class="status-card-foot">
              <span class="status-time" data-status-updated>{esc('官方源：status.claude.com', lang)}</span>
              <a class="btn btn-soft btn-sm" href="https://status.claude.com/" target="_blank" rel="noopener noreferrer">{esc('官方状态页 ↗', lang)}</a>
            </div>
          </article>

          <article class="status-card" data-status-provider="gemini">
            <div class="status-card-head">
              <div>
                <h2 class="notranslate" translate="no">Google Gemini</h2>
                <span class="status-sub">{esc('Gemini Apps · AI Studio · Vertex API', lang)}</span>
              </div>
              <span class="status-pill is-loading" data-status-badge>{esc('待探测', lang)}</span>
            </div>
            <p class="status-detail" data-status-detail>{esc('直连 Google Workspace Apps Status 与 Cloud Status 公开事故源实时核查 Gemini 活跃事件。', lang)}</p>
            <div class="status-card-foot">
              <span class="status-time" data-status-updated>{esc('官方源：appsstatus / cloud status', lang)}</span>
              <a class="btn btn-soft btn-sm" href="https://www.google.com/appsstatus/dashboard/" target="_blank" rel="noopener noreferrer">{esc('官方状态页 ↗', lang)}</a>
            </div>
          </article>
        </div>
      </div>
    </section>

    <section class="section" id="triage-matrix">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('官方状态 vs 本地故障：3 步分流排查表', lang)}</h2>
            <p>{esc('先定性再动手，避免把官方宕机当账号被封一通乱操作。', lang)}</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="cmp-table">
            <thead>
              <tr>
                <th>{esc('官方状态', lang)}</th>
                <th>{esc('你遇到的现象', lang)}</th>
                <th>{esc('最可能根因', lang)}</th>
                <th>{esc('建议动作', lang)}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="pill pill-out">{esc('官方异常 / 过载', lang)}</span></td>
                <td>{esc('529 overloaded / 网页白屏 / 全部对话失败', lang)}</td>
                <td>{esc('官方集群宕机或高峰拥堵，与你的账号无关', lang)}</td>
                <td><a href="{url_for('/errors/claude-529-overloaded-error/', lang)}">{esc('等待恢复或切备用模型 →', lang)}</a></td>
              </tr>
              <tr>
                <td><span class="pill pill-in">{esc('官方全绿正常', lang)}</span></td>
                <td>{esc('回答变傻 / 不联网 / Unusual activity / 1020', lang)}</td>
                <td>{esc('代理出口 IP 纯净度差或跨区跳动触发降智风控', lang)}</td>
                <td><a href="{url_for('/errors/chatgpt-silent-downgrade-pow/', lang)}">{esc('换低共享节点 + 无痕自检 →', lang)}</a></td>
              </tr>
              <tr>
                <td><span class="pill pill-in">{esc('官方全绿正常', lang)}</span></td>
                <td>{esc('Your card was declined / 接码失败 / 地区受限', lang)}</td>
                <td>{esc('发卡行 BIN、VoIP 号段或账号国家归属不匹配', lang)}</td>
                <td><a href="{url_for('/errors/your-card-was-declined/', lang)}">{esc('按报错原话走免卡平替 →', lang)}</a></td>
              </tr>
              <tr>
                <td><span class="pill pill-in">{esc('官方全绿正常', lang)}</span></td>
                <td>{esc('Claude Account Disabled / 组织被禁', lang)}</td>
                <td>{esc('Anthropic 自动化风控封号，切勿同环境硬开新号', lang)}</td>
                <td><a href="{url_for('/errors/claude-account-disabled/', lang)}">{esc('看申诉与零封号 API 中转 →', lang)}</a></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('高频故障直达急救页', lang)}</h2>
            <p>{esc('官方正常但你依旧卡死？直接点下面最高频的 6 类报错。', lang)}</p>
          </div>
          <a class="btn btn-soft btn-sm" href="{url_for('/errors/', lang)}">{esc('全部 30 条报错 →', lang)}</a>
        </div>
        <div class="error-grid">{''.join(hot_cards)}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head"><div><h2>{esc('状态监测常见问答', lang)}</h2></div></div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    page_url = base_url.rstrip("/") + url_for(rel_path, lang)
    web_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": t("ChatGPT / Claude / Gemini 官方服务实时状态聚合页", lang),
        "description": t("一页实时探测 OpenAI、Anthropic Claude 与 Google Gemini 官方运行状态，快速区分官方宕机与本地节点降智。", lang),
        "url": page_url,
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
            for f in status_faqs
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("官方实时状态", lang), "item": page_url},
        ],
    }

    status_i18n = {
        "checking": t("探测中…", lang),
        "operational": t("运行正常", lang),
        "minor": t("局部波动", lang),
        "major": t("服务异常", lang),
        "fallback": t("请直达核验", lang),
        "openaiOk": t("官方接口回报：全部系统正常运行（All Systems Operational）。如你仍无法使用，大概率是本地代理节点或账号问题。", lang),
        "claudeOk": t("官方接口回报：Claude 全部系统正常运行。如终端仍报 529 或连不上，请检查代理 TUN 或中转线路。", lang),
        "geminiOk": t("Google 官方公开事故源中未检测到正在进行的 Gemini 中断事件，服务运行正常。", lang),
        "geminiActive": t("检测到 Google 官方存在进行中的 Gemini 关联事件：{desc}", lang),
        "fallbackMsg": t("当前浏览器网络直连官方状态接口超时或被拦截，请开启海外代理后点刷新，或点击右下角直达官方状态页。", lang),
        "lastCheck": t("最近探测时间：{time}（浏览器直连官方只读接口）", lang),
        "updatedAt": t("官方更新：{time}", lang),
    }
    status_i18n_json = json.dumps(status_i18n, ensure_ascii=False).replace("</", "<\\/")
    extra_js = f"<script>window.__ACYG_STATUS_I18N__ = {status_i18n_json};</script>"

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="ChatGPT / Claude / Gemini 官方实时状态监测｜今天挂了吗｜acyg.cc",
        meta_desc="实时监测 OpenAI (ChatGPT/Codex)、Anthropic (Claude/API) 与 Google Gemini 官方运行状态，5 秒分清是官方宕机过载还是本地代理降智/账号风控。",
        base_url=base_url,
        active_nav="status",
        body_html=body,
        json_lds=[web_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        extra_script=extra_js,
    )


def render_embed_page(
    products: list[dict[str, Any]],
    errors_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/embed/"
    calc_data, _ = build_tools_data(products, lang)
    calc_default = calc_data["daily:cheap"]
    b = base_url.rstrip("/")

    top_slugs = [
        "your-card-was-declined",
        "openai-unable-to-verify-phone",
        "claude-account-disabled",
        "chatgpt-silent-downgrade-pow",
        "gemini-not-available-in-country",
        "claude-529-overloaded-error",
    ]
    err_by_slug = {e["slug"]: e for e in errors_cfg.get("errors", [])}
    err_links_html = "".join(
        f"""<a class="embed-err-item" href="{b}{url_for(f'/errors/{slug}/', lang)}?utm_source=embed_widget&utm_medium=referral" target="_blank" rel="noopener">
          <strong class="notranslate" translate="no">{html.escape(err_by_slug[slug]['error_code'])}</strong>
          <span>{esc(err_by_slug[slug]['category_label'] + ' · 看 4 步排障 →', lang)}</span>
        </a>"""
        for slug in top_slugs
        if slug in err_by_slug
    )

    body = f"""
    <div class="embed-shell" id="cost-calc">
      <div class="embed-head">
        <div>
          <h1 class="embed-title">{esc('AI 订阅省钱算账 & 报错速查', lang)}</h1>
          <span class="embed-sub">{esc('免登录 · 同步于 ' + updated_date, lang)}</span>
        </div>
        <div class="embed-tabs" role="tablist" aria-label="{esc('切换小组件功能', lang)}">
          <button type="button" class="embed-tab active" role="tab" aria-selected="true" data-embed-tab="calc">{esc('省钱算账', lang)}</button>
          <button type="button" class="embed-tab" role="tab" aria-selected="false" data-embed-tab="errors">{esc('报错速查', lang)}</button>
        </div>
      </div>

      <div class="embed-pane" data-embed-pane="calc">
        <div class="embed-opt-row">
          <button type="button" class="quiz-btn selected" data-calc-level="daily" aria-pressed="true">{esc('日常办公', lang)}</button>
          <button type="button" class="quiz-btn" data-calc-level="dev" aria-pressed="false">{esc('写代码', lang)}</button>
          <button type="button" class="quiz-btn" data-calc-level="heavy" aria-pressed="false">{esc('重度 Agent', lang)}</button>
          <button type="button" class="quiz-btn" data-calc-level="multi" aria-pressed="false">{esc('长文多模态', lang)}</button>
        </div>
        <div class="embed-opt-row">
          <button type="button" class="quiz-btn selected" data-calc-pref="cheap" aria-pressed="true">{esc('低月租直充', lang)}</button>
          <button type="button" class="quiz-btn" data-calc-pref="apple" aria-pressed="false">{esc('美区礼品卡', lang)}</button>
          <button type="button" class="quiz-btn" data-calc-pref="api" aria-pressed="false">{esc('防封 API', lang)}</button>
        </div>
        <div class="embed-result">
          <div class="embed-res-title" id="calc-title">{html.escape(calc_default['title'])}</div>
          <div class="calc-metrics" style="margin:8px 0">
            <div class="calc-metric"><small>{esc('官方折算', lang)}</small><strong id="calc-official">{html.escape(calc_default['officialCny'])}</strong></div>
            <div class="calc-metric"><small>{esc('渠道参考', lang)}</small><strong id="calc-actual">{html.escape(calc_default['actualCny'])}</strong></div>
            <div class="calc-metric is-save"><small>{esc('差价', lang)}</small><strong id="calc-save">{html.escape(calc_default['saveText'])}</strong></div>
          </div>
          <p class="embed-res-reason" id="calc-reason">{html.escape(calc_default['reason'])}</p>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px">
            <a id="calc-buy" class="btn btn-primary btn-sm" href="{html.escape(calc_default['buyUrl'], quote=True)}" target="_blank" rel="noopener">{esc('核验实时价 →', lang)}</a>
            <a id="calc-detail" class="btn btn-soft btn-sm" href="{b}{html.escape(calc_default['detailUrl'], quote=True)}?utm_source=embed_widget&utm_medium=referral" target="_blank" rel="noopener">{esc('看规格详情', lang)}</a>
          </div>
        </div>
      </div>

      <div class="embed-pane" data-embed-pane="errors" hidden>
        <div class="embed-err-list">{err_links_html}</div>
      </div>

      <div class="embed-foot">
        <a href="{b}{url_for('/status/', lang)}?utm_source=embed_widget&utm_medium=referral" target="_blank" rel="noopener">{esc('查官方状态', lang)}</a>
        <span>·</span>
        <a href="{b}{url_for('/errors/', lang)}?utm_source=embed_widget&utm_medium=referral" target="_blank" rel="noopener">{esc('30 条报错库', lang)}</a>
        <span style="margin-left:auto">Powered by <a href="{b}{url_for('/tools/', lang)}?utm_source=embed_widget&utm_medium=referral" target="_blank" rel="noopener">acyg.cc ↗</a></span>
      </div>
    </div>
    """

    calc_json = json.dumps(calc_data, ensure_ascii=False).replace("</", "<\\/")
    extra_js = f"<script>window.__ACYG_CALC__ = {calc_json};</script>"
    page_url = b + url_for(rel_path, lang)
    app_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": t("AI 订阅省钱算账与报错速查嵌入组件", lang),
        "url": page_url,
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Web",
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="AI 订阅省钱算账与报错速查挂件｜acyg.cc",
        meta_desc="免费可嵌入博客与导航站的 AI 订阅省钱算账与高频英文报错速查微组件，免登录即用。",
        base_url=base_url,
        active_nav="tools",
        body_html=body,
        json_lds=[app_ld],
        updated_date=updated_date,
        extra_script=extra_js,
        body_class="is-embed",
    )
