from ui import skins


def test_every_form_has_unique_skins_and_open_classic():
    seen = set()
    for form in skins.FORMS:
        items = skins.items(form)
        assert len(items) >= 10, form
        assert items[0][2] is None, form
        for skin_id, name, rule in items:
            assert skin_id not in seen
            seen.add(skin_id)
            assert name
            assert rule is None or rule[0] in skins.WHAT


def test_every_skin_draws():
    for form in skins.FORMS:
        for skin_id in skins.ids(form):
            img = skins.form_image(form, skin_id, (255, 150, 20), (0, 200, 255), "frog", n=64)
            assert img.size == (64, 64)
            assert img.getbbox() is not None, skin_id


def test_choice_is_kept_per_form(monkeypatch):
    monkeypatch.setattr(skins.settings, "save", lambda: None)
    monkeypatch.setitem(skins.settings.values, "stats", {"attempts": 1000, "completed": 100})
    skins.choose(skin_id="ship_dragon", form="ship")
    skins.choose(skin_id="frog")
    assert skins.current("ship")[0] == "ship_dragon"
    assert skins.current("cube")[0] == "frog"
    assert skins.current("ball")[0] == skins.ids("ball")[0]


def test_locked_skin_falls_back_to_classic(monkeypatch):
    monkeypatch.setattr(skins.settings, "save", lambda: None)
    monkeypatch.setitem(skins.settings.values, "stats", {"attempts": 0, "completed": 0})
    monkeypatch.setitem(skins.settings.values, "skin_ufo", "ufo_crown")
    assert not skins.is_open("ufo_crown")
    assert skins.current("ufo")[0] == "ufo_classic"
    assert "Пройди" in skins.lock_text("ufo_crown")
