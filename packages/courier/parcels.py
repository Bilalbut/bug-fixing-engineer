"""Parcels and how heavy they count."""

from dataclasses import dataclass

# A big light box takes space, so its size counts as weight.
CUBIC_CM_PER_KG = 5000


@dataclass(frozen=True)
class Parcel:
    code: str
    kg: float
    size_cm: tuple = (10, 10, 10)
    postcode: str = ""
    fragile: bool = False


def size_weight(parcel):
    """Return the weight in kg that matches the size of the box."""
    length, width, height = parcel.size_cm
    return length * width * height / CUBIC_CM_PER_KG


def billed_weight(parcel):
    """The price uses the real weight or the size weight, the higher one."""
    return max(parcel.kg, size_weight(parcel))


def check_parcel(parcel):
    """Return a list of problems. An empty list means it can be sent."""
    problems = []
    if parcel.kg <= 0:
        problems.append("weight must be above 0")
    if parcel.kg > 30:
        problems.append("heavier than 30 kg")
    if max(parcel.size_cm) > 150:
        problems.append("longer than 150 cm")
    if not parcel.postcode:
        problems.append("no postcode")
    return problems
