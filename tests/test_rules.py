import pytest

from game.rules import DIGITS, check, duplicate_positions, gen_ans, gen_id, is_result


@pytest.mark.parametrize("guess, ans, expected", [
    ("1234", "1234", "4A0B"),
    ("4321", "1234", "0A4B"),
    ("1253", "1234", "2A1B"),
    ("5678", "1234", "0A0B"),
    ("0123", "3210", "0A4B"),
])
def test_check_counts_a_and_b(guess, ans, expected):
    assert check(guess, ans, 4) == expected


@pytest.mark.parametrize("guess, expected", [
    ("12a4", "must be all numbers"),
    ("１２３４", "must be all numbers"),
    ("123", "the length is wrong"),
    ("12345", "the length is wrong"),
    ("1123", "number cannot repeat"),
])
def test_check_rejects_bad_guess(guess, expected):
    assert check(guess, "1234", 4) == expected
    assert not is_result(expected)


@pytest.mark.parametrize("length", [1, 4, len(DIGITS)])
def test_gen_ans_has_unique_digits(length):
    ans = gen_ans(length)
    assert len(ans) == length
    assert len(set(ans)) == length
    assert set(ans) <= set(DIGITS)


def test_gen_id_is_unique():
    assert len({gen_id() for _ in range(1000)}) == 1000


def test_duplicate_positions():
    assert duplicate_positions("1213") == {0, 2}
    assert duplicate_positions("1234") == set()


def test_is_result():
    assert is_result("1A2B")
    assert is_result("10A0B")
    assert not is_result("1A2")
