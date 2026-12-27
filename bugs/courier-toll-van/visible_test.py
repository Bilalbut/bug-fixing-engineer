from courier.dispatch import Dispatcher, Van
from courier.roads import RoadMap


def make_dispatcher():
    roads = RoadMap()
    roads.add_road("depot", "harbour", 10, toll=True)
    roads.add_road("depot", "mill", 12)
    roads.add_road("mill", "harbour", 13)
    return Dispatcher(roads, "depot")


def test_small_van_after_big_van():
    dispatcher = make_dispatcher()
    assert dispatcher.route(Van("big", 900), "harbour")[0] == 10
    assert dispatcher.route(Van("small", 300, pays_tolls=False), "harbour")[0] == 25


def test_small_van_alone():
    dispatcher = make_dispatcher()
    km, places = dispatcher.route(Van("small", 300, pays_tolls=False), "harbour")
    assert (km, places) == (25, ["depot", "mill", "harbour"])
