from library.holds import HoldList


def make_list(*members):
    holds = HoldList()
    for member in members:
        holds.place("x", member)
    return holds


def test_whole_queue_in_order():
    holds = make_list(5, 9, 2)
    assert [holds.next_member("x") for _ in range(4)] == [5, 9, 2, None]


def test_positions_move_up():
    holds = make_list(5, 9, 2)
    holds.next_member("x")
    assert holds.position("x", 9) == 1
    assert holds.position("x", 2) == 2
    assert holds.position("x", 5) is None


def test_cancelled_member_is_skipped():
    holds = make_list(5, 9, 2)
    holds.cancel("x", 5)
    assert holds.next_member("x") == 9
