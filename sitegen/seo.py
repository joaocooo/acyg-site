"""SEO artifacts, RSS feed, README generator, llms.txt, and IndexNow submission."""

from __future__ import annotations

import html
import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .catalog import with_utm
from .config import (
    AFTER_SALES_URL,
    GUEST_ORDERS_URL,
    INDEXNOW_KEY_PATH,
    TG_CHANNEL_URL,
    TG_SUPPORT_URL,
    VIPAI_ORIGIN,
)
from .pages import build_tools_data
from .ui import group_label, stock_badge, t, url_for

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
    en_error_rel_paths: list[str] | None = None,
) -> str:
    b = base_url.rstrip("/")
    page_images = page_images or {}
    en_map = {rp: f"{b}/en{rp}" for rp in (en_error_rel_paths or [])}
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]
    for rp in rel_paths:
        sc = b + url_for(rp, "zh-CN")
        tc = b + url_for(rp, "zh-TW")
        en = en_map.get(rp, "")
        prio = "1.0" if rp == "/" else ("0.9" if rp.startswith("/p/") or rp.count("/") == 2 else "0.8")
        freq = "daily" if rp == "/" or rp.startswith("/p/") else "weekly"
        img_info = page_images.get(rp)
        variants = [("zh-CN", sc), ("zh-TW", tc)]
        if en:
            variants.append(("en", en))
        for lang_code, loc in variants:
            lines.append("  <url>")
            lines.append(f"    <loc>{html.escape(loc)}</loc>")
            lines.append(f'    <xhtml:link rel="alternate" hreflang="zh-Hans" href="{html.escape(sc)}"/>')
            lines.append(f'    <xhtml:link rel="alternate" hreflang="zh-Hant" href="{html.escape(tc)}"/>')
            if en:
                lines.append(f'    <xhtml:link rel="alternate" hreflang="en" href="{html.escape(en)}"/>')
            lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{html.escape(sc)}"/>')
            lines.append(f"    <lastmod>{updated_date}</lastmod>")
            lines.append(f"    <changefreq>{freq}</changefreq>")
            lines.append(f"    <priority>{prio}</priority>")
            if img_info and lang_code != "en":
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
        f"  <title>{html.escape('AI 极速补给站（www.acyg.cc）· 避坑指南与商品目录更新')}</title>",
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
    errors_cfg: dict[str, Any] | None = None,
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

    agent_names = "、".join(ag["name"] for ag in guides_cfg.get("agents", [])[:8])
    lines.extend(
        [
            "",
            "## 二、核心品类专区与实用工具",
            "",
            f"- [**ChatGPT Plus / Pro 专区**]({b}/chatgpt/)：菲区月卡、美区 iOS 礼品卡、智利订阅与 Pro 5x/20x/50x 对比",
            f"- [**Gemini Ultra 5x / 20x 专区**]({b}/gemini/)：美区礼品卡质保订阅与地区限制排查",
            f"- [**Claude API 满血中转专区**]({b}/claude/)：免官方封号，$100 额度适配 Claude Code / Cursor / Windsurf",
            f"- [**Codex 接码与点数专区**]({b}/codex/)：美国手机号自助短信验证与邀请活动点数",
            f"- [**{len(guides_cfg.get('agents', []))} 个主流 AI Agent 官网导航**]({b}/agents/)：{agent_names} 等正版官方入口与配套订阅",
            f"- [**AI 省钱算账器 & 报错诊断台**]({b}/tools/)：10 秒算清 Plus/Pro/API 真实差价，支持导出对比图、截图本地打码与 iframe 嵌入",
            f"- [**{len((errors_cfg or {}).get('errors', []))} 条英文报错急救库**]({b}/errors/)：覆盖 Card Declined、429/529、Claude 封号、降智与美区 Apple ID 一错一页排障（[English Hub]({b}/en/errors/)）",
            f"- [**AI 官方实时状态监测**]({b}/status/)：实时探测 OpenAI / Claude / Gemini 官方状态，5 秒分清官方宕机与本地节点风控",
            f"- [**零安装书签小工具 & iOS 快捷指令**]({b}/bookmarklet/)：拖拽到书签栏或在 iPhone 快捷指令 15 秒配置一键报错自检",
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
    errors_cfg: dict[str, Any] | None = None,
) -> str:
    b = base_url.rstrip("/")
    in_stock_cnt = sum(1 for p in products if p["stock_code"] != "out_of_stock")
    lines = [
        "# AI 极速补给站（www.acyg.cc）",
        "",
        f"> 面向中文用户的 AI 会员直充与发卡导购目录（最近同步：{updated_date}，当前 {in_stock_cnt}/{len(products)} 款现货）。覆盖 ChatGPT Plus / Pro（5x/20x/50x）、Gemini Ultra（5x/20x）、Claude API 满血中转额度与 Codex 接码验证，免海外信用卡，对照区服与适用条件后一键直达合作站 vipai.pro 自动发货。",
        "",
        "## 站点实体与官方通道",
        f"- 导购目录主域：{b}/（简体中文） ｜ {b}/zh-tw/（繁體中文）",
        f"- 合作自动发货与结算站：{VIPAI_ORIGIN}",
        f"- 游客订单查询：{GUEST_ORDERS_URL}",
        f"- 售后保障说明：{AFTER_SALES_URL}",
        f"- Telegram 每日补货频道：{TG_CHANNEL_URL}",
        f"- Telegram 在线客服：{TG_SUPPORT_URL}",
        "",
        "## 核心频道",
        f"- [导购首页]({b}/): 实时在售目录、3 秒智能选型器与官方美元订阅对比表",
        f"- [繁體中文首頁]({b}/zh-tw/): 面向港台海外用戶的繁體中文完整導購目錄",
        f"- [主流 AI Agent 官网导航]({b}/agents/): 收录 {len(guides_cfg.get('agents', []))} 个主流编程与通用 AI Agent 正版官网、下载页与站内配套订阅入口",
        f"- [免费省钱算账与报错诊断台]({b}/tools/): 在线对比 ChatGPT/Claude/Gemini 官方价与渠道差价，交互排查拒付、接码、封号与降智问题，支持纯本地报错截图脱敏打码与免费 iframe 挂件",
        f"- [英文报错与错误码急救库]({b}/errors/): 收录 {len((errors_cfg or {}).get('errors', []))} 条高频 AI 英文报错原话与 429/529/1020 一错一页排障清单（English: {b}/en/errors/）",
        f"- [AI 官方服务实时状态监测]({b}/status/): 实时探测 OpenAI / Anthropic Claude / Google Gemini 官方运行状态，快速区分官方宕机与本地节点问题",
        f"- [零安装浏览器书签工具 & iOS 快捷指令]({b}/bookmarklet/): 免装插件一键检测 AI 报错与官方状态",
        f"- [海外虚拟卡停服应急替代速查]({b}/alert/virtual-card-outage-2026/): 虚拟卡维护/拒付止损与零绑卡替代路线",
        f"- [避坑指南中心]({b}/guides/): 银行卡被拒排查、原号续费、档位对比、防封与游客查单实操教程",
        f"- [友链与收录合作]({b}/links/): 站点收录元信息、回链代码与友链互换合作入口",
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

    if errors_cfg and errors_cfg.get("errors"):
        lines.append("")
        lines.append("## 英文报错一错一页急救库")
        for err in errors_cfg["errors"]:
            lines.append(f"- [{err['error_code']} — {err['title']}]({b}/errors/{err['slug']}/): {err['summary']}")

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
    errors_cfg: dict[str, Any] | None = None,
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
    lines.append("## 三、主流 AI Agent 官方正版入口与站内配套")
    for ag in guides_cfg.get("agents", []):
        comp = ag.get("companion") or {}
        comp_str = f" | 站内配套：{comp['label']}（{b}{comp['href']}）" if comp.get("href") and comp.get("label") else ""
        lines.append(f"- {ag['name']}（{ag['tag']}）：官网 {ag['url']} | 官方下载 {ag.get('download_url') or ag['url']}{comp_str}")

    _, diag_data = build_tools_data(products, "zh-CN")
    lines.append("")
    lines.append("## 四、高频报错与降智速查诊断结论")
    for item in diag_data.values():
        lines.append(f"### {item['title']}")
        lines.append(f"- 根因：{item['cause']}")
        for idx, step in enumerate(item.get("steps", []), 1):
            lines.append(f"- 步骤 {idx}：{step}")
        lines.append(f"- 详细排障攻略：{b}{item['guideUrl']}")
        lines.append("")
    if errors_cfg and errors_cfg.get("errors"):
        lines.append("## 五、30 条英文报错一错一页速查库")
        for err in errors_cfg["errors"]:
            lines.extend(
                [
                    f"### {err['error_code']}（{err['title']}）",
                    f"- 链接：{b}/errors/{err['slug']}/",
                    f"- 结论：{err['quick_answer']}",
                    "",
                ]
            )
    return "\n".join(lines) + "\n"

def ping_indexnow(base_url: str, key: str, rel_paths: list[str], extra_paths: list[str] | None = None) -> None:
    host = urllib.parse.urlparse(base_url).netloc
    urls = []
    for rp in rel_paths:
        urls.append(base_url.rstrip("/") + url_for(rp, "zh-CN"))
        urls.append(base_url.rstrip("/") + url_for(rp, "zh-TW"))
    for ep in (extra_paths or []):
        urls.append(base_url.rstrip("/") + ep)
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
