"""Central configuration: paths, column names and modelling constants."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_EVENTS_FILE = PROJECT_ROOT / "data" / "raw" / "telecom_customer_events.csv"

# column names in the raw dataset
CUSTOMER_COLUMN = "customer_id"
TIMESTAMP_COLUMN = "timestamp"
EVENT_COLUMN = "event"
PROFILE_COLUMN = "profile"
CHURN_COLUMN = "churn"
REQUIRED_COLUMNS = (
    CUSTOMER_COLUMN,
    TIMESTAMP_COLUMN,
    EVENT_COLUMN,
    PROFILE_COLUMN,
    CHURN_COLUMN,
)
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"

# alphabet, in the same order as in the report (section 3)
ALPHABET = (
    "CALL", "SMS", "DATA", "RECHARGE",
    "MOMO", "USSD", "BUNDLE", "CUSTOMER_CARE",
)
ITEM_CODES = {item: code for code, item in enumerate(ALPHABET, start=1)}
ITEM_NAMES = {code: item for item, code in ITEM_CODES.items()}

# subscription status "a" from the model: it is the opposite of "churn"
STATUS_COLUMN = "subscribed"
SUBSCRIBED = 1
UNSUBSCRIBED = 0
CHURN_TO_STATUS = {0: SUBSCRIBED, 1: UNSUBSCRIBED}

# pseudonymisation
PSEUDONYM_KEY_BYTES = 32
PSEUDONYM_LENGTH = 16

# outputs
STATS_DIR = PROJECT_ROOT / "results" / "stats"
FIGURES_DIR = PROJECT_ROOT / "results" / "figures"

STATUS_LABELS = {SUBSCRIBED: "Fidèles", UNSUBSCRIBED: "Désabonnés"}

# figures
FIGURE_DPI = 200
FIGURE_SIZE = (8, 4.5)
HEATMAP_SIZE = (8, 6.5)
HISTOGRAM_BINS = 30
HISTOGRAM_BIN_WIDTH = 7  # 10..100 events gives 13 classes of equal width
HEATMAP_COLORS = "Blues"

# sequences
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
ITEM_CODES_FILE = PROCESSED_DIR / "item_codes.csv"

VIEW_FULL = "full"          # whole history
VIEW_ADOPTION = "adoption"  # first use of each service only

GROUP_ALL = "all"
GROUP_RETAINED = "retained"
GROUP_CHURNED = "churned"
GROUP_STATUS = {GROUP_RETAINED: SUBSCRIBED, GROUP_CHURNED: UNSUBSCRIBED}

# databases used for the report: (view, group)
REPORT_DATABASES = (
    (VIEW_FULL, GROUP_ALL),
    (VIEW_ADOPTION, GROUP_ALL),
    (VIEW_FULL, GROUP_RETAINED),
    (VIEW_FULL, GROUP_CHURNED),
)

# separators of the SPMF sequence format
SPMF_ITEMSET_END = "-1"
SPMF_SEQUENCE_END = "-2"
