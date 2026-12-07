import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42
N_CLIENTS = 5000

MIN_EVENTS = 10
MAX_EVENTS = 100

CHURN_RATE = 0.25

START_DATE = datetime(2026, 1, 1)
END_DATE = datetime(2026, 6, 30)

OUTPUT_EVENTS = "telecom_customer_events.csv"
OUTPUT_CUSTOMERS = "telecom_customers.csv"


random.seed(SEED)
np.random.seed(SEED)


# ============================================================
# ALPHABET DES ÉVÉNEMENTS
# ============================================================

EVENTS = [
    "CALL",
    "SMS",
    "DATA",
    "RECHARGE",
    "MOMO",
    "USSD",
    "BUNDLE",
    "CUSTOMER_CARE",
]


# ============================================================
# PROFILS DE CLIENTS
# ============================================================

PROFILES = [
    "DATA_HEAVY",
    "VOICE_HEAVY",
    "MOMO_USER",
    "BALANCED",
]


# ============================================================
# PROBABILITÉS DE BASE PAR PROFIL
# ============================================================

PROFILE_PROBS = {

    "DATA_HEAVY": {
        "CALL": 0.08,
        "SMS": 0.04,
        "DATA": 0.35,
        "RECHARGE": 0.15,
        "MOMO": 0.07,
        "USSD": 0.08,
        "BUNDLE": 0.18,
        "CUSTOMER_CARE": 0.05,
    },

    "VOICE_HEAVY": {
        "CALL": 0.32,
        "SMS": 0.15,
        "DATA": 0.08,
        "RECHARGE": 0.18,
        "MOMO": 0.08,
        "USSD": 0.08,
        "BUNDLE": 0.06,
        "CUSTOMER_CARE": 0.05,
    },

    "MOMO_USER": {
        "CALL": 0.10,
        "SMS": 0.06,
        "DATA": 0.10,
        "RECHARGE": 0.17,
        "MOMO": 0.32,
        "USSD": 0.12,
        "BUNDLE": 0.08,
        "CUSTOMER_CARE": 0.05,
    },

    "BALANCED": {
        "CALL": 0.16,
        "SMS": 0.09,
        "DATA": 0.18,
        "RECHARGE": 0.17,
        "MOMO": 0.12,
        "USSD": 0.10,
        "BUNDLE": 0.12,
        "CUSTOMER_CARE": 0.06,
    },
}


# ============================================================
# TRANSITIONS COMPORTEMENTALES
# ============================================================

# Ces transitions créent quelques parcours récurrents.
#
# Exemple :
# RECHARGE -> BUNDLE -> DATA
# USSD -> RECHARGE
# RECHARGE -> MOMO

RETAINED_TRANSITIONS = {

    "RECHARGE": {
        "BUNDLE": 0.35,
        "DATA": 0.25,
        "CALL": 0.15,
        "MOMO": 0.15,
        "USSD": 0.10,
    },

    "BUNDLE": {
        "DATA": 0.60,
        "CALL": 0.10,
        "SMS": 0.05,
        "RECHARGE": 0.10,
        "MOMO": 0.05,
        "USSD": 0.10,
    },

    "USSD": {
        "RECHARGE": 0.40,
        "BUNDLE": 0.25,
        "MOMO": 0.15,
        "DATA": 0.10,
        "CALL": 0.10,
    },

    "DATA": {
        "DATA": 0.35,
        "BUNDLE": 0.20,
        "RECHARGE": 0.20,
        "CALL": 0.10,
        "MOMO": 0.10,
        "SMS": 0.05,
    },
}


# Pour les churned, on augmente par exemple :
# CUSTOMER_CARE
# puis diminution d'activité / actions simples.

CHURNED_TRANSITIONS = {

    "CUSTOMER_CARE": {
        "USSD": 0.30,
        "RECHARGE": 0.15,
        "CALL": 0.15,
        "SMS": 0.15,
        "DATA": 0.10,
        "CUSTOMER_CARE": 0.15,
    },

    "RECHARGE": {
        "CALL": 0.25,
        "SMS": 0.15,
        "DATA": 0.15,
        "USSD": 0.20,
        "CUSTOMER_CARE": 0.15,
        "MOMO": 0.10,
    },

    "USSD": {
        "CUSTOMER_CARE": 0.25,
        "RECHARGE": 0.25,
        "CALL": 0.15,
        "SMS": 0.15,
        "DATA": 0.10,
        "MOMO": 0.10,
    },
}


# ============================================================
# OUTILS
# ============================================================

def weighted_choice(probabilities):
    """
    Choisit une clé suivant les probabilités fournies.
    """

    items = list(probabilities.keys())
    probs = list(probabilities.values())

    return np.random.choice(
        items,
        p=probs
    )


def random_timestamp(start, end):
    """
    Génère une date aléatoire entre start et end.
    """

    delta = end - start

    seconds = random.randint(
        0,
        int(delta.total_seconds())
    )

    return start + timedelta(seconds=seconds)


def next_event(
    previous_event,
    profile,
    status
):
    """
    Génère l'événement suivant.

    On utilise parfois une transition comportementale,
    sinon les probabilités normales du profil.
    """

    # Probabilité d'utiliser une transition structurée
    use_transition = random.random() < 0.55

    if status == "RETAINED":
        transitions = RETAINED_TRANSITIONS
    else:
        transitions = CHURNED_TRANSITIONS

    if (
        use_transition
        and previous_event in transitions
    ):
        return weighted_choice(
            transitions[previous_event]
        )

    return weighted_choice(
        PROFILE_PROBS[profile]
    )


# ============================================================
# GÉNÉRATION DES CLIENTS
# ============================================================

customers = []
events_rows = []


for client_number in range(1, N_CLIENTS + 1):

    customer_id = f"C{client_number:05d}"

    # Profil comportemental
    profile = random.choice(PROFILES)

    # Statut
    if random.random() < CHURN_RATE:
        status = "CHURNED"
    else:
        status = "RETAINED"

    churn = 1 if status == "CHURNED" else 0

    # Nombre d'événements
    n_events = random.randint(
        MIN_EVENTS,
        MAX_EVENTS
    )

    # Date du premier événement
    current_time = random_timestamp(
        START_DATE,
        END_DATE - timedelta(days=30)
    )

    customers.append({
        "customer_id": customer_id,
        "profile": profile,
        "status": status,
        "churn": churn,
        "n_events": n_events,
    })

    previous_event = None

    for event_index in range(n_events):

        # Premier événement
        if previous_event is None:
            event = weighted_choice(
                PROFILE_PROBS[profile]
            )

        else:
            event = next_event(
                previous_event,
                profile,
                status
            )

        # Chez les churned, vers la fin du parcours,
        # on augmente progressivement la probabilité
        # de CUSTOMER_CARE / USSD.
        progress = event_index / max(
            1,
            n_events - 1
        )

        if (
            status == "CHURNED"
            and progress > 0.70
        ):
            r = random.random()

            if r < 0.18:
                event = "CUSTOMER_CARE"

            elif r < 0.32:
                event = "USSD"

        events_rows.append({
            "customer_id": customer_id,
            "timestamp": current_time,
            "event": event,
            "profile": profile,
            "status": status,
            "churn": churn,
        })

        previous_event = event

        # Temps avant prochaine action :
        # entre 10 minutes et 48 heures
        minutes = random.randint(
            10,
            48 * 60
        )

        current_time += timedelta(
            minutes=minutes
        )


# ============================================================
# DATAFRAMES
# ============================================================

customers_df = pd.DataFrame(customers)

events_df = pd.DataFrame(events_rows)


# Tri chronologique
events_df = events_df.sort_values(
    ["customer_id", "timestamp"]
).reset_index(drop=True)


# ============================================================
# EXPORT
# ============================================================

customers_df.to_csv(
    OUTPUT_CUSTOMERS,
    index=False
)

events_df.to_csv(
    OUTPUT_EVENTS,
    index=False
)


# ============================================================
# STATISTIQUES
# ============================================================

print("=" * 60)
print("DATASET SYNTHÉTIQUE TELECOM")
print("=" * 60)

print(
    "Nombre de clients :",
    len(customers_df)
)

print(
    "Nombre total d'événements :",
    len(events_df)
)

print(
    "\nStatut clients :"
)

print(
    customers_df["status"].value_counts()
)

print(
    "\nProfils :"
)

print(
    customers_df["profile"].value_counts()
)

print(
    "\nÉvénements :"
)

print(
    events_df["event"].value_counts()
)

print(
    "\nNombre moyen d'événements par client :",
    events_df.groupby(
        "customer_id"
    ).size().mean()
)

print(
    "\nFichiers générés :"
)

print(
    OUTPUT_CUSTOMERS
)

print(
    OUTPUT_EVENTS
)
