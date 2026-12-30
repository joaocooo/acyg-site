"""Shared paths, external URLs, and catalog configuration."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
IMAGE_CACHE_DIR = DATA_DIR / "images"
INDEXNOW_KEY_PATH = DATA_DIR / "indexnow.key"
SNAPSHOT_PATH = DATA_DIR / "snapshot.json"
GUIDES_PATH = ROOT / "content" / "guides.json"
LINKS_PATH = ROOT / "content" / "links.json"
ERRORS_PATH = ROOT / "content" / "errors.json"
ERRORS_EN_PATH = ROOT / "content" / "errors_en.json"
ALERTS_PATH = ROOT / "content" / "alerts.json"
ASSETS_DIR = ROOT / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
DEFAULT_DIST = ROOT / "dist"

VIPAI_ORIGIN = "https://www.vipai.pro"
VIPAI_PRODUCTS_API = f"{VIPAI_ORIGIN}/api/v1/public/products"
VIPAI_CATEGORIES_API = f"{VIPAI_ORIGIN}/api/v1/public/categories"
TG_CHANNEL_URL = "https://t.me/vipaipro"
TG_SUPPORT_URL = "https://t.me/Bear458_TT"
ORG_SAME_AS = [VIPAI_ORIGIN, TG_CHANNEL_URL]
GUEST_ORDERS_URL = f"{VIPAI_ORIGIN}/guest/orders"
AFTER_SALES_URL = f"{VIPAI_ORIGIN}/after-sales"
NOTICE_URL = f"{VIPAI_ORIGIN}/notice"
TERMS_URL = f"{VIPAI_ORIGIN}/terms"
PRIVACY_URL = f"{VIPAI_ORIGIN}/privacy"
CF_BEACON_TOKEN = "77922894334b483baf2cc1bbc5699c92"
CLARITY_PROJECT_ID = "zyahrv1ih5"
USD_TO_CNY_RATE = 7.25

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

