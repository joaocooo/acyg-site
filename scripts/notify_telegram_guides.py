#!/usr/bin/env python3
"""Notify Telegram channel when new guides are added to content/guides.json."""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
GUIDES_PATH = ROOT / "content" / "guides.json"
ZERO_SHA = "0" * 40


def load_guides_from_git(ref: str) -> list[dict[str, Any]] | None:
    if not ref or ref == ZERO_SHA:
        return None
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{ref}:content/guides.json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        data = json.loads(proc.stdout)
        return list(data.get("guides") or [])
    except json.JSONDecodeError:
        return None


def build_message(guide: dict[str, Any], base_url: str) -> str:
    b = base_url.rstrip("/")
    slug = str(guide.get("slug") or "").strip()
    tag = html.escape(str(guide.get("tag") or "避坑指南"))
    title = html.escape(str(guide.get("title") or slug))
    quick = html.escape(str(guide.get("quick_answer") or guide.get("summary") or "").strip())
    guide_url = f"{b}/guide/{slug}/?utm_source=tg_channel&utm_medium=tg"
    tools_url = f"{b}/tools/?utm_source=tg_channel&utm_medium=tg"
    return (
        f"🆕 <b>[{tag}] {title}</b>\n\n"
        f"{quick}\n\n"
        f'📖 <a href="{html.escape(guide_url, quote=True)}">查看完整排障步骤</a> ｜ '
        f'<a href="{html.escape(tools_url, quote=True)}">免费算账与报错诊断台</a>'
    )


def send_telegram_message(token: str, chat_id: str, text_html: str) -> int:
    endpoint = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode(
        {
            "chat_id": chat_id,
            "text": text_html,
            "parse_mode": "HTML",
            "disable_web_page_preview": "false",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return int(resp.status)


def main() -> int:
    parser = argparse.ArgumentParser(description="Push newly added guides to Telegram channel.")
    parser.add_argument("--compare-ref", default="", help="Git ref/SHA before push (defaults to BEFORE_SHA env)")
    parser.add_argument("--dry-run", action="store_true", help="Print formatted messages without sending")
    parser.add_argument("--send-latest", action="store_true", help="Send the latest guide (index 0) for manual testing")
    parser.add_argument("--max-posts", type=int, default=3, help="Maximum messages to send per run")
    args = parser.parse_args()

    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip() or "@vipaipro"
    base_url = os.environ.get("BASE_URL", "").strip() or "https://www.acyg.cc"
    compare_ref = args.compare_ref.strip() or os.environ.get("BEFORE_SHA", "").strip()

    if not token and not args.dry_run:
        print("[tg-notify] TG_BOT_TOKEN not configured; skipping cleanly.")
        return 0

    curr_data = json.loads(GUIDES_PATH.read_text(encoding="utf-8"))
    curr_guides = list(curr_data.get("guides") or [])

    if args.send_latest:
        if not curr_guides:
            print("[tg-notify] No guides found in content/guides.json.")
            return 0
        batch = curr_guides[:1]
        print(f"[tg-notify] Manual test mode: sending latest guide ({batch[0].get('slug')}).")
    else:
        prev_guides = load_guides_from_git(compare_ref)
        if prev_guides is None:
            print(f"[tg-notify] No readable baseline guides at ref={compare_ref!r}; skipping to avoid flooding.")
            return 0

        prev_slugs = {str(g.get("slug") or "") for g in prev_guides}
        new_guides = [g for g in curr_guides if str(g.get("slug") or "") and str(g.get("slug") or "") not in prev_slugs]

        if not new_guides:
            print("[tg-notify] No newly added guides detected.")
            return 0

        batch = new_guides[: max(1, args.max_posts)]
        print(f"[tg-notify] Found {len(new_guides)} new guide(s), processing {len(batch)}.")

    for guide in batch:
        msg = build_message(guide, base_url)
        slug = guide.get("slug")
        if args.dry_run:
            print(f"--- DRY RUN: {slug} (chat_id={chat_id}) ---")
            print(msg)
        else:
            try:
                status = send_telegram_message(token, chat_id, msg)
                print(f"[tg-notify] Sent {slug} -> HTTP {status}")
            except Exception as exc:
                # Never echo token in error output
                err_msg = str(exc).replace(token, "***") if token else str(exc)
                print(f"[tg-notify] WARN failed to send {slug}: {err_msg}", file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
