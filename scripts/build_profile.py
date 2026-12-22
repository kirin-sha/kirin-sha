"""GitHubプロフィールREADME用のSVGを assets/ に書き出す。
- 固定のカード（ヒーロー、キーボード、リンク）は下の設定から作る
- 週報カードは、はてなブログのフィードから作る
- GitHubカードは、GitHub APIの公開リポジトリ情報から作る
GitHub Actions（.github/workflows/update-profile.yml）から1日1回実行される。標準ライブラリだけで動く。
"""
import json
import re
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = "kirin-sha"
FEED = "https://kirinsha-report.hatenablog.com/feed"
OUT = Path(__file__).resolve().parent.parent / "assets"
JST = timezone(timedelta(hours=9))
ATOM = "{http://www.w3.org/2005/Atom}"
W = 900
FONT = "'Hiragino Sans','Noto Sans JP','Yu Gothic UI','Segoe UI',sans-serif"
MONO = "'SFMono-Regular',Consolas,'Liberation Mono',monospace"

THEMES = {
    "light": {"card": "#F6F4F7", "line": "#E3E1E6", "ink": "#1E1F23", "muted": "#5E6068", "accent": "#B8356A", "soft": "#FCE7EF"},
    "dark": {"card": "#1C1D21", "line": "#34363C", "ink": "#E6E6E9", "muted": "#A3A6AE", "accent": "#F28DB2", "soft": "#3A2A32"},
}

KEYBOARDS = [
    # (ファイル名, 幅, タイトル, 説明, ラベル)。公開済みのキーボードだけを書く
    ("tile-bblp-blues", W, "BareBandLP BLUES", "自作キーボード / 設計データをすべて公開", "MIT"),
    ("tile-bblp-guide", W // 2 - 6, "ビルドガイド", "BareBandLP BLUESの組み立て方", ""),
    ("tile-keyboard-public", W // 2 - 6, "keyboard_public", "PCB・ケース・ファームのデータ", ""),
]
LINKS = ["X", "Blog", "note", "Substack", "BOOTH", "Ko-fi", "HP"]
LOGO = OUT / "logo.svg"  # キリン舎のロゴ（差し替えるときはこのファイルを上書きする）


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
            f"<title>{escape(label)}</title>{body}</svg>\n")


def card(w, h, t, r=14):
    return f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="{t["card"]}" stroke="{t["line"]}"/>'


def text(x, y, s, size, fill, weight=400, family=FONT, anchor="start", spacing=0):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{ls}>{escape(s)}</text>')


def keycap(x, y, s, t):
    return (f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{s*0.2}" fill="{t["soft"]}"/>'
            f'<rect x="{x+s*0.18}" y="{y+s*0.16}" width="{s*0.64}" height="{s*0.6}" rx="{s*0.1}" fill="none" stroke="{t["accent"]}" stroke-width="2.5"/>'
            + text(x + s / 2, y + s * 0.58, "K", s * 0.28, t["ink"], 700, anchor="middle"))


def logo(x, y, s, t):
    """assets/logo.svg をヒーローの中に埋め込む。読めないときは仮のマークを描く"""
    try:
        src = LOGO.read_text(encoding="utf-8")
        view = re.search(r'viewBox="([^"]+)"', src).group(1)
        inner = re.sub(r"^.*?<svg[^>]*>|</svg>\s*$", "", src, flags=re.S)
        inner = re.sub(r"<title>.*?</title>|<metadata>.*?</metadata>", "", inner, flags=re.S)
        return f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="{view}">{inner}</svg>'
    except (OSError, AttributeError):
        return keycap(x, y, s, t)


def hero(t):
    h = 170
    body = card(W, h, t, 18) + logo(30, 25, 120, t)
    body += text(160, 82, "KIRINSHA", 40, t["ink"], 700, spacing=3)
    body += text(162, 110, "KEYBOARD & DESK ACCESSORY", 13, t["accent"], 500, spacing=4)
    body += text(162, 140, "自作キーボード / キーキャップ / 週報", 15, t["muted"])
    return svg(W, h, body, "KIRINSHA — KEYBOARD & DESK ACCESSORY")


def section(title, note, t):
    h = 56
    body = card(W, h, t) + text(24, 35, title, 18, t["ink"], 700) + text(W - 24, 35, note, 13, t["muted"], family=MONO, anchor="end")
    return svg(W, h, body, title)


def tile(w, title, desc, label, t):
    h = 96
    body = card(w, h, t) + text(24, 44, title, 20 if w == W else 17, t["ink"], 700) + text(24, 72, desc, 13, t["muted"])
    if label:
        lw = 14 + len(label) * 9
        body += f'<rect x="{w-24-lw}" y="34" width="{lw}" height="26" rx="13" fill="{t["soft"]}"/>'
        body += text(w - 24 - lw / 2, 52, label, 12, t["accent"], 600, MONO, "middle")
    return svg(w, h, body, f"{title} — {desc}")


def pill(name, t):
    w, h = 24 + len(name) * 9, 32
    body = f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="{t["card"]}" stroke="{t["line"]}"/>'
    body += text(w / 2, 21, name, 13, t["accent"], 600, MONO, "middle")
    return svg(w, h, body, name)


def footer(t):
    h = 48
    body = card(W, h, t) + text(W / 2, 30, "kirin-sha.github.io", 14, t["muted"], family=MONO, anchor="middle")
    return svg(W, h, body, "kirin-sha.github.io")


def fetch(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "kirin-sha profile updater", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read()


def weekly_items():
    try:
        root = ET.fromstring(fetch(FEED))
    except Exception as e:
        print(f"週報フィードを読み込めませんでした ({e})", file=sys.stderr)
        return None
    items = []
    for e in root.findall(ATOM + "entry")[:5]:
        # 記事のURLに入っている公開日を使う（なければ published）
        link = next((l.get("href", "") for l in e.findall(ATOM + "link") if l.get("rel", "alternate") == "alternate"), "")
        m = re.search(r"/entry/(\d{4})/(\d{2})/(\d{2})/", link)
        d = f"{m[1]}-{m[2]}-{m[3]}" if m else (e.findtext(ATOM + "published") or "")[:10]
        items.append(((e.findtext(ATOM + "title") or "").strip(), d))
    return items


def weekly(items, t):
    rows = max(len(items), 1)
    h = 32 + rows * 30 + 16
    body = card(W, h, t)
    if not items:
        body += text(24, 52, "新着を読み込めませんでした", 14, t["muted"])
    for i, (title, d) in enumerate(items):
        y = 52 + i * 30
        body += f'<circle cx="30" cy="{y-5}" r="3" fill="{t["accent"]}"/>'
        body += text(44, y, title, 15, t["ink"]) + text(W - 24, y, d, 12, t["muted"], family=MONO, anchor="end")
    return svg(W, h, body, "週報の新着: " + " / ".join(x[0] for x in items))


def github_stats():
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        repos = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner", headers))
    except Exception as e:
        print(f"GitHub APIを読み込めませんでした ({e})", file=sys.stderr)
        return None
    repos = [r for r in repos if not r.get("fork")]
    langs = {}
    for r in repos:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    top = sorted(langs, key=lambda k: -langs[k])[:3]
    return {
        "repos": len(repos),
        "stars": sum(r.get("stargazers_count", 0) for r in repos),
        "langs": " / ".join(top) or "-",
        "updated": max((r.get("pushed_at") or "")[:10] for r in repos) if repos else "-",
    }


def stats_card(s, t):
    h = 110
    body = card(W, h, t)
    cols = [("公開リポジトリ", str(s["repos"])), ("スター", str(s["stars"])), ("よく使う言語", s["langs"]), ("最後のpush", s["updated"])]
    cw = (W - 48) / 4
    for i, (label, value) in enumerate(cols):
        x = 24 + cw * i + cw / 2
        size = 26 if len(value) < 8 else 15
        body += text(x, 58, value, size, t["ink"], 700, anchor="middle") + text(x, 86, label, 12, t["muted"], anchor="middle")
    return svg(W, h, body, "GitHub: " + ", ".join(f"{a} {b}" for a, b in cols))


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    items = weekly_items()
    stats = github_stats()
    for mode, t in THEMES.items():
        write(f"hero-{mode}.svg", hero(t))
        write(f"section-keyboards-{mode}.svg", section("Keyboards", "公開しているキーボード", t))
        write(f"section-weekly-{mode}.svg", section("Weekly", "週報の新着（毎日更新）", t))
        write(f"section-github-{mode}.svg", section("GitHub", "公開リポジトリの集計", t))
        for name, w, title, desc, label in KEYBOARDS:
            write(f"{name}-{mode}.svg", tile(w, title, desc, label, t))
        for name in LINKS:
            write(f"link-{name.lower()}-{mode}.svg", pill(name, t))
        write(f"footer-{mode}.svg", footer(t))
        # 読めなかったときは前回のSVGを残す。前回のSVGもなければ「集計待ち」のカードを置く
        if items is not None:
            write(f"weekly-{mode}.svg", weekly(items, t))
        elif not (OUT / f"weekly-{mode}.svg").exists():
            write(f"weekly-{mode}.svg", weekly([], t))
        if stats is not None:
            write(f"github-{mode}.svg", stats_card(stats, t))
        elif not (OUT / f"github-{mode}.svg").exists():
            write(f"github-{mode}.svg", svg(W, 70, card(W, 70, t) + text(W / 2, 42, "GitHub Actionsの初回実行で集計します", 14, t["muted"], anchor="middle"), "GitHub: 集計待ち"))


if __name__ == "__main__":
    main()
