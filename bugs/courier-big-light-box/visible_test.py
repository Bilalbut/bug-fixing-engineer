from courier.parcels import Parcel
from courier.pricing import quote
from courier.zones import ZoneMap

ZONES = ZoneMap({"E": "city"})


def test_box_with_pillows():
    parcel = Parcel("P1", 2, size_cm=(50, 50, 40), postcode="E1")
    assert quote(parcel, ZONES) == 450 + 19 * 60


def test_parcel_of_one_kilo():
    parcel = Parcel("P2", 1, size_cm=(20, 25, 10), postcode="E1")
    assert quote(parcel, ZONES) == 450
