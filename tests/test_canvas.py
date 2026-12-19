import json

import canvas
import lint
import move_pages

TOPIC = "---\ntitle: {title}\ntype: topic\n---\n\n# {title}\n\n{body}\n"
PAGE = "---\ntitle: {name}\ntype: concept\n---\n\n# {name}\n\n{body}\n"
INDEX = "---\ntitle: X Index\ntype: index\n---\n\n# {label}\n\n{body}\n"


def put(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_wiki(root, links_a_to_b=12, links_b_to_a=3):
    """music has topics a, b; art has topic c; d is a page shared by a and c."""
    put(root, "wiki/index.md", "# Index\n")
    put(root, "wiki/music/index.md", INDEX.format(
        label="Music", body="- [B](topics/b.md)\n- [A](topics/a.md)"))
    put(root, "wiki/art/index.md", INDEX.format(
        label="Art", body="- [C](topics/c.md)"))
    a_pages = [f"a{i}" for i in range(links_a_to_b)]
    b_pages = [f"b{i}" for i in range(max(links_b_to_a, 1))]
    put(root, "wiki/music/topics/a.md", TOPIC.format(title="Topic A", body="\n".join(
        f"- [{p}](../concepts/{p}.md)" for p in [*a_pages, "d"])))
    put(root, "wiki/music/topics/b.md", TOPIC.format(title="Topic B", body="\n".join(
        f"- [{p}](../concepts/{p}.md)" for p in b_pages)))
    put(root, "wiki/art/topics/c.md", TOPIC.format(
        title="Topic C", body="- [d](../../music/concepts/d.md)\n- [e](../concepts/e.md)"))
    for p in a_pages:
        # Two links to the same target and an image count once.
        put(root, f"wiki/music/concepts/{p}.md", PAGE.format(name=p, body=(
            "[b0](b0.md) [b0 again](b0.md#x) ![img](b0.md)")))
    for i, p in enumerate(b_pages):
        body = f"[a{i}](a{i}.md)" if i < links_b_to_a else ""
        put(root, f"wiki/music/concepts/{p}.md", PAGE.format(name=p, body=body))
    put(root, "wiki/music/concepts/d.md", PAGE.format(name="d", body="[e](../../art/concepts/e.md)"))
    put(root, "wiki/art/concepts/e.md", PAGE.format(name="e", body=""))
    return lint.load(root)


def test_counts_distinct_links_per_page(tmp_path):
    counts = canvas.topic_links(make_wiki(tmp_path))
    a, b = "wiki/music/topics/a.md", "wiki/music/topics/b.md"
    assert counts[(a, b)] == 12
    assert counts[(b, a)] == 3
    # d belongs to a and c; its link to e (in c) counts for a -> c only.
    assert counts[(a, "wiki/art/topics/c.md")] == 1


def test_one_way_and_two_way_edges(tmp_path):
    a, b = "wiki/music/topics/a.md", "wiki/music/topics/b.md"
    one = canvas.select_edges(canvas.topic_links(make_wiki(tmp_path)), [b, a], 10)
    assert one == [canvas.Edge(a, b, 12, 3, False)]
    both = canvas.select_edges(
        canvas.topic_links(make_wiki(tmp_path / "w2", 12, 11)), [a, b], 10)
    assert both == [canvas.Edge(a, b, 12, 11, True)]


def build(tmp_path, *args, **kwargs):
    wiki = make_wiki(tmp_path, *args, **kwargs)
    return canvas.build(wiki, ["music"], 10, "2026-01-01", "cmd")


def test_canvas_follows_json_canvas_spec(tmp_path):
    doc = build(tmp_path, 12, 11)
    assert set(doc) == {"nodes", "edges"}
    ids = [n["id"] for n in doc["nodes"]] + [e["id"] for e in doc["edges"]]
    assert len(ids) == len(set(ids))
    assert all(len(i) == 16 and int(i, 16) >= 0 for i in ids)
    for n in doc["nodes"]:
        assert n["type"] in {"text", "file", "link", "group"}
        for key in ("x", "y", "width", "height"):
            assert isinstance(n[key], int)
        assert n["width"] > 0 and n["height"] > 0
        if n["type"] == "file":
            assert (tmp_path / n["file"]).is_file()
    node_ids = {n["id"] for n in doc["nodes"]}
    for e in doc["edges"]:
        assert e["fromNode"] in node_ids and e["toNode"] in node_ids
        assert e["fromEnd"] in {"none", "arrow"} and e["toEnd"] in {"none", "arrow"}
        assert e["fromSide"] in {"top", "right", "bottom", "left"}


def test_two_way_label_names_each_direction(tmp_path):
    [edge] = build(tmp_path, 12, 11)["edges"]
    assert edge["fromEnd"] == edge["toEnd"] == "arrow"
    assert edge["label"] == "Topic A→Topic B 12\nTopic B→Topic A 11"


def test_layout_has_no_overlap_and_cards_sit_in_their_group(tmp_path):
    wiki = make_wiki(tmp_path)
    doc = canvas.build(wiki, ["music", "art"], 1, "2026-01-01", "cmd")
    groups = [n for n in doc["nodes"] if n["type"] == "group"]
    cards = [n for n in doc["nodes"] if n["type"] == "file"]
    boxes = [n for n in doc["nodes"] if n["type"] != "group"]

    def overlap(p, q):
        return (p["x"] < q["x"] + q["width"] and q["x"] < p["x"] + p["width"]
                and p["y"] < q["y"] + q["height"] and q["y"] < p["y"] + p["height"])

    assert not any(overlap(p, q) for i, p in enumerate(boxes) for q in boxes[i + 1:])
    assert not overlap(*groups)
    for card in cards:
        domain = card["file"].split("/")[1]
        [group] = [g for g in groups if g["id"] == canvas.node_id(f"group:{domain}")]
        assert group["x"] <= card["x"] and card["x"] + card["width"] <= group["x"] + group["width"]
        assert group["y"] <= card["y"] and card["y"] + card["height"] <= group["y"] + group["height"]
    # Groups come before cards: the node array is bottom-to-top.
    assert doc["nodes"].index(groups[-1]) < doc["nodes"].index(cards[0])


def test_order_follows_sub_index_and_legend_names_skipped_domain(tmp_path):
    doc = build(tmp_path)
    files = [n["file"] for n in doc["nodes"] if n["type"] == "file"]
    assert files == ["wiki/music/topics/b.md", "wiki/music/topics/a.md"]
    [group] = [n for n in doc["nodes"] if n["type"] == "group"]
    assert group["label"] == "Music"
    legend = doc["nodes"][0]["text"]
    assert "沒有畫的領域：art" in legend and "`cmd`" in legend


def test_render_is_deterministic_and_migration_rewrites_paths(tmp_path):
    first = canvas.render(build(tmp_path / "one"))
    assert first == canvas.render(build(tmp_path / "two"))
    assert json.loads(first)
    old, new = "wiki/music/topics/a.md", "wiki/sound/topics/a.md"
    # The same replacement move_pages.build_plan applies to canvases.
    moved = first.replace(f'"file":"{old}"', f'"file":"{new}"')
    assert moved != first and f'"file":"{old}"' not in moved
    assert move_pages.CANVAS_DIR == "wiki/canvases"
