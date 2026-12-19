import json

import lint
import relation_canvas
from test_canvas import INDEX, TOPIC, put

REL_PAGE = "---\ntitle: {name}\ntype: concept\n{fm}---\n\n# {name}\n\n{body}\n"
C = "wiki/music/concepts/"


def make_wiki(root):
    """base <- mid <- top (requires, plus top -> base implied by the chain);
    alt <-> top; c1 <-> c2 contradicts. Topic T lists base, mid and top."""
    put(root, "wiki/index.md", "# Index\n")
    put(root, "wiki/music/index.md", INDEX.format(
        label="Music", body="- [T](topics/t.md)"))
    put(root, "wiki/music/topics/t.md", TOPIC.format(
        title="T", body="- [base](../concepts/base.md)\n"
        "- [mid](../concepts/mid.md)\n- [top](../concepts/top.md)"))
    pages = {
        "base": "", "alt": "alternative_to: [wiki/music/concepts/top.md]\n",
        "mid": "requires: [wiki/music/concepts/base.md]\n",
        "top": "requires: [wiki/music/concepts/mid.md, "
               "wiki/music/concepts/base.md]\n"
               "alternative_to: [wiki/music/concepts/alt.md]\n",
        "c1": "contradicts: [wiki/music/concepts/c2.md]\n",
        "c2": "contradicts: [wiki/music/concepts/c1.md]\n",
        "lonely": "",
    }
    for name, fm in pages.items():
        put(root, f"{C}{name}.md", REL_PAGE.format(name=name, fm=fm, body=""))
    return lint.load(root)


def build(tmp_path):
    return relation_canvas.build(make_wiki(tmp_path), ["music"], "d", "cmd")


def test_columns_put_prerequisites_left(tmp_path):
    wiki = make_wiki(tmp_path)
    edges = relation_canvas.edges_for(wiki, ["music"])
    col = relation_canvas.columns(
        sorted({e.page for e in edges} | {e.target for e in edges}), edges)
    assert col[C + "base.md"] == 0
    assert col[C + "mid.md"] == 1
    assert col[C + "top.md"] == 2
    assert col[C + "alt.md"] == 0  # alternative_to does not order pages


def test_implied_requires_not_drawn(tmp_path):
    edges = relation_canvas.edges_for(make_wiki(tmp_path), ["music"])
    hidden = relation_canvas.implied(edges)
    assert [(e.page, e.target) for e in hidden] == [
        (C + "top.md", C + "base.md")]
    doc = build(tmp_path)
    ids = {n["id"]: n.get("file") for n in doc["nodes"]}
    drawn = {(ids[e["fromNode"]], ids[e["toNode"]]) for e in doc["edges"]}
    assert (C + "top.md", C + "base.md") not in drawn
    assert (C + "top.md", C + "mid.md") in drawn


def test_symmetric_once_without_arrow_and_labels(tmp_path):
    edges = build(tmp_path)["edges"]
    labels = [e.get("label") for e in edges]
    assert labels.count("說法矛盾") == 1
    assert labels.count("替代做法") == 1
    assert labels.count(None) == 2  # requires edges carry no label
    for e in edges:
        assert (e["toEnd"] == "arrow") == ("label" not in e)


def test_one_band_per_topic(tmp_path):
    doc = build(tmp_path)
    groups = [n for n in doc["nodes"] if n["type"] == "group"]
    files = {n["file"]: n for n in doc["nodes"] if n["type"] == "file"}
    assert [g["label"] for g in groups] == ["T", "不屬於任何主題"]
    assert groups[0]["color"].startswith("#")
    assert "color" not in groups[1]
    assert C + "lonely.md" not in files
    assert len(files) == 6

    def inside(card, g):
        return (g["x"] <= card["x"]
                and card["x"] + card["width"] <= g["x"] + g["width"]
                and g["y"] <= card["y"]
                and card["y"] + card["height"] <= g["y"] + g["height"])

    for name in ("base", "mid", "top"):
        assert inside(files[C + name + ".md"], groups[0])
    for name in ("alt", "c1", "c2"):
        assert inside(files[C + name + ".md"], groups[1])
    # Inside a band the chain still reads left to right.
    xs = [files[C + n + ".md"]["x"] for n in ("base", "mid", "top")]
    assert xs == sorted(xs) and len(set(xs)) == 3


def test_extends_cycle_still_places_every_page():
    edges = [relation_canvas.relations.Edge("a", "extends", "b"),
             relation_canvas.relations.Edge("b", "extends", "a")]
    col = relation_canvas.columns(["a", "b"], edges)
    assert set(col) == {"a", "b"}


def test_output_is_deterministic(tmp_path):
    wiki = make_wiki(tmp_path)
    a = relation_canvas.build(wiki, ["music"], "d", "cmd")
    assert json.dumps(a) == json.dumps(
        relation_canvas.build(wiki, ["music"], "d", "cmd"))
