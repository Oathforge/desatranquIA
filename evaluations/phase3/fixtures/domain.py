from candidate import render_fee


def fee(amount):
    return amount + 1


def fee_label(amount):
    return render_fee(fee(amount))
