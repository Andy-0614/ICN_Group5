from input.confirm_guard import CONFIRM_SECONDS, ConfirmGuard


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_second_tap_in_time_confirms():
    guard = ConfirmGuard(Clock())
    assert not guard.confirm("x")
    assert "x" in guard.armed_keys()
    assert guard.confirm("x")
    assert "x" not in guard.armed_keys()


def test_tap_after_timeout_only_arms_again():
    clock = Clock()
    guard = ConfirmGuard(clock)
    guard.confirm("x")
    clock.now = CONFIRM_SECONDS + 0.1
    assert "x" not in guard.armed_keys()
    assert not guard.confirm("x")
    assert guard.confirm("x")


def test_arming_another_action_disarms_the_first():
    guard = ConfirmGuard(Clock())
    guard.confirm("kick:a")
    assert not guard.confirm("kick:b")
    assert guard.armed_keys() == frozenset({"kick:b"})
    assert not guard.confirm("kick:a")
