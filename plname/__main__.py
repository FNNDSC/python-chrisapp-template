"""The ``plname`` command: the plugin's flags and its ChRIS entry point.

``main`` is what ChRIS runs. The ``@chris_plugin`` decorator adds the two
positional directories to the parser, parses the command line, checks that the
directories exist, and calls ``main`` with the parsed options and the two paths.
It also records the plugin's title, category and resource needs, which
``chris_plugin_info`` turns into the description ChRIS registers.

``@timed``, beneath it, times each run and writes one line of JSON to standard
error when the run ends: how long it took, on which host, and whether it
worked. The order of the two decorators matters; keep it.

Key components:
    - TITLE, CATEGORY, MIN_MEMORY, MIN_CPU, MIN_GPU: what ChRIS is told about the plugin.
    - parser: the plugin's flags.
    - main: the plugin.

Typical usage:
    plname --word ChRIS incoming/ outgoing/
    python -m plname --help

Dependencies:
    chris_plugin, pflog. Exits 0 on success, 1 when no input file matched, 2 on a
    flag whose value cannot be used.
"""

# No ``from __future__ import annotations`` in this one module. chris_plugin
# compares the annotations of ``main`` with the classes ``Namespace`` and ``Path``
# themselves, and that import would turn them into strings; the plugin would
# then refuse to start. ruff.toml exempts this file from the rule for the same reason.

import sys
from argparse import ArgumentDefaultsHelpFormatter, ArgumentParser, Namespace
from pathlib import Path

from chris_plugin import chris_plugin
from pflog import timed

from plname import __version__
from plname.models import RunSummary
from plname.plname import DEFAULT_PATTERN, DEFAULT_WORD, CountOptions, run_execute
from plname.resources import banner_read

TITLE: str = "Count a word in text files"
CATEGORY: str = "Utility"
MIN_MEMORY: str = "100Mi"
MIN_CPU: str = "1000m"
MIN_GPU: int = 0

EXIT_OK: int = 0
EXIT_FAILED: int = 1
EXIT_USAGE: int = 2

# Every flag becomes a field of the form ChRIS shows its users, so a flag is
# ``store``, ``store_true`` or ``store_false``, takes a str, int, float or bool,
# and has a default. A flag marked ``required=True`` would be demanded of every
# user of every form; check the value in ``main`` instead.
parser: ArgumentParser = ArgumentParser(
    prog="plname",
    description="A ChRIS plugin that counts occurrences of a word in every text file of its input",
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

    countOptions: CountOptions = CountOptions(
        word=options.word,
        pattern=options.pattern,
        ignoreCase=options.ignoreCase,
        showTotal=options.total,
        showPercent=options.percent,
        top=options.top,
    )
    summary: RunSummary = run_execute(countOptions, inputDir, outputDir)
    if not summary.files:
        print(f"{parser.prog}: no file in {inputDir} matches {options.pattern!r}", file=sys.stderr)
        return EXIT_FAILED

    for record in summary.files:
        print(f"{record.count:>8}  {record.inputFile.relative_to(inputDir)}")
    # Flushed, so that the record of the run, which goes to standard error
    # after this function returns, comes last when both streams share a log.
    print(f"{summary.count:>8}  total, in {len(summary.files)} file(s)", flush=True)
    return EXIT_OK


if __name__ == "__main__":
    # The decorator parses the command line and supplies the three arguments.
    sys.exit(main())  # pylint: disable=no-value-for-parameter
