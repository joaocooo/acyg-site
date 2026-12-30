"""Page-level HTML renderers for home, hubs, products, agents, guides, tools, and 404."""

from __future__ import annotations

import datetime as dt
import html
import json
from typing import Any

from .catalog import product_image_src, sku_price_str, with_utm
from .config import (
    AFTER_SALES_URL,
    GUEST_ORDERS_URL,
    TG_CHANNEL_URL,
    TG_SUPPORT_URL,
    USD_TO_CNY_RATE,
    VIPAI_ORIGIN,
)
from .ui import (
    UI_SVGS,
    build_reco_data,
    esc,
    group_label,
    load_icon_svg,
    render_agent_cards,
    render_channel_banner,
    render_live_bar,
    render_product_card,
    render_shell,
    stock_badge,
    t,
    url_for,
)


def _clean_table_summary(summary: str, limit: int = 44) -> str:
    """Truncate product summary cleanly without leaving dangling half-phrases."""
    clean = summary.replace("⚠️ ：", "").replace("⚠️:", "").strip()
    if len(clean) <= limit:
        return clean
    cut = clean[:limit]
    for sep in (" · ", "，", "、", "。", " "):
        idx = cut.rfind(sep)
        if idx >= limit // 2:
            return cut[:idx].rstrip(" ·，、。") + "…"
    return cut.rstrip(" ·，、。") + "…"

def render_agents_page(
    agents: list[dict[str, Any]],
    products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/agents/"
    cards_html = render_agent_cards(agents, lang, show_companion=True)

    # Curate diverse developer-focused SKUs (Claude API + ChatGPT Pro + Codex SMS / Plus / Gemini), preferring in-stock
    by_id = {p["id"]: p for p in products}
    plus_p = sku_price_str(products, 1, "136")
    claude_p = sku_price_str(products, 16, "120")
    sms_p = sku_price_str(products, 14, "9.90")
    preferred_ids = [16, 12, 14, 15, 1, 26]
    curated: list[dict[str, Any]] = []
    for pid in preferred_ids:
        item = by_id.get(pid)
        if item and item["stock_code"] != "out_of_stock" and item not in curated:
            curated.append(item)
        if len(curated) >= 3:
            break
    if len(curated) < 3:
        for pid in preferred_ids:
            item = by_id.get(pid)
            if item and item not in curated:
                curated.append(item)
            if len(curated) >= 3:
                break
    featured_html = "".join(render_product_card(p, lang) for p in curated)

    cat_counts = {
        "ide": sum(1 for a in agents if a.get("category") == "ide"),
        "cli": sum(1 for a in agents if a.get("category") == "cli"),
        "chat": sum(1 for a in agents if a.get("category") == "chat"),
    }

    dev_guide_slugs = {"cursor-vs-claude-code-vs-codex", "claude-code-api-relay-guide", "codex-vs-plus-vs-api"}
    dev_guides = [g for g in guides_cfg.get("guides", []) if g["slug"] in dev_guide_slugs]
    if len(dev_guides) < 3:
        dev_guides += [g for g in guides_cfg.get("guides", []) if g not in dev_guides][: 3 - len(dev_guides)]
    dev_guides_html = "".join(
        f"""<article class="guide-card">
          <span class="guide-tag">{esc(g['tag'], lang)}</span>
          <h3><a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc(g['title'], lang)}</a></h3>
          <p>{esc(g['summary'], lang)}</p>
          <a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc('阅读对比攻略 →', lang)}</a>
        </article>"""
        for g in dev_guides[:3]
    )

    agents_faqs = [
        {
            "q": "为什么建议从官网导航下载 AI Agent 客户端，而不是直接搜索下载？",
            "a": "搜索引擎广告位经常混入高仿 Cursor、ChatGPT、Claude 或 Windsurf 的山寨安装包站点，容易携带木马或窃取 API Key。本页所有链接均直指官方主域与官方下载页，收藏后访问更安全。",
        },
        {
            "q": "Cursor、Claude Code、Windsurf、Zed、Trae 怎么搭配订阅或 API 更省钱且防封？",
            "a": f"如果你主要写代码且担心 Anthropic 官方账号封禁，优先把支持自定义 Base URL 的客户端（如 Claude Code、Cursor、Windsurf、Zed）接到 Claude API 满血中转（¥{claude_p} / $100 额度，按量扣费）；若主打 OpenAI Codex 工作流，则选 ChatGPT Plus / Pro 5x / 20x 直充。",
        },
        {
            "q": "下载完官方客户端后，没有海外信用卡怎么开通会员或接码验证？",
            "a": f"每张 Agent 卡片底部都已挂接对应的站内直充或 API 配套入口：ChatGPT 可选菲区直充或美区 iOS 礼品卡，Gemini Ultra 可走美区礼品卡订阅，Codex 短信验证可用自助美国接码卡密（¥{sms_p}），全程免自备海外信用卡。",
        },
    ]
    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in agents_faqs
    )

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
            <div class="hero-badge"><span class="dot-live"></span><span>{esc(f'收录 {len(agents)} 个全球主流 AI Agent 正版官网与下载入口', lang)}</span></div>
            <h1>{esc('主流 AI Agent 官网导航与配套订阅入口', lang)}</h1>
            <p class="hero-desc">{esc('整理 OpenAI Codex、Claude Code、Google Antigravity、Gemini、Cursor、Windsurf、GitHub Copilot、Trae、Zed、Warp、Perplexity、Grok 官方正版网址与下载页，避开山寨仿冒站，并在每张卡片直接衔接对应直充或 API 额度。', lang)}</p>
            <div class="notice-box" style="margin:0 0 18px;font-size:13.5px">
              <strong>{esc('核心速览（更新于 ' + updated_date + '）：', lang)}</strong>{esc(f'本页共核验 {len(agents)} 个官方正版入口（{cat_counts["ide"]} 款 AI 编程 IDE、{cat_counts["cli"]} 款终端/编程 Agent、{cat_counts["chat"]} 款多模态与搜索客户端），免海外信用卡配套方案覆盖 ChatGPT Plus（¥{plus_p} 起）、Claude API $100 中转（¥{claude_p}）与 Codex 自助接码（¥{sms_p}）。', lang)}
            </div>
            <div class="hero-cta">
              <a class="btn btn-primary" href="#agents-list">{esc('浏览全部官方入口', lang)}</a>
              <a class="btn btn-soft" href="#agent-pairing">{esc('看配套直充与 API 推荐', lang)}</a>
              <a class="btn btn-outline" href="{url_for('/', lang)}">{esc('返回商品目录', lang)}</a>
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
            <p>{esc('支持按类型筛选或搜索工具名，全部外链直指官方正版主域，底部可一键跳转站内对应订阅/API 方案。', lang)}</p>
          </div>
        </div>

        <div class="catalog-toolbar">
          <div class="seg-control" role="tablist" aria-label="{esc('AI Agent 分类筛选', lang)}">
            <span class="seg-blob" aria-hidden="true"></span>
            <button type="button" class="filter-tab active" role="tab" data-agent-filter="all" aria-selected="true">{esc(f'全部 ({len(agents)})', lang)}</button>
            <button type="button" class="filter-tab" role="tab" data-agent-filter="ide" aria-selected="false">{esc(f'AI 编程 IDE ({cat_counts["ide"]})', lang)}</button>
            <button type="button" class="filter-tab" role="tab" data-agent-filter="cli" aria-selected="false">{esc(f'编程与终端 Agent ({cat_counts["cli"]})', lang)}</button>
            <button type="button" class="filter-tab" role="tab" data-agent-filter="chat" aria-selected="false">{esc(f'多模态与研究搜索 ({cat_counts["chat"]})', lang)}</button>
          </div>
          <div class="search-box">
            <input id="agent-search" type="search" placeholder="{esc('搜索 Codex、Cursor、Claude...', lang)}" aria-label="{esc('搜索 AI Agent', lang)}">
          </div>
        </div>

        <div class="agent-row agent-row-full">
          {cards_html}
          <div id="agent-empty" class="empty-state" style="display:none">{esc('没有匹配到对应 AI Agent，试试清空搜索词或切换全部分类。', lang)}</div>
        </div>
      </div>
    </section>

    <section class="section" id="agent-pairing">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('不同 AI Agent 怎么配订阅或 API 最省心？', lang)}</h2>
            <p>{esc('按常见主力工具直接对照：避开国内双币卡拒付和官方封号，一键衔接站内对应方案。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/tools/', lang)}">{esc('打开 10 秒省钱算账器 →', lang)}</a>
        </div>
        <div class="table-wrap">
          <table class="cmp-table">
            <thead>
              <tr>
                <th>{esc('主力 AI Agent 工具', lang)}</th>
                <th>{esc('常见卡点', lang)}</th>
                <th>{esc('推荐站内配套方案', lang)}</th>
                <th>{esc('快捷直达', lang)}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong class="notranslate" translate="no">Claude Code / Cursor / Windsurf / Zed / Trae</strong></td>
                <td>{esc('Anthropic 官方易封号、外币卡绑卡难', lang)}</td>
                <td>{esc(f'Claude API $100 满血中转（¥{claude_p}，按量扣费防封）', lang)}</td>
                <td><a class="btn btn-soft btn-sm" href="{url_for('/claude/', lang)}">{esc('看 Claude API 专区', lang)}</a></td>
              </tr>
              <tr>
                <td><strong class="notranslate" translate="no">OpenAI Codex / ChatGPT</strong></td>
                <td>{esc('Stripe 拒付、Pro 5x/20x 档位和区服难选', lang)}</td>
                <td>{esc(f'ChatGPT Plus 菲区（¥{plus_p}）或 Pro 5x/20x 直充', lang)}</td>
                <td><a class="btn btn-soft btn-sm" href="{url_for('/chatgpt/', lang)}">{esc('看 ChatGPT 专区', lang)}</a></td>
              </tr>
              <tr>
                <td><strong><span class="notranslate" translate="no">Codex</span> {esc('新号 / 终端激活验证', lang)}</strong></td>
                <td>{esc('海外手机号接码失败 / 免费虚拟号被拉黑', lang)}</td>
                <td>{esc(f'美国实体段自助短信接码卡密（¥{sms_p}）', lang)}</td>
                <td><a class="btn btn-soft btn-sm" href="{url_for('/codex/', lang)}">{esc('看 Codex 接码专区', lang)}</a></td>
              </tr>
              <tr>
                <td><strong class="notranslate" translate="no">Google Antigravity / Gemini</strong></td>
                <td>{esc('Google 地区限制与外币卡绑定受阻', lang)}</td>
                <td>{esc('Gemini Ultra 5x / 20x 美区 iOS 礼品卡质保订阅', lang)}</td>
                <td><a class="btn btn-soft btn-sm" href="{url_for('/gemini/', lang)}">{esc('看 Gemini 专区', lang)}</a></td>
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
            <h2>{esc('Agent 开发者热门直充配套', lang)}</h2>
            <p>{esc('精选 Claude API 防封中转、ChatGPT Pro 主力开发档与 Codex 接码，免自备海外信用卡自动发货。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/', lang)}#catalog">{esc('查看全部商品目录 →', lang)}</a>
        </div>
        <div class="product-grid">{featured_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('开发者高意向选型与防封攻略', lang)}</h2>
            <p>{esc('纠结 Cursor、Claude Code、Codex 怎么选？先花 2 分钟看清真实成本与防封边界。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/guides/', lang)}">{esc('全部避坑指南 →', lang)}</a>
        </div>
        <div class="guide-grid">{dev_guides_html}</div>
      </div>
    </section>

    <section class="section" id="agents-faq">
      <div class="container">
        <div class="section-head"><div><h2>{esc('AI Agent 下载与配套常见问题', lang)}</h2></div></div>
        <div class="faq-list">{faq_html}</div>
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
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": t(f["q"], lang),
                "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)},
            }
            for f in agents_faqs
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="主流 AI Agent 官网导航｜Codex·Claude Code·Cursor·Gemini｜acyg.cc",
        meta_desc="汇总 OpenAI Codex、Claude Code、Google Antigravity、Gemini、Cursor、Windsurf、GitHub Copilot、Trae、Zed、Warp、Perplexity、Grok 官方正版入口与下载页，一键衔接对应会员直充与 API 中转额度。",
        base_url=base_url,
        active_nav="agents",
        body_html=body,
        json_lds=[crumb_ld, item_list, faq_ld],
        updated_date=updated_date,
    )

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
          <p class="guide-takeaway"><strong>{esc('核心结论：', lang)}</strong>{esc(_clean_table_summary(g['quick_answer'], 76), lang)}</p>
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
              <a class="btn btn-outline" href="{html.escape(with_utm(GUEST_ORDERS_URL, 'guides_hero'), quote=True)}" target="_blank" rel="noopener">{esc('游客查单入口', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <h2 class="sr-only">{esc('全部避坑与排障指南列表', lang)}</h2>
        <div class="catalog-toolbar" style="justify-content:flex-start">
          <div class="filter-tabs" role="tablist" aria-label="{esc('指南主题筛选', lang)}">
            <button type="button" class="quiz-btn selected" role="tab" data-guide-filter="all" aria-selected="true">{esc(f'全部指南 ({len(guides)})', lang)}</button>
            <button type="button" class="quiz-btn" role="tab" data-guide-filter="chatgpt" aria-selected="false">{esc('ChatGPT 续费/拒付', lang)}</button>
            <button type="button" class="quiz-btn" role="tab" data-guide-filter="gemini" aria-selected="false">{esc('Gemini 订阅', lang)}</button>
            <button type="button" class="quiz-btn" role="tab" data-guide-filter="claude" aria-selected="false">{esc('API 与防封', lang)}</button>
            <button type="button" class="quiz-btn" role="tab" data-guide-filter="codex" aria-selected="false">{esc('Codex 接码', lang)}</button>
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
        title="AI 会员直充避坑指南｜拒付·原号续费·防封·游客查单｜acyg.cc",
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
    cards_html = "".join(render_product_card(p, lang, eager=(idx < 3)) for idx, p in enumerate(products))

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
              <td>{esc(_clean_table_summary(p['summary'], 44), lang)}</td>
              <td><a class="btn btn-soft btn-sm" href="{html.escape(p['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">{esc('去下单 ↗', lang)}</a></td>
            </tr>"""
        )

    home_guide_slugs = [
        "card-declined",
        "chatgpt-plus-renew",
        "guest-order-check",
    ]
    guide_by_slug = {g["slug"]: g for g in guides_cfg["guides"]}
    featured_guides = [guide_by_slug[s] for s in home_guide_slugs if s in guide_by_slug]
    if len(featured_guides) < 3:
        featured_guides += [g for g in guides_cfg["guides"] if g not in featured_guides][: 3 - len(featured_guides)]
    guides_html = "".join(
        f"""<article class="guide-card">
          <span class="guide-tag">{esc(g['tag'], lang)}</span>
          <h3><a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc(g['title'], lang)}</a></h3>
          <p>{esc(g['summary'], lang)}</p>
          <a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc('阅读避坑攻略 →', lang)}</a>
        </article>"""
        for g in featured_guides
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
    reco_default = reco_data["daily:free"]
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

    helper_card_html = (
        f"""<div class="catalog-helper-card" id="catalog-helper">
          <div>
            <h3>{esc('不确定选哪款，或想要的档位暂时缺货？', lang)}</h3>
            <p>{esc('不确定菲区/智利/美区礼品卡差异，可先用上方 3 秒选型器核对；热销档位补货会在 @vipaipro 频道第一时间同步。', lang)}</p>
          </div>
          <div class="catalog-helper-actions">
            <a class="btn btn-primary btn-sm" href="#recommender">{esc('打开 3 秒选型器 ↑', lang)}</a>
            <a class="btn btn-tg btn-sm" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('订阅 @vipaipro 补货 ↗', lang)}</a>
            <a class="btn btn-outline btn-sm" href="{url_for('/tools/', lang)}">{esc('算账与报错诊断 →', lang)}</a>
          </div>
        </div>"""
        if len(products) % 3 == 1
        else ""
    )

    agent_strip_pills = [
        ("openai", "#1d1d1f", "Codex"),
        ("claude", "#c25734", "Claude Code"),
        ("cursor", "#1d1d1f", "Cursor"),
        ("gemini", "#1d4ed8", "Gemini"),
        ("windsurf", "#0f766e", "Windsurf"),
        ("zed", "#4338ca", "Zed"),
    ]
    agent_pills_html = "".join(
        f'<span class="agent-mini-pill notranslate" translate="no" style="color:{color}">{load_icon_svg(icon)}<span>{name}</span></span>'
        for icon, color, name in agent_strip_pills
    )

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
              </div>
            </div>
            <div class="hero-trust-grid" aria-label="{esc('服务保障与快捷工具入口', lang)}">
              <a class="hero-trust-item hero-trust-link" href="{url_for('/tools/', lang)}">
                <strong>{esc('省钱算账 / 报错诊断 →', lang)}</strong>
                <span>{esc('拒付·降智·封号 3 秒排查', lang)}</span>
              </a>
              <a class="hero-trust-item hero-trust-link" href="{html.escape(with_utm(GUEST_ORDERS_URL, 'home_hero'), quote=True)}" target="_blank" rel="noopener">
                <strong>{esc('游客订单查询 ↗', lang)}</strong>
                <span>{esc('vipai.pro 凭单号查进度', lang)}</span>
              </a>
              <a class="hero-trust-item hero-trust-link" href="{html.escape(with_utm(AFTER_SALES_URL, 'home_hero'), quote=True)}" target="_blank" rel="noopener">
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

    <section class="section" id="recommender">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('3 秒选型器：我到底该买哪一款？', lang)}</h2>
            <p>{esc('先点选主力场景与账号状态，省去在十余个区服与倍数档位间反复比对的精力。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/tools/', lang)}">{esc('算清官方美元差价 →', lang)}</a>
        </div>
        <div class="tool-card" id="plan-recommender">
          <div class="tool-grid">
            <div>
              <div class="quiz-group">
                <span class="quiz-label">{esc('1. 你主要拿 AI 做什么？', lang)}</span>
                <div class="quiz-options">
                  <button type="button" class="quiz-btn selected" data-quiz-need="daily" aria-pressed="true">{esc('日常写作 / 办公 / 轻度编程', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="coding" aria-pressed="false">{esc('高频写代码 / Codex 主力开发', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="heavy" aria-pressed="false">{esc('重度全栈 / 深度研究旗舰算力', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="gemini" aria-pressed="false">{esc('Gemini 4 推理 / 专业生图影像', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="api" aria-pressed="false">{esc('Claude API 稳定调用防封号', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-need="codex" aria-pressed="false">{esc('Codex 短信接码 / 邀请点数', lang)}</button>
                </div>
              </div>
              <div class="quiz-group" id="reco-q2-group">
                <span class="quiz-label">{esc('2. 你的账号与偏好状态？', lang)}</span>
                <div class="quiz-options">
                  <button type="button" class="quiz-btn selected" data-quiz-account="free" aria-pressed="true">{esc('Free 无订阅号 / 追求性价比', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-account="renew" aria-pressed="false">{esc('菲区老号续费或升级', lang)}</button>
                  <button type="button" class="quiz-btn" data-quiz-account="apple" aria-pressed="false">{esc('偏好美区 iOS 礼品卡渠道', lang)}</button>
                </div>
                <p class="quiz-disabled-hint" id="reco-q2-hint" hidden>{esc('该品类不区分区服或老号续费状态，已为你直接匹配最优规格。', lang)}</p>
              </div>
            </div>
            <div class="quiz-result" aria-live="polite">
              <div class="quiz-result-kicker">{esc('为你匹配的推荐规格', lang)}</div>
              <h3 id="reco-title">{html.escape(reco_default['title'])}</h3>
              <p id="reco-reason">{html.escape(reco_default['reason'])}</p>
              <div class="quiz-price-line" id="reco-price">{html.escape(reco_default['priceText'])}</div>
              <div class="quiz-result-actions">
                <a id="reco-buy" class="btn btn-primary" href="{html.escape(reco_default['buyUrl'], quote=True)}" target="_blank" rel="noopener">{esc('去 vipai.pro 下单 ↗', lang)}</a>
                <a id="reco-detail" class="btn btn-outline" href="{html.escape(reco_default['detailUrl'], quote=True)}">{esc('先看规格详情', lang)}</a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="catalog">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('实时在售直充商品目录', lang)}</h2>
            <p>{esc('按分类切换、仅看现货，或一键切到「比价表」横向核对官方美元档位与适用条件。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', 'home_catalog'), quote=True)}" target="_blank" rel="noopener">{esc('查看 vipai.pro 全店 ↗', lang)}</a>
        </div>

        <div class="catalog-toolbar">
          <div class="seg-control" role="tablist" aria-label="{esc('商品分类筛选', lang)}">
            <span class="seg-blob" aria-hidden="true"></span>
            <button type="button" class="filter-tab active" role="tab" data-filter-cat="all" aria-selected="true">{esc(f'全部 ({len(products)})', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" role="tab" data-filter-cat="chatgpt" aria-selected="false">{esc('ChatGPT', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" role="tab" data-filter-cat="gemini" aria-selected="false">{esc('Gemini Ultra', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" role="tab" data-filter-cat="claude" aria-selected="false">{esc('Claude API', lang)}</button>
            <button type="button" class="filter-tab notranslate" translate="no" role="tab" data-filter-cat="codex" aria-selected="false">{esc('Codex 接码', lang)}</button>
          </div>
          <div class="catalog-toolbar-right">
            <button type="button" class="toolbar-toggle-btn" id="catalog-instock-only" aria-pressed="false">{esc('仅看现货', lang)}</button>
            <div class="view-switch" role="group" aria-label="{esc('目录展示方式', lang)}">
              <button type="button" class="view-switch-btn active" data-catalog-view="cards" aria-pressed="true">{esc('卡片', lang)}</button>
              <button type="button" class="view-switch-btn" data-catalog-view="table" aria-pressed="false">{esc('比价表', lang)}</button>
            </div>
            <div class="search-box">
              <input id="catalog-search" type="search" placeholder="{esc('搜索 Plus、Pro 20x、Gemini...', lang)}" aria-label="{esc('搜索商品', lang)}">
            </div>
          </div>
        </div>

        <div class="catalog-meta-bar">
          <span class="catalog-trust-note">{UI_SVGS['shield']}<span>{esc('本站作实时比价与避坑核对，点击「去下单 ↗」将跳转合作站 vipai.pro 自动发卡结算，支持游客查单。', lang)}</span></span>
          <span class="catalog-count" id="catalog-count" aria-live="polite" data-tmpl="{esc('共显示 {n} 款规格', lang)}">{esc(f'共显示 {len(products)} 款规格', lang)}</span>
        </div>

        <div class="product-grid" id="catalog-grid">
          {cards_html}
          {helper_card_html}
          <div id="catalog-empty" class="empty-state" style="display:none">
            <p style="margin:0 0 12px">{esc('没有匹配到对应规格，试试清空筛选条件或直接访问 vipai.pro 全店查看。', lang)}</p>
            <button type="button" class="btn btn-soft btn-sm" id="catalog-reset-btn">{esc('清空筛选，显示全部', lang)}</button>
          </div>
        </div>

        <div class="catalog-table-panel" id="catalog-table-panel" hidden>
          <p class="table-scroll-hint">{esc('← 左右滑动查看库存、适用条件与下单按钮 →', lang)}</p>
          <div class="table-wrap" id="compare">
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
      </div>
    </section>

    <section class="section" id="flow">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('3 步完成直充 · 透明可验保障', lang)}</h2>
            <p>{esc('公开写清区服与边界，免折腾海外信用卡，全程支持游客查单与活人售后。', lang)}</p>
          </div>
        </div>
        <div class="steps-grid">
          <div class="step-card">
            <span class="step-num">01</span>
            <h3>{esc('核对账号状态选对规格', lang)}</h3>
            <p>{esc('确认账号是 Free 无订阅新号还是菲区老号续费，避开跨区冲突，按需挑选 Plus / Pro、Gemini、Claude API 或接码。', lang)}</p>
          </div>
          <div class="step-card">
            <span class="step-num">02</span>
            <h3>{esc('跳转 vipai.pro 结算自动发货', lang)}</h3>
            <p>{esc('点击「去下单 ↗」直达合作站对应商品页，核对实时售价并填写接收邮箱支付，系统按说明自动发放卡密或交付指引。', lang)}</p>
          </div>
          <div class="step-card">
            <span class="step-num">03</span>
            <h3>{esc('游客查单与官网生效验收', lang)}</h3>
            <p>{esc('保存订单号随时在游客查单页查看进度，完成后登录对应官网核对套餐与到期时间；遇异常直接联系站内客服核查。', lang)}</p>
          </div>
        </div>
        <div class="flow-trust-bar" id="trust">
          <div class="flow-trust-pill">
            <span class="flow-trust-ico">{UI_SVGS['shield']}</span>
            <div>
              <strong>{esc('正规渠道 · 远离黑卡', lang)}</strong>
              <span>{esc('清晰区分菲区、智利与美区礼品卡，降低风控概率。', lang)}</span>
            </div>
          </div>
          <div class="flow-trust-pill">
            <span class="flow-trust-ico">{UI_SVGS['bolt']}</span>
            <div>
              <strong>{esc('实时同步 · 自动发货', lang)}</strong>
              <span>{esc('同步 vipai.pro 公开目录，库存状态与价格透明。', lang)}</span>
            </div>
          </div>
          <div class="flow-trust-pill">
            <span class="flow-trust-ico">{UI_SVGS['search']}</span>
            <div>
              <strong>{esc('游客查单 · 进度可验', lang)}</strong>
              <span>{esc('保留订单号与邮箱即可随时查卡密与交付进度。', lang)}</span>
            </div>
          </div>
          <div class="flow-trust-pill">
            <span class="flow-trust-ico">{UI_SVGS['chat']}</span>
            <div>
              <strong>{esc('活人售后 · 频道补货', lang)}</strong>
              <span>{esc('异常直连 Telegram 客服，缺货补货同步 @vipaipro。', lang)}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="agents">
      <div class="container">
        <div class="agent-strip">
          <div class="agent-strip-copy">
            <h2>{esc('需要下载正版 AI 编程与桌面 Agent？', lang)}</h2>
            <p>{esc(f'收录 {len(guides_cfg.get("agents", []))} 个全球主流 AI Agent 官方正版网址与下载页，避开山寨安装包并一键衔接配套订阅或 API。', lang)}</p>
          </div>
          <div class="agent-strip-icons">{agent_pills_html}</div>
          <a class="btn btn-primary" href="{url_for('/agents/', lang)}">{esc(f'浏览全部 {len(guides_cfg.get("agents", []))} 个官网 →', lang)}</a>
        </div>
      </div>
    </section>

    <section class="section" id="guides">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('高频报错排查与购前避坑指南', lang)}</h2>
            <p>{esc('遇到银行卡被拒、不知道怎么原号续费或游客查单？先花 1 分钟看清再下单。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/guides/', lang)}">{esc(f'查看全部 {len(guides_cfg["guides"])} 篇指南 →', lang)}</a>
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
    home_url = base_url.rstrip("/") + url_for("/", lang)
    website_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "@id": base_url.rstrip("/") + "/#website",
        "name": t("AI 极速补给站 · acyg.cc 直充导购目录", lang),
        "url": home_url,
        "inLanguage": "zh-Hant" if lang == "zh-TW" else "zh-Hans",
        "publisher": {"@id": base_url.rstrip("/") + "/#organization"},
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{home_url}?q={{search_term_string}}#catalog",
            "query-input": "required name=search_term_string",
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
            for f in home_faqs
        ],
    }

    return render_shell(
        lang=lang,
        rel_path="/",
        title=f"AI 极速补给站｜ChatGPT Plus ¥{plus_min}起·Gemini·Claude API｜acyg.cc",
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
    in_stock_cnt = sum(1 for p in group_products if p["stock_code"] != "out_of_stock")
    prices = [p["price_val"] for p in group_products if p["price_val"] > 0]
    if prices:
        p_min = f"{int(min(prices))}" if min(prices).is_integer() else f"{min(prices):.2f}"
        p_max = f"{int(max(prices))}" if max(prices).is_integer() else f"{max(prices):.2f}"
        price_range_str = f"¥{p_min}" if p_min == p_max else f"¥{p_min}–¥{p_max}"
    else:
        price_range_str = "以结算页为准"
    hub_fact_summary = (
        f"截至 {updated_date}，{hub['nav_label']} 共收录 {len(group_products)} 款规格"
        f"（当前 {in_stock_cnt}/{len(group_products)} 款现货可拍），参考价区间 {price_range_str}，"
        f"全程免海外信用卡、支持游客查单与自动发货。"
    )
    hub_cmp_rows = []
    for p in group_products:
        p_cls, p_txt, _ = stock_badge(p["stock_code"], lang)
        hub_cmp_rows.append(
            f"""<tr>
              <td><a href="{url_for(f'/p/{p["clean_slug"]}/', lang)}"><strong>{esc(p['title'], lang)}</strong></a></td>
              <td>{esc(p['official_hint'], lang)}</td>
              <td><strong>¥{p['price_display']}</strong></td>
              <td><span class="pill {p_cls}">{esc(p_txt, lang)}</span></td>
              <td>{esc(' / '.join(p['chips']), lang)}</td>
              <td><a class="btn btn-soft btn-sm" href="{html.escape(p['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">{esc('去下单', lang)}</a></td>
            </tr>"""
        )
    cards_html = "".join(render_product_card(p, lang, eager=(idx < 3)) for idx, p in enumerate(group_products))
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
            <div class="notice-box" style="margin:0 0 18px;font-size:13.5px">
              <strong>{esc('核心行情速览：', lang)}</strong>{esc(hub_fact_summary, lang)}
            </div>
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
          <h2>{esc('规格参数与适用条件速查表', lang)}</h2>
          <div class="table-wrap" style="margin:12px 0 22px">
            <table class="cmp-table">
              <thead>
                <tr>
                  <th>{esc('商品规格', lang)}</th>
                  <th>{esc('官方档位', lang)}</th>
                  <th>{esc('同步参考价', lang)}</th>
                  <th>{esc('库存状态', lang)}</th>
                  <th>{esc('核心条件', lang)}</th>
                  <th>{esc('直达', lang)}</th>
                </tr>
              </thead>
              <tbody>{''.join(hub_cmp_rows)}</tbody>
            </table>
          </div>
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
        title=f"{hub['title']}｜acyg.cc",
        meta_desc=hub["meta_description"],
        base_url=base_url,
        active_nav=hub["slug"],
        body_html=body,
        json_lds=[crumb_ld, item_list, faq_ld],
        updated_date=updated_date,
    )


def _product_faqs(p: dict[str, Any]) -> list[dict[str, str]]:
    title = p["title"]
    summary = p["summary"]
    group = p["group"]
    faqs: list[dict[str, str]] = []

    if group == "claude":
        faqs.append(
            {
                "q": f"购买「{title}」后可以登录 claude.ai 官方网页版吗？",
                "a": "不能。该商品是满血 API 中转额度，通过 Base URL + API Key 接入 Claude Code、Cursor、Windsurf、Zed、Cherry Studio 等客户端按实际 Token 消耗计费，优势是免海外卡且彻底规避 Anthropic 官方封号。",
            }
        )
    elif group == "codex":
        faqs.append(
            {
                "q": f"「{title}」需要提供我的 OpenAI 账号密码吗？",
                "a": "不需要。付款后系统自动发放专属激活卡密或邀请指引，按订单说明自助操作即可完成验证或点数领取，全程不索取主账号密码。",
            }
        )
    elif "仅限菲区" in title or "仅限菲区" in summary:
        faqs.append(
            {
                "q": "不是菲区 20x 的老号或者 Free 新号可以拍这个规格吗？",
                "a": "不可以。本规格仅限已有菲区 Pro 20x 订阅且在到期前 3 天内的账号续费；如果是 Free 新号或 Plus/5x 升级，请改选「ChatGPT Pro 20x · 菲区 / 新开 升级」或对应区服的新开规格。",
            }
        )
    elif "Free" in summary or "Free" in title:
        faqs.append(
            {
                "q": "当前账号还有未到期的 Plus/Pro 订阅，可以直接拍吗？",
                "a": "建议不要直接拍。该规格要求账号处于 Free 无订阅状态，如果原账号有未到期订阅，等当前周期自然结束退回 Free 后再下单即可无缝保留历史聊天与自定义配置。",
            }
        )
    elif group == "gemini":
        faqs.append(
            {
                "q": "开通 Gemini Ultra 提示所在地区不支持怎么办？",
                "a": "请先切换至美国等支持地区的干净网络节点，并确认目标 Google 账号未绑定非支持地区的旧付款资料；本规格走美区 iOS 礼品卡质保订阅通道，免自备海外信用卡。",
            }
        )
    else:
        faqs.append(
            {
                "q": f"拍「{title}」会丢失原来的聊天记录和自定义配置吗？",
                "a": "不会。订阅开通或到期后原号续费均保留原有对话历史与配置；下单前只需确认当前账号订阅状态与商品页说明一致即可。",
            }
        )

    if p["stock_code"] == "out_of_stock":
        faqs.append(
            {
                "q": "当前显示暂时缺货，什么时候补货？",
                "a": "库存实时同步自合作直充站 vipai.pro，热销档位补货后会第一时间在 Telegram 频道 @vipaipro 通知；如急用也可先参考下方同系列现货替代规格。",
            }
        )
    else:
        faqs.append(
            {
                "q": "没有海外信用卡（国内双币卡被拒）能顺利买这款吗？",
                "a": "可以。点击「去下单」前往 vipai.pro 即可直接结算，无需自己折腾海外信用卡或高手续费虚拟卡，付款后按商品说明自动发货。",
            }
        )

    faqs.append(
        {
            "q": "付款后在哪里查订单进度、卡密和售后？",
            "a": "付款成功后请妥善保存订单号与下单邮箱，随时可在 vipai.pro 游客订单查询页查看发货状态与卡密；如遇激活疑问或售后核验，直接凭订单号联系页面公布的 Telegram 在线客服即可。",
        }
    )
    return faqs


def _pick_product_guides(p: dict[str, Any], guides_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    guides = guides_cfg.get("guides", [])
    by_slug = {g["slug"]: g for g in guides}
    preferred: list[str] = []
    title_l = p["title"].lower()
    if p["group"] == "chatgpt":
        if "续费" in p["title"] or "续费" in p["summary"]:
            preferred.append("chatgpt-plus-renew")
        if "pro" in title_l:
            preferred.append("chatgpt-pro-5x-20x-50x-compare")
        preferred.extend(["card-declined", "chatgpt-plus-china-guide", "guest-order-check"])
    elif p["group"] == "gemini":
        preferred.extend(["gemini-region-fix", "chatgpt-vs-claude-vs-gemini", "guest-order-check"])
    elif p["group"] == "claude":
        preferred.extend(["claude-code-api-relay-guide", "claude-ban-check-prevent", "cursor-vs-claude-code-vs-codex"])
    elif p["group"] == "codex":
        preferred.extend(["codex-sms-verify-guide", "openai-phone-verify-failed", "codex-vs-plus-vs-api"])
    else:
        preferred.extend(["card-declined", "guest-order-check", "chatgpt-vs-claude-vs-gemini"])

    picked: list[dict[str, Any]] = []
    for slug in preferred:
        g = by_slug.get(slug)
        if g and g not in picked:
            picked.append(g)
        if len(picked) >= 3:
            break
    if len(picked) < 3:
        for g in guides:
            if g not in picked:
                picked.append(g)
            if len(picked) >= 3:
                break
    return picked


def render_product_page(
    p: dict[str, Any],
    all_products: list[dict[str, Any]],
    guides_cfg: dict[str, Any],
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

    # Prefer in-stock alternatives (especially critical when current SKU is out_of_stock)
    in_stock_same = [x for x in all_products if x["id"] != p["id"] and x["group"] == p["group"] and x["stock_code"] != "out_of_stock"]
    in_stock_other = [x for x in all_products if x["id"] != p["id"] and x["group"] != p["group"] and x["stock_code"] != "out_of_stock"]
    rest_same = [x for x in all_products if x["id"] != p["id"] and x["group"] == p["group"] and x["stock_code"] == "out_of_stock"]
    related_pool = (in_stock_same + in_stock_other + rest_same) if p["stock_code"] == "out_of_stock" else (in_stock_same + rest_same + in_stock_other)
    related: list[dict[str, Any]] = []
    for item in related_pool:
        if item not in related:
            related.append(item)
        if len(related) >= 3:
            break
    related_html = "".join(render_product_card(x, lang) for x in related)

    prod_guides = _pick_product_guides(p, guides_cfg)
    prod_guides_html = "".join(
        f"""<article class="guide-card">
          <span class="guide-tag">{esc(g['tag'], lang)}</span>
          <h3><a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc(g['title'], lang)}</a></h3>
          <p>{esc(g['summary'], lang)}</p>
          <a href="{url_for(f'/guide/{g["slug"]}/', lang)}">{esc('查看避坑攻略 →', lang)}</a>
        </article>"""
        for g in prod_guides
    )

    prod_faqs = _product_faqs(p)
    faq_html = "".join(
        f"""<details class="faq-item">
          <summary>{esc(f['q'], lang)}</summary>
          <div class="faq-answer">{esc(f['a'], lang)}</div>
        </details>"""
        for f in prod_faqs
    )

    img_block = (
        f'<img src="{html.escape(product_image_src(p["img_url"]), quote=True)}" alt="{esc(p["title"], lang)}" width="1000" height="1000" fetchpriority="high" decoding="async">'
        if p["img_url"]
        else f'<div class="thumb-fallback" style="position:static;height:100%">{esc(p["title"], lang)}</div>'
    )

    is_oos = p["stock_code"] == "out_of_stock"
    cta_text = "去 vipai.pro 查看实时补货" if is_oos else "立即前往 vipai.pro 自动发货下单"
    oos_banner = (
        f"""<div class="warn-box" style="margin:12px 0 14px">
          <strong>{esc('当前暂时缺货：', lang)}</strong>{esc('建议加入 @vipaipro 频道接收第一时间补货提醒，或先查看下方现货替代规格。', lang)}
        </div>"""
        if is_oos
        else ""
    )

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
          {oos_banner}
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
            <a class="btn btn-tg btn-lg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('进频道蹲补货/优惠' if is_oos else '进频道看补货/优惠', lang)}</a>
          </div>
          <div class="trust-strip">
            <a href="{html.escape(with_utm(GUEST_ORDERS_URL, f'sku_trust_{p["clean_slug"]}'), quote=True)}" target="_blank" rel="noopener">🔎 {esc('游客订单查询', lang)}</a>
            <a href="{html.escape(with_utm(AFTER_SALES_URL, f'sku_trust_{p["clean_slug"]}'), quote=True)}" target="_blank" rel="noopener">🛡️ {esc('售后保障说明', lang)}</a>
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
        <div class="section-head">
          <div><h2>{esc('购前常见疑问 FAQ', lang)}</h2></div>
          <a class="btn btn-outline btn-sm" href="{url_for('/tools/', lang)}">{esc('省钱算账 / 报错诊断 →', lang)}</a>
        </div>
        <div class="faq-list">{faq_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div><h2>{esc('现货热门替代规格' if is_oos else '同系列热门替代规格', lang)}</h2></div>
        </div>
        <div class="product-grid">{related_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('下单前建议顺手看这 3 篇攻略', lang)}</h2>
            <p>{esc('核对续费窗口、防封要点与游客查单验收，少走弯路。', lang)}</p>
          </div>
          <a class="btn btn-outline btn-sm" href="{url_for('/guides/', lang)}">{esc('全部避坑指南 →', lang)}</a>
        </div>
        <div class="guide-grid">{prod_guides_html}</div>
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
        # No "category": own group labels (e.g. "ChatGPT 订阅") are not in
        # Google's product taxonomy and GSC flags them as invalid values
        # (2026-12-29). The field is optional; Google auto-categorizes.
        "brand": {"@type": "Brand", "name": t("AI 极速补给站", lang)},
        "offers": {
            "@type": "Offer",
            "url": p["vipai_url"],
            "priceCurrency": "CNY",
            "price": f"{p['price_val']:.2f}",
            "priceValidUntil": valid_until,
            "availability": schema_avail,
            "seller": {"@id": base_url.rstrip("/") + "/#organization"},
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
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": t(f["q"], lang),
                "acceptedAnswer": {"@type": "Answer", "text": t(f["a"], lang)},
            }
            for f in prod_faqs
        ],
    }

    mobile_bar = f"""
    <div class="mobile-buy-bar" aria-label="{esc('移动端快捷下单栏', lang)}">
      <div class="mobile-buy-price">
        <strong>¥{p['price_display']}</strong>
        <small>{esc(pill_text, lang)} · {esc('以 vipai.pro 为准', lang)}</small>
      </div>
      <a class="btn btn-primary" href="{html.escape(p['vipai_buy_url'], quote=True)}" target="_blank" rel="noopener">{esc('查看补货' if is_oos else '立即去下单 →', lang)}</a>
    </div>"""

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title=f"{p['title']}（¥{p['price_display']}）｜acyg.cc",
        meta_desc=f"{p['title']} 实时参考价 ¥{p['price_display']}，{p['summary']}。查看完整适用条件、续费说明并直达 vipai.pro 自动发货下单。",
        base_url=base_url,
        active_nav=hub_slug or "home",
        body_html=body,
        json_lds=[product_ld, crumb_ld, faq_ld],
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
    word_count = len(guide["quick_answer"])
    for sec in guide["sections"]:
        blocks = [f"<h2>{esc(sec['h2'], lang)}</h2>"]
        for para in sec.get("paragraphs", []):
            word_count += len(para)
            blocks.append(f"<p>{esc(para, lang)}</p>")
        if sec.get("list"):
            for li in sec["list"]:
                word_count += len(li)
            items = "".join(f"<li>{esc(li, lang)}</li>" for li in sec["list"])
            blocks.append(f"<ul>{items}</ul>")
        sections_html.append("\n".join(blocks))
    read_mins = max(1, round(word_count / 360))
    hub_slug = guide["related_group"] if guide["related_group"] in {"chatgpt", "gemini", "claude", "codex"} else ""
    hub_meta_link = (
        f'<span>·</span><a href="{url_for(f"/{hub_slug}/", lang)}">{esc(group_label(hub_slug, lang) + "专区 →", lang)}</a>'
        if hub_slug
        else ""
    )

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

    same_group = [g for g in all_guides if g["slug"] != guide["slug"] and g.get("related_group") == guide.get("related_group")]
    diff_group = [g for g in all_guides if g["slug"] != guide["slug"] and g.get("related_group") != guide.get("related_group")]
    other_guides = (same_group[:2] + diff_group[:2])[:3]
    if len(other_guides) < 3:
        other_guides += [g for g in all_guides if g["slug"] != guide["slug"] and g not in other_guides][: 3 - len(other_guides)]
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
          <h1 style="margin:10px 0 10px;font-size:clamp(22px,3vw,30px);color:var(--accent-dark);line-height:1.3">{esc(guide['title'], lang)}</h1>
          <div class="article-meta">
            <span>{esc(f'更新于 {updated_date}', lang)}</span>
            <span>·</span>
            <span>{esc(f'约 {read_mins} 分钟读完', lang)}</span>
            {hub_meta_link}
          </div>
          <div class="notice-box">
            <strong>{esc('一句话结论：', lang)}</strong>{esc(guide['quick_answer'], lang)}
          </div>
          {''.join(sections_html)}
          <div class="hero-cta" style="margin-top:20px">
            <a class="btn btn-primary" href="#guide-products">{esc('直接看对应在售直充商品', lang)}</a>
            <a class="btn btn-soft" href="{url_for('/tools/', lang)}#error-diag">{esc('3 秒报错诊断 / 算账器', lang)}</a>
            <a class="btn btn-tg" href="{TG_CHANNEL_URL}" target="_blank" rel="noopener">{esc('关注 @vipaipro 每日更新', lang)}</a>
            <button type="button" class="btn btn-outline" data-copy-link data-copy-done="{esc('已复制链接，可直接发群', lang)}">📋 {esc('复制攻略链接', lang)}</button>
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
        "author": {"@id": base_url.rstrip("/") + "/#organization"},
        "publisher": {"@id": base_url.rstrip("/") + "/#organization"},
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
            {"@type": "ListItem", "position": 2, "name": t("避坑指南", lang), "item": base_url.rstrip("/") + url_for("/guides/", lang)},
            {"@type": "ListItem", "position": 3, "name": t(guide["title"], lang), "item": canon_page},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title=f"{guide['title']}｜acyg.cc",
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
    usd_rate = USD_TO_CNY_RATE

    def pack_calc(pid: int, official_usd: float, reason: str, fallback_idx: int = 0) -> dict[str, Any]:
        p = by_id.get(pid) or products[min(fallback_idx, len(products) - 1)]
        off_cny = int(round(official_usd * usd_rate))
        act_cny = p["price_val"]
        diff = off_cny - act_cny
        if diff >= 10:
            save_text = t(f"约省 ¥{int(round(diff))}/月", lang)
        elif diff >= 0:
            save_text = t("免外币卡损", lang)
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

    plus_p = sku_price_str(products, 1, "136")
    claude_p = sku_price_str(products, 16, "120")
    sms_p = sku_price_str(products, 14, "9.90")

    diag_data = {
        "card_declined": {
            "title": t("诊断结果：Stripe 拦截了国内发卡行 BIN 或风控虚拟卡", lang),
            "cause": t("OpenAI 网页端会交叉校验发卡地、账单邮编与当前出口 IP，国内双币卡和公共虚拟卡段几乎必拒。", lang),
            "steps": [
                t("立刻停止短时间反复重试（连续失败 3 次以上会触发 24 小时冷却）。", lang),
                t(f"不要再花冤枉钱办高手续费虚拟卡，改走菲区直充月卡（¥{plus_p} 起）或美区 iOS 礼品卡内购。", lang),
                t("确认账号当前处于 Free 无订阅状态，再前往下单站自动发货激活。", lang),
            ],
            "guideUrl": url_for("/guide/card-declined/", lang),
            "buyUrl": buy_of(1, "card_declined"),
            "buyLabel": t(f"看免卡直充方案（¥{plus_p} 起）→", lang),
        },
        "phone_verify": {
            "title": t("诊断结果：命中 VoIP 虚拟号拦截或高风险共享节点 IP", lang),
            "cause": t("Google Voice、TextNow 及公开免费接码站号码已被 OpenAI 拉黑，高风险共享 IP 也会直接抛出 verify failed。", lang),
            "steps": [
                t("切换到低共享、干净的美国/海外节点，打开全新浏览器无痕窗口登录。", lang),
                t("若刚刚频繁点击发送验证码，先静置 15–30 分钟解除冷却。", lang),
                t(f"使用专用一次性美国实体段接码（¥{sms_p}），粘贴纯数字号码（勿重复加 +1）。", lang),
            ],
            "guideUrl": url_for("/guide/openai-phone-verify-failed/", lang),
            "buyUrl": buy_of(14, "phone_verify"),
            "buyLabel": t(f"去拿自助美国接码（¥{sms_p}）→", lang),
        },
        "claude_ban": {
            "title": t("诊断结果：触发 Anthropic 账号风控封禁（Account Disabled）", lang),
            "cause": t("共享机场 IP 连坐、频繁跨地区切换节点、或虚拟卡 BIN 异常，导致 Anthropic 后台自动封号。", lang),
            "steps": [
                t("先检查注册邮箱里的封禁通知并按真实个人开发用途提交一次申诉（切忌刷单）。", lang),
                t("不要在同 IP、同设备上立刻重买官方网页号，极大概率几小时内再次连坐。", lang),
                t(f"开发与客户端使用直接切换「Claude API 满血中转 $100 额度（¥{claude_p}）」，彻底告别封号。", lang),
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
    usd_rate = USD_TO_CNY_RATE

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

    calc_default = calc_data["daily:cheap"]
    diag_default = diag_data["card_declined"]
    diag_default_steps = "".join(f"<li>{html.escape(s)}</li>" for s in diag_default["steps"])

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
              <a class="btn btn-soft" href="#screenshot-redact">{esc('报错截图本地打码', lang)}</a>
              <a class="btn btn-soft" href="{url_for('/errors/', lang)}">{esc('30 条英文报错库', lang)}</a>
              <a class="btn btn-soft" href="{url_for('/status/', lang)}">{esc('官方实时状态', lang)}</a>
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
            <div class="quiz-group">
              <span class="quiz-label">{esc('1. 你的主要使用强度？', lang)}</span>
              <div class="quiz-options">
                <button type="button" class="quiz-btn selected" data-calc-level="daily" aria-pressed="true">{esc('轻度日常 / 办公写作', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-level="dev" aria-pressed="false">{esc('独立开发 / 高频写代码', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-level="heavy" aria-pressed="false">{esc('极限并发 / 多项目 Agent', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-level="multi" aria-pressed="false">{esc('超长文档 / 多模态视频', lang)}</button>
              </div>
            </div>
            <div class="quiz-group">
              <span class="quiz-label">{esc('2. 你的付费与防封偏好？', lang)}</span>
              <div class="quiz-options">
                <button type="button" class="quiz-btn selected" data-calc-pref="cheap" aria-pressed="true">{esc('追求最低月成本（菲区/智利）', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-pref="apple" aria-pressed="false">{esc('偏爱苹果官方内购账单（美区礼品卡）', lang)}</button>
                <button type="button" class="quiz-btn" data-calc-pref="api" aria-pressed="false">{esc('怕封号 / 优先按量 API 额度', lang)}</button>
              </div>
            </div>
          </div>
          <div class="quiz-result" aria-live="polite">
            <span class="pill pill-in">{esc('实时算账推荐', lang)}</span>
            <h3 id="calc-title">{html.escape(calc_default['title'])}</h3>
            <div class="calc-metrics">
              <div class="calc-metric">
                <small>{esc('官方美金折算', lang)}</small>
                <strong id="calc-official">{html.escape(calc_default['officialCny'])}</strong>
              </div>
              <div class="calc-metric">
                <small>{esc('同步渠道实付', lang)}</small>
                <strong id="calc-actual">{html.escape(calc_default['actualCny'])}</strong>
              </div>
              <div class="calc-metric is-save">
                <small>{esc('差价优势', lang)}</small>
                <strong id="calc-save">{html.escape(calc_default['saveText'])}</strong>
              </div>
            </div>
            <p id="calc-reason">{html.escape(calc_default['reason'])}</p>
            <div class="hero-cta">
              <a id="calc-buy" class="btn btn-primary" href="{html.escape(calc_default['buyUrl'], quote=True)}" target="_blank" rel="noopener">{esc('直达下单站核验实时价 →', lang)}</a>
              <a id="calc-detail" class="btn btn-outline" href="{html.escape(calc_default['detailUrl'], quote=True)}">{esc('看规格与适用条件', lang)}</a>
            </div>
            <div class="tool-share-row">
              <button type="button" class="btn btn-soft btn-sm" id="calc-export-png" data-done="{esc('已保存对比图 PNG', lang)}">{esc('生成对比图 PNG（发群/知乎）', lang)}</button>
              <button type="button" class="btn btn-soft btn-sm" id="calc-copy-share" data-done="{esc('已复制组合分享链接', lang)}">{esc('复制当前组合链接', lang)}</button>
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
            <button type="button" class="diag-btn selected" data-diag-key="card_declined" aria-pressed="true">{esc('Your card was declined / 银行卡被拒', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="phone_verify" aria-pressed="false">{esc("We couldn't verify your phone number / 接码失败", lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="claude_ban" aria-pressed="false">{esc('Your account has been disabled / Claude 封号', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="downgrade" aria-pressed="false">{esc('ChatGPT 突然变笨 / 不联网不调工具（降智）', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="gemini_region" aria-pressed="false">{esc('Gemini 提示所在地区暂不支持', lang)}</button>
            <button type="button" class="diag-btn" data-diag-key="renew_old" aria-pressed="false">{esc('老号到期想续费 / 怕丢历史对话和 GPTs', lang)}</button>
          </div>
          <div class="quiz-result" style="margin-top:0" aria-live="polite">
            <h3 id="diag-title">{html.escape(diag_default['title'])}</h3>
            <div class="notice-box" style="margin:8px 0 12px">
              <strong>{esc('根因判定：', lang)}</strong><span id="diag-cause">{html.escape(diag_default['cause'])}</span>
            </div>
            <strong>{esc('建议排查步骤：', lang)}</strong>
            <ul class="diag-steps" id="diag-steps">{diag_default_steps}</ul>
            <div class="hero-cta">
              <a id="diag-guide" class="btn btn-outline" href="{html.escape(diag_default['guideUrl'], quote=True)}">{esc('阅读完整图文排障攻略', lang)}</a>
              <a id="diag-buy" class="btn btn-primary" href="{html.escape(diag_default['buyUrl'], quote=True)}" target="_blank" rel="noopener">{html.escape(diag_default['buyLabel'])}</a>
              <a class="btn btn-soft" href="{url_for('/errors/', lang)}">{esc('查看全部 30 条英文报错库 →', lang)}</a>
              <a class="btn btn-soft" href="{url_for('/status/', lang)}">{esc('查官方是否宕机 →', lang)}</a>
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
          <table class="cmp-table">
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

    <section class="section" id="screenshot-redact">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('工具 4：AI 报错 / 账单截图纯本地打码脱敏器', lang)}</h2>
            <p>{esc('发 V2EX、Linux.do、小红书或 TG 群求助前，3 秒遮住邮箱、银行卡后四位与订单号；100% 浏览器本地 Canvas 处理，图片绝不上传服务器。', lang)}</p>
          </div>
        </div>
        <div class="tool-panel redact-panel">
          <div class="redact-toolbar">
            <label class="btn btn-primary btn-sm" for="redact-file-input">{esc('选择截图（或直接 Ctrl/Cmd+V 粘贴）', lang)}</label>
            <input id="redact-file-input" type="file" accept="image/png,image/jpeg,image/webp" hidden>
            <div class="redact-mode-group" role="group" aria-label="{esc('打码样式', lang)}">
              <button type="button" class="btn btn-soft btn-sm active" data-redact-mode="pixel" aria-pressed="true">{esc('马赛克模糊', lang)}</button>
              <button type="button" class="btn btn-soft btn-sm" data-redact-mode="solid" aria-pressed="false">{esc('深色实心遮挡', lang)}</button>
            </div>
            <button type="button" class="btn btn-soft btn-sm" id="redact-undo" disabled>{esc('撤销上一步', lang)}</button>
            <button type="button" class="btn btn-soft btn-sm" id="redact-clear" disabled>{esc('还原原图', lang)}</button>
            <button type="button" class="btn btn-outline btn-sm" id="redact-download" disabled>{esc('导出脱敏 PNG', lang)}</button>
          </div>
          <div class="redact-stage" id="redact-stage">
            <p class="redact-placeholder" id="redact-placeholder">{esc('点击上方按钮选图、拖入截图，或直接按 Ctrl/Cmd + V 粘贴剪贴板截图；在图上按住拖动框选即可打码。', lang)}</p>
            <canvas id="redact-canvas" hidden></canvas>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="embed-widget">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('工具 5：免费嵌入小组件（欢迎博客、教程站与导航站引用）', lang)}</h2>
            <p>{esc('一行 iframe 代码把「AI 订阅算账 & 高频报错速查」嵌进你的文章或侧边栏，零依赖、响应式自适应且免登录。', lang)}</p>
          </div>
        </div>
        <div class="kit-grid">
          <div class="kit-card">
            <h3>{esc('一键复制嵌入代码', lang)}</h3>
            <p class="kit-sub">{esc('支持 Markdown / WordPress / Ghost / Astro / 任意静态博客直接粘贴。', lang)}</p>
            <div class="kit-row">
              <div class="kit-label">{esc('iframe 代码', lang)}</div>
              <div class="kit-content">
                <div class="kit-value kit-code notranslate" translate="no">&lt;iframe src=&quot;{html.escape(base_url.rstrip('/') + url_for('/embed/', lang), quote=True)}&quot; width=&quot;100%&quot; height=&quot;440&quot; style=&quot;border:0;border-radius:18px;max-width:560px&quot; loading=&quot;lazy&quot; title=&quot;AI Subscription Calculator &amp; Error Lookup&quot;&gt;&lt;/iframe&gt;</div>
                <button type="button" class="btn btn-soft btn-sm copy-inline-btn" data-copy-text="&lt;iframe src=&quot;{html.escape(base_url.rstrip('/') + url_for('/embed/', lang), quote=True)}&quot; width=&quot;100%&quot; height=&quot;440&quot; style=&quot;border:0;border-radius:18px;max-width:560px&quot; loading=&quot;lazy&quot; title=&quot;AI Subscription Calculator &amp; Error Lookup&quot;&gt;&lt;/iframe&gt;" data-copy-done="{esc('已复制嵌入代码', lang)}">{esc('复制', lang)}</button>
              </div>
            </div>
            <div class="hero-cta" style="margin-top:14px">
              <a class="btn btn-soft btn-sm" href="{url_for('/embed/', lang)}" target="_blank" rel="noopener">{esc('新窗口打开小组件预览 ↗', lang)}</a>
              <a class="btn btn-outline btn-sm" href="{url_for('/links/', lang)}">{esc('申请友链互换 →', lang)}</a>
            </div>
          </div>
          <div class="kit-card embed-preview-card">
            <iframe src="{url_for('/embed/', lang)}" width="100%" height="420" style="border:0;border-radius:16px;display:block" loading="lazy" title="{esc('AI 订阅算账与报错速查嵌入组件预览', lang)}"></iframe>
          </div>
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
        title="AI 订阅省钱算账器 & 报错降智诊断台｜acyg.cc",
        meta_desc="免费在线工具：10 秒对比 ChatGPT Plus/Pro、Gemini Ultra 与 Claude API 真实月成本，以及 Your card was declined、接码失败、Claude 封号与 ChatGPT 降智交互排查。",
        base_url=base_url,
        active_nav="tools",
        body_html=body,
        json_lds=[app_ld, faq_ld, crumb_ld],
        updated_date=updated_date,
        extra_script=extra_js,
    )

def render_links_page(
    links_cfg: dict[str, Any],
    products: list[dict[str, Any]],
    lang: str,
    base_url: str,
    updated_date: str,
) -> str:
    rel_path = "/links/"
    profile = links_cfg.get("site_profile") or {}
    partners = links_cfg.get("partner_links") or []
    rules = links_cfg.get("exchange_rules") or []

    site_name = str(profile.get("name") or "AI 极速补给站")
    site_url = str(profile.get("url") or base_url.rstrip("/") + "/")
    tools_url = str(profile.get("tools_url") or base_url.rstrip("/") + "/tools/")
    agents_url = str(profile.get("agents_url") or base_url.rstrip("/") + "/agents/")
    logo_url = str(profile.get("logo") or base_url.rstrip("/") + "/assets/favicon.svg")
    og_url = str(profile.get("og_image") or base_url.rstrip("/") + "/assets/og-card.png")
    short_desc = str(profile.get("short_desc") or "")
    tools_desc_zh = str(profile.get("tools_desc_zh") or "")
    tools_desc_en = str(profile.get("tools_desc_en") or "")
    backlink_html = str(profile.get("backlink_html") or "")

    partner_cards_parts: list[str] = []
    for item in partners:
        host = item["url"].split("//", 1)[-1].split("/", 1)[0].split("?", 1)[0]
        partner_cards_parts.append(
            f"""<article class="link-card">
              <div class="link-card-head">
                <span class="guide-tag">{esc(item.get('tag', '合作站点'), lang)}</span>
                <span class="agent-domain notranslate" translate="no">{html.escape(host)}</span>
              </div>
              <h3><a href="{html.escape(item['url'], quote=True)}" target="_blank" rel="noopener">{esc(item['name'], lang)}</a></h3>
              <p>{esc(item['desc'], lang)}</p>
              <a class="link-card-foot" href="{html.escape(item['url'], quote=True)}" target="_blank" rel="noopener">{esc('访问站点 ↗', lang)}</a>
            </article>"""
        )

    partner_cards_parts.append(
        f"""<article class="link-card link-card-cta">
          <div class="link-card-head">
            <span class="guide-tag">{esc('虚位以待', lang)}</span>
            <span class="agent-domain">{esc('开放互换', lang)}</span>
          </div>
          <h3>{esc('申请互换友链 / 导航收录', lang)}</h3>
          <p>{esc('欢迎 AI 工具导航、开发者博客、效率社区与合规发卡比价站联系互换，核验连通后同步上线。', lang)}</p>
          <a class="btn btn-primary btn-sm" href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">{esc('Telegram 联系站长 ↗', lang)}</a>
        </article>"""
    )
    partner_cards_html = "".join(partner_cards_parts)

    def _kit_row(label: str, value: str, *, is_code: bool = False, copy_val: str | None = None, lang_fix: bool = True) -> str:
        raw_copy = value if copy_val is None else copy_val
        val_display = html.escape(t(value, lang) if lang_fix else value)
        val_cls = "kit-value kit-code notranslate" if is_code else "kit-value"
        translate_attr = ' translate="no"' if (is_code or not lang_fix) else ""
        return (
            f'<div class="kit-row">'
            f'<div class="kit-label">{esc(label, lang)}</div>'
            f'<div class="kit-content">'
            f'<div class="{val_cls}"{translate_attr}>{val_display}</div>'
            f'<button type="button" class="btn btn-soft btn-sm copy-inline-btn" '
            f'data-copy-text="{html.escape(t(raw_copy, lang) if lang_fix else raw_copy, quote=True)}" '
            f'data-copy-done="{esc("已复制", lang)}">{esc("复制", lang)}</button>'
            f'</div>'
            f'</div>'
        )

    main_kit_html = "".join(
        [
            _kit_row("网站名称", site_name, lang_fix=True),
            _kit_row("主站链接", site_url, is_code=True, lang_fix=False),
            _kit_row("站点图标", logo_url, is_code=True, lang_fix=False),
            _kit_row("横版封面", og_url, is_code=True, lang_fix=False),
            _kit_row("中文简介", short_desc, lang_fix=True),
            _kit_row("友链 HTML 代码", backlink_html, is_code=True, lang_fix=False),
        ]
    )

    tools_kit_html = "".join(
        [
            _kit_row("工具页链接", tools_url, is_code=True, lang_fix=False),
            _kit_row("导航页链接", agents_url, is_code=True, lang_fix=False),
            _kit_row("中文简介（推工具页）", tools_desc_zh, lang_fix=True),
            _kit_row("英文简介（海外目录）", tools_desc_en, is_code=True, lang_fix=False),
        ]
    )

    rules_html = "".join(f"<li>{esc(r, lang)}</li>" for r in rules)

    body = f"""
    <div class="container">
      <nav class="breadcrumb" aria-label="{esc('面包屑导航', lang)}">
        <a href="{url_for('/', lang)}">{esc('首页', lang)}</a> /
        <span>{esc('友链与收录合作', lang)}</span>
      </nav>
    </div>

    <section class="hero" style="padding-top:10px">
      <div class="container">
        <div class="hero-card" style="grid-template-columns:1fr">
          <div>
            <div class="hero-badge"><span class="dot-live"></span><span>{esc('开放友链互换 · 欢迎导航站收录合作', lang)}</span></div>
            <h1>{esc('友情链接与网站收录合作', lang)}</h1>
            <p class="hero-desc">{esc('欢迎各类 AI 工具导航、开发者博客、发卡/比价导航与技术社区互换友链或收录本站免费工具页。下方已备好全套收录信息与回链代码，一键复制即可提交。', lang)}</p>
            <div class="hero-cta">
              <a class="btn btn-primary" href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">{esc('申请换链 / 收录合作 ↗', lang)}</a>
              <a class="btn btn-soft" href="#site-kit">{esc('复制本站收录资料', lang)}</a>
              <a class="btn btn-outline" href="{url_for('/tools/', lang)}">{esc('查看免费工具页', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="partners">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('合作站点与官方通道', lang)}</h2>
            <p>{esc('当前仅展示已核验的真实合作入口与官方频道，优质第三方友链持续开放申请中。', lang)}</p>
          </div>
        </div>
        <div class="links-grid">{partner_cards_html}</div>
      </div>
    </section>

    <section class="section" id="site-kit">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('本站收录资料（一键复制）', lang)}</h2>
            <p>{esc('投发卡/比价导航请用左侧主站资料；投国内外 AI 工具导航或 GitHub Awesome 列表建议用右侧免费工具页资料，过审率更高。', lang)}</p>
          </div>
        </div>
        <div class="kit-grid">
          <div class="kit-card">
            <h3>{esc('发卡导航 / AI 导购目录收录资料', lang)}</h3>
            <p class="kit-sub">{esc('适合垂直发卡导航、AI 订阅比价平台及同行博客友链互换。', lang)}</p>
            {main_kit_html}
          </div>
          <div class="kit-card">
            <h3>{esc('海外 / 开发者 AI 工具导航收录资料', lang)}</h3>
            <p class="kit-sub">{esc('主推免费免登录省钱算账器与报错诊断台（/tools/），减少审核阻力。', lang)}</p>
            {tools_kit_html}
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="exchange-rules">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>{esc('友链互换与收录说明', lang)}</h2>
            <p>{esc('遵循对等、透明、长期稳定的互链原则，保证双方站点收录质量。', lang)}</p>
          </div>
        </div>
        <div class="kit-grid">
          <div class="kit-card">
            <h3>{esc('收录与换链要求', lang)}</h3>
            <ul class="rules-list">{rules_html}</ul>
          </div>
          <div class="kit-card">
            <h3>{esc('3 步完成申请', lang)}</h3>
            <ol class="rules-list">
              <li>{esc('先在贵站挂上上方本站链接，或完成目录收录页面准备。', lang)}</li>
              <li>{esc('通过 Telegram 联系站长，发送贵站名称、网址、简介与友链页面地址。', lang)}</li>
              <li>{esc('核验连通性与内容合规后，将在下一次目录同步时把贵站更新至本页。', lang)}</li>
            </ol>
            <div style="margin-top:16px">
              <a class="btn btn-tg btn-sm" href="{TG_SUPPORT_URL}" target="_blank" rel="noopener">{esc('Telegram 联系申请 ↗', lang)}</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    {render_channel_banner(lang)}
    """

    page_url = base_url.rstrip("/") + url_for(rel_path, lang)
    web_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": t("友情链接与网站收录合作", lang),
        "description": t("AI 极速补给站（acyg.cc）官方友链互换、收录元信息与回链代码页面。", lang),
        "url": page_url,
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": t("首页", lang), "item": base_url.rstrip("/") + url_for("/", lang)},
            {"@type": "ListItem", "position": 2, "name": t("友链与收录合作", lang), "item": page_url},
        ],
    }

    return render_shell(
        lang=lang,
        rel_path=rel_path,
        title="友链与收录合作｜AI 极速补给站 acyg.cc",
        meta_desc="AI 极速补给站（www.acyg.cc）友情链接互换、导航收录资料一键复制与回链代码，欢迎 AI 工具导航、发卡比价站与技术博客合作。",
        base_url=base_url,
        active_nav="links",
        body_html=body,
        json_lds=[web_ld, crumb_ld],
        updated_date=updated_date,
    )

def render_404_page(base_url: str, updated_date: str) -> str:
    body = f"""
    <section class="section">
      <div class="container">
        <article class="detail-article" style="text-align:center;padding:44px 24px">
          <h1 style="margin:0 0 10px;color:var(--accent-dark)">404 · 页面不存在或已归档</h1>
          <p>你访问的旧地址或页面已下线，可以直接回到首页或点击下方热门频道继续浏览。</p>
          <div class="hero-cta" style="justify-content:center;margin:20px 0 28px">
            <a class="btn btn-primary" href="/">返回 acyg.cc 首页</a>
            <a class="btn btn-outline" href="{html.escape(with_utm(f'{VIPAI_ORIGIN}/products', '404_page'), quote=True)}" target="_blank" rel="noopener">前往 vipai.pro 全店</a>
          </div>
          <div class="quick-nav-grid" aria-label="热门频道快捷入口">
            <a class="quick-nav-card" href="/chatgpt/"><strong>ChatGPT Plus / Pro 专区</strong><span>菲区直充 · 智利订阅 · 美区礼品卡</span></a>
            <a class="quick-nav-card" href="/claude/"><strong>Claude API 满血中转</strong><span>$100 额度按量扣费 · 防官方封号</span></a>
            <a class="quick-nav-card" href="/gemini/"><strong>Gemini Ultra 专区</strong><span>5x / 20x 美区礼品卡质保订阅</span></a>
            <a class="quick-nav-card" href="/codex/"><strong>Codex 接码与点数</strong><span>美国手机号自助短信验证</span></a>
            <a class="quick-nav-card" href="/agents/"><strong>主流 AI Agent 官网导航</strong><span>12 个官方正版入口与下载页</span></a>
            <a class="quick-nav-card" href="/tools/"><strong>省钱算账 & 报错诊断台</strong><span>10 秒比差价 · 截图本地打码</span></a>
            <a class="quick-nav-card" href="/errors/"><strong>30 条英文报错急救库</strong><span>拒付 / 接码 / 封号 / 429 一错一页</span></a>
            <a class="quick-nav-card" href="/status/"><strong>AI 官方实时状态监测</strong><span>5 秒看 OpenAI / Claude / Gemini 挂没挂</span></a>
          </div>
        </article>
      </div>
    </section>"""
    return render_shell(
        lang="zh-CN",
        rel_path="/404.html",
        title="页面不存在（404）｜acyg.cc",
        meta_desc="访问的页面不存在，返回 AI 极速补给站导购首页查看实时在售商品、主流 Agent 官网与避坑排障指南。",
        base_url=base_url,
        active_nav="",
        body_html=body,
        json_lds=[],
        updated_date=updated_date,
        robots_meta="noindex,follow",
        other_href_override="/zh-tw/",
    )
