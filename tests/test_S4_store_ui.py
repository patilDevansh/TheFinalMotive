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


def test_home_page_has_a_shopper_placeholder_asking_for_twelve():
    home = read("pages/HomePage.jsx")
    assert "HOME_RECOMMENDATIONS = 12" in home
    assert "{ id: PLACEHOLDER_ID, [COUNT_ATTRIBUTE]: HOME_RECOMMENDATIONS }" in home
    assert "ITEM_ATTRIBUTE" not in home  # shopper context, not a product
    assert 'key={account ? account.visitorid : "guest"}' in home
    assert 'COUNT_ATTRIBUTE = "data-motive-count"' in read("motive.js")


def test_shopper_id_is_applied_before_the_snippet_sees_a_new_placeholder():
    app = read("App.jsx")
    assert "useLayoutEffect(() => {\n    saveAccount(account);\n    applyShopperId(account);" in app


def test_home_hero_offers_sign_in_only_to_guests():
    home = read("pages/HomePage.jsx")
    hero = home[home.index('className="hero-ctas"'):home.index('className="hero-art"')]
    assert "{account ? (" in hero
    assert "Signed in as {account.displayName}" in hero
