"""When the big card of a new NovaOS appears."""

import pytest

wm = pytest.importorskip("novaos.welcome.main")


class FakeSettings:
    def __init__(self, **values):
        self.values = values

    def value(self, key, default=None, type=None):  # noqa: A002 - QSettings signature
        return self.values.get(key, default)


@pytest.mark.parametrize("edition,values,shown", [
    (2, {"done": True, "nova2_tour": 2}, False),             # NovaOS 2: no card
    (3, {"done": False}, False),                             # assistant not done yet
    (3, {"done": True, "nova2_tour": 2}, True),              # after "NovaOS 3 holen"
    (3, {"done": True, "tour_edition": 3}, False),           # seen
])
def test_card_shown_once(monkeypatch, edition, values, shown):
    monkeypatch.setattr(wm, "edition", lambda: edition)
    monkeypatch.setattr(wm, "SETTINGS", FakeSettings(**values))
    monkeypatch.setattr(wm.sys, "argv", ["nova-welcome", "--autostart"])
    assert wm.show_tour(live=False) is shown


def test_no_old_wording():
    import inspect

    assert "just like before" not in inspect.getsource(wm)
