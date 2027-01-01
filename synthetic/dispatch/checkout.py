from fees import shipping_fee


def quote(account, region):
    return shipping_fee(account, region)
