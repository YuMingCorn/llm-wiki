"""Topic map as an Obsidian canvas (schema §2 「畫布」).

Draws one file card per topic page, one group per domain, and an edge between
two topics when enough content pages link across them. Usage::

    uv run python -I tools/canvas.py [--domains D ...] [--min-links N]
        [--out wiki/canvases/main.canvas] [--date YYYY-MM-DD] [--print]

How the edge numbers are counted:

- A topic's members are the content pages its topic page links to (images and
  links to topic or index pages do not count). A page may belong to several
  topics, and a member may live in a domain that is not drawn.
- For each content page, each distinct content page it links to counts once.
  The link adds one to ``A -> B`` for every topic A of the linking page and
  every other topic B of the target.
- An edge is drawn when a direction reaches ``--min-links``. When both
  directions reach it, one edge with arrows at both ends carries both counts,
  each labelled with its own direction, the larger first (schema §2: the
  arrow is the link direction).

The output is deterministic: ids are hashes of the page paths, and nodes and
edges are in a fixed order, so the same wiki and date give the same bytes.
Running it again replaces the whole file, including card positions moved by
hand in Obsidian. File paths are repo-relative (the vault root is the repo
root), written as ``"file":"wiki/..."`` with no space after the colon, which
is the form ``migrate_domains`` rewrites when pages move.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

# -I drops the script directory from sys.path; _paths lives next to this file.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _paths  # noqa: E402  (resource limits)
import lint  # noqa: E402

DEFAULT_OUT = "wiki/canvases/main.canvas"
DEFAULT_MIN_LINKS = 10
CARD_W, CARD_H = 400, 240
CARD_GAP = 160  # room for an edge label between two cards
PAD = 20  # group inner padding
GROUP_GAP = 240
MAX_COLS = 3
LEGEND_W, LEGEND_H = 760, 400
LEGEND_GAP = 120
_H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)


@dataclass(frozen=True)
class Edge:
    """One drawn edge between two topic pages."""

    source: str
    target: str
    forward: int
    backward: int
    both: bool


def node_id(key: str) -> str:
    """A stable 16-character lowercase hex id for a path or edge key."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def _title(page: lint.Page, fallback: str) -> str:
    title = (page.frontmatter or {}).get("title")
    return str(title) if title else fallback


def members(wiki: lint.Wiki) -> dict[str, set[str]]:
    """Content page -> the topic pages that list it."""
    owners: dict[str, set[str]] = defaultdict(set)
    for topic, page in wiki.topics.items():
        for link in page.links:
            if not link.is_image and link.resolved in wiki.pages:
                owners[link.resolved].add(topic)
    return owners


def topic_links(wiki: lint.Wiki) -> Counter:
    """(topic A, topic B) -> number of distinct page links from A to B."""
    owners = members(wiki)
    counts: Counter = Counter()
    for key, topics in owners.items():
        targets = {link.resolved for link in wiki.pages[key].links
                   if not link.is_image and link.resolved in owners
                   and link.resolved != key}
        for target in targets:
            for a in topics:
                for b in owners[target]:
                    if a != b:
                        counts[(a, b)] += 1
    return counts


def select_edges(counts: Counter, topics: list[str],
                 min_links: int) -> list[Edge]:
    """Edges between drawn topics whose count reaches ``min_links``."""
    order = {t: i for i, t in enumerate(topics)}
    edges = []
    for a in topics:
        for b in topics:
            if order[a] >= order[b]:
                continue
            ab, ba = counts.get((a, b), 0), counts.get((b, a), 0)
            if ab >= min_links and ba >= min_links:
                # The larger direction goes first in the label.
                edges.append(Edge(a, b, ab, ba, True) if ab >= ba
                             else Edge(b, a, ba, ab, True))
            elif ab >= min_links:
                edges.append(Edge(a, b, ab, ba, False))
            elif ba >= min_links:
                edges.append(Edge(b, a, ba, ab, False))
    edges.sort(key=lambda e: (-max(e.forward, e.backward),
                              order[e.source], order[e.target]))
    return edges


def domain_topics(wiki: lint.Wiki, domain: str) -> list[str]:
    """The domain's topic pages, in the order its sub-index lists them."""
    prefix = f"wiki/{domain}/topics/"
    own = sorted(k for k in wiki.topics if k.startswith(prefix))
    index = wiki.special.get(f"wiki/{domain}/index.md")
    listed = [] if index is None else [
        link.resolved for link in index.links if link.resolved in own]
    seen = list(dict.fromkeys(listed))
    return seen + [k for k in own if k not in seen]


def domain_label(wiki: lint.Wiki, domain: str) -> str:
    """The H1 of the domain's sub-index, or the domain name."""
    index = wiki.special.get(f"wiki/{domain}/index.md")
    match = _H1_RE.search(index.body) if index else None
    return match.group(1) if match else domain


def _sides(a: dict, b: dict) -> tuple[str, str]:
    dx = (b["x"] + b["width"] / 2) - (a["x"] + a["width"] / 2)
    dy = (b["y"] + b["height"] / 2) - (a["y"] + a["height"] / 2)
    if abs(dx) >= abs(dy):
        return ("right", "left") if dx >= 0 else ("left", "right")
    return ("bottom", "top") if dy >= 0 else ("top", "bottom")


def _legend(domains: list[str], skipped: list[str], min_links: int,
            date: str, command: str) -> str:
    lines = [
        "# 主題地圖",
        "",
        f"- 產生日期：{date}；領域：{'、'.join(domains)}",
        f"- 箭頭：兩個主題的成員頁之間，不重複的頁面連結至少 {min_links} 條；"
        "箭頭方向是連結方向，標籤寫「起點→終點 條數」",
        "- 一頁可以同時屬於幾個主題，這時它的連結會算進每個主題，數字偏高",
        "- 頁面歸屬以主題頁為準；這張圖可能比主題頁舊",
    ]
    if skipped:
        lines.append(f"- 沒有畫的領域：{'、'.join(skipped)}。"
                     "兩個 group 之間沒有箭頭，不代表沒有關係，"
                     "關係可能經過沒畫的領域")
    lines += ["- 重新產生（會覆蓋手動調整的位置）：", f"  `{command}`"]
    return "\n".join(lines)


def build(wiki: lint.Wiki, domains: list[str], min_links: int, date: str,
          command: str) -> dict:
    """The canvas document for ``domains``."""
    nodes: list[dict] = []
    cards: dict[str, dict] = {}
    titles: dict[str, str] = {}
    x = 0
    y0 = LEGEND_H + LEGEND_GAP
    for domain in domains:
        topics = domain_topics(wiki, domain)
        cols = max(1, min(MAX_COLS, math.ceil(math.sqrt(len(topics)))))
        rows = max(1, math.ceil(len(topics) / cols))
        width = 2 * PAD + cols * CARD_W + (cols - 1) * CARD_GAP
        height = 2 * PAD + rows * CARD_H + (rows - 1) * CARD_GAP
        nodes.append({"id": node_id(f"group:{domain}"), "type": "group",
                      "label": domain_label(wiki, domain),
                      "x": x, "y": y0, "width": width, "height": height})
        for i, topic in enumerate(topics):
            row, col = divmod(i, cols)
            card = {"id": node_id(topic), "type": "file", "file": topic,
                    "x": x + PAD + col * (CARD_W + CARD_GAP),
                    "y": y0 + PAD + row * (CARD_H + CARD_GAP),
                    "width": CARD_W, "height": CARD_H}
            cards[topic] = card
            titles[topic] = _title(wiki.topics[topic], topic)
        x += width + GROUP_GAP
    nodes.extend(cards.values())
    skipped = [d for d in wiki.domains if d not in domains]
    nodes.insert(0, {"id": node_id("legend"), "type": "text",
                     "text": _legend(domains, skipped, min_links, date,
                                     command),
                     "x": 0, "y": 0, "width": LEGEND_W, "height": LEGEND_H})
    edges = []
    for e in select_edges(topic_links(wiki), list(cards), min_links):
        a, b = cards[e.source], cards[e.target]
        from_side, to_side = _sides(a, b)
        label = f"{titles[e.source]}→{titles[e.target]} {e.forward}"
        if e.both:
            label += f"\n{titles[e.target]}→{titles[e.source]} {e.backward}"
        edges.append({"id": node_id(f"edge:{e.source}->{e.target}"),
                      "fromNode": a["id"], "fromSide": from_side,
                      "fromEnd": "arrow" if e.both else "none",
                      "toNode": b["id"], "toSide": to_side, "toEnd": "arrow",
                      "label": label})
    return {"nodes": nodes, "edges": edges}


def render(canvas: dict) -> str:
    """JSON text with ``"key":"value"`` pairs (no space after the colon)."""
    return json.dumps(canvas, ensure_ascii=False, indent="\t",
                      separators=(",", ":")) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Writes or prints the topic map."""
    # "\n" keeps --print byte-identical to the written file on Windows.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[0] + "\n\n"
        + '每個領域一個 group、每個主題頁一張卡片；兩個主題的成員頁之間的頁面'
          '連結達 --min-links 才畫箭頭。重跑會覆蓋整個檔案，包括在 Obsidian 手'
          '動拉過的位置。路徑寫成 "file":"wiki/…"（冒號後無空白），migrate_dom'
          'ains.py 搬頁時才會跟著改。lint 不檢查 canvas。',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--domains", nargs="+",
                        help="domains to draw, in order (default: all)")
    parser.add_argument("--min-links", type=int, default=DEFAULT_MIN_LINKS)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--date", default=dt.date.today().isoformat())
    parser.add_argument("--print", action="store_true",
                        help="print the canvas instead of writing it")
    args = parser.parse_args(argv)
    root = _paths.ROOT
    wiki = lint.load(root)
    domains = args.domains or list(wiki.domains)
    unknown = [d for d in domains if d not in wiki.domains]
    if unknown:
        parser.error(f"unknown domains: {', '.join(unknown)}")
    if args.min_links < 1:
        parser.error("--min-links must be at least 1")
    command = ("uv run python -I tools/canvas.py --domains "
               f"{' '.join(domains)} --min-links {args.min_links}")
    if args.out != DEFAULT_OUT:
        command += f" --out {args.out}"
    text = render(build(wiki, domains, args.min_links, args.date, command))
    if args.print:
        print(text, end="")
        return 0
    out = root / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
