"""Descriptive statistics of the cleaned events."""

import pandas as pd

import config
from sequences import keep_first_occurrences


def general_summary(events):
    """Computes the global figures of the dataset.

    Args:
        events: Cleaned events.

    Returns:
        A dict with counts, observation period and churn rate (in %).
    """
    statuses = events.groupby(config.CUSTOMER_COLUMN)[config.STATUS_COLUMN].first()
    return {
        "customers": len(statuses),
        "events": len(events),
        "first_event": events[config.TIMESTAMP_COLUMN].min(),
        "last_event": events[config.TIMESTAMP_COLUMN].max(),
        "churn_rate": (statuses == config.UNSUBSCRIBED).mean() * 100,
    }


def event_frequencies(events):
    """Counts each service.

    Args:
        events: Cleaned events.

    Returns:
        A DataFrame with the count and percentage of each service.
    """
    counts = events[config.EVENT_COLUMN].value_counts()
    return pd.DataFrame(
        {"count": counts, "percentage": (counts / counts.sum() * 100).round(2)}
    )


def customer_lengths(events):
    """Computes the sequence lengths of every customer.

    Args:
        events: Cleaned events.

    Returns:
        A DataFrame indexed by customer: status, number of events and
        number of distinct services (length of the adoption sequence).
    """
    return events.groupby(config.CUSTOMER_COLUMN).agg(
        status=(config.STATUS_COLUMN, "first"),
        n_events=(config.EVENT_COLUMN, "size"),
        n_services=(config.EVENT_COLUMN, "nunique"),
    )


def length_summary(lengths):
    """Summarises sequence lengths for all customers and for each group.

    Args:
        lengths: DataFrame returned by customer_lengths.

    Returns:
        A DataFrame with one row per group.
    """
    groups = {"Tous": lengths}
    for status, label in config.STATUS_LABELS.items():
        groups[label] = lengths[lengths["status"] == status]

    rows = {}
    for label, group in groups.items():
        rows[label] = {
            "customers": len(group),
            "mean_events": group["n_events"].mean(),
            "median_events": group["n_events"].median(),
            "min_events": group["n_events"].min(),
            "max_events": group["n_events"].max(),
            "mean_services": group["n_services"].mean(),
        }
    return pd.DataFrame.from_dict(rows, orient="index").round(2)


def transition_matrix(events):
    """Computes how often a service is directly followed by another one.

    Args:
        events: Events sorted by customer and time.

    Returns:
        A square DataFrame of percentages (each row sums to 100).
    """
    next_event = events.groupby(config.CUSTOMER_COLUMN)[config.EVENT_COLUMN].shift(-1)
    matrix = pd.crosstab(events[config.EVENT_COLUMN], next_event, normalize="index")
    return matrix.reindex(
        index=config.ALPHABET, columns=config.ALPHABET, fill_value=0
    ) * 100


def adoption_rank_matrix(events):
    """Computes at which position each service is used for the first time.

    Args:
        events: Events sorted by customer and time.

    Returns:
        A DataFrame (service x adoption rank) of percentages.
    """
    first_uses = keep_first_occurrences(events)
    rank = first_uses.groupby(config.CUSTOMER_COLUMN).cumcount() + 1
    matrix = pd.crosstab(first_uses[config.EVENT_COLUMN], rank, normalize="index")
    return matrix.reindex(
        index=config.ALPHABET,
        columns=range(1, len(config.ALPHABET) + 1),
        fill_value=0,
    ) * 100
