import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import requests
from requests_oauthlib import OAuth1


DEFAULT_ENTRY_URL = "https://finance.yahoo.co.jp/"
SNAPSHOT_PATH = Path(os.getenv("SNAPSHOT_PATH", "data/comment-counts.json"))
MAX_CANDIDATES = int(os.getenv("MAX_CANDIDATES", "40"))
TOP_N = int(os.getenv("TOP_N", "10"))
TIMEOUT_SECONDS = int(os.getenv("HTTP_TIMEOUT_SECONDS", "20"))

QUOTE_LINK_RE = re.compile(r"/quote/(?P<code>\d{4})(?:\.T)?(?:[/?#]|$)")
COUNT_PATTERNS = (
    re.compile(r'"(?:commentCount|comment_count|comments)"\s*:\s*(\d[\d,]*)', re.I),
    re.compile(r'(?:コメント|投稿)(?:数)?[^0-9]{0,30}([0-9][0-9,]*)\s*(?:件|件以上)?', re.I),
)


def fetch_text(url: str) -> str:
    response = requests.get(
        url,
        timeout=TIMEOUT_SECONDS,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; YahooBoardMomentum/1.0)",
            "Accept-Language": "ja,en;q=0.8",
        },
    )
    response.raise_for_status()
    return response.text


def extract_candidate_codes(html: str) -> list[str]:
    codes = []
    for match in QUOTE_LINK_RE.finditer(html):
        code = match.group("code")
        if code and code not in codes:
            codes.append(code)
    return codes


def extract_comment_count(html: str) -> int | None:
    counts = []
    for pattern in COUNT_PATTERNS:
        counts.extend(int(value.replace(",", "")) for value in pattern.findall(html))
    return max(counts) if counts else None


def load_snapshot(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    items = data.get("items", data if isinstance(data, dict) else {})
    return {str(code): int(count) for code, count in items.items() if str(code).isdigit()}


def save_snapshot(path: Path, items: dict[str, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "items": items,
    }
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True)


def collect_counts(entry_url: str, candidates: Iterable[str] | None = None) -> dict[str, int]:
    if candidates is None:
        entry_html = fetch_text(entry_url)
        candidates = extract_candidate_codes(entry_html)

    counts = {}
    for code in list(candidates)[:MAX_CANDIDATES]:
        try:
            board_html = fetch_text(f"https://finance.yahoo.co.jp/quote/{code}.T/bbs")
        except requests.RequestException as error:
            print(f"skip {code}: {error}", file=sys.stderr)
            continue
        count = extract_comment_count(board_html)
        if count is not None:
            counts[code] = count
    return counts


def calculate_momentum(previous: dict[str, int], current: dict[str, int]) -> list[tuple[str, int, int]]:
    momentum = []
    for code, count in current.items():
        old_count = previous.get(code)
        if old_count is not None:
            delta = count - old_count
            if delta > 0:
                momentum.append((code, delta, count))
    return sorted(momentum, key=lambda item: (-item[1], item[0]))[:TOP_N]


def build_tweet(ranked: list[tuple[str, int, int]]) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y/%m/%d %H:%M")
    lines = [f"📈 Yahoo!ファイナンス掲示板 コメント増加ランキング {now}"]
    for index, (code, delta, count) in enumerate(ranked, start=1):
        lines.append(
            f"{index}. {code} +{delta}（累計約{count:,}件）"
            f" https://finance.yahoo.co.jp/quote/{code}.T/bbs"
        )
    lines.append("#株 #コメント勢い")
    return "\n".join(lines)


def post_tweet(text: str) -> None:
    required = (
        "X_API_KEY",
        "X_API_SECRET",
        "X_ACCESS_TOKEN",
        "X_ACCESS_TOKEN_SECRET",
    )
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing X API secrets: " + ", ".join(missing))

    auth = OAuth1(
        os.environ["X_API_KEY"],
        os.environ["X_API_SECRET"],
        os.environ["X_ACCESS_TOKEN"],
        os.environ["X_ACCESS_TOKEN_SECRET"],
    )
    response = requests.post(
        "https://api.x.com/2/tweets",
        json={"text": text},
        auth=auth,
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    print(json.dumps(response.json(), ensure_ascii=False))


def main() -> int:
    previous = load_snapshot(SNAPSHOT_PATH)
    current = collect_counts(os.getenv("YAHOO_BOARD_URL", DEFAULT_ENTRY_URL))
    save_snapshot(SNAPSHOT_PATH, current)

    ranked = calculate_momentum(previous, current)
    if not ranked:
        print("No positive comment momentum found; no tweet posted.")
        return 0

    post_tweet(build_tweet(ranked))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
