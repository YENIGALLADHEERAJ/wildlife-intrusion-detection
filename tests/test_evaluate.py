from evaluate import score


def test_score():
    rows = [
        ("tiger", {"tiger"}),
        ("deer", set()),
        ("", set()),
        ("", {"bear"}),
        ("leopard", {"tiger"}),
    ]
    assert score(rows) == {
        "correct": 1,
        "unnamed": 0,
        "missed": 2,
        "false_alarm": 2,
        "quiet_ok": 1,
    }


def test_alert_without_a_species_is_counted_on_its_own():
    result = score([("tiger", {"unidentified animal"})])
    assert result["unnamed"] == 1
    assert result["missed"] == 0 and result["false_alarm"] == 0


def test_extra_wrong_name_beside_the_right_one_is_a_false_alarm():
    result = score([("deer", {"deer", "bear"})])
    assert result["correct"] == 1 and result["false_alarm"] == 1
