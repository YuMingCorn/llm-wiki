"""Obsidian Graph view settings coloured by topic (schema §2 「畫布」 nearby).

Writes the search filter and colour groups of ``.obsidian/graph.json`` so the
graph shows one colour per topic. Usage::

    uv run python -I tools/graph_view.py [--show-sources] [--apply] [--force]

How it decides:

- Filter: everything under ``wiki/`` except the index pages, the log and the
  overview; ``/sources/`` pages are hidden too unless ``--show-sources``.
- A page's topic is the first topic page, in the domain sub-index order, that
  lists it (the same membership as ``canvas.py``). Topic pages take their own
  colour. Pages that no topic lists keep Obsidian's default colour.
- Each group's query names its pages by full path, so the groups never
  overlap and the order of the groups does not matter.
- The domain with the most topic pages gets distinct hues; other domains get
  greys, so its clusters stand out.

Only the ``search`` and ``colorGroups`` keys change; every other setting
(forces, display, the open/closed panels) is kept. Without ``--apply`` it
prints the new file. Obsidian rewrites ``graph.json`` from memory, so the tool
refuses to write while Obsidian is running unless ``--force``.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

# -I drops the script directory from sys.path; _paths lives next to this file.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _paths  # noqa: E402  (resource limits)
import canvas  # noqa: E402
import lint  # noqa: E402

GRAPH_JSON = ".obsidian/graph.json"
# Tableau 10, a categorical palette with distinct hues.
HUES = (0x4E79A7, 0xF28E2B, 0xE15759, 0x76B7B2, 0x59A14F,
        0xEDC948, 0xB07AA1, 0xFF9DA7, 0x9C755F, 0x17BECF)
GREYS = (0x8C8C8C, 0xB0B0B0, 0x6E6E6E, 0xC8C8C8)


def highlight_domain(wiki: lint.Wiki) -> str:
    """The domain with the most topic pages (ties: alphabetical; none: "")."""
    return min(sorted(wiki.domains), default="",
               key=lambda d: -len(canvas.domain_topics(wiki, d)))


def topic_order(wiki: lint.Wiki) -> list[str]:
    """All topic pages, the highlighted domain first, then sub-index order."""
    top = highlight_domain(wiki)
    domains = sorted(wiki.domains, key=lambda d: d != top)
    return [t for d in domains for t in canvas.domain_topics(wiki, d)]


def assign(wiki: lint.Wiki, shown: set[str]) -> dict[str, list[str]]:
    """Topic page -> the shown pages coloured with it (topic page first)."""
    order = topic_order(wiki)
    rank = {t: i for i, t in enumerate(order)}
    groups: dict[str, list[str]] = {t: [t] if t in shown else [] for t in order}
    for page, topics in sorted(canvas.members(wiki).items()):
        if page in shown and page not in wiki.topics:
            groups[min(topics, key=rank.__getitem__)].append(page)
    return groups


def search_filter(wiki: lint.Wiki, show_sources: bool) -> str:
    """The Graph view search: wiki pages minus indexes, log and overview.

    ``path:`` matches a substring, so ``path:wiki`` alone also keeps
    ``template/wiki/``; that folder and the generated ``wiki/meta/`` and
    ``wiki/canvases/`` are hidden explicitly.
    """
    hidden = ["template/", "wiki/meta/", "wiki/canvases/",
              "wiki/index.md", "wiki/log.md", "wiki/overview.md",
              *(f"wiki/{d}/index.md" for d in sorted(wiki.domains))]
    parts = ["path:wiki", *(f'-path:"{p}"' for p in hidden)]
    if not show_sources:
        parts.append('-path:"/sources/"')
    return " ".join(parts)


def shown_pages(wiki: lint.Wiki, show_sources: bool) -> set[str]:
    """Content and topic pages the filter keeps."""
    keys = set(wiki.pages) | set(wiki.topics)
    return {k for k in keys if not k.startswith("wiki/meta/")
            and (show_sources or "/sources/" not in k)}


def color_groups(wiki: lint.Wiki, groups: dict[str, list[str]]) -> list[dict]:
    """Obsidian colour groups, one per topic that has shown pages."""
    out, hue, grey = [], 0, 0
    top = highlight_domain(wiki)
    for topic, pages in groups.items():
        if not pages:
            continue
        if topic.startswith(f"wiki/{top}/"):
            rgb, hue = HUES[hue % len(HUES)], hue + 1
        else:
            rgb, grey = GREYS[grey % len(GREYS)], grey + 1
        query = " OR ".join(f'path:"{p}"' for p in pages)
        out.append({"query": query, "color": {"a": 1, "rgb": rgb}})
    return out


def build(wiki: lint.Wiki, current: dict, show_sources: bool) -> dict:
    """``current`` with the search filter and colour groups replaced."""
    groups = assign(wiki, shown_pages(wiki, show_sources))
    return {**current, "search": search_filter(wiki, show_sources),
            "colorGroups": color_groups(wiki, groups)}


def summary(wiki: lint.Wiki, show_sources: bool) -> list[str]:
    """One line per topic group, then the shown pages without a colour."""
    shown = shown_pages(wiki, show_sources)
    groups = assign(wiki, shown)
    lines = []
    for topic, pages in groups.items():
        if pages:
            title = (wiki.topics[topic].frontmatter or {}).get("title", topic)
            lines.append(f"{len(pages):4d}  {title}  ({topic})")
    coloured = {p for pages in groups.values() for p in pages}
    lines.append(f"{len(shown):4d}  shown pages in total")
    lines += [f"   -  no topic: {p}" for p in sorted(shown - coloured)]
    return lines


def obsidian_running() -> bool:
    """Whether an Obsidian process is running on this machine."""
    if sys.platform == "win32":
        cmd = ["tasklist", "/FI", "IMAGENAME eq Obsidian.exe", "/NH"]
    else:
        cmd = ["pgrep", "-x", "obsidian"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                check=False)
    except OSError:
        return False
    if sys.platform == "win32":
        return "obsidian.exe" in result.stdout.lower()
    return result.returncode == 0


def main(argv: list[str] | None = None) -> int:
    """Prints or writes the Graph view settings."""
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[0] + "\n\n"
        + '只改寫 .obsidian/graph.json 的 search 與 colorGroups；預設只印出，-'
          '-apply 才寫入。Obsidian 執行中會從記憶體蓋回 graph.json，所以這時拒'
          '絕寫入，除非 --force。.obsidian/ 不進 git。',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--show-sources", action="store_true",
                        help="keep source pages in the graph")
    parser.add_argument("--apply", action="store_true",
                        help=f"write {GRAPH_JSON} (default: print it)")
    parser.add_argument("--force", action="store_true",
                        help="write even while Obsidian is running")
    args = parser.parse_args(argv)
    root = _paths.ROOT
    wiki = lint.load(root)
    path = root / GRAPH_JSON
    current = (json.loads(path.read_text(encoding="utf-8"))
               if path.exists() else {})
    text = json.dumps(build(wiki, current, args.show_sources),
                      ensure_ascii=False, indent=2) + "\n"
    for line in summary(wiki, args.show_sources):
        print(line, file=sys.stderr)
    if not args.apply:
        print(text, end="")
        return 0
    if obsidian_running() and not args.force:
        print("Obsidian is running and would overwrite the file; close it "
              "first or pass --force", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {GRAPH_JSON}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
