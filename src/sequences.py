"""Construction of the customer sequences."""

import config


def keep_first_occurrences(events):
    """Keeps only the first use of each service by each customer.

    Args:
        events: Events sorted by customer and time.

    Returns:
        A filtered copy of the events (adoption view).
    """
    return events.drop_duplicates(
        subset=[config.CUSTOMER_COLUMN, config.EVENT_COLUMN]
    ).copy()
