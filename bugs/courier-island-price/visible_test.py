from courier.parcels import Parcel
from courier.pricing import quote
from courier.zones import ZoneMap

ZONES = ZoneMap({"IV": "region", "IV27": "island", "E": "city"})


def test_island_postcode():
    assert quote(Parcel("P1", 1, postcode="IV27 4AB"), ZONES) == 1590


def test_region_and_unknown_postcodes():
    assert quote(Parcel("P1", 1, postcode="IV30 1XY"), ZONES) == 650
    assert quote(Parcel("P2", 1, postcode="ZZ1 1ZZ"), ZONES) == 890
