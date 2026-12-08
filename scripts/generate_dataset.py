"""Generates the synthetic telecom dataset.

Warning: the order of the random draws and of the dictionary keys defines
the data. Changing it changes the generated files.
"""

import argparse
import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
EVENTS_FILENAME = "telecom_customer_events.csv"
CUSTOMERS_FILENAME = "telecom_customers.csv"

SEED = 42
CUSTOMER_COUNT = 5000
MIN_EVENTS = 10
MAX_EVENTS = 100
CHURN_PROBABILITY = 0.25

# only the first event of a customer is bounded, later ones can go further
FIRST_START_DATE = datetime(2026, 1, 1)
LAST_START_DATE = datetime(2026, 6, 30) - timedelta(days=30)

MIN_GAP_MINUTES = 10
MAX_GAP_MINUTES = 48 * 60

STATUS_RETAINED = "RETAINED"
STATUS_CHURNED = "CHURNED"

# probability of following a transition rule instead of the profile
TRANSITION_PROBABILITY = 0.55

# end of the path of churned customers
LATE_STAGE_START = 0.70
# cumulative thresholds of a single random draw (18 % care, then 14 % USSD)
LATE_CARE_THRESHOLD = 0.18
LATE_USSD_THRESHOLD = 0.32

PROFILE_PROBABILITIES = {
    "DATA_HEAVY": {
        "CALL": 0.08, "SMS": 0.04, "DATA": 0.35, "RECHARGE": 0.15,
        "MOMO": 0.07, "USSD": 0.08, "BUNDLE": 0.18, "CUSTOMER_CARE": 0.05,
    },
    "VOICE_HEAVY": {
        "CALL": 0.32, "SMS": 0.15, "DATA": 0.08, "RECHARGE": 0.18,
        "MOMO": 0.08, "USSD": 0.08, "BUNDLE": 0.06, "CUSTOMER_CARE": 0.05,
    },
    "MOMO_USER": {
        "CALL": 0.10, "SMS": 0.06, "DATA": 0.10, "RECHARGE": 0.17,
        "MOMO": 0.32, "USSD": 0.12, "BUNDLE": 0.08, "CUSTOMER_CARE": 0.05,
    },
    "BALANCED": {
        "CALL": 0.16, "SMS": 0.09, "DATA": 0.18, "RECHARGE": 0.17,
        "MOMO": 0.12, "USSD": 0.10, "BUNDLE": 0.12, "CUSTOMER_CARE": 0.06,
    },
}
PROFILES = list(PROFILE_PROBABILITIES)

# previous event -> probabilities of the next one
RETAINED_TRANSITIONS = {
    "RECHARGE": {
        "BUNDLE": 0.35, "DATA": 0.25, "CALL": 0.15, "MOMO": 0.15, "USSD": 0.10,
    },
    "BUNDLE": {
        "DATA": 0.60, "CALL": 0.10, "SMS": 0.05, "RECHARGE": 0.10,
        "MOMO": 0.05, "USSD": 0.10,
    },
    "USSD": {
        "RECHARGE": 0.40, "BUNDLE": 0.25, "MOMO": 0.15, "DATA": 0.10,
        "CALL": 0.10,
    },
    "DATA": {
        "DATA": 0.35, "BUNDLE": 0.20, "RECHARGE": 0.20, "CALL": 0.10,
        "MOMO": 0.10, "SMS": 0.05,
    },
}

CHURNED_TRANSITIONS = {
    "CUSTOMER_CARE": {
        "USSD": 0.30, "RECHARGE": 0.15, "CALL": 0.15, "SMS": 0.15,
        "DATA": 0.10, "CUSTOMER_CARE": 0.15,
    },
    "RECHARGE": {
        "CALL": 0.25, "SMS": 0.15, "DATA": 0.15, "USSD": 0.20,
        "CUSTOMER_CARE": 0.15, "MOMO": 0.10,
    },
    "USSD": {
        "CUSTOMER_CARE": 0.25, "RECHARGE": 0.25, "CALL": 0.15, "SMS": 0.15,
        "DATA": 0.10, "MOMO": 0.10,
    },
}


def weighted_choice(probabilities):
    """Picks a key according to the given probabilities.

    Args:
        probabilities: Dict item -> probability.

    Returns:
        The chosen item.
    """
    return np.random.choice(list(probabilities), p=list(probabilities.values()))


def random_start_date():
    """Draws the date of the first event of a customer.

    Returns:
        A datetime between the two start bounds.
    """
    span = LAST_START_DATE - FIRST_START_DATE
    seconds = random.randint(0, int(span.total_seconds()))
    return FIRST_START_DATE + timedelta(seconds=seconds)


def next_event(previous_event, profile, status):
    """Generates the event following another one.

    Args:
        previous_event: Last event of the customer.
        profile: Customer profile.
        status: STATUS_RETAINED or STATUS_CHURNED.

    Returns:
        The new event.
    """
    # drawn even when no rule exists, to keep the same random sequence
    use_transition = random.random() < TRANSITION_PROBABILITY
    transitions = (RETAINED_TRANSITIONS if status == STATUS_RETAINED
                   else CHURNED_TRANSITIONS)

    if use_transition and previous_event in transitions:
        return weighted_choice(transitions[previous_event])
    return weighted_choice(PROFILE_PROBABILITIES[profile])


def apply_late_churn_signal(event):
    """Sometimes replaces an event at the end of a churned path.

    Args:
        event: Event initially generated.

    Returns:
        CUSTOMER_CARE, USSD or the initial event.
    """
    draw = random.random()
    if draw < LATE_CARE_THRESHOLD:
        return "CUSTOMER_CARE"
    if draw < LATE_USSD_THRESHOLD:
        return "USSD"
    return event


def generate_customer(number):
    """Generates one customer and all their events.

    Args:
        number: Customer number, starting at 1.

    Returns:
        A tuple (customer dict, list of event dicts).
    """
    customer_id = f"C{number:05d}"
    profile = random.choice(PROFILES)
    churned = random.random() < CHURN_PROBABILITY
    status = STATUS_CHURNED if churned else STATUS_RETAINED
    event_count = random.randint(MIN_EVENTS, MAX_EVENTS)
    current_time = random_start_date()

    customer = {
        "customer_id": customer_id,
        "profile": profile,
        "status": status,
        "churn": int(churned),
        "n_events": event_count,
    }

    events = []
    previous_event = None
    for index in range(event_count):
        if previous_event is None:
            event = weighted_choice(PROFILE_PROBABILITIES[profile])
        else:
            event = next_event(previous_event, profile, status)

        progress = index / max(1, event_count - 1)
        if churned and progress > LATE_STAGE_START:
            event = apply_late_churn_signal(event)

        events.append({
            "customer_id": customer_id,
            "timestamp": current_time,
            "event": event,
            "profile": profile,
            "status": status,
            "churn": int(churned),
        })
        previous_event = event
        current_time += timedelta(
            minutes=random.randint(MIN_GAP_MINUTES, MAX_GAP_MINUTES))

    return customer, events


def generate_dataset():
    """Generates the whole dataset.

    Returns:
        A tuple (customers DataFrame, events DataFrame).
    """
    random.seed(SEED)
    np.random.seed(SEED)

    customers, events = [], []
    for number in range(1, CUSTOMER_COUNT + 1):
        customer, customer_events = generate_customer(number)
        customers.append(customer)
        events.extend(customer_events)

    events_table = pd.DataFrame(events).sort_values(
        ["customer_id", "timestamp"]).reset_index(drop=True)
    return pd.DataFrame(customers), events_table


def print_summary(customers, events):
    """Prints the main figures of the dataset.

    Args:
        customers: Customers DataFrame.
        events: Events DataFrame.
    """
    print("Nombre de clients :", len(customers))
    print("Nombre total d'événements :", len(events))
    print("\nStatut des clients :")
    print(customers["status"].value_counts())
    print("\nProfils :")
    print(customers["profile"].value_counts())
    print("\nÉvénements :")
    print(events["event"].value_counts())


def main():
    """Generates the dataset and writes the CSV files."""
    parser = argparse.ArgumentParser(description="Génère le dataset synthétique.")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR,
                        help="dossier de sortie (défaut : data/raw/)")
    output_dir = parser.parse_args().output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    customers, events = generate_dataset()
    customers.to_csv(output_dir / CUSTOMERS_FILENAME, index=False)
    events.to_csv(output_dir / EVENTS_FILENAME, index=False)

    print_summary(customers, events)
    print("\nFichiers générés dans :", output_dir)


if __name__ == "__main__":
    main()
