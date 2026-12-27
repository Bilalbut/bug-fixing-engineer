from courier.parcels import Parcel, billed_weight
from courier.pricing import quote
from courier.zones import ZoneMap

ZONES = ZoneMap({"E": "city", "N": "region"})


def test_small_heavy_parcel():
    assert billed_weight(Parcel("a", 9, size_cm=(10, 10, 10))) == 9


def test_large_light_parcel():
    assert billed_weight(Parcel("b", 1, size_cm=(100, 50, 20))) == 20


def test_prices():
    heavy = Parcel("a", 9, size_cm=(10, 10, 10), postcode="N1")
    light = Parcel("b", 0.5, size_cm=(30, 50, 20), postcode="N1", fragile=True)
    assert quote(heavy, ZONES) == 650 + 8 * 90
    assert quote(light, ZONES) == 650 + 5 * 90 + 250
