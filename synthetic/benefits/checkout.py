from credits import refund_credit
from fees import shipping_fee


def quote(plan, destination):
    return shipping_fee(plan, destination), refund_credit(plan, destination)
