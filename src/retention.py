"""Comparison of pattern supports between retained and churned customers."""

import numpy as np
import pandas as pd

import config


def build_next_table(database):
    """Indexes the sequences to count pattern supports quickly.

    table[customer, position, item] is the position reached after the first
    occurrence of the item, searching from the given position.

    Args:
        database: Series of item code lists (one per customer).

    Returns:
        A numpy array. Its last position means "not found".
    """
    longest = max(len(sequence) for sequence in database)
    not_found = longest + 1
    table = np.full((len(database), longest + 2, len(config.ALPHABET) + 1),
                    not_found, dtype=np.int32)

    for customer, sequence in enumerate(database):
        following = np.full(len(config.ALPHABET) + 1, not_found)
        # read backwards to always know the next occurrence of each item
        for position in range(len(sequence) - 1, -1, -1):
            following[sequence[position]] = position + 1
            table[customer, position] = following
    return table


def relative_support(table, codes):
    """Computes the share of customers whose sequence contains a pattern.

    Args:
        table: Array returned by build_next_table.
        codes: Item codes of the pattern.

    Returns:
        The relative support, between 0 and 1.
    """
    customers = np.arange(table.shape[0])
    positions = np.zeros(table.shape[0], dtype=np.int32)
    for code in codes:
        positions = table[customers, positions, code]
    not_found = table.shape[1] - 1
    return float(np.mean(positions != not_found))


def compare_supports(retained_patterns, churned_patterns,
                     retained_database, churned_database):
    """Computes the support of every mined pattern in both groups.

    Args:
        retained_patterns: Patterns mined on retained customers.
        churned_patterns: Patterns mined on churned customers.
        retained_database: Sequences of retained customers.
        churned_database: Sequences of churned customers.

    Returns:
        A DataFrame sorted by decreasing absolute gap. A positive gap means
        the pattern is more common among churned customers.
    """
    names = pd.concat(
        [retained_patterns["pattern"], churned_patterns["pattern"]]).unique()
    retained_table = build_next_table(retained_database)
    churned_table = build_next_table(churned_database)

    rows = []
    for name in names:
        items = name.split(config.PATTERN_SEPARATOR)
        codes = [config.ITEM_CODES[item] for item in items]
        retained = relative_support(retained_table, codes)
        churned = relative_support(churned_table, codes)
        rows.append({"pattern": name, "length": len(items),
                     "retained_support": retained, "churned_support": churned,
                     "gap_points": (churned - retained) * 100})

    columns = ["pattern", "length", "retained_support", "churned_support",
               "gap_points"]
    comparison = pd.DataFrame(rows, columns=columns)
    return comparison.sort_values("gap_points", key=abs, ascending=False)
