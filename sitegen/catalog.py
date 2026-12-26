"""Catalog fetching, normalization, HTML sanitization, and local image mirroring."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .config import (
    ALLOWED_HTML_TAGS,
    CLEAN_SLUG_OVERRIDES,
    DATA_DIR,
    EXCLUDED_CATEGORY_SLUGS,
    IMAGE_CACHE_DIR,
    OFFICIAL_USD_HINTS,
    SNAPSHOT_PATH,
    VIPAI_CATEGORIES_API,
    VIPAI_ORIGIN,
    VIPAI_PRODUCTS_API,
)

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
    # Normalize heading jumps (e.g. h2 -> h4 with no h3)
    if "<h4>" in text and "<h3>" not in text:
        text = text.replace("<h4>", "<h3>").replace("</h4>", "</h3>")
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

def clean_product_title(title: str) -> str:
    """Normalize inconsistent upstream product title casing and spacing."""
    s = re.sub(r"\s+", " ", title).strip()
    s = re.sub(r"(?i)\bchatgpt\b", "ChatGPT", s)
    s = re.sub(r"\bChatGPT\s+plus\b", "ChatGPT Plus", s)
    s = re.sub(r"(?i)\bCodex(?=[\u4e00-\u9fff])", "Codex ", s)
    s = re.sub(r"(?i)\biOS(?=[\u4e00-\u9fff])", "iOS ", s)
    return re.sub(r"\s+", " ", s).strip()

def clean_product_content(content_html: str, title: str) -> str:
    """Fix known upstream editorial typos in sanitized product descriptions."""
    out = content_html
    if "50x" in title.lower():
        out = re.sub(r"\bPro\s*25x\b", "Pro 50x", out, flags=re.I)
    return out

def sku_price_str(products: list[dict[str, Any]], pid: int, fallback: str) -> str:
    for p in products:
        if p["id"] == pid:
            return p["price_display"]
    return fallback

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
        title_zh = clean_product_title(title_zh)
        desc_zh = ((raw.get("description") or {}).get("zh-CN") or "").strip()
        desc_lines = [line.strip() for line in desc_zh.splitlines() if line.strip()]
        summary = " · ".join(desc_lines[:3]) if desc_lines else title_zh
        content_zh = clean_product_content(sanitize_product_html((raw.get("content") or {}).get("zh-CN") or ""), title_zh)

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
                "cat_name": clean_product_title(re.sub(r"[\uf8ff\s]+", " ", cat_name)) or group.upper(),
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
