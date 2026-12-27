import pytest

from courier.dispatch import Dispatcher, Van
from courier.roads import NoRoute, RoadMap

BIG = Van("big", 900)
SMALL = Van("small", 300, pays_tolls=False)


def make_dispatcher():
    roads = RoadMap()
    roads.add_road("yard", "north", 30, toll=True)
    roads.add_road("yard", "west", 40)
    roads.add_road("west", "north", 20)
    roads.add_road("yard", "isle", 8, toll=True)
    return Dispatcher(roads, "yard")


def test_big_van_after_small_van():
    dispatcher = make_dispatcher()
    assert dispatcher.route(SMALL, "north") == (60, ["yard", "west", "north"])
    assert dispatcher.route(BIG, "north") == (30, ["yard", "north"])


def test_minutes_for_both_vans():
    dispatcher = make_dispatcher()
    assert dispatcher.minutes(BIG, "north") == 35
    assert dispatcher.minutes(SMALL, "north") == 65


def test_no_free_road_at_all():
    dispatcher = make_dispatcher()
    assert dispatcher.route(BIG, "isle")[0] == 8
    with pytest.raises(NoRoute):
        dispatcher.route(SMALL, "isle")


def test_answers_are_still_reused():
    dispatcher = make_dispatcher()
    assert dispatcher.route(BIG, "west") is dispatcher.route(BIG, "west")
