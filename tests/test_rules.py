from wildlife.config import Settings
from wildlife.labels import UNIDENTIFIED as U
from wildlife.rules import AlertGate


def run(*frames):
    gate = AlertGate(Settings())
    return [gate.update(set(names), t) for t, names in frames]


def test_one_frame_is_not_enough():
    assert run((0, ["tiger"]), (1, []), (2, []), (3, ["tiger"])) == [[], [], [], []]


def test_two_of_three_alerts_once():
    out = run((0, ["tiger"]), (1, []), (2, ["tiger"]), (3, ["tiger"]))
    assert out == [[], [], ["tiger"], []]


def test_repeats_after_cooldown():
    out = run((0, ["deer"]), (1, ["deer"]), (30, ["deer"]), (61, ["deer"]))
    assert out == [[], ["deer"], [], ["deer"]]


def test_flicker_gives_one_alert():
    out = run((0, [U]), (1, ["leopard"]), (2, [U]), (3, ["leopard"]), (4, [U]))
    assert sum(out, []) == ["leopard"]


def test_unclear_alone_alerts():
    assert run((0, [U]), (1, [U]))[-1] == [U]


def test_unclear_just_after_a_named_alert_is_quiet():
    out = run((0, ["bear"]), (1, ["bear"]), (2, []), (3, []), (4, [U]), (5, [U]))
    assert sum(out, []) == ["bear"]


def test_two_animals_both_alert():
    out = run((0, ["deer", "bear"]), (1, ["deer", "bear"]))
    assert sorted(out[-1]) == ["bear", "deer"]
