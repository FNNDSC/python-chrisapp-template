"""The plugin. START HERE: this is the file to edit.

It holds everything a first change needs, in the order you are likely to need it:

1. the flags (``parser``);
2. ``file_process``, which does the job for one input file. Rewrite this first;
3. ``run_execute``, which calls it for every file the pattern selects, and can
   usually stay as it is;
4. ``main``, the function ChRIS runs.

A flag is one ``parser.add_argument`` line. Its value then arrives in ``main``
as ``options.<name>``, and ``options`` is handed down unchanged to
``run_execute`` and ``file_process``.

The ``@chris_plugin`` decorator on ``main`` adds the two positional directories
to the parser, parses the command line, checks that the directories exist, and
calls ``main`` with the parsed options and the two paths. It also records the
plugin's title, category and resource needs, which ``chris_plugin_info`` turns
into the description ChRIS registers. ``@timed``, beneath it, times each run and
writes one line of JSON to standard error when the run ends: how long it took,
on which host, and whether it worked. The order of the two decorators matters;
keep it.

Key components:
    - TITLE, DESCRIPTION, CATEGORY, MIN_MEMORY, MIN_CPU, MIN_GPU: what ChRIS is told
      about the plugin.
    - parser: the plugin's flags.
    - OUTPUT_SUFFIX: what replaces an input file's extension in the output tree.
    - report_render: the text written for one file.
    - file_process: count the word in one file and write the report.
    - run_execute: do that for every selected file.
    - main: the plugin.

Typical usage:
    plname --word ChRIS incoming/ outgoing/
    python -m plname --help

    summary = run_execute(parser.parse_args(["--word", "ChRIS"]), Path("in"), Path("out"))
    print(summary.count)

Dependencies:
    chris_plugin, pflog. Input files are read as UTF-8 text. Exits 0 on success,
    1 when no input file matched, 2 on a flag whose value cannot be used.
"""

# No ``from __future__ import annotations`` in this one module. chris_plugin
# compares the annotations of ``main`` with the classes ``Namespace`` and ``Path``
# themselves, and that import would turn them into strings; the plugin would
# then refuse to start. ruff.toml exempts this file from the rule for the same reason.

import sys
from argparse import ArgumentDefaultsHelpFormatter, ArgumentParser, Namespace
from pathlib import Path

from chris_plugin import PathMapper, chris_plugin
from pflog import timed

from plname import __version__
from plname.counting import frequencies_rank, occurrences_count, words_count
from plname.models import FileCount, RunSummary, WordFrequency
from plname.resources import banner_read

TITLE: str = "Count a word in text files"
DESCRIPTION: str = (
    "A ChRIS plugin that counts occurrences of a word in every text file of its input"
)
CATEGORY: str = "Utility"
MIN_MEMORY: str = "100Mi"
MIN_CPU: str = "1000m"
MIN_GPU: int = 0

DEFAULT_WORD: str = "ChRIS"
DEFAULT_PATTERN: str = "**/*.txt"
OUTPUT_SUFFIX: str = ".count.txt"

EXIT_OK: int = 0
EXIT_FAILED: int = 1
EXIT_USAGE: int = 2

# ---------------------------------------------------------------------------
# The flags. One add_argument line each; the value is then options.<name>.
#
# Every flag becomes a field of the form ChRIS shows its users, so a flag is
# ``store``, ``store_true`` or ``store_false``, takes a str, int, float or bool,
# and has a default. A flag marked ``required=True`` would be demanded of every
# user of every form; check the value in ``main`` instead.
# ---------------------------------------------------------------------------

parser: ArgumentParser = ArgumentParser(
    prog="plname",
    description=DESCRIPTION,
    formatter_class=ArgumentDefaultsHelpFormatter,
)
parser.add_argument("-w", "--word", type=str, default=DEFAULT_WORD, help="word to count")
parser.add_argument(
    "-p", "--pattern", type=str, default=DEFAULT_PATTERN, help="glob selecting the input files"
)
parser.add_argument(
    "-i", "--ignoreCase", action="store_true", help="treat upper and lower case as the same"
)
parser.add_argument(
    "-t", "--total", action="store_true", help="also report the number of words in each file"
)
parser.add_argument(
    "-P",
    "--percent",
    action="store_true",
    help="also report the word's share of all the words, as a percentage",
)
parser.add_argument(
    "-n", "--top", type=int, default=0, help="also report this many of the most frequent words"
)
parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")


# ---------------------------------------------------------------------------
# Your analysis goes here. Replace the body of file_process with your own work:
# read inputFile, do something, write outputFile.
# ---------------------------------------------------------------------------


def report_render(record: FileCount, options: Namespace) -> str:
    """Write out what was counted in one file, one ``name: value`` line per fact.

    Args:
        record: What was counted.
        options: The parsed flags; ``total`` and ``percent`` choose the facts.

    Returns:
        The report, ending in a newline. The count is always in it.

    Example:
        >>> record = FileCount(Path("a.txt"), Path("a.count.txt"), count=2, total=7)
        >>> print(report_render(record, parser.parse_args(["--total", "--percent"])), end="")
        count: 2
        total: 7
        percent: 28.57
    """
    lines: list[str] = [f"count: {record.count}"]
    if options.total:
        lines.append(f"total: {record.total}")
    if options.percent:
        lines.append(f"percent: {record.percent:.2f}")
    if record.frequencies:
        ranked: str = ", ".join(f"{entry.word} {entry.count}" for entry in record.frequencies)
        lines.append(f"top: {ranked}")
    return "\n".join(lines) + "\n"


def file_process(inputFile: Path, outputFile: Path, options: Namespace) -> FileCount:
    """Count the word in one file and write a report beside its name in the output tree.

    Args:
        inputFile: Text file to read.
        outputFile: File to write the report to. Its directory must exist.
        options: The parsed flags: the word, how to match it, and what to report.

    Returns:
        The record of what was read, written and counted.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> _ = (work / "a.txt").write_text("ChRIS and ChRIS")
        >>> file_process(work / "a.txt", work / "a.count.txt", parser.parse_args([])).count
        2
        >>> (work / "a.count.txt").read_text().strip()
        'count: 2'
    """
    text: str = inputFile.read_text(encoding="utf-8", errors="replace")
    count: int = occurrences_count(text, options.word, options.ignoreCase)
    total: int = words_count(text)
    frequencies: list[WordFrequency] = frequencies_rank(text, options.top, options.ignoreCase)
    record: FileCount = FileCount(
        inputFile=inputFile,
        outputFile=outputFile,
        count=count,
        total=total,
        frequencies=frequencies,
    )
    outputFile.write_text(report_render(record, options), encoding="utf-8")
    return record


# ---------------------------------------------------------------------------
# From here down is the walk over the input tree, and then main. Both rarely
# need changing.
# ---------------------------------------------------------------------------


def run_execute(options: Namespace, inputDir: Path, outputDir: Path) -> RunSummary:
    """Count the word in every file of the input tree that the pattern selects.

    ``PathMapper`` pairs each selected input file with a path of the same shape
    under the output directory and creates the directories on the way, so
    ``in/sub/a.txt`` becomes ``out/sub/a.count.txt``.

    Args:
        options: The parsed flags; ``pattern`` selects the files.
        inputDir: Directory to read. Never written to.
        outputDir: Directory to write. Created by the caller.

    Returns:
        One record per file read. No records if the pattern selected nothing.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> (work / "in").mkdir(); (work / "out").mkdir()
        >>> _ = (work / "in" / "a.txt").write_text("a ChRIS plugin")
        >>> run_execute(parser.parse_args([]), work / "in", work / "out").count
        1
    """
    mapper: PathMapper = PathMapper.file_mapper(
        inputDir, outputDir, glob=options.pattern, suffix=OUTPUT_SUFFIX, fail_if_empty=False
    )
    records: list[FileCount] = [
        file_process(inputFile, outputFile, options) for inputFile, outputFile in mapper
    ]
    return RunSummary(files=records)


@chris_plugin(
    parser=parser,
    title=TITLE,
    category=CATEGORY,
    min_memory_limit=MIN_MEMORY,
    min_cpu_limit=MIN_CPU,
    min_gpu_limit=MIN_GPU,
)
@timed(parser.prog)
def main(options: Namespace, inputDir: Path, outputDir: Path) -> int:
    """Run the plugin: count the word in every selected file of the input tree.

    Args:
        options: The parsed flags.
        inputDir: Directory of input files, read-only when ChRIS runs the plugin.
        outputDir: Directory for output files; it exists when this is called.

    Returns:
        The process's exit status: 0, 1 or 2 as the module docstring says.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> (work / "in").mkdir()
        >>> _ = (work / "in" / "a.txt").write_text("a ChRIS plugin")
        >>> main(parser.parse_args(["--word", "plugin"]), work / "in", work / "out")
        ... # doctest: +SKIP
        0
    """
    print(banner_read(), end="", flush=True)
    if not options.word:
        print(f"{parser.prog}: --word must not be empty", file=sys.stderr)
        return EXIT_USAGE

    if options.top < 0:
        print(f"{parser.prog}: --top must not be negative", file=sys.stderr)
        return EXIT_USAGE

    summary: RunSummary = run_execute(options, inputDir, outputDir)
    if not summary.files:
        print(f"{parser.prog}: no file in {inputDir} matches {options.pattern!r}", file=sys.stderr)
        return EXIT_FAILED

    for record in summary.files:
        print(f"{record.count:>8}  {record.inputFile.relative_to(inputDir)}")
    # Flushed, so that the record of the run, which goes to standard error
    # after this function returns, comes last when both streams share a log.
    print(f"{summary.count:>8}  total, in {len(summary.files)} file(s)", flush=True)
    return EXIT_OK
