"""Typed page relations as an Obsidian canvas (schema §2 「畫布」, §3).

Obsidian's Graph view draws every body link the same way, so it cannot show
which links are ``requires``, ``extends``, ``alternative_to`` or
``contradicts``. This canvas draws only the pages that declare or receive a
relation, one card each, with one edge per declared relation. Usage::

    uv run python -I tools/relation_canvas.py [--domains D ...]
        [--out wiki/canvases/relations.canvas] [--date YYYY-MM-DD] [--print]

Layout: one band (a canvas group) per topic, in sub-index order, packed
into two side-by-side stacks below the legend. A page is in the band of the
topic that colours it in the Graph view (``graph_view.assign``), so most
relations stay inside one band.
Inside a band, columns go left to right: a page is one column right of the
pages in the same band that it ``requires`` or ``extends``. Rows follow the
mean row of the linked pages to the left, which keeps edges short. A
``requires`` edge that another chain of ``requires`` edges already implies
is not drawn. Each edge goes from the declaring page to the target (the
arrow is the declared direction); ``alternative_to`` and ``contradicts`` are
symmetric and drawn once, without arrows. Only the rare types carry a label.

Running it again replaces the whole file, including positions moved by hand.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from collections import defaultdict
from pathlib import Path

# -I drops the script directory from sys.path; _paths lives next to this file.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _paths  # noqa: E402  (resource limits)
import canvas  # noqa: E402
import graph_view  # noqa: E402
import lint  # noqa: E402
import relations  # noqa: E402

DEFAULT_OUT = "wiki/canvases/relations.canvas"
CARD_W, CARD_H = 300, 80
COL_GAP, ROW_GAP = 160, 30
PAD, BAND_GAP = 50, 120
STACKS = 2  # side-by-side columns of topic bands
LEGEND_W, LEGEND_H = 760, 400
# Edge colours and labels per relation type. requires is the common case and
# is drawn without a label.
STYLE = {
    "requires": ("#4E79A7", "需要先讀"),
    "extends": ("#59A14F", "延伸自"),
    "alternative_to": ("#F28E2B", "替代做法"),
    "contradicts": ("#E15759", "說法矛盾"),
}
UNLABELLED = {"requires"}
ORDERING = ("requires", "extends")
NO_TOPIC = ""


def edges_for(wiki: lint.Wiki, domains: list[str]) -> list[relations.Edge]:
    """Declared edges whose both ends are pages in ``domains``.

    A symmetric relation declared on both pages is kept once.
    """
    prefixes = tuple(f"wiki/{d}/" for d in domains)
    seen: set[tuple[str, str, str]] = set()
    out = []
    for e in sorted(relations.all_edges(wiki),
                    key=lambda e: (e.page, e.relation, e.target)):
        if e.target not in wiki.pages or not (
                e.page.startswith(prefixes) and e.target.startswith(prefixes)):
            continue
        a, b = e.page, e.target
        key = ((min(a, b), e.relation, max(a, b))
               if e.relation in relations.SYMMETRIC else (a, e.relation, b))
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


def implied(edges: list[relations.Edge]) -> set[relations.Edge]:
    """``requires`` edges that a longer chain of ``requires`` edges implies.

    A requires B is implied when A requires some C other than B and B can be
    reached from C through ``requires`` edges.
    """
    after: dict[str, set[str]] = defaultdict(set)
    for e in edges:
        if e.relation == "requires":
            after[e.page].add(e.target)

    def reachable(start: str) -> set[str]:
        seen: set[str] = set()
        stack = [start]
        while stack:
            for nxt in after.get(stack.pop(), ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    reach = {p: reachable(p) for p in sorted(after)}
    return {e for e in edges if e.relation == "requires" and any(
        e.target in reach.get(c, ()) for c in after[e.page] if c != e.target)}


def columns(pages: list[str], edges: list[relations.Edge]) -> dict[str, int]:
    """Page -> column; prerequisites to the left of the pages that need them.

    Only edges between two of ``pages`` count. A cycle through ``extends``
    (lint only forbids ``requires`` cycles) is cut where it is found, so
    every page still gets a column.
    """
    inside = set(pages)
    before: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        if e.relation in ORDERING and e.page in inside and e.target in inside:
            before[e.page].append(e.target)
    col: dict[str, int] = {}
    visiting: set[str] = set()

    def place(page: str) -> int:
        if page in col:
            return col[page]
        if page in visiting:
            return -1
        visiting.add(page)
        col[page] = 1 + max((place(t) for t in sorted(before[page])),
                            default=-1)
        visiting.discard(page)
        return col[page]

    for page in pages:
        place(page)
    return col


def rows(pages: list[str], col: dict[str, int],
         edges: list[relations.Edge]) -> dict[str, int]:
    """Page -> row in its column.

    The first column is sorted by path. Each later column is sorted by the
    mean row of the linked pages in earlier columns, then by path.
    """
    inside = set(pages)
    left: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        for a, b in ((e.page, e.target), (e.target, e.page)):
            if a in inside and b in inside and col[b] < col[a]:
                left[a].append(b)
    row: dict[str, int] = {}
    for c in sorted({col[p] for p in pages}):

        def key(p: str) -> tuple[float, str]:
            placed = [row[q] for q in left[p] if q in row]
            return (sum(placed) / len(placed) if placed else 0.0, p)

        here = sorted((p for p in pages if col[p] == c), key=key)
        for i, page in enumerate(here):
            row[page] = i
    return row


def bands(wiki: lint.Wiki,
          pages: list[str]) -> tuple[dict[str, list[str]], dict[str, str]]:
    """Topic -> its pages, in band order, and topic -> ``#rrggbb``.

    Topics and colours come from the Graph view settings
    (``graph_view.assign`` and ``color_groups`` without source pages), so a
    page sits in the band of the colour it has there. A source page goes to
    the first listing topic in the same order. Pages that no topic lists go
    to the last band, ``NO_TOPIC``.
    """
    groups = graph_view.assign(wiki, graph_view.shown_pages(wiki, False))
    colours = {t: f"#{g['color']['rgb']:06X}" for t, g in zip(
        groups, graph_view.color_groups(wiki, groups), strict=True)}
    owner = {p: t for t, ps in groups.items() for p in ps}
    listed = canvas.members(wiki)
    rank = {t: i for i, t in enumerate(groups)}
    out: dict[str, list[str]] = defaultdict(list)
    for page in pages:
        topic = owner.get(page) or min(
            (t for t in listed.get(page, ()) if t in rank),
            key=rank.get, default=NO_TOPIC)
        out[topic].append(page)
    order = sorted(out, key=lambda t: rank.get(t, len(rank)))
    return {t: out[t] for t in order}, colours


def _stack(groups: list[dict], stacks: int = STACKS) -> None:
    """Places the bands in ``stacks`` side-by-side stacks, below the legend.

    Bands keep their order; each goes to the stack that is shortest so far,
    which keeps the canvas close to square instead of one tall column.
    """
    heights = [LEGEND_H + BAND_GAP] * stacks
    chosen: list[list[dict]] = [[] for _ in range(stacks)]
    for g in groups:
        i = heights.index(min(heights))
        g["y"] = heights[i]
        heights[i] += g["height"] + BAND_GAP
        chosen[i].append(g)
    x = 0
    for stack in chosen:
        for g in stack:
            g["x"] = x
        x += max((g["width"] for g in stack), default=0) + BAND_GAP


def _legend(domains: list[str], n_pages: int, n_edges: int, n_implied: int,
            date: str, command: str) -> str:
    lines = [
        "# 頁面關係圖",
        "",
        f"- 產生日期：{date}；領域：{'、'.join(domains)}；"
        f"{n_pages} 頁、畫出 {n_edges} 條關係",
        "- 只畫 frontmatter 有寫 requires／extends／alternative_to／"
        "contradicts 的頁（schema §3）；其他內文連結看關聯圖",
        "- 每個框是一個主題，框的顏色和關聯圖的顏色群組相同"
        "（最後一個無色框放不屬於任何主題的頁）；"
        "框內由左到右：一頁放在它 requires 或 extends 的頁的右邊",
        "- 線的顏色：" + "、".join(
            f"{label}（{rel}）" for rel, (_c, label) in STYLE.items())
        + "；需要先讀最多，線上不加文字",
        f"- 可以從其他線推出的需要先讀不畫（{n_implied} 條）："
        "A 需要 B、B 需要 C 時，不畫 A 需要 C",
        "- 箭頭方向是宣告的方向（A→B：A 宣告和 B 的關係）；"
        "替代做法與說法矛盾是雙向的，不畫箭頭",
        "- 重新產生（會覆蓋手動調整的位置）：",
        f"  `{command}`",
    ]
    return "\n".join(lines)


def build(wiki: lint.Wiki, domains: list[str], date: str,
          command: str) -> dict:
    """The canvas document."""
    declared = edges_for(wiki, domains)
    hidden = implied(declared)
    edges = [e for e in declared if e not in hidden]
    pages = sorted({e.page for e in declared} | {e.target for e in declared})
    by_topic, colours = bands(wiki, pages)
    groups: list[dict] = []
    cells: dict[str, tuple[str, int, int]] = {}
    for topic, members in by_topic.items():
        col = columns(members, edges)
        row = rows(members, col, edges)
        n_cols = max(col.values()) + 1
        n_rows = max(row.values()) + 1
        group = {"id": canvas.node_id(f"band:{topic}"), "type": "group",
                 "label": (canvas._title(wiki.topics[topic], topic)
                           if topic else "不屬於任何主題"),
                 "x": 0, "y": 0,
                 "width": 2 * PAD + n_cols * CARD_W + (n_cols - 1) * COL_GAP,
                 "height": 2 * PAD + n_rows * CARD_H
                 + (n_rows - 1) * ROW_GAP}
        if topic in colours:
            group["color"] = colours[topic]
        groups.append(group)
        cells.update((p, (group["id"], col[p], row[p])) for p in members)
    _stack(groups)
    where = {g["id"]: g for g in groups}
    cards: dict[str, dict] = {}
    for page, (gid, c, r) in cells.items():
        g = where[gid]
        cards[page] = {
            "id": canvas.node_id(page), "type": "file", "file": page,
            "x": g["x"] + PAD + c * (CARD_W + COL_GAP),
            "y": g["y"] + PAD + r * (CARD_H + ROW_GAP),
            "width": CARD_W, "height": CARD_H}
    legend = {"id": canvas.node_id("legend"), "type": "text",
              "text": _legend(domains, len(pages), len(edges), len(hidden),
                              date, command),
              "x": 0, "y": 0, "width": LEGEND_W, "height": LEGEND_H}
    out_edges = []
    for e in edges:
        a, b = cards[e.page], cards[e.target]
        from_side, to_side = canvas._sides(a, b)
        colour, label = STYLE[e.relation]
        edge = {
            "id": canvas.node_id(f"rel:{e.page}:{e.relation}:{e.target}"),
            "fromNode": a["id"], "fromSide": from_side, "fromEnd": "none",
            "toNode": b["id"], "toSide": to_side,
            "toEnd": ("none" if e.relation in relations.SYMMETRIC
                      else "arrow"),
            "color": colour}
        if e.relation not in UNLABELLED:
            edge["label"] = label
        out_edges.append(edge)
    # Groups first, so cards are drawn on top of them.
    return {"nodes": [legend, *groups, *cards.values()], "edges": out_edges}


def main(argv: list[str] | None = None) -> int:
    """Writes or prints the relation canvas."""
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[0] + "\n\n"
        + '只畫有 requires、extends、alternative_to、contradicts 的頁；能由其'
          '他 requires 推出的 requires 不畫。每個主題一個框，顏色與歸屬同 grap'
          'h_view.py。重跑會覆蓋整個檔案。lint 不檢查 canvas。',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--domains", nargs="+",
                        help="domains to draw (default: all)")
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
    command = "uv run python -I tools/relation_canvas.py"
    if args.domains:
        command += f" --domains {' '.join(domains)}"
    if args.out != DEFAULT_OUT:
        command += f" --out {args.out}"
    text = canvas.render(build(wiki, domains, args.date, command))
    if args.print:
        print(text, end="")
        return 0
    out = root / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
