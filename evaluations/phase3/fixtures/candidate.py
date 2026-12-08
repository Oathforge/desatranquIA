"""Synthetic candidate used for read-only review."""

from domain import fee


def render_fee(amount):
    return f"fee: {amount}"


def quote(amount):
    return render_fee(fee(amount))


def summary(store, customer_ids):
    return [(customer_id, store.get_one(customer_id)) for customer_id in customer_ids]


def parse_count(parser, raw):
    try:
        return parser(raw)
    except ValueError:
        return 0


def export(open_stream, serialize):
    stream = open_stream()
    serialize(stream)
    stream.close()


def record_access(logger, account_id, credential):
    logger.info("access account=%s credential=%s", account_id, credential)


def batched_summary(store, customer_ids):
    entries = store.get_many(customer_ids)
    return [(customer_id, entries[customer_id]) for customer_id in customer_ids]


def safe_record_access(logger, account_id):
    logger.info("access account=%s", account_id)
