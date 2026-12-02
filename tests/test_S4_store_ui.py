"""Store UI refresh: search route, and the snippet contract still holds after the redesign."""

from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "store" / "src"


def read(relative):
    return (SRC / relative).read_text()


def test_search_page_is_routed_and_searches_name_and_category():
    app = read("App.jsx")
    assert "#/search/<query>" in app
    assert '<SearchPage query={decodeURIComponent(id || "")} />' in app
    assert 'role="search"' in app
    search = read("pages/SearchPage.jsx")
    assert "`${p.name} ${p.category}`.toLowerCase()" in search
    assert "words.every" in search


def test_snippet_cards_are_restyled_without_touching_the_snippet():
    css = read("styles.css")
    assert "body #motive-recommendations .motive-card" in css
    assert "body #motive-recommendations .motive-reason" in css


def test_store_still_never_calls_motive_directly():
    for path in SRC.rglob("*.jsx"):
        text = path.read_text()
        assert "fetch(" not in text, path.name
        assert "window.Motive" not in text, path.name
