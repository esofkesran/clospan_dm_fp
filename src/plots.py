"""Figures of the descriptive analysis."""

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

import config


def plot_event_frequencies(frequencies):
    """Draws the bar chart of the services.

    Args:
        frequencies: DataFrame returned by event_frequencies.

    Returns:
        A matplotlib Figure.
    """
    figure = Figure(figsize=config.FIGURE_SIZE, layout="tight")
    axis = figure.subplots()
    bars = axis.bar(frequencies.index, frequencies["count"])
    axis.bar_label(bars, fontsize=8)
    axis.set_title("Fréquence des événements par service")
    axis.set_xlabel("Service")
    axis.set_ylabel("Nombre d'événements")
    axis.tick_params(axis="x", rotation=45)
    axis.grid(True, alpha=config.GRID_ALPHA)
    axis.set_axisbelow(True)  # grid behind the bars
    return figure


def plot_length_histogram(lengths):
    """Draws the number of events per customer, for each group.

    Args:
        lengths: DataFrame returned by customer_lengths.

    Returns:
        A matplotlib Figure.
    """
    figure = Figure(figsize=config.FIGURE_SIZE, layout="tight")
    axis = figure.subplots()
    # half-integer edges: each class holds the same number of integer values
    width = config.HISTOGRAM_BIN_WIDTH
    bins = np.arange(lengths["n_events"].min() - 0.5,
                     lengths["n_events"].max() + width, width)

    for index, (status, label) in enumerate(config.STATUS_LABELS.items()):
        values = lengths.loc[lengths["status"] == status, "n_events"]
        if values.empty:
            continue
        # percentages, because the groups don't have the same size
        weights = np.full(len(values), 100 / len(values))
        style = config.SERIES_STYLES[index]
        axis.hist(values, bins=bins, weights=weights, label=label,
                  histtype="step", linewidth=style["linewidth"],
                  linestyle=style["linestyle"])

    axis.grid(True, alpha=config.GRID_ALPHA)
    axis.set_title("Longueur des séquences par groupe de clients")
    axis.set_xlabel("Nombre d'événements par client")
    axis.set_ylabel("Clients du groupe (%)")
    axis.legend(title="Statut")
    return figure


def plot_heatmap(matrix, title, x_label, y_label, x_rotation=90):
    """Draws an annotated heatmap of percentages.

    Args:
        matrix: DataFrame of percentages.
        title: Figure title.
        x_label: Label of the horizontal axis.
        y_label: Label of the vertical axis.
        x_rotation: Rotation of the horizontal tick labels, in degrees.

    Returns:
        A matplotlib Figure.
    """
    figure = Figure(figsize=config.HEATMAP_SIZE, layout="tight")
    axis = figure.subplots()
    image = axis.imshow(matrix.values, cmap=config.HEATMAP_COLORS,
                        aspect="auto")
    axis.set_xticks(range(len(matrix.columns)), matrix.columns,
                    rotation=x_rotation)
    figure.colorbar(image, ax=axis, label="Pourcentage (%)")

    axis.set_xticks(range(len(matrix.columns)), matrix.columns, rotation=90)
    axis.set_yticks(range(len(matrix.index)), matrix.index)
    axis.set_title(title)
    axis.set_xlabel(x_label)
    axis.set_ylabel(y_label)

    threshold = matrix.values.max() / 2
    for (row, column), value in np.ndenumerate(matrix.values):
        color = "white" if value > threshold else "black"
        axis.text(column, row, f"{value:.0f}", ha="center", va="center",
                  color=color, fontsize=8)
    return figure


def plot_benchmark(results, column, y_label, title):
    """Draws a measure against the minimum support, one curve per group.

    Timeouts and errors are shown apart and never joined to the curves.

    Args:
        results: Benchmark rows of a single view.
        column: Column to plot.
        y_label: Label of the vertical axis.
        title: Figure title.

    Returns:
        A matplotlib Figure.
    """
    figure = Figure(figsize=config.FIGURE_SIZE, layout="tight")
    axis = figure.subplots()
    labels = {config.GROUP_ALL: "Tous", config.GROUP_RETAINED: "Fidèles",
              config.GROUP_CHURNED: "Désabonnés"}

    for index, (group, rows) in enumerate(results.groupby("group", sort=False)):
        style = config.SERIES_STYLES[index]
        done = rows[rows["status"] == config.STATUS_OK]
        line, = axis.plot(done["min_support"] * 100, done[column].astype(float),
                          label=labels[group], **style)

        failed = rows[rows["status"].isin(
            [config.STATUS_TIMEOUT, config.STATUS_ERROR])]
        for _, row in failed.iterrows():
            is_timeout = row["status"] == config.STATUS_TIMEOUT
            # the limit applies to the total time, Java startup included
            reason = f"> {config.TIMEOUT_SECONDS} s au total" if is_timeout else "échec"
            label = f"{labels[group]} : {reason}"
            support = row["min_support"] * 100
            if column == "mean_spmf_time_s" and is_timeout:
                axis.scatter(support, config.TIMEOUT_SECONDS, marker="X",
                             s=config.FAILURE_MARKER_SIZES[index],
                             color=line.get_color(), label=label)
            else:
                # no value to show, only mark the support
                axis.axvline(support, color=line.get_color(), label=label,
                             linewidth=style["linewidth"],
                             linestyle=style["linestyle"], alpha=0.6)

    if column in config.LOG_SCALE_COLUMNS:
        axis.set_yscale("log")
        y_label += " - échelle log"

    axis.set_xticks(results["min_support"].unique() * 100)
    axis.tick_params(axis="x", labelrotation=90)
    axis.invert_xaxis()  # the problem gets harder towards the right
    axis.grid(True, alpha=config.GRID_ALPHA)
    axis.set_title(title)
    axis.set_xlabel("Support minimum (%)")
    axis.set_ylabel(y_label)
    axis.legend(handlelength=4)  # long enough to see the line styles
    return figure


def shorten_pattern(pattern):
    """Abbreviates the services of a pattern.

    Args:
        pattern: Pattern with full service names.

    Returns:
        The short text, e.g. "D→R→B".
    """
    items = pattern.split(config.PATTERN_SEPARATOR)
    return config.SHORT_SEPARATOR.join(
        config.ITEM_SHORT_NAMES[item] for item in items)


def abbreviation_key():
    """Builds the text explaining the abbreviations.

    Returns:
        A few lines of "short = full name".
    """
    entries = [f"{short} = {name}"
               for name, short in config.ITEM_SHORT_NAMES.items()]
    step = config.KEY_ITEMS_PER_LINE
    return "\n".join(", ".join(entries[start:start + step])
                     for start in range(0, len(entries), step))


def plot_top_patterns(patterns):
    """Draws the most frequent patterns.

    Args:
        patterns: DataFrame sorted by decreasing support.

    Returns:
        A matplotlib Figure.
    """
    top = patterns.head(config.TOP_PATTERNS)
    figure = Figure(figsize=config.HEATMAP_SIZE, layout="tight")
    axis = figure.subplots()
    axis.barh(top["pattern"].map(shorten_pattern),
              top["relative_support"] * 100)
    axis.invert_yaxis()
    axis.grid(True, alpha=config.GRID_ALPHA)
    axis.set_axisbelow(True)
    axis.set_title("Motifs fermés les plus fréquents")
    axis.set_xlabel("Support relatif (%)\n\n" + abbreviation_key())
    axis.set_ylabel("Motif")
    return figure


def plot_retention_gaps(comparison):
    """Draws the patterns that differ the most between the two groups.

    Args:
        comparison: DataFrame returned by compare_supports.

    Returns:
        A matplotlib Figure.
    """
    # half of the figure for each group, otherwise one side hides the other
    count = config.RETENTION_PATTERNS_PER_SIDE
    churned_side = comparison[comparison["gap_points"] > 0].nlargest(
        count, "gap_points")
    retained_side = comparison[comparison["gap_points"] < 0].nsmallest(
        count, "gap_points")
    top = pd.concat([churned_side, retained_side])
    positions = np.arange(len(top))
    figure = Figure(figsize=config.HEATMAP_SIZE, layout="tight")
    axis = figure.subplots()
    height = 0.4
    axis.barh(positions - height / 2, top["retained_support"] * 100, height,
              label="Fidèles")
    axis.barh(positions + height / 2, top["churned_support"] * 100, height,
              label="Désabonnés")
    axis.set_yticks(positions, top["pattern"].map(shorten_pattern))
    axis.invert_yaxis()
    axis.grid(True, alpha=config.GRID_ALPHA)
    axis.set_axisbelow(True)
    axis.set_title("Motifs les plus typiques de chaque groupe")
    axis.set_xlabel("Support relatif (%)\n\n" + abbreviation_key())
    axis.set_ylabel("Motif")
    axis.legend(title="Statut")
    # line between the two families of patterns
    if len(churned_side) and len(retained_side):
        axis.axhline(len(churned_side) - 0.5, color="black", linewidth=1)
    return figure
