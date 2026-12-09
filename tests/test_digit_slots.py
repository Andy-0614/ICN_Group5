from game.digit_slots import DigitSlots


def typed(slots, text):
    for digit in text:
        slots.type(digit)


def test_tap_clears_only_that_slot():
    slots = DigitSlots(4)
    typed(slots, "1234")
    slots.clear_at(1)
    assert slots.slots == ["1", "", "3", "4"]
    slots.type("9")
    assert slots.text == "1934"


def test_digit_after_duplicate_starts_over():
    slots = DigitSlots(4)
    typed(slots, "11")
    slots.type("5")
    assert slots.slots == ["5", "", "", ""]


def test_take_only_full_and_unique():
    slots = DigitSlots(4)
    typed(slots, "123")
    assert slots.take() is None
    typed(slots, "1234")
    assert slots.take() == "1234"
    assert slots.text == ""


def test_backspace_clears_last_filled():
    slots = DigitSlots(4)
    typed(slots, "12")
    slots.backspace()
    assert slots.slots == ["1", "", "", ""]
