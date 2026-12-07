"""Construction of the customer sequences and export to the SPMF format."""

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


def filter_customers(events, group=config.GROUP_ALL, profile=None):
    """Selects the events of a group of customers.

    Args:
        events: Cleaned events.
        group: One of the GROUP_* values of the configuration.
        profile: Customer profile to keep, or None for every profile.

    Returns:
        The events of the selected customers.

    Raises:
        ValueError: If no customer matches the filters.
    """
    if group != config.GROUP_ALL:
        events = events[events[config.STATUS_COLUMN] == config.GROUP_STATUS[group]]
    if profile is not None:
        events = events[events[config.PROFILE_COLUMN] == profile]

    if events.empty:
        raise ValueError("Aucun client ne correspond aux filtres choisis.")
    return events


def build_sequences(events, view=config.VIEW_FULL, last_n=None):
    """Turns the events into one sequence of item codes per customer.

    Args:
        events: Events sorted by customer and time.
        view: VIEW_FULL or VIEW_ADOPTION.
        last_n: Keep only the last N events of each customer (None means
            no limit). Ignored for the adoption view.

    Returns:
        A Series: customer id -> list of item codes.

    Raises:
        ValueError: If last_n is smaller than 1.
    """
    if view == config.VIEW_ADOPTION:
        events = keep_first_occurrences(events)
    elif last_n is not None:
        if last_n < 1:
            raise ValueError("La limite d'événements doit être au moins 1.")
        events = events.groupby(config.CUSTOMER_COLUMN, sort=False).tail(last_n)

    codes = events[config.EVENT_COLUMN].map(config.ITEM_CODES)
    # sort=False keeps the same line order from one run to another
    return codes.groupby(events[config.CUSTOMER_COLUMN], sort=False).agg(list)


def to_spmf_line(sequence):
    """Formats one sequence for SPMF, e.g. [1, 3] -> "1 -1 3 -1 -2".

    Args:
        sequence: List of item codes.

    Returns:
        The text line, without line break.
    """
    parts = [f"{code} {config.SPMF_ITEMSET_END}" for code in sequence]
    parts.append(config.SPMF_SEQUENCE_END)
    return " ".join(parts)


def write_spmf_file(sequences, path):
    """Writes the sequences to a SPMF input file.

    Customer identifiers are not written.

    Args:
        sequences: Series returned by build_sequences.
        path: Output file path.

    Returns:
        The number of sequences written.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.writelines(to_spmf_line(sequence) + "\n" for sequence in sequences)
    return len(sequences)
