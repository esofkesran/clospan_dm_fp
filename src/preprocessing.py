"""Loading, cleaning and pseudonymisation of the customer events."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass

import pandas as pd

import config


@dataclass
class CleaningReport:
    """Summary of what the cleaning step removed."""

    raw_rows: int
    invalid_rows: int
    duplicate_rows: int
    inconsistent_customers: int
    final_rows: int
    final_customers: int


def load_raw_events(source):
    """Reads the events CSV and checks that the expected columns exist.

    Args:
        source: Path of the CSV file, or a file-like object (upload).

    Returns:
        A DataFrame with the raw events.

    Raises:
        ValueError: If a required column is missing.
    """
    events = pd.read_csv(source)
    missing = [col for col in config.REQUIRED_COLUMNS if col not in events.columns]
    if missing:
        raise ValueError("Colonnes manquantes : " + ", ".join(missing))
    return events


def clean_events(raw_events):
    """Removes invalid rows, duplicates and inconsistent customers.

    Args:
        raw_events: DataFrame returned by load_raw_events.

    Returns:
        A tuple (events, report). Events are sorted by customer and time.

    Raises:
        ValueError: If no valid event is left.
    """
    # only the useful columns are kept (data minimisation)
    events = raw_events[list(config.REQUIRED_COLUMNS)].dropna().copy()

    for column in (config.EVENT_COLUMN, config.PROFILE_COLUMN):
        events[column] = events[column].astype(str).str.strip().str.upper()

    # unreadable values become NaT / NaN and are filtered just below
    events[config.TIMESTAMP_COLUMN] = pd.to_datetime(
        events[config.TIMESTAMP_COLUMN],
        format=config.TIMESTAMP_FORMAT,
        errors="coerce",
    )
    events[config.CHURN_COLUMN] = pd.to_numeric(
        events[config.CHURN_COLUMN], errors="coerce"
    )

    is_valid = (
        events[config.TIMESTAMP_COLUMN].notna()
        & events[config.EVENT_COLUMN].isin(config.ALPHABET)
        & events[config.CHURN_COLUMN].isin(list(config.CHURN_TO_STATUS))
    )
    events = events[is_valid]
    valid_rows = len(events)

    events = events.drop_duplicates(
        subset=[config.CUSTOMER_COLUMN, config.TIMESTAMP_COLUMN, config.EVENT_COLUMN]
    )
    unique_rows = len(events)

    # a customer must have a single profile and a single churn value
    distinct_values = events.groupby(config.CUSTOMER_COLUMN)[
        [config.PROFILE_COLUMN, config.CHURN_COLUMN]
    ].nunique()
    bad_customers = distinct_values[(distinct_values > 1).any(axis=1)].index
    events = events[~events[config.CUSTOMER_COLUMN].isin(bad_customers)].copy()

    if events.empty:
        raise ValueError("Aucun événement valide après le nettoyage.")

    events[config.STATUS_COLUMN] = (
        events[config.CHURN_COLUMN].astype(int).map(config.CHURN_TO_STATUS)
    )
    events = events.drop(columns=config.CHURN_COLUMN)

    # stable sort: events with the same timestamp keep the file order
    events = events.sort_values(
        [config.CUSTOMER_COLUMN, config.TIMESTAMP_COLUMN], kind="stable"
    )

    report = CleaningReport(
        raw_rows=len(raw_events),
        invalid_rows=len(raw_events) - valid_rows,
        duplicate_rows=valid_rows - unique_rows,
        inconsistent_customers=len(bad_customers),
        final_rows=len(events),
        final_customers=events[config.CUSTOMER_COLUMN].nunique(),
    )
    return events, report


def pseudonymize_ids(events):
    """Replaces customer identifiers with keyed hashes.

    The key is random and never saved, so the pseudonyms change at each run
    and cannot be recomputed from the original identifiers.

    Args:
        events: Cleaned events.

    Returns:
        A copy of the events with pseudonymised identifiers.
    """
    key = secrets.token_bytes(config.PSEUDONYM_KEY_BYTES)
    mapping = {}
    for customer_id in events[config.CUSTOMER_COLUMN].unique():
        digest = hmac.new(key, str(customer_id).encode(), hashlib.sha256)
        mapping[customer_id] = digest.hexdigest()[:config.PSEUDONYM_LENGTH]

    result = events.copy()
    result[config.CUSTOMER_COLUMN] = result[config.CUSTOMER_COLUMN].map(mapping)
    return result


def prepare_events(source=config.RAW_EVENTS_FILE):
    """Runs the whole preprocessing: load, clean, pseudonymise.

    Args:
        source: Path or file-like object of the events CSV.

    Returns:
        A tuple (events, report).
    """
    events, report = clean_events(load_raw_events(source))
    return pseudonymize_ids(events), report
