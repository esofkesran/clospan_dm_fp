"""Execution of CloSpan through SPMF and reading of its output."""

import re
import subprocess
import time
from dataclasses import dataclass

import pandas as pd

import config


@dataclass
class RunResult:
    """Outcome of one CloSpan execution."""

    status: str
    time_s: float|None = None
    spmf_time_s: float|None = None
    memory_mb: float|None = None
    log: str = ""


def run_clospan(input_path, output_path, min_support,
                timeout=config.TIMEOUT_SECONDS):
    """Runs CloSpan once.

    The time is measured from Python, so it includes the Java startup.

    Args:
        input_path: SPMF sequence database.
        output_path: File where SPMF writes the patterns.
        min_support: Relative minimum support, between 0 and 1.
        timeout: Time limit in seconds.

    Returns:
        A RunResult.

    Raises:
        FileNotFoundError: If spmf.jar is missing.
    """
    if not config.SPMF_JAR.exists():
        raise FileNotFoundError("spmf.jar est introuvable dans le dossier lib/.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.unlink(missing_ok=True)  # never read an old result

    command = [
        "java", f"-Xmx{config.JAVA_MAX_HEAP}", "-jar", str(config.SPMF_JAR),
        "run", config.SPMF_ALGORITHM, str(input_path), str(output_path),
        f"{round(min_support * 100, 2):g}%",
    ]
    start = time.perf_counter()
    try:
        process = subprocess.run(command, capture_output=True, text=True,
                                 timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        output_path.unlink(missing_ok=True)  # partial output
        return RunResult(config.STATUS_TIMEOUT)
    duration = time.perf_counter() - start

    log = process.stdout + process.stderr
    # SPMF can print a Java exception and still exit normally
    failed = (process.returncode != 0 or not output_path.exists()
              or "Exception" in log or "OutOfMemoryError" in log)
    if failed:
        return RunResult(config.STATUS_ERROR, log=log)

    memory = re.search(r"memory[^\d\n]*(\d+(?:\.\d+)?)", log, re.IGNORECASE)
    spmf_time = re.search(r"Total time ~\s*(\d+)\s*ms", log)
    return RunResult(
        config.STATUS_OK,
        time_s=duration,
        # SPMF gives milliseconds
        spmf_time_s=int(spmf_time.group(1)) / 1000 if spmf_time else None,
        memory_mb=float(memory.group(1)) if memory else None,
        log=log,
    )


def read_patterns(output_path, sequence_count):
    """Reads the patterns found by SPMF and decodes the items.

    Args:
        output_path: SPMF output file.
        sequence_count: Number of sequences of the mined database.

    Returns:
        A DataFrame sorted by decreasing support.
    """
    rows = []
    with open(output_path, encoding="utf-8") as file:
        for line in file:
            if "#SUP:" not in line:
                continue
            items_part, support_part = line.split("#SUP:")
            items = [config.ITEM_NAMES[int(token)] for token in items_part.split()
                     if token != config.SPMF_ITEMSET_END]
            support = int(support_part.split()[0])
            rows.append({
                "pattern": config.PATTERN_SEPARATOR.join(items),
                "length": len(items),
                "support": support,
                "relative_support": support / sequence_count,
            })
    columns = ["pattern", "length", "support", "relative_support"]
    patterns = pd.DataFrame(rows, columns=columns)
    return patterns.sort_values("support", ascending=False)
