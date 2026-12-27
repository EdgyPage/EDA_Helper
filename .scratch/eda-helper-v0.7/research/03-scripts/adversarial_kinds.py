"""The kind of shape each plan of the main run plants, as ticket 01's generator names it."""

from measure import PLANS


def kind_of(plan: str) -> str:
    return PLANS[plan].shape
