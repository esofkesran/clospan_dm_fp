"""Repeated executions, averaged measures and saved parameters."""

import json
import os
import platform
import subprocess
from datetime import datetime

import pandas as pd

import config
from mining import read_patterns, run_clospan


def mean_or_none(values):
    """Averages the available values.

    Args:
        values: List of numbers, possibly containing None.

    Returns:
        The mean, or None if there is no value.
    """
    known = [value for value in values if value is not None]
    return sum(known) / len(known) if known else None


def run_repeated(input_path, output_path, min_support,
                 repetitions=config.REPETITIONS, timeout=config.TIMEOUT_SECONDS):
    """Runs CloSpan several times with the same parameters.

    Stops at the first timeout or error, in which case no mean is given.

    Args:
        input_path: SPMF sequence database.
        output_path: SPMF output file.
        min_support: Relative minimum support.
        repetitions: Number of executions.
        timeout: Time limit of each execution, in seconds.

    Returns:
        A tuple (summary dict, log of the last execution).
    """
    runs = []
    for _ in range(repetitions):
        result = run_clospan(input_path, output_path, min_support, timeout)
        runs.append(result)
        if result.status != config.STATUS_OK:
            break

    last = runs[-1]
    summary = {"status": last.status, "mean_time_s": None,
               "mean_spmf_time_s": None, "mean_memory_mb": None}
    if last.status == config.STATUS_OK:
        summary["mean_time_s"] = mean_or_none([run.time_s for run in runs])
        summary["mean_spmf_time_s"] = mean_or_none(
            [run.spmf_time_s for run in runs])
        summary["mean_memory_mb"] = mean_or_none([run.memory_mb for run in runs])
    return summary, last.log


def save_parameters():
    """Saves the software, hardware and execution parameters."""
    java = subprocess.run(["java", "-version"], capture_output=True, text=True,
                          check=False)
    # these details are read differently depending on the system
    cpu = platform.processor() or platform.machine()
    ram_gb = None  # stays empty where sysconf doesn't exist (Windows)
    if hasattr(os, "sysconf"):
        ram_gb = round(
            os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3, 1)

    if os.path.exists("/proc/cpuinfo"):  # Linux gives a better CPU name
        with open("/proc/cpuinfo", encoding="utf-8") as file:
            for line in file:
                if line.startswith("model name"):
                    cpu = line.split(":", 1)[1].strip()
                    break

    parameters = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "system": platform.platform(),
        "cpu": cpu,
        "ram_gb": ram_gb,
        "python": platform.python_version(),
        "java": java.stderr.splitlines()[0],
        "spmf": config.SPMF_VERSION,
        "java_max_heap": config.JAVA_MAX_HEAP,
        "timeout_s": config.TIMEOUT_SECONDS,
        "repetitions": config.REPETITIONS,
        "min_supports": config.MIN_SUPPORTS,
        "event_limit": None,
    }
    with open(config.PARAMETERS_FILE, "w", encoding="utf-8") as file:
        json.dump(parameters, file, indent=2)


def run_report_benchmarks():
    """Mines every report database with every minimum support.

    After a timeout or error, lower supports of that database are skipped.

    Returns:
        A DataFrame with one row per database and support.
    """
    for folder in (config.PATTERNS_DIR, config.LOGS_DIR):
        folder.mkdir(parents=True, exist_ok=True)
    save_parameters()

    rows = []
    for view, group in config.REPORT_DATABASES:
        input_path = config.PROCESSED_DIR / f"{view}_{group}.txt"
        with open(input_path, encoding="utf-8") as file:
            sequence_count = sum(1 for _ in file)

        stopped = False
        for min_support in sorted(config.MIN_SUPPORTS[view], reverse=True):
            name = f"{view}_{group}_{round(min_support * 100):02d}"
            row = {"view": view, "group": group, "min_support": min_support,
                   "status": config.STATUS_SKIPPED, "mean_time_s": None,
                   "mean_spmf_time_s": None, "mean_memory_mb": None,
                   "pattern_count": None}

            if not stopped:
                output_path = config.PATTERNS_DIR / f"{name}.txt"
                summary, log = run_repeated(input_path, output_path, min_support)
                row.update(summary)
                (config.LOGS_DIR / f"{name}.log").write_text(log, encoding="utf-8")

                if row["status"] == config.STATUS_OK:
                    patterns = read_patterns(output_path, sequence_count)
                    patterns.to_csv(output_path.with_suffix(".csv"), index=False)
                    row["pattern_count"] = len(patterns)
                else:
                    stopped = True

            print(f"{name}: {row['status']}, patterns={row['pattern_count']}, "
                  f"time={row['mean_time_s']}")
            rows.append(row)
            # saved after each support, so nothing is lost if interrupted
            pd.DataFrame(rows).to_csv(config.BENCHMARK_FILE, index=False)

    return pd.DataFrame(rows)
