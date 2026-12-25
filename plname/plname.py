"""What the plugin does. START HERE: this is the file to edit.

The work is two functions. ``file_process`` does the job for one input file,
and is the one to rewrite first. ``run_execute`` calls it for every file the
pattern selects, and can usually stay as it is. ``CountOptions`` holds the
settings they are given; a new flag is a new field there, and a new line in
``__main__.py``.

Nothing here knows about argparse or ``@chris_plugin``, so a test or another
program can call these functions directly.

Key components:
    - CountOptions: the settings of one run.
    - OUTPUT_SUFFIX: what replaces an input file's extension in the output tree.
    - file_process: count the word in one file and write the count.
    - run_execute: do that for every selected file.

Typical usage:
    summary = run_execute(CountOptions(word="ChRIS"), Path("in"), Path("out"))
    print(summary.total)

Dependencies:
    chris_plugin, for ``PathMapper``. Input files are read as UTF-8 text.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from chris_plugin import PathMapper

from plname.counting import occurrences_count
from plname.models import FileCount, RunSummary

DEFAULT_WORD: str = "ChRIS"
DEFAULT_PATTERN: str = "**/*.txt"
OUTPUT_SUFFIX: str = ".count.txt"


@dataclass(frozen=True)
class CountOptions:
    """The settings of one run. A new flag is a new field here.

    Attributes:
        word: The word to count. Must not be empty.
        pattern: Glob, relative to the input directory, selecting the files to read.
        ignoreCase: Count ``chris`` and ``ChRIS`` as the same word.

    Example:
        >>> CountOptions(word="brain").pattern
        '**/*.txt'
    """

    word: str = DEFAULT_WORD
    pattern: str = DEFAULT_PATTERN
    ignoreCase: bool = False


# ---------------------------------------------------------------------------
# Your analysis goes here. Replace the body of file_process with your own work:
# read inputFile, do something, write outputFile.
# ---------------------------------------------------------------------------


def file_process(inputFile: Path, outputFile: Path, options: CountOptions) -> FileCount:
    """Count the word in one file and write the count beside its name in the output tree.

    Args:
        inputFile: Text file to read.
        outputFile: File to write the count to. Its directory must exist.
        options: The word and how to match it.

    Returns:
        The record of what was read, written and counted.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> _ = (work / "a.txt").write_text("ChRIS and ChRIS")
        >>> file_process(work / "a.txt", work / "a.count.txt", CountOptions()).count
        2
        >>> (work / "a.count.txt").read_text().strip()
        '2'
    """
    text: str = inputFile.read_text(encoding="utf-8", errors="replace")
    count: int = occurrences_count(text, options.word, options.ignoreCase)
    outputFile.write_text(f"{count}\n", encoding="utf-8")
    return FileCount(inputFile=inputFile, outputFile=outputFile, count=count)


# ---------------------------------------------------------------------------
# From here down is the walk over the input tree. It rarely needs changing.
# ---------------------------------------------------------------------------


def run_execute(options: CountOptions, inputDir: Path, outputDir: Path) -> RunSummary:
    """Count the word in every file of the input tree that the pattern selects.

    ``PathMapper`` pairs each selected input file with a path of the same shape
    under the output directory and creates the directories on the way, so
    ``in/sub/a.txt`` becomes ``out/sub/a.count.txt``.

    Args:
        options: The word, the file pattern and how to match.
        inputDir: Directory to read. Never written to.
        outputDir: Directory to write. Created by the caller.

    Returns:
        One record per file read. No records if the pattern selected nothing.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> (work / "in").mkdir(); (work / "out").mkdir()
        >>> _ = (work / "in" / "a.txt").write_text("a ChRIS plugin")
        >>> run_execute(CountOptions(), work / "in", work / "out").total
        1
    """
    mapper: PathMapper = PathMapper.file_mapper(
        inputDir, outputDir, glob=options.pattern, suffix=OUTPUT_SUFFIX, fail_if_empty=False
    )
    records: list[FileCount] = [
        file_process(inputFile, outputFile, options) for inputFile, outputFile in mapper
    ]
    return RunSummary(files=records)
