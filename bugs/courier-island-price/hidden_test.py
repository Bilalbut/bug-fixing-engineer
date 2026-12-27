from courier.parcels import Parcel
from courier.pricing import quote_all
from courier.zones import ZoneMap

ZONES = ZoneMap({"1": "region", "10": "city", "10 99": "island", "7": "island"})


def test_three_levels():
    assert ZONES.zone_of("1500") == "region"
    assert ZONES.zone_of("1055") == "city"
    assert ZONES.zone_of("10991") == "island"


def test_small_letters_and_exact_code():
    zones = ZoneMap({"ab": "region", "ab1": "city"})
    assert zones.zone_of("AB 1") == "city"
    assert zones.zone_of("ab2") == "region"


def test_unknown_and_empty():
    assert ZONES.zone_of("9999") == "national"
    assert ZONES.zone_of("") == "national"


def test_price_of_a_group():
    parcels = [Parcel("a", 1, postcode="1099"), Parcel("b", 1, postcode="1000")]
    assert quote_all(parcels, ZONES) == 1590 + 450
