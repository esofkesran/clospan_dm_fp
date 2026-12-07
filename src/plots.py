"""Figures of the descriptive analysis."""

import numpy as np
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
    # same bins for both groups so that they can be compared
    bins = np.histogram_bin_edges(lengths["n_events"], bins=config.HISTOGRAM_BINS)

    for status, label in config.STATUS_LABELS.items():
        values = lengths.loc[lengths["status"] == status, "n_events"]
        if values.empty:
            continue
        # percentages, because the groups don't have the same size
        weights = np.full(len(values), 100 / len(values))
        axis.hist(values, bins=bins, weights=weights, alpha=0.6, label=label)

    axis.set_title("Longueur des séquences par groupe de clients")
    axis.set_xlabel("Nombre d'événements par client")
    axis.set_ylabel("Clients du groupe (%)")
    axis.legend(title="Statut")
    return figure


def plot_heatmap(matrix, title, x_label, y_label):
    """Draws an annotated heatmap of percentages.

    Args:
        matrix: DataFrame of percentages.
        title: Figure title.
        x_label: Label of the horizontal axis.
        y_label: Label of the vertical axis.

    Returns:
        A matplotlib Figure.
    """
    figure = Figure(figsize=config.HEATMAP_SIZE, layout="tight")
    axis = figure.subplots()
    image = axis.imshow(matrix.values, cmap=config.HEATMAP_COLORS)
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
