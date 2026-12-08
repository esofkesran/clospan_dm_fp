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
GRID_ALPHA = 0.4

# drawn from thickest to thinnest, so that no curve is fully hidden
SERIES_STYLES = (
    {"linewidth": 5, "linestyle": "-", "marker": "o", "markersize": 12},
    {"linewidth": 3, "linestyle": "--", "marker": "s", "markersize": 8},
    {"linewidth": 1.5, "linestyle": ":", "marker": "^", "markersize": 5},
)
FAILURE_MARKER_SIZES = (260, 140, 60)  # same idea for timeout markers
LOG_SCALE_COLUMNS = ("mean_spmf_time_s", "pattern_count")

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

# CloSpan execution
SPMF_JAR = PROJECT_ROOT / "lib" / "spmf.jar"
SPMF_VERSION = "2.67"
SPMF_ALGORITHM = "CloSpan"
JAVA_MAX_HEAP = "4g"
TIMEOUT_SECONDS = 300
REPETITIONS = 3

# adoption sequences have at most 8 items, so they need lower supports
MIN_SUPPORTS = {
    VIEW_FULL: (0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6),
    VIEW_ADOPTION: (0.5, 0.4, 0.3, 0.2, 0.1, 0.05, 0.02, 0.01),
}

STATUS_OK = "ok"
STATUS_TIMEOUT = "timeout"
STATUS_ERROR = "error"
STATUS_SKIPPED = "skipped"

RESULTS_DIR = PROJECT_ROOT / "results"
PATTERNS_DIR = RESULTS_DIR / "patterns"
LOGS_DIR = RESULTS_DIR / "logs"
BENCHMARK_FILE = RESULTS_DIR / "benchmark.csv"
PARAMETERS_FILE = RESULTS_DIR / "parameters.json"

# only used in figures, long patterns were squeezing the bars
ITEM_SHORT_NAMES = {
    "CALL": "C", "SMS": "S", "DATA": "D", "RECHARGE": "R",
    "MOMO": "M", "USSD": "U", "BUNDLE": "B", "CUSTOMER_CARE": "CC",
}
SHORT_SEPARATOR = "→"
KEY_ITEMS_PER_LINE = 4

PATTERN_SEPARATOR = " -> "
GROUP_LABELS = {GROUP_ALL: "Tous", GROUP_RETAINED: "Fidèles",
                GROUP_CHURNED: "Désabonnés"}

# retention comparison of the report
COMPARISON_SUPPORT = 0.7  # lowest support completed by both groups

RETENTION_PATTERNS_PER_SIDE = 6

# interface (supports in %)
DEFAULT_SUPPORT_FULL = 80
DEFAULT_SUPPORT_ADOPTION = 10
DEFAULT_MIN_LENGTH = 2
DEFAULT_EVENT_LIMIT = 20
MAX_REPETITIONS = 10
TOP_PATTERNS = 15

# column names shown to the user
DISPLAY_COLUMNS = {
    "pattern": "Motif",
    "length": "Longueur",
    "support": "Nombre de clients",
    "relative_support": "Support relatif (0 à 1)",
    "retained_support": "Support fidèles (0 à 1)",
    "churned_support": "Support désabonnés (0 à 1)",
    "gap_points": "Écart (points)",
    "customers": "Clients",
    "mean_events": "Moyenne d'événements",
    "median_events": "Médiane d'événements",
    "min_events": "Minimum",
    "max_events": "Maximum",
    "mean_services": "Services distincts (moyenne)",
}
