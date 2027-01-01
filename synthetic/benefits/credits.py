"""Refund credit for subscription shipping."""


def refund_credit(plan, destination):
    return "eligible" if plan == "business" and destination == "domestic" else "ineligible"
