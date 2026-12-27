from courier.dispatch import Dispatcher, Van
from courier.parcels import Parcel
from courier.roads import RoadMap


def test_single_parcel_that_fits_exactly():
    van = Van("tiny", 12)
    assert van.has_room(Parcel("a", 12))
    assert not van.has_room(Parcel("a", 12.1))


def test_two_vans_filled_exactly():
    vans = [Van("one", 15), Van("two", 10)]
    parcels = [Parcel("a", 10), Parcel("b", 10), Parcel("c", 5)]
    assert Dispatcher(RoadMap(), "depot").fill(vans, parcels) == []
    assert [van.loaded_kg() for van in vans] == [15, 10]
