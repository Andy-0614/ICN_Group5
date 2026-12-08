import pytest

from game.names import NAME_MAX, clean_name, name_error, parse_name_command, player_label


@pytest.mark.parametrize("name, error", [
    ("小明", None),
    ("", None),
    ("a" * NAME_MAX, None),
    ("a" * (NAME_MAX + 1), "name_too_long"),
    ("3 號玩家", "name_reserved"),
    ("Player 7", "name_reserved"),
    ("bad\tname", "name_invalid"),
])
def test_name_rules(name, error):
    assert name_error(name, []) == error


def test_names_are_unique_ignoring_case_and_spaces():
    assert name_error("andy", ["Andy"]) == "name_taken"
    assert name_error(clean_name("  Andy   Lee "), ["andy lee"]) == "name_taken"
    assert name_error("Andy2", ["Andy"]) is None


def test_parse_name_command():
    assert parse_name_command("n 小明") == "小明"
    assert parse_name_command("N   Andy  Lee ") == "Andy Lee"
    assert parse_name_command("n") == ""
    assert parse_name_command("1234") is None
    assert parse_name_command("no") is None


def test_player_label_falls_back_to_number():
    assert player_label(3, "", zh=True) == "3 號玩家"
    assert player_label(3, "", zh=False) == "player 3"
    assert player_label(3, "小明", zh=True) == "小明"
