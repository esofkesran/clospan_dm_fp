"""Streamlit interface. Run with: streamlit run src/app.py"""

import io
import tempfile
from pathlib import Path

import streamlit as st

import config
import descriptive_stats as stats
import plots
import retention
import sequences
from benchmark import run_repeated
from documentation import DOCUMENTATION
from mining import read_patterns
from preprocessing import prepare_events

FREQUENT = "Services et actions fréquents"
ADOPTION = "Séquences d'adoption"
RETENTION = "Rétention (fidèles / désabonnés)"


@st.cache_data(show_spinner="Préparation des données...")
def load_events(content):
    """Prepares the uploaded file.

    Args:
        content: Bytes of the uploaded CSV.

    Returns:
        A tuple (events, cleaning report).
    """
    return prepare_events(io.BytesIO(content))


def clear_result():
    """Forgets the previous results when the file changes or is removed."""
    st.session_state.pop("result", None)


def choose_settings(events):
    """Draws the settings of the analysis tab.

    Args:
        events: Cleaned events.

    Returns:
        A dict of the chosen settings.
    """
    st.subheader("Réglages")
    left, middle, right = st.columns(3)

    analysis = left.radio("Analyse", [FREQUENT, ADOPTION, RETENTION])
    is_adoption = analysis == ADOPTION

    group = config.GROUP_ALL
    if analysis != RETENTION:
        group = middle.selectbox(
            "Groupe", list(config.GROUP_LABELS), format_func=config.GROUP_LABELS.get)
    profiles = sorted(events[config.PROFILE_COLUMN].unique())
    profile = middle.selectbox("Profil", ["Tous"] + profiles)

    default = (config.DEFAULT_SUPPORT_ADOPTION if is_adoption
               else config.DEFAULT_SUPPORT_FULL)
    support = middle.slider("Support minimum (%)", 1, 100, default,
                            key=f"support_{analysis}")

    timeout = right.number_input(
        "Limite de temps (s)", min_value=10, value=config.TIMEOUT_SECONDS)
    repetitions = right.number_input(
        "Répétitions", min_value=1, max_value=config.MAX_REPETITIONS,
        value=config.REPETITIONS)

    last_n = None
    if not is_adoption and right.checkbox("Limiter aux derniers événements"):
        last_n = right.number_input(
            "Nombre d'événements", min_value=1, value=config.DEFAULT_EVENT_LIMIT)

    return {
        "analysis": analysis,
        "view": config.VIEW_ADOPTION if is_adoption else config.VIEW_FULL,
        "group": group,
        "profile": None if profile == "Tous" else profile,
        "min_support": support / 100,
        "last_n": last_n,
        "timeout": timeout,
        "repetitions": repetitions,
    }


def mine_group(events, group, settings):
    """Builds the sequences of a group and runs CloSpan on them.

    Args:
        events: Cleaned events.
        group: Group of customers.
        settings: Dict returned by choose_settings.

    Returns:
        A dict with the measures, patterns and sequences.
    """
    selected = sequences.filter_customers(events, group, settings["profile"])
    database = sequences.build_sequences(
        selected, settings["view"], settings["last_n"])

    # temporary files, so the report results are never overwritten
    with tempfile.TemporaryDirectory() as folder:
        input_path = Path(folder) / "input.txt"
        output_path = Path(folder) / "output.txt"
        count = sequences.write_spmf_file(database, input_path)
        summary, log = run_repeated(
            input_path, output_path, settings["min_support"],
            settings["repetitions"], settings["timeout"])
        patterns = None
        if summary["status"] == config.STATUS_OK:
            patterns = read_patterns(output_path, count)

    return {"group": group, "customers": count, "database": database,
            "summary": summary, "log": log, "patterns": patterns}


def run_analysis(events, settings):
    """Runs the chosen analysis.

    Args:
        events: Cleaned events.
        settings: Dict returned by choose_settings.

    Returns:
        A dict with the settings, the runs and the comparison (or None).
    """
    groups = [settings["group"]]
    if settings["analysis"] == RETENTION:
        groups = [config.GROUP_RETAINED, config.GROUP_CHURNED]
    runs = [mine_group(events, group, settings) for group in groups]

    comparison = None
    all_done = all(run["patterns"] is not None for run in runs)
    if settings["analysis"] == RETENTION and all_done:
        retained, churned = runs
        comparison = retention.compare_supports(
            retained["patterns"], churned["patterns"],
            retained["database"], churned["database"])
    return {"settings": settings, "runs": runs, "comparison": comparison}


def show_measures(run, timeout):
    """Shows the performance of one execution.

    Args:
        run: Dict returned by mine_group.
        timeout: Time limit used, in seconds.
    """
    summary = run["summary"]
    st.subheader(config.GROUP_LABELS[run["group"]])
    if summary["status"] == config.STATUS_TIMEOUT:
        st.warning(f"Limite de {timeout} s dépassée. Augmentez le support.")
        return
    if summary["status"] == config.STATUS_ERROR:
        st.error("CloSpan a échoué.")
        st.code(run["log"])
        return

    columns = st.columns(4)
    columns[0].metric("Clients", run["customers"])
    columns[1].metric("Motifs", len(run["patterns"]))
    spmf_time = summary["mean_spmf_time_s"]
    columns[2].metric("Temps SPMF", "-" if spmf_time is None else f"{spmf_time:.2f} s")
    memory = summary["mean_memory_mb"]
    columns[3].metric("Mémoire", "-" if memory is None else f"{memory:.0f} Mo")


def show_results(result):
    """Shows measures, patterns, chart and export button.

    Args:
        result: Dict returned by run_analysis.
    """
    settings = result["settings"]
    st.caption(
        f"{settings['analysis']} | support {settings['min_support']:.0%} | "
        f"profil {settings['profile'] or 'Tous'} | "
        f"limite d'événements {settings['last_n'] or 'aucune'} | "
        f"{settings['repetitions']} répétition(s)")
    for run in result["runs"]:
        show_measures(run, settings["timeout"])

    is_retention = settings["analysis"] == RETENTION
    table = result["comparison"] if is_retention else result["runs"][0]["patterns"]
    if table is None:
        return

    # display filter only, no need to mine again
    min_length = st.number_input(
        "Longueur minimale des motifs", min_value=1,
        value=config.DEFAULT_MIN_LENGTH)
    table = table[table["length"] >= min_length]
    if table.empty:
        st.info("Aucun motif. Essayez un support ou une longueur plus faible.")
        return

    if is_retention:
        figure_title = "Comparaison des deux groupes"
        table_title = "Supports des motifs chez les fidèles et les désabonnés"
        draw = plots.plot_retention_gaps
    else:
        figure_title = "Principaux motifs"
        table_title = "Liste des motifs fermés"
        draw = plots.plot_top_patterns

    st.subheader(figure_title)
    st.pyplot(draw(table))

    st.subheader(table_title)
    shown = table.rename(columns=config.DISPLAY_COLUMNS)
    st.dataframe(shown, hide_index=True)
    st.download_button("Exporter (CSV)", shown.to_csv(index=False),
                       "resultats.csv", "text/csv")


def show_section(title, description):
    """Writes the title and description of a statistics section.

    Args:
        title: Section title.
        description: Short explanation shown under the title.
    """
    st.subheader(title)
    st.write(description)


def show_statistics(events):
    """Shows the descriptive analysis of the uploaded file.

    Args:
        events: Cleaned events.
    """
    st.info("Ces statistiques portent sur l'ensemble du fichier importé.")
    lengths = stats.customer_lengths(events)

    show_section(
        "Longueur des séquences",
        "Nombre de clients et d'événements par client, au total et par statut. "
        "La dernière colonne indique le nombre moyen de services différents utilisés.")
    st.dataframe(stats.length_summary(lengths).rename(columns=config.DISPLAY_COLUMNS))

    show_section(
        "Fréquence des services",
        "Nombre total d'événements de chaque service. "
        "Un même client peut compter plusieurs fois.")
    st.pyplot(plots.plot_event_frequencies(stats.event_frequencies(events)))

    show_section(
        "Répartition des longueurs",
        "Part des clients de chaque groupe selon leur nombre d'événements.")
    st.pyplot(plots.plot_length_histogram(lengths))

    show_section(
        "Enchaînements immédiats",
        "Chaque ligne indique, après un service donné, la part de chaque service "
        "utilisé juste ensuite (total de 100 % par ligne, aux arrondis près).")
    st.pyplot(plots.plot_heatmap(
        stats.transition_matrix(events), "Transitions entre services consécutifs",
        "Service suivant", "Service courant"))

    show_section(
        "Ordre d'adoption",
        "Pour chaque service, position à laquelle les clients l'utilisent pour la "
        "première fois dans la période observée (1 = premier service).")
    st.pyplot(plots.plot_heatmap(
        stats.adoption_rank_matrix(events), "Rang de première utilisation des services",
        "Rang d'adoption", "Service", x_rotation=0))


def main():
    """Builds the page."""
    st.title("Analyse des comportements clients")
    uploaded = st.file_uploader("Importer des événements (CSV)", type="csv",
                                on_change=clear_result)

    events = None
    if uploaded is not None:
        try:
            events, _ = load_events(uploaded.getvalue())
        except ValueError as error:
            st.error(str(error))

    analysis_tab, statistics_tab, documentation_tab = st.tabs(
        ["Analyse", "Statistiques", "Documentation"])

    with documentation_tab:
        st.markdown(DOCUMENTATION)

    if events is None:
        for tab in (analysis_tab, statistics_tab):
            tab.info("Importez un fichier CSV pour commencer.")
        return

    with analysis_tab:
        settings = choose_settings(events)
        if st.button("Lancer CloSpan", type="primary"):
            try:
                with st.spinner("Fouille en cours..."):
                    st.session_state["result"] = run_analysis(events, settings)
            except (ValueError, FileNotFoundError) as error:
                clear_result()
                st.error(str(error))
        # kept in the session so widgets don't erase the results
        if "result" in st.session_state:
            show_results(st.session_state["result"])

    with statistics_tab:
        show_statistics(events)


main()
