from courier.dispatch import Dispatcher, Van
from courier.parcels import Parcel
from courier.roads import RoadMap


def test_van_can_be_filled_to_the_limit():
    van = Van("big", 100)
    parcels = [Parcel("a", 60), Parcel("b", 30), Parcel("c", 10)]
    assert Dispatcher(RoadMap(), "depot").fill([van], parcels) == []
    assert van.loaded_kg() == 100


def test_too_heavy_parcel_stays():
    van = Van("small", 20)
    heavy = Parcel("a", 25)
    assert Dispatcher(RoadMap(), "depot").fill([van], [heavy]) == [heavy]
