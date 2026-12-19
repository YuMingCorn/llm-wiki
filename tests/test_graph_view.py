import json

import graph_view
import lint
from test_canvas import PAGE, TOPIC, make_wiki, put


def wiki_with_source(root):
    make_wiki(root)
    put(root, "wiki/music/sources/2024-x-s.md", PAGE.format(name="s", body=""))
    put(root, "wiki/music/topics/b.md", TOPIC.format(
        title="Topic B", body="- [b0](../concepts/b0.md)\n"
        "- [s](../sources/2024-x-s.md)\n- [d](../concepts/d.md)"))
    return lint.load(root)


def test_first_topic_in_index_order_wins(tmp_path):
    wiki = wiki_with_source(tmp_path)
    groups = graph_view.assign(wiki, graph_view.shown_pages(wiki, False))
    a, b = "wiki/music/topics/a.md", "wiki/music/topics/b.md"
    # The music index lists b before a, so d (in a, b and c) goes to b.
    assert list(groups)[:2] == [b, a]
    assert "wiki/music/concepts/d.md" in groups[b]
    assert "wiki/music/concepts/d.md" not in groups[a]
    assert groups[a][0] == a
    # Source pages are hidden by default.
    assert all("/sources/" not in p for ps in groups.values() for p in ps)


def test_groups_never_overlap(tmp_path):
    wiki = wiki_with_source(tmp_path)
    shown = graph_view.shown_pages(wiki, True)
    groups = graph_view.assign(wiki, shown)
    pages = [p for ps in groups.values() for p in ps]
    assert len(pages) == len(set(pages))
    assert "wiki/music/sources/2024-x-s.md" in pages


def test_highlight_domain_gets_hues(tmp_path):
    wiki = make_wiki(tmp_path)
    cg = graph_view.color_groups(
        wiki, graph_view.assign(wiki, graph_view.shown_pages(wiki, False)))
    rgbs = [g["color"]["rgb"] for g in cg]
    assert rgbs[:2] == list(graph_view.HUES[:2])
    assert rgbs[2] == graph_view.GREYS[0]  # art is not highlighted
    assert cg[0]["query"].startswith('path:"wiki/music/topics/b.md" OR ')


def test_domain_with_most_topics_is_highlighted(tmp_path):
    # music lists two topics (a, b), art one (c).
    assert graph_view.highlight_domain(make_wiki(tmp_path)) == "music"


def test_blank_wiki_has_no_highlight_and_no_groups(tmp_path):
    (tmp_path / "wiki").mkdir()
    wiki = lint.load(tmp_path)
    assert graph_view.highlight_domain(wiki) == ""
    assert graph_view.build(wiki, {}, False)["colorGroups"] == []


def test_filter_and_other_settings_kept(tmp_path):
    wiki = make_wiki(tmp_path)
    out = graph_view.build(wiki, {"repelStrength": 10, "search": "old",
                                  "colorGroups": []}, False)
    assert out["repelStrength"] == 10
    assert out["search"].startswith("path:wiki ")
    assert '-path:"/sources/"' in out["search"]
    assert '-path:"wiki/art/index.md"' in out["search"]
    assert '-path:"template/"' in out["search"]
    assert '-path:"wiki/meta/"' in out["search"]
    shown = graph_view.build(wiki, {}, True)["search"]
    assert "/sources/" not in shown


def test_apply_refuses_while_obsidian_runs(tmp_path, monkeypatch):
    make_wiki(tmp_path)
    monkeypatch.setattr(graph_view._paths, "ROOT", tmp_path)
    monkeypatch.setattr(graph_view, "obsidian_running", lambda: True)
    assert graph_view.main(["--apply"]) == 1
    assert not (tmp_path / graph_view.GRAPH_JSON).exists()
    assert graph_view.main(["--apply", "--force"]) == 0
    data = json.loads((tmp_path / graph_view.GRAPH_JSON).read_text("utf-8"))
    assert data["colorGroups"]
