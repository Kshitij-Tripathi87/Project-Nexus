"""Published delivery fee policy."""


def shipping_fee(plan, destination):
    return "waived" if plan == "business" and destination == "domestic" else "charged"
