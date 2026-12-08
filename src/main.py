"""Runs the pipeline without the graphical interface."""

import pandas as pd

import config
import descriptive_stats as stats
import plots
import retention
import sequences
from benchmark import run_report_benchmarks
from preprocessing import prepare_events


def run_descriptive_analysis(events):
    """Computes, prints and saves the statistics and figures.

    Args:
        events: Cleaned events.
    """
    config.STATS_DIR.mkdir(parents=True, exist_ok=True)
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    lengths = stats.customer_lengths(events)
    frequencies = stats.event_frequencies(events)
    tables = {
        "event_frequencies": frequencies,
        "length_summary": stats.length_summary(lengths),
    }

    for name, value in stats.general_summary(events).items():
        print(f"{name}: {value}")
    for name, table in tables.items():
        print(f"\n{name}\n{table.to_string()}")
        table.to_csv(config.STATS_DIR / f"{name}.csv")

    figures = {
        "event_frequencies": plots.plot_event_frequencies(frequencies),
        "sequence_lengths": plots.plot_length_histogram(lengths),
        "service_transitions": plots.plot_heatmap(
            stats.transition_matrix(events),
            "Transitions entre services consécutifs",
            "Service suivant", "Service courant"),
        "adoption_ranks": plots.plot_heatmap(
            stats.adoption_rank_matrix(events),
            "Rang de première utilisation des services",
            "Rang d'adoption", "Service", x_rotation=0),
    }
    for name, figure in figures.items():
        figure.savefig(config.FIGURES_DIR / f"{name}.png", dpi=config.FIGURE_DPI)


def export_sequences(events):
    """Builds and saves the SPMF databases used for the report.

    Args:
        events: Cleaned events.
    """
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # keep a trace of the item coding next to the databases
    pd.DataFrame(
        list(config.ITEM_CODES.items()), columns=["item", "code"]
    ).to_csv(config.ITEM_CODES_FILE, index=False)

    print("\nSequence databases")
    for view, group in config.REPORT_DATABASES:
        selected = sequences.filter_customers(events, group)
        database = sequences.build_sequences(selected, view)
        path = config.PROCESSED_DIR / f"{view}_{group}.txt"
        count = sequences.write_spmf_file(database, path)
        print(f"{path.name}: {count} sequences, {database.str.len().sum()} items")


def plot_benchmarks(results):
    """Saves the performance figures of each view.

    Args:
        results: DataFrame returned by run_report_benchmarks.
    """
    measures = {
        "mean_spmf_time_s": "Temps SPMF moyen (s)",
        "mean_memory_mb": "Mémoire moyenne (Mo)",
        "pattern_count": "Nombre de motifs fermés",
    }
    view_names = {config.VIEW_FULL: "historique complet",
                  config.VIEW_ADOPTION: "adoption"}

    for view, rows in results.groupby("view", sort=False):
        for column, y_label in measures.items():
            figure = plots.plot_benchmark(
                rows, column, y_label, f"{y_label} - {view_names[view]}")
            figure.savefig(config.FIGURES_DIR / f"{view}_{column}.png",
                           dpi=config.FIGURE_DPI)


def export_retention_comparison(events):
    """Saves the retention comparison of the report.

    Needs the patterns produced by the benchmarks.

    Args:
        events: Cleaned events.
    """
    percent = round(config.COMPARISON_SUPPORT * 100)
    patterns, databases = [], []
    for group in (config.GROUP_RETAINED, config.GROUP_CHURNED):
        name = f"{config.VIEW_FULL}_{group}_{percent}.csv"
        patterns.append(pd.read_csv(config.PATTERNS_DIR / name))
        selected = sequences.filter_customers(events, group)
        databases.append(sequences.build_sequences(selected))

    comparison = retention.compare_supports(*patterns, *databases)
    comparison.to_csv(
        config.RESULTS_DIR / f"retention_comparison_{percent}.csv", index=False)
    plots.plot_retention_gaps(comparison).savefig(
        config.FIGURES_DIR / "retention_gaps.png", dpi=config.FIGURE_DPI)
    print(comparison.head(config.TOP_PATTERNS).to_string(index=False))


def main():
    """Entry point."""
    events, report = prepare_events()
    print(report)
    run_descriptive_analysis(events)
    export_sequences(events)
    plot_benchmarks(run_report_benchmarks())
    export_retention_comparison(events)


if __name__ == "__main__":
    main()
